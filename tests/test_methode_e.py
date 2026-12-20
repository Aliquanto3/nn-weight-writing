"""Méthode E (4-6) : `retrain(init="written")`, boucle avec reprise, tableau."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")

from nn_weight_writing import network  # noqa: E402
from nn_weight_writing.baselines.curve import measure, read_jsonl  # noqa: E402
from nn_weight_writing.baselines.train import retrain, train  # noqa: E402
from nn_weight_writing.datasets.legal import Sizes, generate  # noqa: E402
from nn_weight_writing.evaluation.verify import verify_frozen  # noqa: E402

_SPEC = importlib.util.spec_from_file_location(
    "methode_e", Path(__file__).resolve().parent.parent / "scripts" / "methode_e.py"
)
methode_e = importlib.util.module_from_spec(_SPEC)
sys.modules["methode_e"] = methode_e
_SPEC.loader.exec_module(methode_e)


@pytest.fixture(scope="module")
def legal_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("e")
    generate(seed=0, root=root, sizes=Sizes(eval=300, session=30, train=300))
    return root


@pytest.fixture(scope="module")
def source(legal_root):
    data = legal_root / "data" / "legal_s" / "train"
    return train("legal_s", data, n=64, seed=1, runs_root=legal_root / "src", lot="s")


def _zero_epoch_config(tmp_path: Path) -> Path:
    path = tmp_path / "train.toml"
    path.write_text(
        '[defaults]\noptimizer = "adam"\nlearning_rate = 0.01\nepochs = 0\nbatch_size = 64\n'
        "n_values = [64]\nseeds = [0]\n[tasks.legal_s]\nhidden = [32]\nepochs = 0\n",
        encoding="utf-8",
    )
    return path


def test_written_with_zero_epochs_is_the_frozen_network(legal_root, source, tmp_path):
    data = legal_root / "data" / "legal_s" / "train"
    before = verify_frozen(source)[2]
    out = retrain(
        source, data, n=64, seed=0, runs_root=tmp_path, lot="e",
        config_path=_zero_epoch_config(tmp_path), init="written",
    )  # fmt: skip
    assert out.name == f"{source.name}-written-n64-s0"
    _, w_src = network.load(source / "frozen")
    _, w_out = network.load(out / "frozen")
    assert w_src.keys() == w_out.keys()
    for key in w_src:
        assert np.array_equal(w_src[key], w_out[key]), key
    held = legal_root / "heldout" / "legal_s" / "eval"
    assert measure(out, "legal_s", held) == measure(source, "legal_s", held)
    run = json.loads((out / "run.json").read_text("utf-8"))
    src_run = json.loads((source / "run.json").read_text("utf-8"))
    assert run["dataset"]["init"] == "written"
    assert run["dataset"]["init_weights_sha256"] == src_run["files"]["weights.npz"]
    assert verify_frozen(source)[2] == before  # la séance source n'est pas touchée


def test_written_trains_from_the_frozen_weights_and_random_is_unchanged(
    legal_root, source, tmp_path
):
    data = legal_root / "data" / "legal_s" / "train"
    w = retrain(source, data, n=64, seed=2, runs_root=tmp_path, lot="e", init="written")
    r = retrain(source, data, n=64, seed=2, runs_root=tmp_path, lot="e")
    assert r.name == f"{source.name}-retrain-n64-s2"
    assert "init" not in json.loads((r / "run.json").read_text("utf-8"))["dataset"]
    _, w_src = network.load(source / "frozen")
    _, w_w = network.load(w / "frozen")
    _, w_r = network.load(r / "frozen")
    assert not np.array_equal(w_w["L0.W"], w_src["L0.W"])  # il a bien appris
    assert not np.array_equal(w_w["L0.W"], w_r["L0.W"])  # départs différents
    again = retrain(source, data, n=64, seed=2, runs_root=tmp_path, lot="e2", init="written")
    _, w_again = network.load(again / "frozen")
    assert np.array_equal(w_again["L1.W"], w_w["L1.W"])  # déterministe par graine


def test_retrain_refuses_an_unknown_init(legal_root, source, tmp_path):
    with pytest.raises(ValueError, match="init 'x' inconnu"):
        retrain(source, legal_root / "data", n=64, seed=0, runs_root=tmp_path, lot="e", init="x")


def test_select_rows_keeps_the_eight_networks():
    def row(task, case, session):
        return {"task": task, "case": case, "session": session}

    rows = [
        row("legal_s", "A-program 10^5", "a"),
        row("legal_s", "A-literal 10^4", "b"),
        row("legal_s", "A-program 10^4", "c"),
        row("legal_s_reserved", "A-program 10^5", "d"),
    ]
    assert [r["session"] for r in methode_e.select_rows(rows)] == ["a", "b"]


def test_run_resumes_without_retraining(legal_root, source, tmp_path):
    cells = ["Sonnet 5.5", "legal_s", "A-program 10^5", "1", "frozen", "1", "6", "98018"]
    cells += ["3797/4000 (94.9 %)", "0.3", "163", "aucun", "x", f"`runs/1/{source.name}`"]
    table = tmp_path / "table.md"
    table.write_text("| " + " | ".join(cells) + " |\n", encoding="utf-8")
    argv = ["run", "--table", str(table), "--runs-from", str(source.parent),
            "--root", str(legal_root), "--n", "64", "--seeds", "0"]  # fmt: skip
    assert methode_e.main(argv) == 0
    out = legal_root / "runs" / "7" / "methode-e.jsonl"
    first = read_jsonl(out)
    assert sorted(r["init"] for r in first) == ["random", "written"]
    assert {r["run"] for r in first} == {
        f"{source.name}-written-n64-s0",
        f"{source.name}-retrain-n64-s0",
    }
    assert all(r["accuracy"]["all"]["n"] == 300 for r in first)
    text = out.read_text("utf-8")
    assert methode_e.main(argv) == 0  # relancée : rien n'est refait
    assert out.read_text("utf-8") == text


def test_wilson_bounds():
    lo, hi = methode_e.wilson(0, 5)
    assert lo == 0.0 and hi == pytest.approx(0.4345, abs=1e-4)
    lo, hi = methode_e.wilson(5, 5)
    assert lo == pytest.approx(0.5655, abs=1e-4) and hi == 1.0
    with pytest.raises(ValueError):
        methode_e.wilson(0, 0)


def test_table_on_a_small_fake_set():
    def rec(init, seed, correct, session="net", n=64):
        acc = {"all": {"correct": correct, "n": 100}}
        return {"session": session, "init": init, "n": n, "seed": seed, "accuracy": acc}

    records = [rec("written", s, c) for s, c in enumerate([95, 91, 85, 99, 95])]
    records += [rec("random", s, c) for s, c in enumerate([60, 70, 92, 50, 90])]
    text = methode_e.build_table(records)
    # Calcul à la main, é.-t. d'échantillon (n - 1) : E, écarts 2, -2, -8, 6, 2 -> 112 / 4 = 28,
    # racine 5,29 ; aléatoire, somme des carrés 1 355,2 / 4 = 338,8, racine 18,41.
    assert (
        "| net | 64 | 93.0 ± 5.3 ; 1/5 ; [0.04, 0.62] | 72.4 ± 18.4 ; 3/5 ; [0.23, 0.88] | +20.6 |"
        in text
    )
    assert "| 64 | +20.6 | 1 |" in text


def _sample(run_dir: Path) -> dict:
    return json.loads((run_dir / "run.json").read_text("utf-8"))["dataset"]["sample"]


def test_seeded_sample_depends_on_the_seed_and_is_paired(legal_root, source, tmp_path):
    data = legal_root / "data" / "legal_s" / "train"
    kw = {"n": 64, "runs_root": tmp_path, "lot": "e", "sample": "seeded"}
    w0 = _sample(retrain(source, data, seed=0, init="written", **kw))
    r0 = _sample(retrain(source, data, seed=0, **kw))
    w1 = _sample(retrain(source, data, seed=1, init="written", **kw))
    assert w0 == r0  # E et aléatoire à même graine : mêmes exemples
    assert w0["indices_sha256"] != w1["indices_sha256"]  # autre graine, autre tirage
    assert (w0["mode"], w0["seed"], w0["n"]) == ("seeded", 0, 64)
    first = retrain(source, data, n=64, seed=0, runs_root=tmp_path, lot="f")
    assert "sample" not in json.loads((first / "run.json").read_text("utf-8"))["dataset"]


def _table(tmp_path: Path, source: Path, correct: int, n: int) -> Path:
    cells = ["Sonnet 5.5", "legal_s", "A-program 10^5", "1", "frozen", "1", "6", "98018"]
    cells += [f"{correct}/{n} (x %)", "0.3", "163", "aucun", "x", f"`runs/1/{source.name}`"]
    table = tmp_path / "table.md"
    table.write_text("| " + " | ".join(cells) + " |\n", encoding="utf-8")
    return table


def test_run_measures_a_frozen_cell_without_a_line(legal_root, source, tmp_path):
    table = str(_table(tmp_path, source, 1, 1))
    argv = ["run", "--table", table, "--runs-from", str(source.parent),
            "--root", str(legal_root), "--n", "256", "--seeds", "3"]  # fmt: skip
    assert methode_e.main(argv) == 0
    out = legal_root / "runs" / "7" / "methode-e.jsonl"
    lines = [r for r in read_jsonl(out) if r["n"] == 256]
    weights = {r["run"]: (legal_root / "runs" / "7" / "train" / r["run"] / "frozen" /
                          "weights.npz").read_bytes() for r in lines}  # fmt: skip
    kept = [line for line in out.read_text("utf-8").splitlines() if '"n": 256' not in line]
    out.write_text("".join(f"{line}\n" for line in kept), encoding="utf-8")
    assert methode_e.main(argv) == 0  # relance : lignes rajoutées, rien de réentraîné
    again = [r for r in read_jsonl(out) if r["n"] == 256]
    assert sorted(r["init"] for r in again) == ["random", "written"]
    assert all(r["seconds"] is None for r in again)
    assert [r["accuracy"] for r in again] == [r["accuracy"] for r in lines]
    for name, blob in weights.items():
        path = legal_root / "runs" / "7" / "train" / name / "frozen" / "weights.npz"
        assert path.read_bytes() == blob


def test_check_start_matches_the_lot_1_accuracy(legal_root, source, tmp_path, capsys):
    held = legal_root / "heldout" / "legal_s" / "eval"
    acc = measure(source, "legal_s", held)["all"]
    before = sorted(p.name for p in source.parent.iterdir())
    argv = ["check-start", "--runs-from", str(source.parent), "--root", str(legal_root)]
    ok = _table(tmp_path, source, acc["correct"], acc["n"])
    assert methode_e.main([*argv, "--table", str(ok)]) == 0
    assert capsys.readouterr().out.startswith("ok ")
    bad = _table(tmp_path, source, acc["correct"] - 1, acc["n"])
    assert methode_e.main([*argv, "--table", str(bad)]) == 1
    assert "ÉCART" in capsys.readouterr().out
    assert sorted(p.name for p in source.parent.iterdir()) == before  # rien écrit à côté


def test_lot_9_uses_its_config_and_refuses_another_rate(legal_root, source, tmp_path):
    cells = ["Sonnet 5.5", "legal_s", "A-program 10^5", "1", "frozen", "1", "6", "98018"]
    cells += ["3797/4000 (94.9 %)", "0.3", "163", "aucun", "x", f"`runs/1/{source.name}`"]
    table = tmp_path / "table.md"
    table.write_text("| " + " | ".join(cells) + " |\n", encoding="utf-8")
    base = ["run", "--table", str(table), "--runs-from", str(source.parent),
            "--root", str(legal_root), "--n", "64", "--seeds", "0"]  # fmt: skip
    with pytest.raises(SystemExit):
        methode_e.main([*base, "--lot", "9"])  # sans --config
    config = tmp_path / "train.toml"
    text = (Path(__file__).parents[1] / "config" / "train-lot9.toml").read_text("utf-8")
    config.write_text(text.replace("epochs = 100", "epochs = 1"), encoding="utf-8")
    assert methode_e.main([*base, "--lot", "9", "--config", str(config)]) == 0
    rows = read_jsonl(legal_root / "runs" / "9" / "methode-e.jsonl")
    assert {(r["lot"], r["learning_rate"], r["epochs"]) for r in rows} == {("9", 0.001, 1)}
    other = tmp_path / "other.toml"
    other.write_text(text.replace("0.001", "0.01"), encoding="utf-8")
    with pytest.raises(SystemExit):
        methode_e.main([*base, "--lot", "9", "--config", str(other)])
