"""Méthode `decompile` et `nnww decompile-check` (story 4-4), sur des fixtures jouet."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from artefacts import TYPED_ROWS, typed_network, typed_spec, write_heldout, write_session
from conftest import (
    ENCODER,
    EXAMPLES,
    MANIFEST,
    TASK,
    VOCABULARY,
    LenCodec,
    claude_model,
    journal_records,
    read_journal,
    scenario,
    write_examples,
    write_lot_file,
)
from test_cli_session import args as session_args
from test_cli_session import setup as session_setup

from nn_weight_writing import cli
from nn_weight_writing.evaluation.decompile import decompile_check
from nn_weight_writing.evaluation.verify import EvalRefusalCode, EvaluationRefused
from nn_weight_writing.session.decompile import SourceRunRefused, load_source
from nn_weight_writing.session.refusals import RefusalCode
from nn_weight_writing.session.service import OpenInfo, ToolService
from nn_weight_writing.session.tools import Method, catalogue, check_size_target
from nn_weight_writing.tasks.io import materialize_bundle
from nn_weight_writing.tasks.registry import TASKS

WEIGHTS = {
    "L0.W": np.array([[1, 0, 0.5], [0, 1, 0.5]], dtype=np.float32),
    "L0.b": np.zeros(3, dtype=np.float32),
    "L1.W": np.array([[1], [1], [-1]], dtype=np.float32),
    "L1.b": np.array([0.25], dtype=np.float32),
}
DECLARED_BLOCKS = [{"rule": "REGLE-SECRETE", "types": ["T1"], "units": [[0, 0], [0, 1], [0, 2]]}]


def toy_source(lot_dir: Path) -> Path:
    """Réseau source gelé de la tâche `toy` (codec `LenCodec`), règles déclarées au gel."""
    return write_session(lot_dir, task="toy", network=(MANIFEST, WEIGHTS), blocks=DECLARED_BLOCKS)


def make_decompile(tmp_path, source_dir: Path | None = None, **lot_fields) -> ToolService:
    run_dir = tmp_path / "runs" / "toy-decompile-test-t1-0"
    examples = write_examples(tmp_path / "examples.jsonl", EXAMPLES)
    materialize_bundle(
        examples,
        run_dir / "bundle",
        task="toy",
        description="d",
        encoder=ENCODER,
        vocabulary=VOCABULARY,
    )
    source = None
    if source_dir is not None:
        source = load_source(source_dir, "toy", ENCODER)
    info = OpenInfo(
        task="toy",
        dataset="toy",
        dataset_sha256="0" * 64,
        method="decompile",
        model="test-model",
        driver="test-driver",
        provider="test-provider",
        attempt=1,
        seed=7,
        system_prompt_sha256="1" * 64,
        source_run=None if source is None else source.record,
        **lot_fields,
    )
    return ToolService(run_dir, LenCodec(), info, source=source)


@pytest.fixture
def service(tmp_path):
    return make_decompile(tmp_path, toy_source(tmp_path / "src"))


# --- Séance : ce que l'agent reçoit ------------------------------------------------------------

PROBE = """\
print(sorted(WEIGHTS))
print(MANIFEST)
print(encode("CE, 3 juin 2020"))
def predict(raw):
    return "ok"
