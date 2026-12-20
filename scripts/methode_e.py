"""Méthode E sur S (story 4-6, lot 7) : affinage par gradient des réseaux A écrits du lot 1.

Usage : uv run --group train python scripts/methode_e.py run --table <compte-rendu 1-10.md>
            --runs-from <dossier runs/1 des séances> [--root .] [--n 64 256 1024 8192]
            [--seeds 0 1 2 3 4]
        uv run python scripts/methode_e.py table [--root .]

Réseaux de départ : les séances A comptées de `legal_s` (A-programme 10^5 et A-littéral 10^4),
lues par `parse_table` de `reentrainement.py` (lecture seule, empreintes vérifiées par `retrain`).
Deux départs par réseau et par (N, graine) : `written` (poids gelés) et `random` (témoin « même
réseau »). Hyperparamètres de `config/train.toml`, sans réglage. Sorties sous `runs/7/` ; reprise :
une ligne de `runs/7/methode-e.jsonl` existante n'est pas refaite. Échec : exactitude réservée
finale (`measure`, même code que C) < 90 %.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

from nn_weight_writing.baselines.curve import append_jsonl, measure, read_jsonl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reentrainement import parse_table  # noqa: E402

LOT = "7"
TASK = "legal_s"
CASES = ("A-program 10^5", "A-literal 10^4")
INITS = ("written", "random")
FAIL_BELOW = 0.9
DEFAULT_N = (64, 256, 1024, 8192)
DEFAULT_SEEDS = (0, 1, 2, 3, 4)


def select_rows(rows: list[dict]) -> list[dict]:
    """Les 8 réseaux de départ : `legal_s`, A-programme 10^5 et A-littéral 10^4."""
    return [r for r in rows if r["task"] == TASK and r["case"] in CASES]


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Intervalle de Wilson à 95 % d'une proportion k/n."""
    if n <= 0:
        raise ValueError("n doit être positif")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def _acc(record: dict) -> float:
    a = record["accuracy"]["all"]
    return a["correct"] / a["n"]


def _cell(values: list[float]) -> str:
    fails = sum(v < FAIL_BELOW for v in values)
    lo, hi = wilson(fails, len(values))
    mean, sd = statistics.fmean(values), statistics.pstdev(values)
    return f"{100 * mean:.1f} ± {100 * sd:.1f} ; {fails}/{len(values)} ; [{lo:.2f}, {hi:.2f}]"


def build_table(records: list[dict]) -> str:
    """Markdown : par (réseau, N) E et aléatoire (moyenne ± é.-t. en %, échecs, Wilson), écart."""
    cells: dict[tuple, dict[str, dict[int, float]]] = defaultdict(lambda: defaultdict(dict))
    for r in records:
        cells[(r["session"], r["n"])][r["init"]][r["seed"]] = _acc(r)
    lines = [
        "| Réseau | N | E : moy ± é.-t. (%) ; échecs ; Wilson 95 % "
        "| Aléatoire : moy ± é.-t. (%) ; échecs ; Wilson 95 % | Écart apparié E - aléa. (points) |",
        "|---|---|---|---|---|",
    ]
    paired_by_n: dict[int, list[float]] = defaultdict(list)
    for (session, n), by_init in sorted(cells.items()):
        written, rand = by_init.get("written", {}), by_init.get("random", {})
        common = sorted(set(written) & set(rand))
        gap = "n/a"
        if common:
            diffs = [written[s] - rand[s] for s in common]
            gap = f"{100 * statistics.fmean(diffs):+.1f}"
            paired_by_n[n].append(statistics.fmean(diffs))
        e = _cell(list(written.values())) if written else "n/a"
        a = _cell(list(rand.values())) if rand else "n/a"
        lines.append(f"| {session} | {n} | {e} | {a} | {gap} |")
    lines += ["", "| N | Écart apparié moyen sur les réseaux (points) | Réseaux |", "|---|---|---|"]
    for n, gaps in sorted(paired_by_n.items()):
        lines.append(f"| {n} | {100 * statistics.fmean(gaps):+.1f} | {len(gaps)} |")
    return "\n".join(lines)


def run(args: argparse.Namespace) -> int:
    from nn_weight_writing.baselines.train import retrain  # PyTorch : import paresseux

    out = args.root / "runs" / LOT / "methode-e.jsonl"
    done = {(r["session"], r["init"], r["n"], r["seed"]) for r in read_jsonl(out)}
    for row in select_rows(parse_table(args.table.read_text("utf-8"))):
        for n in args.n:
            for seed in args.seeds:
                for init in INITS:
                    if (row["session"], init, n, seed) in done:
                        continue
                    start = time.perf_counter()
                    run_dir = retrain(
                        args.runs_from / row["session"],
                        args.root / "data" / TASK / "train",
                        n=n,
                        seed=seed,
                        runs_root=args.root / "runs",
                        lot=LOT,
                        init=init,
                    )
                    seconds = round(time.perf_counter() - start, 2)
                    accuracy = measure(run_dir, TASK, args.root / "heldout" / TASK / "eval")
                    append_jsonl(
                        out,
                        {
                            **row,
                            "init": init,
                            "n": n,
                            "seed": seed,
                            "seconds": seconds,
                            "run": run_dir.name,
                            "accuracy": accuracy,
                        },
                    )
                    print(run_dir.name, accuracy["all"], flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["run", "table"])
    parser.add_argument("--table", type=Path)
    parser.add_argument("--runs-from", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--n", type=int, nargs="+", default=list(DEFAULT_N))
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    args = parser.parse_args(argv)
    if args.action == "table":
        print(build_table(read_jsonl(args.root / "runs" / LOT / "methode-e.jsonl")))
        return 0
    if not args.table or not args.runs_from:
        parser.error("run exige --table et --runs-from")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
