"""`nnww session` et `nnww ledger reconcile` (CLI), avec le faux `claude`."""

from __future__ import annotations

import json
import sys

import pytest
from conftest import EXAMPLES, FAKE_CLAUDE, TASK, scenario, write_examples

from nn_weight_writing import cli
from nn_weight_writing.budget import ledger
from nn_weight_writing.tasks import registry


def args(tmp_path, *extra: str) -> list[str]:
    return [
        "session",
        "--task",
        "toy",
        "--dataset",
        "toy",
        "--method",
        "B",
        "--attempt",
        "1",
        "--seed",
        "7",
        "--lot",
        "1",
        "--data-dir",
        str(tmp_path / "data"),
        "--runs-dir",
        str(tmp_path / "runs"),
        "--ledger",
        str(tmp_path / "ledger.csv"),
        "--claude-command",
        json.dumps([sys.executable, str(FAKE_CLAUDE)]),
        *extra,
    ]


def setup(tmp_path, monkeypatch, cwd_root):
    monkeypatch.setitem(registry.TASKS, "toy", TASK)
    examples = tmp_path / "data" / "toy" / "toy" / "examples.jsonl"
    examples.parent.mkdir(parents=True)
    write_examples(examples, EXAMPLES)
    config_dir = tmp_path / "claude-config"
    config_dir.mkdir()
    monkeypatch.setenv("NNWW_CLAUDE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("NNWW_CLAUDE_CWD_ROOT", str(cwd_root))


def test_session_command_runs_claude_code_session(tmp_path, monkeypatch, capsys, claude_cwd_root):
    setup(tmp_path, monkeypatch, claude_cwd_root)
    rules = {"code": 'def predict(raw):\n    return "ok"\n'}
    calls = [["submit_rules", rules], ["freeze", {}]]
    turns = [{"id": "m1", "usage": {"input_tokens": 1000}, "calls": calls}]
    scenario(monkeypatch, tmp_path, {"turns": turns})
    assert cli.main(args(tmp_path, "--model", "sonnet-5.5")) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["reason"] == "frozen"
    assert summary["session_id"].startswith("toy-B-sonnet-5.5-t1-")
    # 1000 jetons d'entrée × 2 $/Mtok (Sonnet 5.5), 0 $ facturé.
    assert (summary["billed_usd"], summary["cost_equiv_usd"]) == (0.0, 0.002)
    rows = ledger.read(tmp_path / "ledger.csv")
    assert [r.status for r in rows] == ["reserved", "closed"]


def test_session_command_refused_by_cap(tmp_path, monkeypatch, capsys, claude_cwd_root):
    setup(tmp_path, monkeypatch, claude_cwd_root)
    path = tmp_path / "ledger.csv"
    ledger.append(ledger.LedgerRow("t", "x", 1, ledger.Status.CLOSED, billed_usd=99.0), path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-test-0000000000")
    assert cli.main(args(tmp_path, "--model", "mimo-v2.6-pro")) == 3
    err = capsys.readouterr().err
    assert err.startswith("séance refusée : plafond lot 1 : 99.000000 facturés")
    assert len(ledger.read(path)) == 1


def test_session_command_unknown_task_or_model(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(registry, "TASKS", {})
    assert cli.main(args(tmp_path, "--model", "sonnet-5.5")) == 2
    assert "tâche inconnue : toy" in capsys.readouterr().err
    assert cli.main(args(tmp_path, "--model", "gpt-9")) == 2
    assert capsys.readouterr().err.startswith("modèle inconnu : gpt-9")


def test_ledger_reconcile_command(tmp_path, capsys):
    path = tmp_path / "ledger.csv"
    ledger.append(ledger.LedgerRow("t", "s1", 1, ledger.Status.RESERVED, reserved_usd=5.0), path)
    argv = ["ledger", "reconcile", "--runs-dir", str(tmp_path / "runs"), "--ledger", str(path)]
    assert cli.main(argv) == 0
    assert capsys.readouterr().out.splitlines() == [
        "s1 clos : 0.000000 $ facturés",
        "1 réservation(s) orpheline(s) close(s)",
    ]


def legal_args(tmp_path, dataset: str) -> list[str]:
    argv = args(tmp_path, "--model", "sonnet-5.5")
    argv[argv.index("--task") + 1] = "legal_s"
    argv[argv.index("--dataset") + 1] = dataset
    return argv


def test_session_refuses_training_eval_and_path_datasets(tmp_path, capsys):  # O1
    for dataset, message in [
        ("train", "jeu d'entraînement des témoins, pas un jeu de séance"),
        ("eval", "jeu de séance inconnu : eval"),
        ("../../heldout/legal_s/eval", "jeu invalide"),
        ("..", "jeu invalide"),
        ("a/b", "jeu invalide"),
        ("Session", "jeu invalide"),
    ]:
        assert cli.main(legal_args(tmp_path, dataset)) == 2, dataset
        assert message in capsys.readouterr().err, dataset
    assert not (tmp_path / "runs").exists()


def test_session_accepts_the_legal_session_dataset_name(tmp_path, capsys):
    assert cli.main(legal_args(tmp_path, "session")) == 2  # jeu absent, mais nom admis
    assert "exemples absents" in capsys.readouterr().err


def test_registry_validates_names_that_compose_a_path(tmp_path):
    from nn_weight_writing.tasks.registry import examples_path

    for bad in ("../x", "a/b", "a\\b", "..", "", "A", "x y", "x.y"):
        with pytest.raises(ValueError, match="invalide"):
            examples_path("legal_s", bad, tmp_path)
        with pytest.raises(ValueError, match="invalide"):
            examples_path(bad, "session", tmp_path)
    assert examples_path("legal_s", "session", tmp_path) == (
        tmp_path / "legal_s" / "session" / "examples.jsonl"
    )
    assert examples_path("parity", "toy", tmp_path).name == "examples.jsonl"


@pytest.mark.parametrize(
    ("method", "extra", "message"),
    [
        ("B", ["--size-target", "10000"], "la taille cible est interdite pour la méthode B"),
        ("A-program", [], "la taille cible est obligatoire pour la méthode A-program"),
        ("A-literal", ["--size-target", "5000"], "taille cible 5000 refusée"),
    ],
)
def test_session_command_refuses_invalid_size_target(
    tmp_path, monkeypatch, capsys, claude_cwd_root, method, extra, message
):
    setup(tmp_path, monkeypatch, claude_cwd_root)
    argv = args(tmp_path, "--model", "sonnet-5.5", *extra)
    argv[argv.index("--method") + 1] = method
    assert cli.main(argv) == 2
    assert message in capsys.readouterr().err
    assert not (tmp_path / "ledger.csv").exists()


# --- lot à fichier (4-1) ------------------------------------------------------------------------


def lot_args(tmp_path, *extra: str) -> list[str]:
    from conftest import write_lot_file

    write_lot_file(tmp_path / "lots")
    base = args(tmp_path, "--lots-dir", str(tmp_path / "lots"), *extra)
    base[base.index("--lot") + 1] = "9"
    return base


def test_session_command_runs_a_lot_file_case(tmp_path, monkeypatch, capsys, claude_cwd_root):
    setup(tmp_path, monkeypatch, claude_cwd_root)
    calls = [["submit_rules", {"code": 'def predict(raw):\n    return "ok"\n'}]]
    calls.append(["freeze", {"predicted_accuracy": 55}])
    scenario(monkeypatch, tmp_path, {"turns": [{"id": "m1", "usage": {}, "calls": calls}]})
    argv = lot_args(tmp_path, "--model", "sonnet-5.5", "--case", "toy-B-p0", "--attempt", "2")
    argv.remove("--attempt")
    argv.remove("1")  # --attempt 1 d'args() remplacé par --attempt 2
    assert cli.main(argv) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["reason"] == "frozen" and "-t2-" in summary["session_id"]
    journal = (tmp_path / "runs" / "9" / summary["session_id"] / "journal.jsonl").read_text("utf-8")
    opening = json.loads(journal.splitlines()[0])
    assert (opening["case_id"], opening["pass_budget"], opening["schema_version"]) == (
        "toy-B-p0",
        0,
        2,
    )


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ((), "--case obligatoire pour le lot 9 ; cases : toy-B-p0, toy-Alit-1e4"),
        (("--case", "absente"), "case inconnue du lot 9 : absente"),
        (
            ("--case", "toy-Alit-1e4"),
            "séance hors protocole du lot : --method B ≠ 'A-literal' attendu par la case",
        ),
    ],
)
def test_session_command_lot_file_refusals(tmp_path, capsys, extra, message):
    assert cli.main(lot_args(tmp_path, "--model", "sonnet-5.5", *extra)) == 2
    assert message in capsys.readouterr().err


def test_session_command_case_mismatch_and_attempts(tmp_path, capsys):
    argv = lot_args(tmp_path, "--model", "sonnet-5.5-api", "--case", "toy-B-p0")
    assert cli.main(argv) == 2
    assert "--model sonnet-5.5-api ≠ 'sonnet-5.5' attendu" in capsys.readouterr().err
    argv = lot_args(tmp_path, "--model", "sonnet-5.5", "--case", "toy-B-p0")
    argv[argv.index("--attempt") + 1] = "3"
    assert cli.main(argv) == 2
    assert "--attempt 3 hors de 1..2 (case toy-B-p0)" in capsys.readouterr().err
    argv = lot_args(
        tmp_path, "--model", "sonnet-5.5", "--case", "toy-B-p0", "--size-target", "10000"
    )
    assert cli.main(argv) == 2
    assert "--size-target 10000 ≠ None attendu" in capsys.readouterr().err


def test_session_command_case_refused_without_lot_file(tmp_path, capsys):
    argv = args(tmp_path, "--model", "sonnet-5.5", "--case", "x", "--lots-dir", str(tmp_path))
    assert cli.main(argv) == 2
    assert "--case refusé : le lot 1 n'a pas de fichier de lot" in capsys.readouterr().err


def test_session_command_invalid_lot_file(tmp_path, capsys):
    from conftest import LOT9, write_lot_file

    write_lot_file(tmp_path / "lots", LOT9.replace("pass_budget = 0", "pass_budget = -2"))
    argv = args(tmp_path, "--model", "sonnet-5.5", "--lots-dir", str(tmp_path / "lots"))
    argv[argv.index("--lot") + 1] = "9"
    assert cli.main(argv) == 2
    assert "fichier de lot refusé : lot-9.toml case toy-B-p0 : pass_budget" in (
        capsys.readouterr().err
    )


def test_session_command_refuses_second_frozen_session_of_a_case(
    tmp_path, monkeypatch, capsys, claude_cwd_root
):
    """Une tentative déjà gelée d'une case ne se rejoue pas (code 3, rien d'ouvert)."""
    setup(tmp_path, monkeypatch, claude_cwd_root)
    calls = [["submit_rules", {"code": 'def predict(raw):\n    return "ok"\n'}]]
    calls.append(["freeze", {"predicted_accuracy": 55}])
    scenario(monkeypatch, tmp_path, {"turns": [{"id": "m1", "usage": {}, "calls": calls}]})
    argv = lot_args(tmp_path, "--model", "sonnet-5.5", "--case", "toy-B-p0")
    assert cli.main(argv) == 0
    first = json.loads(capsys.readouterr().out)["session_id"]
    assert cli.main(argv) == 3
    assert f"case toy-B-p0, tentative 1 : déjà gelée par la séance {first}" in (
        capsys.readouterr().err
    )
    assert [p.name for p in (tmp_path / "runs" / "9").iterdir()] == [first]


def test_frozen_case_session_ignores_errored_and_other_attempts(tmp_path):
    from nn_weight_writing.session.run import frozen_case_session

    def journal(name: str, *records: dict) -> None:
        (tmp_path / name).mkdir()
        lines = [json.dumps(r) for r in records] + ["{tronqué"]
        (tmp_path / name / "journal.jsonl").write_text("\n".join(lines), "utf-8")

    opening = {"type": "open", "case_id": "c", "attempt": 1}
    journal("errored", opening, {"type": "end", "reason": "error"})
    journal("other", {**opening, "attempt": 2}, {"type": "freeze"})
    assert frozen_case_session(tmp_path, "c", 1) is None
    journal("frozen", opening, {"type": "freeze"})
    assert frozen_case_session(tmp_path, "c", 1) == "frozen"
    assert frozen_case_session(tmp_path, "d", 2) is None