"""


def test_exploration_pass_gives_weights_manifest_and_codec_only(service):
    assert service.call("submit_rules", {"code": PROBE}) == {"ok": True}
    result = service.call("run_on_examples")
    assert result["valid"] is True and result["pass"] == 1 and result["remaining"] == 19
    lines = result["log"].splitlines()
    assert lines[0] == "['L0.W', 'L0.b', 'L1.W', 'L1.b']"
    # Le manifeste exposé : encoder et layers, jamais les règles déclarées au gel.
    assert json.loads(lines[1].replace("'", '"')) == MANIFEST
    assert "REGLE-SECRETE" not in json.dumps(result) and "blocks" not in lines[1]
    # encode(raw) : 15 caractères, 3 chiffres (2, 0, 2, 0 -> « 3 » + « 2020 » = 5 chiffres).
    assert lines[2] == str(LenCodec().encode("CE, 3 juin 2020").tolist())


def test_sandbox_payload_has_no_path_label_or_journal(service, tmp_path):
    payload = service._explore_names()
    assert set(payload) == {"manifest", "weights", "encodings", "n_inputs"}
    assert payload["n_inputs"] == 2 and sorted(payload["weights"]) == sorted(WEIGHTS)
    assert payload["manifest"] == MANIFEST  # pas de blocks
    text = json.dumps(payload)
    for forbidden in (str(tmp_path), "src", "journal", "frozen", "REGLE-SECRETE", "runs"):
        assert forbidden not in text.replace("encodings", "")
    # Seuls les exemples non annotés ont un encodage ; aucune étiquette ni type.
    assert len(payload["encodings"]) == len(EXAMPLES)
    assert "T1" not in text and "ok" not in text


def test_weights_are_read_only_and_names_are_absent_without_exploration(service):
    mutate = 'def predict(raw):\n    WEIGHTS["x"] = 1\n    return "ok"\n'
    service.call("submit_rules", {"code": mutate})
    result = service.call("run_on_examples")
    assert result["valid"] is False
    assert "TypeError" in result["outputs"][0]["error"]
    # Le code qui s'appuie sur WEIGHTS valide une passe, mais le gel le juge sans eux.
    uses = 'def predict(raw):\n    return "ok" if len(WEIGHTS) == 4 else "err"\n'
    service.call("submit_rules", {"code": uses})
    assert service.call("run_on_examples")["valid"] is True
    assert service.call("freeze")["frozen"] is True
    freeze = [r for r in journal_records(service) if r["type"] == "freeze"][0]
    assert freeze["valid"] is False
    assert (service.frozen_dir / "rules.py").read_text("utf-8") == uses


def test_encode_unknown_example_is_refused(service):
    code = 'def predict(raw):\n    encode("inconnu")\n    return "ok"\n'
    service.call("submit_rules", {"code": code})
    result = service.call("run_on_examples")
    assert result["valid"] is False
    assert result["error"] == "au moins un exemple en erreur"
    assert "encode ne connaît que les exemples du paquet" in result["outputs"][0]["error"]


def test_pass_counts_and_never_returns_a_score(service):
    service.call("submit_rules", {"code": 'def predict(raw):\n    return "ok"\n'})
    result = service.call("run_on_examples")
    assert set(result) == {"pass", "remaining", "valid", "outputs", "error", "log"}
    assert result["outputs"] == [{"id": e["id"], "label": "ok"} for e in EXAMPLES]
    text = str(result).lower()
    assert "score" not in text and "accuracy" not in text and "correct" not in text
    assert service.passes_used == 1
    passes = [r for r in journal_records(service) if r["type"] == "pass"]
    assert set(passes[0]) == {
        "schema_version",
        "seq",
        "ts",
        "type",
        "number",
        "remaining",
        "valid",
        "outputs",
        "error",
    }


def test_zero_pass_budget_refuses_exploration(tmp_path):
    service = make_decompile(
        tmp_path, toy_source(tmp_path / "src"), lot_file_sha256="a" * 64, case_id="c", pass_budget=0
    )
    service.call("submit_rules", {"code": 'def predict(raw):\n    return "ok"\n'})
    refused = service.call("run_on_examples")
    assert refused["refused"] == RefusalCode.PASS_BUDGET_EXHAUSTED
    assert service.passes_used == 0
    # Prédiction exigée au gel d'un lot à fichier, comme pour les autres méthodes.
    assert service.call("freeze")["refused"] == RefusalCode.PREDICTION_MISSING
    assert service.call("freeze", {"predicted_accuracy": 70})["frozen"] is True


def test_literals_over_512_numbers_are_refused(service):
    numbers = ", ".join(str(i) for i in range(513))
    refused = service.call(
        "submit_rules", {"code": f"W = [{numbers}]\ndef predict(raw):\n  pass\n"}
    )
    assert refused["refused"] == RefusalCode.LITERALS_TOO_LARGE
    assert "513 nombres littéraux > 512" in refused["detail"]
    ok = ", ".join(str(i) for i in range(512))
    assert service.call("submit_rules", {"code": f"W = [{ok}]\ndef predict(raw):\n  pass\n"}) == {
        "ok": True
    }


def test_open_event_records_the_source_and_blocks_are_refused(service):
    opened = journal_records(service)[0]
    assert set(opened["source_run"]) == {"session", "tree_sha256"}
    assert opened["method"] == "decompile" and opened["size_target"] is None
    service.call("submit_rules", {"code": 'def predict(raw):\n    return "ok"\n'})
    assert service.call("freeze", {"blocks": []})["refused"] == RefusalCode.INVALID_BLOCKS
    assert service.call("freeze")["frozen"] is True


def test_catalogue_is_the_one_of_b_and_has_no_network_tools():
    names = [t.name for t in catalogue(Method.DECOMPILE)]
    assert names == ["submit_rules", "run_on_examples", "freeze"]
    assert catalogue("decompile") == catalogue("B")
    assert catalogue("decompile", prediction=True) == catalogue("B", prediction=True)
    with pytest.raises(ValueError, match="interdite pour la méthode decompile"):
        check_size_target("decompile", 10_000)
    check_size_target("decompile", None)


def test_service_requires_a_source_for_decompile_only(tmp_path, make_service):
    with pytest.raises(ValueError, match="réseau source obligatoire"):
        make_decompile(tmp_path, None)
    source = load_source(toy_source(tmp_path / "src"), "toy", ENCODER)
    run_dir = tmp_path / "x"
    materialize_bundle(
        write_examples(tmp_path / "e.jsonl", EXAMPLES),
        run_dir / "bundle",
        task="toy",
        description="d",
        encoder=ENCODER,
        vocabulary=VOCABULARY,
    )
    info = OpenInfo(
        task="toy",
        dataset="toy",
        dataset_sha256="0" * 64,
        method="B",
        model="m",
        driver="d",
        provider="p",
        attempt=1,
        seed=1,
        system_prompt_sha256="1" * 64,
    )
    with pytest.raises(ValueError, match="interdit sinon"):
        ToolService(run_dir, LenCodec(), info, source=source)


# --- Réseau source : empreintes ----------------------------------------------------------------


def test_load_source_strips_declared_rules_and_checks_task(tmp_path):
    source = load_source(toy_source(tmp_path / "src"), "toy", ENCODER)
    assert source.manifest == MANIFEST and "blocks" not in source.manifest
    assert source.n_inputs == 2
    assert np.array_equal(source.weights["L1.b"], WEIGHTS["L1.b"])
    with pytest.raises(SourceRunRefused, match="réseau écrit pour 'toy', séance de 'autre'"):
        load_source(toy_source(tmp_path / "src2"), "autre", ENCODER)
    with pytest.raises(SourceRunRefused, match="encodeur 'test.len@1' ≠ 'x@1'"):
        load_source(toy_source(tmp_path / "src3"), "toy", "x@1")


def test_load_source_refuses_a_diverging_fingerprint(tmp_path):
    source_dir = toy_source(tmp_path / "src")
    (source_dir / "frozen" / "weights.npz").write_bytes(b"autre contenu")
    with pytest.raises(SourceRunRefused, match="fingerprint_mismatch"):
        load_source(source_dir, "toy", ENCODER)


def test_load_source_refuses_rules_and_ungated_runs(tmp_path):
    rules = write_session(tmp_path / "a", task="toy", method="B", rules="def predict(raw): ...\n")
    with pytest.raises(SourceRunRefused, match="pas un réseau"):
        load_source(rules, "toy", ENCODER)
    unfrozen = write_session(tmp_path / "b", task="toy", network=(MANIFEST, WEIGHTS), frozen=False)
    with pytest.raises(SourceRunRefused, match="no_freeze_record"):
        load_source(unfrozen, "toy", ENCODER)


def test_load_source_refuses_an_invalid_freeze(tmp_path):
    source_dir = toy_source(tmp_path / "src")
    journal = source_dir / "journal.jsonl"
    lines = journal.read_text("utf-8").splitlines()
    lines = [x.replace('"valid": true', '"valid": false') if '"freeze"' in x else x for x in lines]
    journal.write_text("\n".join(lines) + "\n", "utf-8")
    with pytest.raises(SourceRunRefused, match="invalid_freeze"):
        load_source(source_dir, "toy", ENCODER)


def test_lot_case_source_run_is_required_for_decompile_only(tmp_path):
    from conftest import LOT9, LOT_MODELS

    from nn_weight_writing.config import load_lot

    case = """
