"""Pilote API sur le fournisseur `fake`, plafonds, registre et identité du protocole (AD-10, AD-11,
AD-15)."""

from __future__ import annotations

import dataclasses
import json

import httpx2
import pytest
from conftest import (
    EXAMPLES,
    TEST_PRICE,
    claude_model,
    fake_model,
    read_journal,
    scenario,
    write_examples,
)

from nn_weight_writing.budget import ledger
from nn_weight_writing.providers.anthropic import AnthropicProvider
from nn_weight_writing.providers.fake import FakeProvider, reply
from nn_weight_writing.providers.openrouter import OpenRouterProvider
from nn_weight_writing.providers.types import ProviderError, Usage
from nn_weight_writing.session import prompt
from nn_weight_writing.session.api_driver import decode_arguments
from nn_weight_writing.session.tools import catalogue
from nn_weight_writing.tasks.io import BundleError

RULES = 'def predict(raw):\n    return "ok"\n'
# 1000 × 1 + 100 × 2 = 1200 µ$ par appel au tarif de test.
CALL_USAGE = Usage(input=1000, output=100, provider_cost=0.0011)


def freeze_script():
    return [
        reply(calls=[("submit_rules", {"code": RULES})], usage=CALL_USAGE),
        reply(calls=[("run_on_examples", {}), ("freeze", {})], usage=CALL_USAGE),
    ]


def test_frozen_session_journal_and_ledger(session_env):
    provider = FakeProvider(freeze_script())
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert (outcome.reason, outcome.billed_usd, outcome.cost_equiv_usd) == (
        "frozen",
        0.0024,
        0.0024,
    )
    records = read_journal(outcome.run_dir)
    calls = [r for r in records if r["type"] == "model_call"]
    assert [(c["cost_equiv_usd"], c["billed_usd"], c["provider_cost"]) for c in calls] == [
        (0.0012, 0.0012, 0.0011),
        (0.0012, 0.0012, 0.0011),
    ]
    assert calls[0]["exchange"]["sent"][0]["role"] == "user"
    # Chaque échange porte ce qui a été envoyé depuis la réponse précédente, puis la réponse.
    assert [m["role"] for m in calls[1]["exchange"]["sent"]] == ["tool"]
    assert calls[1]["exchange"]["response"]["tool_calls"][1]["name"] == "freeze"
    assert records[0]["driver"] == "api" and records[0]["provider"] == "fake"
    rows = ledger.read(session_env.ledger)
    assert [(r.status, r.reserved_usd, r.billed_usd) for r in rows] == [
        ("reserved", 5.0, 0.0),
        ("closed", 0.0, 0.0024),
    ]
    # Le résultat d'outil renvoyé au modèle est celui du service.
    second = provider.requests[1].messages
    assert json.loads(second[-1].text) == {"ok": True}


def test_answer_without_tool_call_ends_in_pass_budget(session_env):
    provider = FakeProvider([reply("J'ai fini.")])
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert (outcome.reason, outcome.detail) == ("pass_budget", "l'agent a rendu la main sans geler")


def test_empty_answer_is_pass_budget_like_claude_code(session_env):
    # Ni texte ni outil (`stop`) : même fin que le pilote Claude Code (résultat `success`).
    provider = FakeProvider([dataclasses.replace(reply(), stop_reason="stop")])
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert (outcome.reason, outcome.detail) == ("pass_budget", "l'agent a rendu la main sans geler")


def test_truncated_answer_with_tool_call_is_error_and_tool_not_run(session_env):
    partial = reply(calls=[("submit_rules", '{"code": "def predict(raw):')], usage=CALL_USAGE)
    provider = FakeProvider([dataclasses.replace(partial, stop_reason="length")])
    outcome = session_env.run(fake_model(max_tokens=64), method="B", provider=provider)
    assert (outcome.reason, outcome.detail) == ("error", "réponse tronquée (length) à 64 jetons")
    records = read_journal(outcome.run_dir)
    assert not [r for r in records if r["type"] in ("tool_call", "refusal")]


