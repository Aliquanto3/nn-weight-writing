"""`nnww decompile-check` (story 4-4) : un programme décompilé est-il le réseau source ?

Commande à part, après le gel, comme `evaluate` : les empreintes de la séance `decompile` et du
réseau source sont vérifiées avant toute lecture du jeu réservé. Le programme gelé (`rules.py`)
est exécuté par le chemin de B, sans poids ni codec. Mesures : exactitude du programme et du
réseau, accord programme / réseau, accord avec chaque règle B donnée, le tout par type d'erreur.
Écrit `decompile.json` à côté de `eval.json`. Pas de torch : `evaluation/` n'en importe pas.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import numpy as np

from nn_weight_writing import network, sandbox
from nn_weight_writing.evaluation import measures
from nn_weight_writing.evaluation.labels import Label, read_labels
from nn_weight_writing.evaluation.schema import FROZEN_DIR, JOURNAL_FILE
from nn_weight_writing.evaluation.score import check_alignment, run_task
from nn_weight_writing.evaluation.verify import (
    EvalRefusalCode,
    EvaluationRefused,
    _rounded,
    verify_frozen,
)
from nn_weight_writing.journal.reader import find_last
from nn_weight_writing.network import io as netio
from nn_weight_writing.tasks.io import Example, read_examples
from nn_weight_writing.tasks.registry import TASKS

DECOMPILE_FILE = "decompile.json"
SCHEMA_VERSION = 1
# Valeur par défaut du seuil « traduction exacte » ; le lot la scelle (`[thresholds]`).
DEFAULT_EXACT_THRESHOLD = 0.99


def _check_session(session_dir: Path, source_dir: Path) -> tuple[dict, dict]:
    """Empreintes de la séance et de sa source, lien journalisé à l'ouverture : (open, source)."""
    verify_frozen(session_dir)
    opened = find_last(session_dir / JOURNAL_FILE, "open") or {}
    if opened.get("method") != "decompile":
        raise EvaluationRefused(
            EvalRefusalCode.TASK_MISMATCH, f"{session_dir.name} n'est pas une séance decompile"
        )
    if not (session_dir / FROZEN_DIR / measures.RULES_FILE).is_file():
        raise EvaluationRefused(EvalRefusalCode.MISSING_FILE, "séance decompile sans rules.py")
    linked = opened.get("source_run")
    _, _, tree, _ = verify_frozen(source_dir)
    if not isinstance(linked, dict) or linked != {
        "session": Path(source_dir).name,
        "tree_sha256": tree,
    }:
        raise EvaluationRefused(
            EvalRefusalCode.FINGERPRINT_MISMATCH,
            f"la source {Path(source_dir).name} n'est pas celle du journal ({linked})",
        )
    freeze = find_last(Path(source_dir) / JOURNAL_FILE, "freeze") or {}
    return opened, freeze


def _run_rules(code: str, examples: list[Example], where: str) -> dict[str, object]:
    """Règles exécutées sur les chaînes brutes (profil B, aucun nom ajouté) : id -> label."""
    result = sandbox.run(code, sandbox.Profile.B, {"examples": [e.raw for e in examples]})
    if not result.ok or not isinstance(result.value, list) or len(result.value) != len(examples):
        raise measures.RulesFailed(f"{where} en échec : {result.error} {result.violations or ''}")
    return {
        e.id: (item.get("label") if isinstance(item, dict) else None)
        for e, item in zip(examples, result.value, strict=True)
    }


def agreement(
    left: Mapping[str, object], right: Mapping[str, object], labels: Mapping[str, Label]
) -> dict:
    """Accord de deux prédicteurs (même étiquette prédite), total et par type d'erreur."""
    by_type: dict[str, dict[str, int]] = {}
    for lid, label in labels.items():
        entry = by_type.setdefault(label.type_id, {"agree": 0, "n": 0})
        entry["n"] += 1
        entry["agree"] += int(left.get(lid) == right.get(lid))
    agree = sum(e["agree"] for e in by_type.values())
    n = sum(e["n"] for e in by_type.values())
    return {"agree": agree, "n": n, "rate": agree / n, "by_type": dict(sorted(by_type.items()))}


def _network_predictions(source_dir: Path, spec, examples: list[Example]) -> dict[str, object]:
    manifest, weights = network.load(Path(source_dir) / FROZEN_DIR)
    encode = measures.encoder_for(spec, manifest["encoder"])
    inputs = np.stack([encode(e.raw) for e in examples])
    outputs = network.forward(manifest, weights, inputs)
    return {e.id: spec.codec.decode(row) for e, row in zip(examples, outputs, strict=True)}


