"""Méthode E sur S (story 4-6, lots 7 et 9) : affinage par gradient des réseaux A écrits du lot 1.

Usage : uv run --group train python scripts/methode_e.py check-start --table <compte-rendu 1-10.md>
            --runs-from <dossier runs/1 des séances> [--root .]
        uv run --group train python scripts/methode_e.py run --table <compte-rendu 1-10.md>
            --runs-from <dossier runs/1 des séances> [--root .] [--n 64 256 1024 8192]
            [--seeds 0 1 2 3 4] [--lot 9 --config config/train-lot9.toml]
        uv run python scripts/methode_e.py table [--root .] [--lot 9]   (sans PyTorch)

Réseaux de départ : les séances A comptées de `legal_s` (A-programme 10^5 et A-littéral 10^4),
lues par `parse_table` de `reentrainement.py` (lecture seule, empreintes vérifiées par `retrain`).
Deux départs par réseau et par (N, graine) : `written` (poids gelés) et `random` (témoin « même
réseau »). N exemples tirés sans remise selon la graine, mêmes indices pour les deux départs
(`sample="seeded"`, tirage dans `run.json`). Hyperparamètres de `config/train.toml`, sans
réglage. Sorties sous `runs/7/` ; reprise : une ligne de `runs/7/methode-e.jsonl` existante n'est
pas refaite, un réseau gelé sans ligne est mesuré sans réentraînement. Échec : exactitude réservée
finale (`measure`, même code que C) < 90 %. `check-start` : départ écrit gelé à 0 époque dans un
dossier temporaire, exactitude comparée à celle du lot 1 (tableau 1-10), rien écrit sous `runs/`.
Lot 9 : même plan, hyperparamètres d'un autre fichier (`--config`, exigé hors du lot 7), sorties
sous `runs/9/` ; chaque ligne porte `lot`, `learning_rate` et `epochs`, et une reprise refuse un
fichier de résultats écrit avec un autre taux.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LOT = "7"  # lot par défaut ; le lot 9 passe --lot et --config
TASK = "legal_s"
CASES = ("A-program 10^5", "A-literal 10^4")
INITS = ("written", "random")
SAMPLE = "seeded"
FAIL_BELOW = 0.9
DEFAULT_N = (64, 256, 1024, 8192)
DEFAULT_SEEDS = (0, 1, 2, 3, 4)
ZERO_EPOCH_TOML = (
    '[defaults]\noptimizer = "adam"\nlearning_rate = 0.01\nepochs = 0\nbatch_size = 64\n'
    f"n_values = [64]\nseeds = [0]\n[tasks.{TASK}]\nhidden = [32]\nepochs = 0\n"
)


def read_jsonl(path: Path) -> list[dict]:
    """Copie de `curve.read_jsonl`, pour que `table` tourne sans PyTorch."""
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _rows(table: Path) -> list[dict]:
    from reentrainement import parse_table  # importe PyTorch (via `retrain`)

    return select_rows(parse_table(table.read_text("utf-8")))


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
    """Moyenne ± écart-type d'échantillon (n - 1) en %, échecs, Wilson 95 % des échecs."""
    fails = sum(v < FAIL_BELOW for v in values)
    lo, hi = wilson(fails, len(values))
    mean = statistics.fmean(values)
    sd = f"{100 * statistics.stdev(values):.1f}" if len(values) > 1 else "n/a"
    return f"{100 * mean:.1f} ± {sd} ; {fails}/{len(values)} ; [{lo:.2f}, {hi:.2f}]"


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


def _frozen_sample(run_dir: Path, n: int, seed: int) -> dict:
    """Tirage d'un réseau déjà gelé (reprise) ; refuse un autre protocole, N ou graine."""
    dataset = json.loads((run_dir / "run.json").read_text("utf-8"))["dataset"]
    sample = dataset.get("sample") or {}
    got = (sample.get("mode"), sample.get("n"), sample.get("seed"))
    if got != (SAMPLE, n, seed):
        raise ValueError(f"{run_dir} : tirage {got!r}, attendu {(SAMPLE, n, seed)!r} ; à écarter")
    return sample