def test_session_timeout_bounds_api_session(session_env, protocol):
    import time

    class SlowProvider(FakeProvider):
        def complete(self, request):
            time.sleep(0.2)
            return super().complete(request)

    fast = dataclasses.replace(protocol, session_timeout_s=0.1)
    looping = [reply(calls=[("run_on_examples", {})], usage=CALL_USAGE) for _ in range(5)]
    provider = SlowProvider(looping)
    outcome = session_env.run(fake_model(), method="B", provider=provider, protocol=fast)
    assert (outcome.reason, outcome.detail) == (
        "error",
        "délai de séance dépassé (0.1 s) avant le tour 2",
    )
    assert len(provider.requests) == 1
    rows = ledger.read(session_env.ledger)
    assert (rows[-1].status, rows[-1].billed_usd) == ("closed", 0.0012)


def test_open_event_logs_max_tokens_and_call_timeout(session_env):
    provider = FakeProvider([reply("fini")])
    provider.timeout_s = 3600.0
    outcome = session_env.run(fake_model(max_tokens=131072), method="B", provider=provider)
    opened = read_journal(outcome.run_dir)[0]
    assert (opened["max_tokens"], opened["call_timeout_s"]) == (131072, 3600.0)


def test_session_seed_is_sent_in_every_request(session_env):
    provider = FakeProvider([reply("fini")])
    session_env.run(fake_model(), method="B", provider=provider)
    assert [r.seed for r in provider.requests] == [7]


@pytest.mark.parametrize("stop", ["length", "max_tokens"])
def test_truncated_answer_is_error_not_pass_budget(session_env, stop):
    provider = FakeProvider([dataclasses.replace(reply(), stop_reason=stop)])
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert outcome.reason == "error"
    assert outcome.detail.startswith(f"réponse tronquée ({stop}) à ")
    # La réservation est levée sur ce chemin aussi (ligne `closed`, appel facturé compté).
    rows = ledger.read(session_env.ledger)
    assert [r.status for r in rows] == ["reserved", "closed"]
    assert rows[-1].billed_usd == outcome.billed_usd


def test_money_budget_stops_at_session_cap(session_env, protocol):
    capped = dataclasses.replace(protocol, max_session_usd=0.003)
    looping = [reply(calls=[("run_on_examples", {})], usage=CALL_USAGE) for _ in range(10)]
    provider = FakeProvider(looping)
    outcome = session_env.run(fake_model(), method="B", provider=provider, protocol=capped)
    assert outcome.reason == "money_budget"
    assert outcome.detail == "plafond de séance 0.003000 $ atteint"
    # 0.0012, 0.0024, 0.0036 : arrêt au troisième appel, sans exécuter ses outils.
    assert len(provider.requests) == 3
    assert outcome.billed_usd == 0.0036
    records = read_journal(outcome.run_dir)
    assert [r["number"] for r in records if r["type"] == "pass"] == [1, 2]
    rows = ledger.read(session_env.ledger)
    assert (rows[0].reserved_usd, rows[-1].status, rows[-1].billed_usd) == (0.003, "closed", 0.0036)


def test_turn_limit(session_env, protocol):
    limited = dataclasses.replace(protocol, turn_limit=3)
    provider = FakeProvider([reply(calls=[("submit_rules", {"code": RULES})]) for _ in range(9)])
    outcome = session_env.run(fake_model(), method="B", provider=provider, protocol=limited)
    assert (outcome.reason, outcome.detail) == ("turn_limit", "3 tours")
    assert len(provider.requests) == 3


@pytest.mark.parametrize("raw", ["{pas du json", "[1, 2]", "42"])
def test_non_json_tool_arguments_are_refused_not_fatal(session_env, raw):
    provider = FakeProvider([reply(calls=[("submit_rules", raw)]), *freeze_script()])
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert outcome.reason == "frozen"
    records = read_journal(outcome.run_dir)
    refusals = [r for r in records if r["type"] == "refusal"]
    assert [r["code"] for r in refusals] == ["invalid_arguments"]
    assert refusals[0]["detail"] == "les arguments doivent être un objet"
    first_tool = next(r for r in records if r["type"] == "tool_call")
    assert first_tool["arguments"] == {"invalid": repr(decode_arguments(raw))}