[[case]]
id = "toy-dec"
task = "toy"
dataset = "toy"
method = "decompile"
model = "sonnet-5.5"
attempts = 1
predicted_accuracy = 50
"""
    lots = tmp_path / "lots"
    write_lot_file(lots, LOT9 + case + 'source_run = "toy-A-literal-x-t1-1"\n')
    lot = load_lot(9, lots, LOT_MODELS)
    assert lot.case("toy-dec").source_run == "toy-A-literal-x-t1-1"
    assert lot.case("toy-B-p0").source_run is None
    for extra, message in (
        ("", "source_run doit être une chaîne"),
        ('source_run = "runs/1/x"\n', "sans chemin"),
        ('source_run = ".."\n', "sans chemin"),
    ):
        write_lot_file(lots, LOT9 + case + extra)
        with pytest.raises(ValueError, match=message):
            load_lot(9, lots, LOT_MODELS)
    write_lot_file(lots, LOT9.replace("pass_budget = 0", 'pass_budget = 0\nsource_run = "x"'))
    with pytest.raises(ValueError, match="réservé à la méthode decompile"):
        load_lot(9, lots, LOT_MODELS)


# --- CLI de séance -----------------------------------------------------------------------------


def test_cli_decompile_without_source_run_is_refused(tmp_path, capsys):
    argv = session_args(tmp_path, "--model", "sonnet-5.5")
    argv[argv.index("--method") + 1] = "decompile"
    assert cli.main(argv) == 2
    assert "--source-run : obligatoire pour decompile" in capsys.readouterr().err
    assert not (tmp_path / "ledger.csv").exists()


def test_cli_source_run_without_decompile_is_refused(tmp_path, capsys):
    argv = session_args(tmp_path, "--model", "sonnet-5.5", "--source-run", str(tmp_path))
    assert cli.main(argv) == 2
    assert "interdit sinon" in capsys.readouterr().err


def test_cli_refuses_a_source_with_a_diverging_fingerprint(
    tmp_path, monkeypatch, capsys, claude_cwd_root
):
    session_setup(tmp_path, monkeypatch, claude_cwd_root)
    source_dir = toy_source(tmp_path / "src")
    (source_dir / "frozen" / "manifest.json").write_text("{}", "utf-8")
    argv = session_args(tmp_path, "--model", "sonnet-5.5", "--source-run", str(source_dir))
    argv[argv.index("--method") + 1] = "decompile"
    assert cli.main(argv) == 2
    assert "fingerprint_mismatch" in capsys.readouterr().err
    assert not (tmp_path / "ledger.csv").exists()  # refus avant toute réservation
    assert not (tmp_path / "runs").exists()


def test_cli_decompile_session_end_to_end(tmp_path, monkeypatch, capsys, claude_cwd_root):
    session_setup(tmp_path, monkeypatch, claude_cwd_root)
    source_dir = toy_source(tmp_path / "src")
    code = 'print(len(WEIGHTS))\ndef predict(raw):\n    return "ok"\n'
    calls = [["submit_rules", {"code": code}], ["run_on_examples", {}], ["freeze", {}]]
    scenario(monkeypatch, tmp_path, {"turns": [{"id": "m1", "usage": {}, "calls": calls}]})
    argv = session_args(tmp_path, "--model", "sonnet-5.5", "--source-run", str(source_dir))
    argv[argv.index("--method") + 1] = "decompile"
    assert cli.main(argv) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["reason"] == "frozen" and "toy-decompile-sonnet-5.5-t1-" in summary["session_id"]
    records = read_journal(Path(summary["run_dir"]))
    opened = records[0]
    assert opened["method"] == "decompile"
    assert opened["source_run"]["session"] == source_dir.name
    assert [r["type"] for r in records if r["type"] in ("pass", "freeze")] == ["pass", "freeze"]
    pass_call = [r for r in records if r["type"] == "tool_call" and r["tool"] == "run_on_examples"]
    assert pass_call[0]["result"]["log"].splitlines()[0] == "4"
    # Aucun chemin de fichier dans ce que l'agent a pu lire : ni le prompt ni les résultats.
    prompt = (Path(summary["run_dir"]) / "system_prompt.md").read_text("utf-8")
    assert str(tmp_path) not in prompt and "runs/" not in prompt
    assert str(tmp_path) not in json.dumps(pass_call[0]["result"])
    assert (Path(summary["run_dir"]) / "frozen" / "rules.py").read_text("utf-8") == code


def test_claude_code_session_run_refuses_source_without_decompile(tmp_path, session_env):
    from nn_weight_writing.session.run import run_session  # noqa: F401

    with pytest.raises(ValueError, match="--source-run obligatoire pour decompile"):
        session_env.run(claude_model(), "decompile", size_target=None)
    with pytest.raises(ValueError, match="interdit sinon"):
        session_env.run(claude_model(), "B", source_run=tmp_path)
    assert not session_env.ledger.exists()


def test_run_session_refuses_a_source_other_than_the_one_of_the_case(tmp_path, session_env):
    from conftest import LOT9, LOT_MODELS

    from nn_weight_writing.config import load_lot

    source_dir = toy_source(tmp_path / "src")
    case = (
        '\n[[case]]\nid = "toy-dec"\ntask = "toy"\ndataset = "toy"\nmethod = "decompile"\n'
        'model = "sonnet-5.5"\nattempts = 1\npredicted_accuracy = 50\nsource_run = "{}"\n'
    )
    lots = tmp_path / "lots"
    write_lot_file(lots, LOT9 + case.format("autre-seance"))
    lot = load_lot(9, lots, LOT_MODELS)
    with pytest.raises(ValueError, match="attendue par la case toy-dec"):
        session_env.run(
            claude_model(),
            "decompile",
            size_target=None,
            source_run=source_dir,
            lot=9,
            lot_config=lot,
            case_id="toy-dec",
        )
    # Case B avec une source : refusée avant même la lecture de la case.
    with pytest.raises(ValueError, match="interdit sinon"):
        session_env.run(
            claude_model(), "B", source_run=source_dir, lot=9, lot_config=lot, case_id="toy-B-p0"
        )
    assert not session_env.ledger.exists()
    assert not (tmp_path / "runs").exists()


# --- decompile-check ---------------------------------------------------------------------------

FAITHFUL = 'def predict(raw):\n    return "fake" if ("A" in raw or "B" in raw) else "real"\n'
CONSTANT = 'def predict(raw):\n    return "real"\n'
ONLY_A = 'def predict(raw):\n    return "fake" if "A" in raw else "real"\n'


@pytest.fixture
def typed(monkeypatch):
    monkeypatch.setitem(TASKS, "typed", typed_spec())


@pytest.fixture
def heldout(tmp_path):
    root = tmp_path / "heldout"
    write_heldout(root, "typed", "eval", TYPED_ROWS)
    return root


def decompiled(
    tmp_path, program: str, name: str = "p", case_id: str | None = None
) -> tuple[Path, Path]:
    """(séance decompile gelée, réseau source) : la séance relie la source dans `open`."""
    source = write_session(tmp_path / "src", network=typed_network())
    lot = tmp_path / "runs" / name
    session = write_session(lot, method="decompile", rules=program, case_id=case_id)
    path = session / "journal.jsonl"
    lines = path.read_text("utf-8").splitlines()
    tree = json.loads([x for x in lines if '"type": "freeze"' in x][0])
    source_tree = json.loads(
        [x for x in (source / "journal.jsonl").read_text("utf-8").splitlines() if '"freeze"' in x][
            0
        ]
    )["tree_sha256"]
    assert tree["tree_sha256"] != source_tree
    opened = json.loads(lines[0])
    opened["source_run"] = {"session": source.name, "tree_sha256": source_tree}
    path.write_text("\n".join([json.dumps(opened), *lines[1:]]) + "\n", "utf-8")
    return session, source


def check(session, source, heldout, rules=(), **kwargs) -> dict:
    out = decompile_check(session, heldout, source_run=source, rules_files=list(rules), **kwargs)
    assert out == session / "decompile.json"
    return json.loads(out.read_text("utf-8"))


def test_faithful_program_is_exact_with_full_agreement(typed, heldout, tmp_path):
    session, source = decompiled(tmp_path, FAITHFUL)
    record = check(session, source, heldout)
    assert record["agreement_network"]["agree"] == 6 and record["agreement_network"]["n"] == 6
    assert record["agreement_network"]["rate"] == 1.0
    assert record["exact"] is True and record["error"] is None and record["threshold"] == 0.99
    assert record["program"]["accuracy"] == {"correct": 6, "n": 6}
    assert record["network"]["accuracy"] == {"correct": 6, "n": 6}
    assert record["source"]["session"] == source.name
    assert record["target"]["task"] == "typed" and record["target"]["dataset"] == "eval"
    assert record["size"]["program_bytes"] == len(FAITHFUL.encode())
    assert (record["size"]["network_params"], record["size"]["network_weights_zlib"]) == (14, 10)
    assert record["matrix"]["t01"] == {
        "n": 2,
        "program_correct": 2,
        "network_correct": 2,
        "agree_network": 2,
        "agree_rules": {},
    }


def test_constant_program_has_the_expected_agreement(typed, heldout, tmp_path):
    session, source = decompiled(tmp_path, CONSTANT)
    record = check(session, source, heldout)
    agreement = record["agreement_network"]
    assert (agreement["agree"], agreement["n"]) == (2, 6)
    assert agreement["rate"] == pytest.approx(1 / 3, abs=1e-6)
    assert agreement["by_type"] == {
        "real": {"agree": 2, "n": 2},
        "t01": {"agree": 0, "n": 2},
        "t02": {"agree": 0, "n": 2},
    }
    assert record["exact"] is False
    assert record["program"]["accuracy"] == {"correct": 2, "n": 6}


def test_threshold_is_inclusive_and_validated(typed, heldout, tmp_path):
    session, source = decompiled(tmp_path, ONLY_A)  # accord 4/6 avec le réseau
    assert check(session, source, heldout, threshold=4 / 6)["exact"] is True
    assert check(session, source, heldout, threshold=0.67)["exact"] is False
    for bad in (0, 1.01, -0.5):
        with pytest.raises(ValueError, match="seuil d'exactitude"):
            check(session, source, heldout, threshold=bad)


def test_agreement_with_each_b_rules_file_by_type(typed, heldout, tmp_path, monkeypatch):
    session, source = decompiled(tmp_path, FAITHFUL)
    monkeypatch.chdir(tmp_path)  # chemins relatifs, comme docs/rapport-lot1/b/…
    b1, b2, broken = Path("b1.py"), Path("b2.py"), Path("b3.py")
    b1.write_text(ONLY_A, "utf-8")
    b2.write_text(CONSTANT, "utf-8")
    broken.write_text("def predict(raw):\n    return 1 / 0\n", "utf-8")
    record = check(session, source, heldout, rules=[b1, b2, broken])
    assert set(record["agreement_rules"]) == {"b1.py", "b2.py"}
    assert record["rules_sha256"]["b1.py"] == hashlib.sha256(b1.read_bytes()).hexdigest()
    assert set(record["rules_sha256"]) == {"b1.py", "b2.py", "b3.py"}
    assert record["agreement_rules"]["b1.py"]["agree"] == 4
    assert record["agreement_rules"]["b1.py"]["by_type"]["t02"] == {"agree": 0, "n": 2}
    assert record["agreement_rules"]["b2.py"]["agree"] == 2
    assert "b3.py" in record["rules_errors"] and "b3.py en échec" in record["rules_errors"]["b3.py"]
    assert record["matrix"]["t02"]["agree_rules"] == {"b1.py": 0, "b2.py": 0}
    assert record["matrix"]["real"]["agree_rules"] == {"b1.py": 2, "b2.py": 2}


def test_failing_program_records_an_error_not_a_score(typed, heldout, tmp_path):
    session, source = decompiled(tmp_path, "def predict(raw):\n    return 1 / 0\n")
    record = check(session, source, heldout)
    assert "programme décompilé en échec" in record["error"]
    assert "exact" not in record and "agreement_network" not in record


def test_check_refuses_a_source_that_is_not_the_one_of_the_journal(typed, tmp_path):
    session, source = decompiled(tmp_path, FAITHFUL)
    other = write_session(
        tmp_path / "other", network=typed_network(neutral=True), stamp="1" * 8 + "T000001Z"
    )
    with pytest.raises(EvaluationRefused) as exc:
        decompile_check(
            session, tmp_path / "absent", source_run=other, rules_files=[], dataset=None
        )
    assert exc.value.code == EvalRefusalCode.FINGERPRINT_MISMATCH
    assert "n'est pas celle du journal" in exc.value.detail


def test_check_verifies_fingerprints_before_reading_the_heldout(typed, tmp_path):
    session, source = decompiled(tmp_path, FAITHFUL)
    (session / "frozen" / "rules.py").write_text(CONSTANT, "utf-8")
    absent = tmp_path / "absent"  # jeu réservé inexistant : la divergence est jugée d'abord
    with pytest.raises(EvaluationRefused) as exc:
        decompile_check(session, absent, source_run=source, rules_files=[])
    assert exc.value.code == EvalRefusalCode.FINGERPRINT_MISMATCH
    session2, source2 = decompiled(tmp_path / "b", FAITHFUL)
    (source2 / "frozen" / "weights.npz").write_bytes(b"x")
    with pytest.raises(EvaluationRefused) as exc2:
        decompile_check(session2, absent, source_run=source2, rules_files=[])
    assert exc2.value.code == EvalRefusalCode.FINGERPRINT_MISMATCH
    assert not (session2 / "decompile.json").exists()


def test_check_refuses_a_session_that_is_not_decompile(typed, heldout, tmp_path):
    source = write_session(tmp_path / "src", network=typed_network())
    plain = write_session(tmp_path / "runs", method="B", rules=FAITHFUL)
    with pytest.raises(EvaluationRefused, match="n'est pas une séance decompile"):
        decompile_check(plain, heldout, source_run=source, rules_files=[])


LOT_DECOMPILE = """\
[lot]
id = 9
title = "Lot de test"
cap_usd = 15.0