def _matrix(labels, program, net, rules: dict[str, dict]) -> dict:
    """Par type : effectif, justes (programme, réseau), accord avec le réseau et avec chaque B."""
    table: dict[str, dict] = {}
    for lid, label in labels.items():
        row = table.setdefault(
            label.type_id,
            {
                "n": 0,
                "program_correct": 0,
                "network_correct": 0,
                "agree_network": 0,
                "agree_rules": {name: 0 for name in rules},
            },
        )
        row["n"] += 1
        row["program_correct"] += int(program[lid] == label.label)
        row["network_correct"] += int(net[lid] == label.label)
        row["agree_network"] += int(program[lid] == net[lid])
        for name, predictions in rules.items():
            row["agree_rules"][name] += int(program[lid] == predictions[lid])
    return dict(sorted(table.items()))


def decompile_check(
    session_dir: Path,
    heldout_root: Path,
    *,
    source_run: Path,
    rules_files: list[Path],
    dataset: str | None = None,
    threshold: float = DEFAULT_EXACT_THRESHOLD,
) -> Path:
    """Mesure une séance `decompile` gelée sur le jeu réservé ; écrit `decompile.json`."""
    session_dir, source_dir = Path(session_dir), Path(source_run)
    if not 0 < threshold <= 1:
        raise ValueError(f"seuil d'exactitude hors de ]0 ; 1] : {threshold!r}")
    opened, source_freeze = _check_session(session_dir, source_dir)  # avant tout le réservé
    task = run_task(session_dir)
    if task not in TASKS or run_task(source_dir) != task:
        raise EvaluationRefused(
            EvalRefusalCode.TASK_MISMATCH, f"tâche {task!r} inconnue ou différente de la source"
        )
    heldout_dir = measures.resolve_heldout(Path(heldout_root), task, dataset)
    identity = measures.dataset_identity(heldout_dir)
    if identity["task"] not in (None, task):
        found = identity["task"]
        raise EvaluationRefused(EvalRefusalCode.TASK_MISMATCH, f"dataset.json de {found}")
    examples = read_examples(heldout_dir / measures.EXAMPLES_FILE)
    labels = read_labels(heldout_dir / measures.LABELS_FILE)
    check_alignment(examples, labels)
    held = identity["held_out_types"]
    code = (session_dir / FROZEN_DIR / measures.RULES_FILE).read_text(encoding="utf-8")
    record: dict = {
        "schema_version": SCHEMA_VERSION,
        "run": session_dir.name,
        "source": {"session": source_dir.name, "tree_sha256": opened["source_run"]["tree_sha256"]},
        "target": {
            "task": task,
            "dataset": heldout_dir.name,
            "examples_sha256": identity["examples_sha256"],
            "labels_sha256": identity["labels_sha256"],
        },
        "threshold": threshold,
        "size": {
            "program_bytes": len(code.encode("utf-8")),
            "network_params": source_freeze.get("size_nominal"),
            "network_weights_zlib": source_freeze.get("size_weights_zlib"),
        },
        "error": None,
    }
    try:
        program = _run_rules(code, examples, "programme décompilé")
    except measures.RulesFailed as exc:
        record["error"] = str(exc)
        return _write(session_dir, record)
    net = _network_predictions(source_dir, TASKS[task], examples)
    rules: dict[str, dict] = {}
    rule_errors: dict[str, str] = {}
    for path in sorted(Path(p) for p in rules_files):
        try:
            rules[path.name] = _run_rules(path.read_text(encoding="utf-8"), examples, path.name)
        except measures.RulesFailed as exc:
            rule_errors[path.name] = str(exc)
    vs_network = agreement(program, net, labels)
    record.update(
        {
            "program": measures.metrics_of(program, labels, held),
            "network": measures.metrics_of(net, labels, held),
            "agreement_network": vs_network,
            "exact": vs_network["rate"] >= threshold,
            "agreement_rules": {n: agreement(program, p, labels) for n, p in rules.items()},
            "rules_errors": rule_errors,
            "matrix": _matrix(labels, program, net, rules),
        }
    )
    return _write(session_dir, record)


def _write(session_dir: Path, record: dict) -> Path:
    out = session_dir / DECOMPILE_FILE
    data = json.dumps(_rounded(record), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    netio.atomic_write_bytes(out, data.encode("utf-8"))
    return out