def test_decode_arguments():
    assert decode_arguments("") == {}
    assert decode_arguments('{"a": 1}') == {"a": 1}
    assert decode_arguments("{x") == "{x"
    assert decode_arguments("[" * 100_000) == "[" * 100_000


def test_provider_error_ends_in_error_and_closes_ledger(session_env):
    provider = FakeProvider(
        [
            reply(calls=[("submit_rules", {"code": RULES})], usage=CALL_USAGE),
            ProviderError("APIStatusError: 503 après 3 tentatives"),
        ]
    )
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert outcome.reason == "error"
    assert outcome.detail == (
        "fournisseur fake : APIStatusError: 503 après 3 tentatives "
        "(coût de l'appel perdu inconnu, non compté)"
    )
    rows = ledger.read(session_env.ledger)
    assert (rows[-1].status, rows[-1].billed_usd) == ("closed", 0.0012)


def test_closed_line_written_even_when_session_crashes(session_env):
    bad = write_examples(session_env.tmp / "bad.jsonl", [{**EXAMPLES[0], "label": "ok"}])
    with pytest.raises(BundleError):
        session_env.run(fake_model(), method="B", provider=FakeProvider([]), examples=bad)
    rows = ledger.read(session_env.ledger)
    assert [(r.status, r.billed_usd, r.cost_equiv_usd) for r in rows] == [
        ("reserved", 0.0, 0.0),
        ("closed", 0.0, 0.0),
    ]


def test_opening_refused_beyond_billed_cap_reservations_included(session_env, protocol):
    path = session_env.ledger
    ledger.append(ledger.LedgerRow("t", "old", 1, ledger.Status.CLOSED, billed_usd=94.0), path)
    ledger.append(ledger.LedgerRow("t", "open", 1, ledger.Status.RESERVED, reserved_usd=1.5), path)
    with pytest.raises(ledger.BudgetRefused) as refused:
        session_env.run(fake_model(), method="B", provider=FakeProvider(freeze_script()))
    assert str(refused.value) == (
        "plafond lot 1 : 94.000000 facturés + 1.500000 réservés + 5.000000 > 100.00 $ : "
        "décision d'Anaël requise"
    )
    assert len(ledger.read(path)) == 2
    assert not (session_env.tmp / "runs").exists()
    # Sans la réservation ouverte, la séance passe (94 + 5 ≤ 100).
    ledger.append(ledger.LedgerRow("t", "open", 1, ledger.Status.CLOSED), path)
    outcome = session_env.run(fake_model(), method="B", provider=FakeProvider(freeze_script()))
    assert outcome.reason == "frozen"


def test_subscription_session_opens_even_when_cap_is_reached(session_env, monkeypatch):
    path = session_env.ledger
    ledger.append(ledger.LedgerRow("t", "old", 1, ledger.Status.CLOSED, billed_usd=100.0), path)
    scenario(monkeypatch, session_env.tmp, {"result": {"result": "rien"}})
    outcome = session_env.run(claude_model(), method="B")
    assert outcome.reason == "pass_budget"


@pytest.mark.parametrize(
    ("method", "size_target"),
    [("A-literal", 10_000), ("A-program", 10_000), ("A-program", 100_000), ("B", None)],
)
def test_protocol_identity_across_models_and_drivers(session_env, monkeypatch, method, size_target):
    """AD-15 : même prompt système, description, outils et budget, quel que soit le modèle,
    à (tâche, méthode, taille cible) égaux."""
    seen = {}
    for model in (
        fake_model(name="mimo-v2.6-pro", id="xiaomi/mimo-v2.6-pro"),
        fake_model(name="sonnet-5.5-api", id="claude-sonnet-5-5", effort="medium"),
    ):
        provider = FakeProvider([reply("fin")])
        outcome = session_env.run(model, method=method, provider=provider, size_target=size_target)
        request = provider.requests[0]
        assert len(request.messages) == 1
        seen[model.name] = {
            "system": request.system,
            "task": request.messages[0].text,
            "tools": [(t.name, t.description, t.input_schema) for t in request.tools],
            "open": _open(outcome.run_dir),
        }
    capture = scenario(monkeypatch, session_env.tmp, {"result": {"result": "fin"}})
    outcome = session_env.run(claude_model(), method=method, size_target=size_target)
    claude = json.loads(capture.read_text("utf-8"))
    seen["sonnet-5.5"] = {
        "system": claude["system_prompt"],
        "task": claude["stdin"],
        "tools": [(t["name"], t["description"], t["input_schema"]) for t in claude["tools"]],
        "open": _open(outcome.run_dir),
    }
    reference = seen["sonnet-5.5"]
    assert reference["system"] == prompt.system_prompt(method, 20, size_target)
    assert reference["tools"] == [
        (t.name, t.description, t.input_schema) for t in catalogue(method)
    ]
    assert reference["open"] == (20, prompt.sha256_text(reference["system"]))
    for name, values in seen.items():
        assert values == reference, name