[thresholds]
decompile_exact_agreement = 0.6

[[case]]
id = "typed-dec"
task = "typed"
dataset = "eval"
method = "decompile"
model = "sonnet-5.5"
attempts = 1
predicted_accuracy = 80.0
source_run = "{source}"
"""


def check_argv(session, source, heldout, lots) -> list[str]:
    return [
        "decompile-check",
        str(session),
        "--heldout-root",
        str(heldout),
        "--source-run",
        str(source),
        "--lot",
        "9",
        "--lots-dir",
        str(lots),
    ]


def test_check_cli_uses_the_sealed_threshold_and_refuses_another(typed, heldout, tmp_path, capsys):
    session, source = decompiled(tmp_path, ONLY_A, case_id="typed-dec")
    lots = tmp_path / "lots"
    write_lot_file(lots, LOT_DECOMPILE.format(source=source.name), 9)
    argv = check_argv(session, source, heldout, lots)
    assert cli.main(argv) == 0
    assert capsys.readouterr().out.strip() == str(session / "decompile.json")
    record = json.loads((session / "decompile.json").read_text("utf-8"))
    assert record["threshold"] == 0.6 and record["exact"] is True
    assert record["threshold_source"] == "lot-9.toml [thresholds].decompile_exact_agreement"
    # Le seuil scellé ne se remplace pas ; la même valeur est admise.
    assert cli.main([*argv, "--threshold", "0.9"]) == 2
    assert "seuil scellé 0.6" in capsys.readouterr().err
    assert json.loads((session / "decompile.json").read_text("utf-8"))["exact"] is True
    assert cli.main([*argv, "--threshold", "0.6"]) == 0
    capsys.readouterr()


def test_check_cli_without_sealed_threshold(typed, heldout, tmp_path, capsys):
    session, source = decompiled(tmp_path, ONLY_A)
    argv = check_argv(session, source, heldout, tmp_path / "vide")
    assert cli.main(argv) == 0
    capsys.readouterr()
    record = json.loads((session / "decompile.json").read_text("utf-8"))
    assert (record["threshold"], record["threshold_source"]) == (0.99, "default")
    assert cli.main([*argv, "--threshold", "0.6"]) == 0
    capsys.readouterr()
    record = json.loads((session / "decompile.json").read_text("utf-8"))
    assert (record["threshold"], record["threshold_source"], record["exact"]) == (
        0.6,
        "--threshold",
        True,
    )


def test_check_cli_refuses_a_source_other_than_the_preregistered_one(
    typed, heldout, tmp_path, capsys
):
    session, source = decompiled(tmp_path, ONLY_A, case_id="typed-dec")
    lots = tmp_path / "lots"
    write_lot_file(lots, LOT_DECOMPILE.format(source="autre-seance"), 9)
    assert cli.main(check_argv(session, source, heldout, lots)) == 1
    assert "pré-enregistrée par la case" in capsys.readouterr().err
    assert not (session / "decompile.json").exists()
    # Séance sans case alors que le lot a un fichier : refus.
    plain, source2 = decompiled(tmp_path / "x", ONLY_A)
    assert cli.main(check_argv(plain, source2, heldout, lots)) == 1
    assert "sans case du lot 9" in capsys.readouterr().err


def test_none_output_is_never_an_agreement(typed, heldout, tmp_path):
    from nn_weight_writing.evaluation.decompile import agreement
    from nn_weight_writing.evaluation.labels import read_labels

    labels = read_labels(heldout / "typed" / "eval" / "labels.jsonl")
    ids = list(labels)
    nones = dict.fromkeys(ids)
    assert agreement(nones, nones, labels)["agree"] == 0
    half = {i: (None if k % 2 else "real") for k, i in enumerate(ids)}
    assert agreement(half, half, labels)["agree"] == len(ids) - len(ids) // 2
    session, source = decompiled(tmp_path, "def predict(raw):\n    return None\n")
    record = check(session, source, heldout)
    assert record["agreement_network"]["agree"] == 0


def test_literal_payload_is_measured_and_flagged(typed, heldout, tmp_path):
    session, source = decompiled(tmp_path, FAITHFUL)
    record = check(session, source, heldout)
    assert record["literal_payload_flag"] is False
    assert record["literal_payload"]["string_bytes"] == len("fakeABreal")
    # Sous AD-19 (500 nombres, 8 Kio de bytes), mais au-delà de 512 équivalents nombres.
    heavy = "T = (" + ", ".join(["1.5"] * 500) + f")\nP = b'{'x' * 8000}'\n" + FAITHFUL
    from nn_weight_writing import sandbox

    assert sandbox.check(heavy, sandbox.Profile.B) == []
    session2, source2 = decompiled(tmp_path / "h", heavy)
    record2 = check(session2, source2, heldout)
    assert record2["literal_payload"]["number_equivalent"] == 500 + 2000 + 0 + 3
    assert record2["literal_payload_flag"] is True and record2["exact"] is True


def test_check_refuses_a_source_whose_freeze_is_not_valid(typed, tmp_path):
    session, source = decompiled(tmp_path, FAITHFUL)
    journal = source / "journal.jsonl"
    lines = journal.read_text("utf-8").splitlines()
    lines = [x.replace('"valid": true', '"valid": false') if '"freeze"' in x else x for x in lines]
    journal.write_text("\n".join(lines) + "\n", "utf-8")
    with pytest.raises(EvaluationRefused, match="gel valide"):
        decompile_check(session, tmp_path / "absent", source_run=source, rules_files=[])


def test_check_cli_refusal_is_reported(typed, heldout, tmp_path, capsys):
    session, source = decompiled(tmp_path, FAITHFUL)
    (session / "frozen" / "rules.py").write_text(CONSTANT, "utf-8")
    argv = ["decompile-check", str(session), "--heldout-root", str(heldout)]
    assert cli.main([*argv, "--source-run", str(source)]) == 1
    assert "decompile-check refusé" in capsys.readouterr().err


def test_evaluation_package_does_not_import_torch():
    import subprocess
    import sys

    code = (
        "import sys; import nn_weight_writing.evaluation.decompile; "
        "import nn_weight_writing.session.decompile; assert 'torch' not in sys.modules"
    )
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_cli_session_source_run_must_be_the_one_of_the_case(
    tmp_path, monkeypatch, capsys, claude_cwd_root
):
    from conftest import LOT9

    session_setup(tmp_path, monkeypatch, claude_cwd_root)
    source_dir = toy_source(tmp_path / "src")
    case = (
        '\n[[case]]\nid = "toy-dec"\ntask = "toy"\ndataset = "toy"\nmethod = "decompile"\n'
        'model = "sonnet-5.5"\nattempts = 1\npredicted_accuracy = 50\nsource_run = "{}"\n'
    )
    lots = tmp_path / "lots"
    argv = session_args(
        tmp_path, "--model", "sonnet-5.5", "--source-run", str(source_dir), "--case", "toy-dec"
    )
    argv[argv.index("--method") + 1] = "decompile"
    argv[argv.index("--lot") + 1] = "9"
    argv += ["--lots-dir", str(lots)]
    write_lot_file(lots, LOT9 + case.format("autre-seance"))
    assert cli.main(argv) == 2
    assert "--source-run " + source_dir.name + " ≠ 'autre-seance'" in capsys.readouterr().err
    assert not (tmp_path / "ledger.csv").exists()
    write_lot_file(lots, LOT9 + case.format(source_dir.name))
    code = 'def predict(raw):\n    return "ok"\n'
    calls = [["submit_rules", {"code": code}], ["freeze", {"predicted_accuracy": 50}]]
    scenario(monkeypatch, tmp_path, {"turns": [{"id": "m1", "usage": {}, "calls": calls}]})
    assert cli.main(argv) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["reason"] == "frozen"
    assert read_journal(Path(summary["run_dir"]))[0]["case_id"] == "toy-dec"


# --- Décompilation à l'aveugle (story 4-7) -----------------------------------------------------

BLIND_CASE = """
[[case]]
id = "toy-dec"
task = "toy"
dataset = "toy"
method = "decompile"
model = "sonnet-5.5"
attempts = 1
predicted_accuracy = 50
source_run = "{source}"
"""


def test_lot_case_blind_field(tmp_path):
    from conftest import LOT9, LOT_MODELS

    from nn_weight_writing.config import load_lot

    lots = tmp_path / "lots"
    write_lot_file(lots, LOT9 + BLIND_CASE.format(source="x") + "blind = true\n")
    assert load_lot(9, lots, LOT_MODELS).case("toy-dec").blind is True
    write_lot_file(lots, LOT9 + BLIND_CASE.format(source="x"))
    lot = load_lot(9, lots, LOT_MODELS)
    assert lot.case("toy-dec").blind is False and lot.case("toy-B-p0").blind is False
    write_lot_file(lots, LOT9 + BLIND_CASE.format(source="x") + "blind = false\n")
    assert load_lot(9, lots, LOT_MODELS).case("toy-dec").blind is False
    write_lot_file(lots, LOT9.replace("pass_budget = 0", "pass_budget = 0\nblind = true"))
    with pytest.raises(ValueError, match="blind réservé à la méthode decompile"):
        load_lot(9, lots, LOT_MODELS)
    write_lot_file(lots, LOT9 + BLIND_CASE.format(source="x") + 'blind = "oui"\n')
    with pytest.raises(ValueError, match="blind doit être un booléen"):
        load_lot(9, lots, LOT_MODELS)


def _bundle(tmp_path):
    examples = write_examples(tmp_path / "examples.jsonl", EXAMPLES)
    return materialize_bundle(
        examples,
        tmp_path / "bundle",
        task="tache-secrete",
        description="DESCRIPTION-SECRETE",
        encoder=ENCODER,
        vocabulary=[{"id": "T1", "description": "DESC-T1"}, {"id": "T2", "description": "DESC-T2"}],
    )


def test_blind_task_message_has_no_task_information(tmp_path):
    from nn_weight_writing.session.prompt import task_message

    bundle = _bundle(tmp_path)
    text = task_message(bundle, blind=True, labels=("ok", "err"))
    for hidden in ("tache-secrete", "DESCRIPTION-SECRETE", "DESC-T1", "DESC-T2", "Tâche", "T1"):
        assert hidden not in text
    assert "test." not in text  # famille d'encodeur (préfixe de tâche) retirée
    lines = text.splitlines()
    assert lines[0] == "# Réseau à traduire"
    assert "Encodeur des entrées (fixé par le réseau) : len@1" in lines
    assert "- ok" in lines and "- err" in lines
    assert f"## Exemples non annotés ({len(EXAMPLES)})" in lines
    for example in bundle.examples:
        assert json.dumps({"id": example.id, "raw": example.raw}, ensure_ascii=False) in lines


def test_non_blind_task_message_is_unchanged(tmp_path):
    from nn_weight_writing.session.prompt import task_message

    bundle = _bundle(tmp_path)
    expected = [
        "# Tâche : tache-secrete",
        "",
        "DESCRIPTION-SECRETE",
        "",
        f"Encodeur des entrées (fixé par la tâche) : {ENCODER}",
        "",
        "## Vocabulaire des types d'erreur visibles",
        "",
        "- T1 : DESC-T1",
        "- T2 : DESC-T2",
        "",
        f"## Exemples non annotés ({len(EXAMPLES)})",
        "",
        *(json.dumps({"id": e.id, "raw": e.raw}, ensure_ascii=False) for e in bundle.examples),
    ]
    assert task_message(bundle) == task_message(bundle, blind=False) == "\n".join(expected) + "\n"
    with pytest.raises(ValueError, match="labels réservés"):
        task_message(bundle, labels=("ok",))
    with pytest.raises(ValueError, match="labels obligatoires"):
        task_message(bundle, blind=True)


def test_system_prompts_unchanged_without_blind():
    from nn_weight_writing.session.prompt import _METHODS, system_prompt

    plain = system_prompt("decompile", 5, prediction=True)
    assert plain == system_prompt("decompile", 5, prediction=True, blind=False)
    assert _METHODS[Method.DECOMPILE] in plain and "à l'aveugle" not in plain
    assert hashlib.sha256(_METHODS[Method.DECOMPILE].encode()).hexdigest() == (
        "f01e94eb11759ceb6162b872c7c527a6551ac35ebd637c65ed2f8856dced7fb9"
    )
    blind = system_prompt("decompile", 5, prediction=True, blind=True)
    assert "à l'aveugle" in blind and "erreurs du réseau comprises" in blind
    assert "ne dois pas la deviner" in blind
    with pytest.raises(ValueError, match="blind réservé"):
        system_prompt("B", 5, blind=True)


def test_open_carries_blind_only_when_true(tmp_path):
    blind = make_decompile(tmp_path / "a", toy_source(tmp_path / "a" / "src"), blind=True)
    plain = make_decompile(tmp_path / "b", toy_source(tmp_path / "b" / "src"))
    assert read_journal(blind.run_dir)[0]["blind"] is True
    assert "blind" not in read_journal(plain.run_dir)[0]


def test_blind_case_session_end_to_end(tmp_path, monkeypatch, session_env):
    from conftest import LOT9, LOT_MODELS

    from nn_weight_writing.config import load_lot

    source_dir = toy_source(tmp_path / "src")
    lots = tmp_path / "lots"
    write_lot_file(lots, LOT9 + BLIND_CASE.format(source=source_dir.name) + "blind = true\n")
    lot = load_lot(9, lots, LOT_MODELS)
    code = 'print(MANIFEST)\ndef predict(raw):\n    return "ok"\n'
    calls = [
        ["submit_rules", {"code": code}],
        ["run_on_examples", {}],
        ["freeze", {"predicted_accuracy": 50}],
    ]
    capture = scenario(
        monkeypatch, tmp_path, {"turns": [{"id": "m1", "usage": {}, "calls": calls}]}
    )
    outcome = session_env.run(
        claude_model(),
        "decompile",
        size_target=None,
        source_run=source_dir,
        lot=9,
        lot_config=lot,
        case_id="toy-dec",
    )
    assert outcome.reason == "frozen"
    assert outcome.run_dir.name.startswith("toy-decompile-")
    opened = read_journal(outcome.run_dir)[0]
    assert opened["blind"] is True and opened["case_id"] == "toy-dec"
    system = (outcome.run_dir / "system_prompt.md").read_text("utf-8")
    assert "Méthode décompilation à l'aveugle" in system
    seen = json.loads(capture.read_text("utf-8"))
    agent_text = json.dumps(
        {k: seen[k] for k in ("stdin", "system_prompt", "tools")}, ensure_ascii=False
    )
    hidden = [TASK.description, *(v["description"] for v in VOCABULARY), "test.len", "Tâche"]
    for secret in (*hidden, "T1", "T2", "description de tâche"):
        assert secret not in agent_text
    assert seen["system_prompt"] == system
    lines = seen["stdin"].splitlines()
    assert "- ok" in lines and "- err" in lines
    assert "Encodeur des entrées (fixé par le réseau) : len@1" in lines
    # MANIFEST vu par le code de passe : encodeur neutre ; le journal garde la vraie tâche.
    passes = [r for r in read_journal(outcome.run_dir) if r["type"] == "pass"]
    assert passes and opened["task"] == "toy"
    logs = [
        r["result"]["log"]
        for r in read_journal(outcome.run_dir)
        if r["type"] == "tool_call" and r["tool"] == "run_on_examples"
    ]
    assert any("'encoder': 'len@1'" in log for log in logs)
    assert not any("test.len" in log for log in logs)


def test_blind_common_text_announces_no_task_description():
    from nn_weight_writing.session.prompt import _COMMON, system_prompt

    blind = system_prompt("decompile", 5, prediction=True, blind=True)
    assert "description de tâche" not in blind and "la description du réseau et les" in blind
    plain = system_prompt("decompile", 5, prediction=True)
    assert plain.startswith(_COMMON.format(pass_budget=5)) and "description de tâche" in plain
    assert hashlib.sha256(_COMMON.encode()).hexdigest() == (
        "5ab6d4e636789e85b83eec7cabda065dd35f7d78e12ede018761f6f977d17909"
    )


def test_blind_task_message_on_legal_s_lists_decoder_classes(tmp_path):
    """Vraie tâche legal_s : labels = classes du décodeur, aucun type d'erreur ni préfixe."""
    from nn_weight_writing.session.prompt import task_message

    task = TASKS["legal_s"]
    examples = write_examples(tmp_path / "examples.jsonl", EXAMPLES)
    bundle = materialize_bundle(
        examples,
        tmp_path / "bundle",
        task=task.name,
        description=task.description,
        encoder=task.codec.encoder_id,
        vocabulary=list(task.vocabulary),
    )
    text = task_message(bundle, blind=True, labels=task.codec.class_ids)
    lines = text.splitlines()
    start = lines.index("## Labels possibles en sortie") + 2
    labels = lines[start : lines.index("", start)]
    assert labels == ["- real", "- fake"]
    assert task.codec.decode(np.array([0.0, 1.0])) == "fake"
    assert "Encodeur des entrées (fixé par le réseau) : chars@1" in lines
    assert "legal" not in text and task.description not in text
    for entry in task.vocabulary:
        assert f"- {entry['id']}" not in lines and entry["description"] not in text