def run(args: argparse.Namespace) -> int:
    from nn_weight_writing.baselines.curve import append_jsonl, measure  # PyTorch
    from nn_weight_writing.baselines.train import load_train_config, retrain, retrain_dir

    config = load_train_config(TASK, args.config)
    out = args.root / "runs" / args.lot / "methode-e.jsonl"
    previous = read_jsonl(out)
    rates = {r.get("learning_rate", 0.01 if args.lot == LOT else None) for r in previous}
    if rates - {config.learning_rate}:
        raise SystemExit(f"{out} : taux {sorted(map(str, rates))}, attendu {config.learning_rate}")
    done = {(r["session"], r["init"], r["n"], r["seed"]) for r in previous}
    for row in _rows(args.table):
        for n in args.n:
            for seed in args.seeds:
                for init in INITS:
                    if (row["session"], init, n, seed) in done:
                        continue
                    run_dir = retrain_dir(
                        args.root / "runs", args.lot, row["session"], init, n, seed
                    )
                    seconds = None  # gelé avant un arrêt : mesuré seulement, pas réentraîné
                    if (run_dir / "run.json").is_file():
                        _frozen_sample(run_dir, n, seed)
                    else:
                        start = time.perf_counter()
                        run_dir = retrain(
                            args.runs_from / row["session"],
                            args.root / "data" / TASK / "train",
                            n=n,
                            seed=seed,
                            runs_root=args.root / "runs",
                            lot=args.lot,
                            config_path=args.config,
                            init=init,
                            sample=SAMPLE,
                        )
                        seconds = round(time.perf_counter() - start, 2)
                    accuracy = measure(run_dir, TASK, args.root / "heldout" / TASK / "eval")
                    append_jsonl(
                        out,
                        {
                            **row,
                            "lot": args.lot,
                            "learning_rate": config.learning_rate,
                            "epochs": config.epochs,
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


def check_start(args: argparse.Namespace) -> int:
    """Départ écrit à 0 époque : même exactitude réservée que le lot 1 (contrôle de non-dérive)."""
    from nn_weight_writing.baselines.curve import measure  # PyTorch
    from nn_weight_writing.baselines.train import retrain

    status = 0
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "train.toml"
        config.write_text(ZERO_EPOCH_TOML, encoding="utf-8")
        for row in _rows(args.table):
            run_dir = retrain(
                args.runs_from / row["session"],
                args.root / "data" / TASK / "train",
                n=64,
                seed=0,
                runs_root=Path(tmp) / "runs",
                lot="check",
                config_path=config,
                init="written",
                sample=SAMPLE,
            )
            got = measure(run_dir, TASK, args.root / "heldout" / TASK / "eval")["all"]
            ok = (got["correct"], got["n"]) == (row["session_correct"], row["session_n"])
            status |= not ok
            expected = f"{row['session_correct']}/{row['session_n']}"
            verdict = "ok" if ok else "ÉCART"
            print(f"{verdict} {row['session']} : {got['correct']}/{got['n']} (lot 1 : {expected})")
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["run", "table", "check-start"])
    parser.add_argument("--table", type=Path)
    parser.add_argument("--runs-from", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--n", type=int, nargs="+", default=list(DEFAULT_N))
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--lot", default=LOT)
    parser.add_argument(
        "--config", type=Path, help="train.toml du lot (défaut : config/train.toml)"
    )
    args = parser.parse_args(argv)
    if args.action == "run" and args.lot != LOT and args.config is None:
        parser.error(
            f"le lot {args.lot} exige --config (le lot {LOT} seul garde config/train.toml)"
        )
    if args.action == "table":
        print(build_table(read_jsonl(args.root / "runs" / args.lot / "methode-e.jsonl")))
        return 0
    if not args.table or not args.runs_from:
        parser.error(f"{args.action} exige --table et --runs-from")
    return check_start(args) if args.action == "check-start" else run(args)


if __name__ == "__main__":
    sys.exit(main())