def _open(run_dir) -> tuple[int, str]:
    record = read_journal(run_dir)[0]
    return record["pass_budget"], record["system_prompt_sha256"]


def test_no_key_reaches_the_journal(session_env, monkeypatch):
    key = "sk-or-v1-0123456789abcdefghij"
    monkeypatch.setenv("OPENROUTER_API_KEY", key)
    provider = FakeProvider([reply(f"Ma clé est {key}, en-tête Authorization: Bearer {key}")])
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    text = (outcome.run_dir / "journal.jsonl").read_text("utf-8")
    assert key not in text and "[secret masqué]" in text


def _pad_to_window(manifest, weights, size_target):
    """Ajoute des unités cachées inertes (poids nuls) à la couche 0 jusqu'à la fenêtre cible."""
    import numpy as np

    from nn_weight_writing.network import io as netio
    from nn_weight_writing.session.tools import size_window

    low, high = size_window(size_target)
    first, last = manifest["layers"][0], manifest["layers"][1]
    per_unit = first["in"] + 1 + last["out"]
    extra = -(-(low - netio.n_params(manifest)) // per_unit)
    padded = {
        **manifest,
        "layers": [
            {**first, "out": first["out"] + extra},
            {**last, "in": last["in"] + extra},
            *manifest["layers"][2:],
        ],
    }
    assert low <= netio.n_params(padded) <= high
    weights = dict(weights)
    weights["L0.W"] = np.pad(weights["L0.W"], ((0, 0), (0, extra)))
    weights["L0.b"] = np.pad(weights["L0.b"], (0, extra))
    weights["L1.W"] = np.pad(weights["L1.W"], ((0, extra), (0, 0)))
    return padded, weights


@pytest.mark.parametrize("task_name", ["parity", "compare", "automaton"])
def test_toy_session_through_api_driver(tmp_path, protocol, task_name):
    """Séance jouet complète (tâche inscrite par 1-7) par le pilote API et le fournisseur `fake` :
    l'agent scripté écrit les poids de la solution à la main, gèle, et le réseau gelé fait 100 %
    sur le jeu réservé par le chemin d'évaluation."""
    from nn_weight_writing.baselines import handmade
    from nn_weight_writing.datasets.toy import generate
    from nn_weight_writing.evaluation.score import score_frozen
    from nn_weight_writing.network import io as netio
    from nn_weight_writing.session.run import run_session
    from nn_weight_writing.tasks.registry import examples_path, get_task

    _, held = generate(task_name, seed=3, n=32, n_heldout=64, root=tmp_path)
    task = get_task(task_name)
    manifest, weights = handmade.build(task_name)
    manifest, weights = _pad_to_window(manifest, weights, 10_000)
    writes = [
        (
            "write_weights",
            {
                "layer": int(key[1:].split(".")[0]),
                "param": key.split(".")[1],
                "row_start": 0,
                "rows": value.tolist(),
            },
        )
        for key, value in sorted(weights.items())
    ]
    units = sorted([list(u) for u in netio.hidden_units(manifest)])
    types = [entry["id"] for entry in task.vocabulary]
    blocks = [{"rule": "solution écrite à la main", "types": types, "units": units}]
    provider = FakeProvider(
        [
            reply(calls=[("declare_network", {"manifest": manifest}), *writes], usage=CALL_USAGE),
            reply(
                calls=[("run_on_examples", {}), ("freeze", {"blocks": blocks})], usage=CALL_USAGE
            ),
        ]
    )
    outcome = run_session(
        task=task,
        dataset="toy",
        examples=examples_path(task_name, "toy", tmp_path / "data"),
        method="A-literal",
        size_target=10_000,
        model=fake_model(),
        price=TEST_PRICE,
        protocol=protocol,
        attempt=1,
        seed=3,
        lot=1,
        runs_dir=tmp_path / "runs",
        ledger_path=tmp_path / "ledger.csv",
        provider=provider,
    )
    assert (outcome.reason, outcome.billed_usd) == ("frozen", 0.0024)
    records = read_journal(outcome.run_dir)
    assert records[0]["task"] == task_name and records[0]["provider"] == "fake"
    assert "heldout" not in json.dumps(records)
    score = score_frozen(
        outcome.run_dir, task.codec, held / "examples.jsonl", held / "labels.jsonl"
    )
    assert (score.n, score.accuracy) == (64, 1.0)
    assert [r.status for r in ledger.read(tmp_path / "ledger.csv")] == ["reserved", "closed"]


# --- lot à fichier (4-1) ------------------------------------------------------------------------


def _lot9(tmp_path):
    from conftest import LOT_MODELS, write_lot_file

    from nn_weight_writing.config import load_lot

    write_lot_file(tmp_path / "lots")
    return load_lot(9, tmp_path / "lots", LOT_MODELS)


def test_lot_file_protocol_identity_across_drivers(session_env, monkeypatch):
    """CAP-3 : même prompt et même catalogue (freeze avec prédiction) pour les deux pilotes."""
    lot = _lot9(session_env.tmp)
    kwargs = {"method": "B", "lot": 9, "lot_config": lot, "case_id": "toy-B-p0"}
    provider = FakeProvider([reply("fin")])
    api = session_env.run(fake_model(), provider=provider, **kwargs)
    request = provider.requests[0]
    capture = scenario(monkeypatch, session_env.tmp, {"result": {"result": "fin"}})
    claude = session_env.run(claude_model(), **kwargs)
    seen = json.loads(capture.read_text("utf-8"))
    expected = prompt.system_prompt("B", 0, None, prediction=True)
    assert request.system == seen["system_prompt"] == expected
    assert expected.startswith(prompt.system_prompt("B", 0))
    assert "freeze exige predicted_accuracy" in expected and "0 passe" in expected
    tools = [(t.name, t.description, t.input_schema) for t in catalogue("B", prediction=True)]
    assert [(t.name, t.description, t.input_schema) for t in request.tools] == tools
    assert [(t["name"], t["description"], t["input_schema"]) for t in seen["tools"]] == tools
    for outcome in (api, claude):
        opening = read_journal(outcome.run_dir)[0]
        assert opening["schema_version"] == 2
        assert (opening["pass_budget"], opening["case_id"], opening["lot_file_sha256"]) == (
            0,
            "toy-B-p0",
            lot.sha256,
        )
        assert opening["system_prompt_sha256"] == prompt.sha256_text(expected)
        assert outcome.run_dir.parent.name == "9"


def test_lot_file_session_freezes_with_prediction(session_env):
    lot = _lot9(session_env.tmp)
    provider = FakeProvider(
        [
            reply(calls=[("submit_rules", {"code": RULES})], usage=CALL_USAGE),
            reply(calls=[("run_on_examples", {})], usage=CALL_USAGE),
            reply(calls=[("freeze", {})], usage=CALL_USAGE),
            reply(calls=[("freeze", {"predicted_accuracy": 61.5})], usage=CALL_USAGE),
        ]
    )
    outcome = session_env.run(
        fake_model(), method="B", provider=provider, lot=9, lot_config=lot, case_id="toy-B-p0"
    )
    assert outcome.reason == "frozen"
    records = read_journal(outcome.run_dir)
    types = [r["type"] for r in records]
    assert [r["code"] for r in records if r["type"] == "refusal"] == [
        "pass_budget_exhausted",
        "prediction_missing",
    ]
    assert types.index("prediction") == types.index("freeze") - 1
    assert records[types.index("prediction")]["predicted_accuracy"] == 61.5
    assert records[-1]["passes_used"] == 0
    rows = ledger.read(session_env.ledger)
    assert [(r.lot, r.status) for r in rows] == [(9, "reserved"), (9, "closed")]


def test_lot_file_cap_replaces_protocol_cap(session_env):
    """Plafond du lot : `cap_usd` du fichier (lot 9 absent de protocol.toml)."""
    from conftest import LOT9, LOT_MODELS, write_lot_file

    from nn_weight_writing.config import load_lot

    path = write_lot_file(
        session_env.tmp / "small", LOT9.replace("cap_usd = 15.0", "cap_usd = 6.0")
    )
    lot = load_lot(9, path.parent, LOT_MODELS)
    kwargs = {"method": "B", "lot": 9, "lot_config": lot, "case_id": "toy-B-p0"}
    first = session_env.run(fake_model(), provider=FakeProvider([reply("fin")]), **kwargs)
    assert first.reason == "pass_budget"  # réservation de 5 $ admise sous 6 $
    # 1,5 $ facturé de plus : 1,5 + 5 $ réservés > 6 $, refus (le lot 9 a son plafond).
    ledger.append(
        ledger.LedgerRow("t", "x", 9, ledger.Status.CLOSED, billed_usd=1.5), session_env.ledger
    )
    with pytest.raises(ledger.BudgetRefused, match="plafond lot 9 .* > 6.00 \\$"):
        session_env.run(fake_model(), provider=FakeProvider(freeze_script()), attempt=2, **kwargs)


def test_case_id_required_with_lot_file_and_refused_without(session_env):
    lot = _lot9(session_env.tmp)
    with pytest.raises(ValueError, match="case inconnue du lot 9"):
        session_env.run(fake_model(), method="B", lot=9, lot_config=lot, case_id=None)
    with pytest.raises(ValueError, match="sans fichier"):
        session_env.run(fake_model(), method="B", case_id="toy-B-p0")


@pytest.mark.parametrize("calls", [[], [("submit_rules", {"code": RULES})]])
@pytest.mark.parametrize(
    ("stop", "category", "detail"),
    [
        ("refusal", "cyber", "refus du modèle (refusal, catégorie cyber)"),
        ("content_filter", None, "refus du modèle (content_filter)"),
    ],
)
def test_refusal_is_error_and_tool_not_run(session_env, calls, stop, category, detail):
    refused = reply(calls=calls, usage=CALL_USAGE)
    provider = FakeProvider(
        [dataclasses.replace(refused, stop_reason=stop, stop_category=category)]
    )
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert (outcome.reason, outcome.detail, outcome.billed_usd) == ("error", detail, 0.0012)
    records = read_journal(outcome.run_dir)
    assert not [r for r in records if r["type"] in ("tool_call", "refusal")]
    assert len([r for r in records if r["type"] == "model_call"]) == 1
    assert ledger.read(session_env.ledger)[-1].billed_usd == 0.0012


def test_refusal_wins_over_session_cap(session_env, protocol):
    capped = dataclasses.replace(protocol, max_session_usd=0.001)
    provider = FakeProvider([dataclasses.replace(reply(usage=CALL_USAGE), stop_reason="refusal")])
    outcome = session_env.run(fake_model(), method="B", provider=provider, protocol=capped)
    assert outcome.reason == "error"


def test_context_window_exceeded_is_truncated(session_env):
    partial = reply(calls=[("submit_rules", {"code": RULES})], usage=CALL_USAGE)
    provider = FakeProvider(
        [dataclasses.replace(partial, stop_reason="model_context_window_exceeded")]
    )
    outcome = session_env.run(fake_model(), method="B", provider=provider)
    assert (outcome.reason, outcome.detail) == (
        "error",
        "réponse tronquée (model_context_window_exceeded) : fenêtre de contexte dépassée",
    )
    assert not [r for r in read_journal(outcome.run_dir) if r["type"] == "tool_call"]


def _body(provider_name, answer):
    """Corps HTTP du fournisseur pour une réponse scriptée ; `model` omis s'il est `None`."""
    calls = answer.message.tool_calls
    tokens = (answer.usage.input, answer.usage.output)
    model = {} if answer.model is None else {"model": answer.model}
    if provider_name == "anthropic":
        content = [
            {"type": "tool_use", "id": c.id, "name": c.name, "input": json.loads(c.arguments)}
            for c in calls
        ]
        usage = {"input_tokens": tokens[0], "output_tokens": tokens[1]}
        head = {"id": "msg", "type": "message", "role": "assistant"}
        return {
            **head,
            **model,
            "content": content,
            "stop_reason": answer.stop_reason,
            "usage": usage,
        }
    tool_calls = [
        {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
        for c in calls
    ]
    message = {"role": "assistant", "content": None, "tool_calls": tool_calls}
    choice = {"index": 0, "finish_reason": answer.stop_reason, "message": message}
    usage = {"prompt_tokens": tokens[0], "completion_tokens": tokens[1]}
    head = {"id": "gen", "object": "chat.completion", "created": 1}
    return {**head, **model, "choices": [choice], "usage": usage}


def _adapted(provider_name, script):
    """Vrai adaptateur et vrai SDK, réseau remplacé par un transport simulé."""
    bodies = iter([_body(provider_name, answer) for answer in script])
    client = httpx2.Client(
        transport=httpx2.MockTransport(lambda _: httpx2.Response(200, json=next(bodies)))
    )
    adapter = {"anthropic": AnthropicProvider, "openrouter": OpenRouterProvider}[provider_name]
    return adapter(api_key="sk-test-0000000000000000", http_client=client)


@pytest.mark.parametrize("provider_name", ["anthropic", "openrouter"])
@pytest.mark.parametrize(
    ("requested", "served"),
    [
        ("claude-sonnet-5-5", "claude-sonnet-5-5"),
        ("claude-sonnet-5-5", "claude-sonnet-5-5-20261101"),
        ("anthropic/claude-sonnet-4.5", "anthropic/claude-4.5-sonnet-20250929"),
        ("claude-sonnet-5-5", None),
        ("xiaomi/mimo-v2.6-pro", "xiaomi/mimo-v2.6-pro-20260921"),
        ("xiaomi/mimo-v2.6-pro", "MiMo-V2.6-Pro"),
    ],
)
def test_served_model_accepted_freezes(session_env, provider_name, requested, served):
    script = [dataclasses.replace(r, model=served) for r in freeze_script()]
    provider = _adapted(provider_name, script)
    outcome = session_env.run(fake_model(id=requested), method="B", provider=provider)
    assert (outcome.reason, outcome.billed_usd) == ("frozen", 0.0024)


@pytest.mark.parametrize("provider_name", ["anthropic", "openrouter"])
@pytest.mark.parametrize("stop", [None, "refusal", "length"])
def test_other_served_model_is_error_and_freeze_not_run(session_env, protocol, provider_name, stop):
    calls = [("submit_rules", {"code": RULES}), ("freeze", {})]
    answer = dataclasses.replace(reply(calls=calls, usage=CALL_USAGE), model="claude-opus-4-8")
    if stop:
        answer = dataclasses.replace(answer, stop_reason=stop)
    # Plafond déjà atteint par cet appel : le changement de modèle prime.
    capped = dataclasses.replace(protocol, max_session_usd=0.001)
    outcome = session_env.run(
        fake_model(id="claude-sonnet-5-5"),
        method="B",
        provider=_adapted(provider_name, [answer]),
        protocol=capped,
    )
    assert (outcome.reason, outcome.detail, outcome.billed_usd) == (
        "error",
        "modèle servi claude-opus-4-8 différent du modèle demandé claude-sonnet-5-5",
        0.0012,
    )
    records = read_journal(outcome.run_dir)
    assert not [r for r in records if r["type"] in ("tool_call", "freeze", "refusal")]
    assert len([r for r in records if r["type"] == "model_call"]) == 1
    assert ledger.read(session_env.ledger)[-1].billed_usd == 0.0012