def test_blind_service_exposes_a_neutral_manifest(tmp_path):
    from nn_weight_writing.session.decompile import blind_manifest, neutral_encoder_id

    assert neutral_encoder_id("legal.chars@1") == "chars@1"
    assert neutral_encoder_id("chars@1") == "chars@1"
    blind = make_decompile(tmp_path / "a", toy_source(tmp_path / "a" / "src"), blind=True)
    assert blind._explore_names()["manifest"] == blind_manifest(MANIFEST)
    assert blind._explore_names()["manifest"]["encoder"] == "len@1"
    plain = make_decompile(tmp_path / "b", toy_source(tmp_path / "b" / "src"))
    assert plain._explore_names()["manifest"] == MANIFEST


def test_check_measures_a_blind_session(typed, heldout, tmp_path):
    """decompile-check mesure une séance aveugle comme une autre (champ `blind` du journal)."""
    session, source = decompiled(tmp_path, FAITHFUL)
    path = session / "journal.jsonl"
    lines = path.read_text("utf-8").splitlines()
    opened = {**json.loads(lines[0]), "blind": True}
    path.write_text("\n".join([json.dumps(opened), *lines[1:]]) + "\n", "utf-8")
    record = check(session, source, heldout)
    assert record["exact"] is True and record["agreement_network"]["rate"] == 1.0


def test_blind_prediction_asks_for_agreement_not_accuracy():
    """Aveugle : la prédiction est l'accord prévu avec le réseau ; non aveugle inchangé (4-7)."""
    from nn_weight_writing.session.prompt import _PREDICTION, system_prompt

    blind = system_prompt("decompile", 5, prediction=True, blind=True)
    assert "l'accord prévu (en %, de 0 à 100) entre ton programme et le réseau" in blind
    assert "exactitude" not in blind and "jeu d'évaluation réservé" not in blind
    plain = system_prompt("decompile", 5, prediction=True)
    assert plain.endswith("\n" + _PREDICTION)
    assert hashlib.sha256(_PREDICTION.encode()).hexdigest() == (
        "08d0ac3c799f2b002cb18208c7bdb050a495a41ef161e7081ef193e8d80bd540"
    )
    freeze = {t.name: t for t in catalogue("decompile", prediction=True, blind=True)}["freeze"]
    assert "l'accord prévu" in freeze.description and "exactitude" not in freeze.description
    assert (
        freeze.input_schema
        == {t.name: t for t in catalogue("decompile", prediction=True)}["freeze"].input_schema
    )
    assert catalogue("decompile", blind=True) == catalogue("decompile")
    assert catalogue("decompile", prediction=True, blind=False) == catalogue("B", prediction=True)


def test_check_records_the_prediction_target(typed, heldout, tmp_path):
    """decompile-check : prévision scellée et mesure de comparaison, selon `blind` (4-7)."""
    session, source = decompiled(tmp_path / "plain", FAITHFUL)
    record = check(session, source, heldout)
    assert record["prediction_target"] == "accuracy"
    session, source = decompiled(tmp_path / "blind", FAITHFUL)
    path = session / "journal.jsonl"
    records = [json.loads(x) for x in path.read_text("utf-8").splitlines()]
    records[0]["blind"] = True
    at = next(i for i, r in enumerate(records) if r["type"] == "freeze")
    records.insert(at, {**records[at], "type": "prediction", "predicted_accuracy": 87.5})
    for seq, record in enumerate(records):
        record["seq"] = seq
    path.write_text("".join(json.dumps(r) + "\n" for r in records), "utf-8")
    record = check(session, source, heldout)
    assert record["prediction_target"] == "agreement_network"
    assert record["predicted_accuracy"] == 87.5
