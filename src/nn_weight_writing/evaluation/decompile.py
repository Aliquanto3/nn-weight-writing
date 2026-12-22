"""`nnww decompile-check` (story 4-4) : un programme décompilé est-il le réseau source ?

Commande à part, après le gel, comme `evaluate` : les empreintes de la séance `decompile` et du
réseau source sont vérifiées avant toute lecture du jeu réservé. Le programme gelé (`rules.py`)
est exécuté par le chemin de B, sans poids ni codec. Mesures : exactitude du programme et du
réseau, accord programme / réseau, accord avec chaque règle B donnée, le tout par type d'erreur.
Écrit `decompile.json` à côté de `eval.json`. Pas de torch : `evaluation/` n'en importe pas.
"""

from __future__ import annotations

import hashlib
import json
import math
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
from nn_weight_writing.journal.reader import find_freeze, find_last
from nn_weight_writing.network import io as netio
from nn_weight_writing.sandbox.filter import MAX_NUMBERS, literal_counts
from nn_weight_writing.tasks.io import Example, read_examples
from nn_weight_writing.tasks.registry import TASKS

DECOMPILE_FILE = "decompile.json"
SCHEMA_VERSION = 1
# Valeur par défaut du seuil « traduction exacte » ; le lot la scelle (`[thresholds]`).
DEFAULT_EXACT_THRESHOLD = 0.99
THRESHOLD_KEY = "decompile_exact_agreement"
# Charge littérale (story 4-4, revue) : un nombre vaut 4 octets (float32) de chaîne ou de bytes.
# Au-delà de MAX_NUMBERS équivalents, le programme est signalé (recopie partielle possible des
# poids sous AD-19) : drapeau à juger avant conclusion, sans refus.
BYTES_PER_NUMBER = 4


def literal_payload(code: str) -> dict:
    """Charge littérale du programme, en équivalent nombres, et drapeau au-delà de 512."""
    numbers, string_bytes = literal_counts(code)
    equivalent = numbers + math.ceil(string_bytes / BYTES_PER_NUMBER)
    return {
        "numbers": numbers,
        "string_bytes": string_bytes,
        "number_equivalent": equivalent,
        "limit": MAX_NUMBERS,
    }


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
    _, files, tree, valid = verify_frozen(source_dir)
    if valid is not True or netio.MANIFEST_NAME not in files:
        raise EvaluationRefused(
            EvalRefusalCode.UNLOADABLE,
            f"la source {Path(source_dir).name} n'est pas un réseau au gel valide",
        )
    if not isinstance(linked, dict) or linked != {
        "session": Path(source_dir).name,
        "tree_sha256": tree,
    }:
        raise EvaluationRefused(
            EvalRefusalCode.FINGERPRINT_MISMATCH,
            f"la source {Path(source_dir).name} n'est pas celle du journal ({linked})",
        )
    freeze = find_freeze(Path(source_dir) / JOURNAL_FILE) or {}
    return opened, freeze


def _prediction(session_dir: Path, opened: dict) -> dict:
    """Prévision scellée de l'agent et la mesure à laquelle la comparer (story 4-7).

    Séance aveugle (drapeau `blind` du journal `open`) : l'agent, sans étiquettes, prévoit
    l'accord avec le réseau (`agreement_network`) ; sinon, son exactitude (`accuracy`).
    """
    event = find_last(session_dir / JOURNAL_FILE, "prediction") or {}
    return {
        "predicted_accuracy": event.get("predicted_accuracy"),
        "prediction_target": "agreement_network" if opened.get("blind") else "accuracy",
    }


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
    """Accord de deux prédicteurs (même étiquette prédite), total et par type d'erreur.

    Une sortie `None` (programme ou réseau sans étiquette) n'est jamais un accord.
    """
    by_type: dict[str, dict[str, int]] = {}
    for lid, label in labels.items():
        entry = by_type.setdefault(label.type_id, {"agree": 0, "n": 0})
        entry["n"] += 1
        entry["agree"] += int(_same(left.get(lid), right.get(lid)))
    agree = sum(e["agree"] for e in by_type.values())
    n = sum(e["n"] for e in by_type.values())
    return {"agree": agree, "n": n, "rate": agree / n, "by_type": dict(sorted(by_type.items()))}


def _same(left: object, right: object) -> bool:
    return left is not None and left == right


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
        row["agree_network"] += int(_same(program[lid], net[lid]))
        for name, predictions in rules.items():
            row["agree_rules"][name] += int(_same(program[lid], predictions[lid]))
    return dict(sorted(table.items()))


def decompile_check(
    session_dir: Path,
    heldout_root: Path,
    *,
    source_run: Path,
    rules_files: list[Path],
    dataset: str | None = None,
    threshold: float = DEFAULT_EXACT_THRESHOLD,
    threshold_source: str = "default",
    expected_source: str | None = None,
) -> Path:
    """Mesure une séance `decompile` gelée sur le jeu réservé ; écrit `decompile.json`.

    `expected_source` : nom de dossier pré-enregistré par la case du lot (`source_run`) ; un
    `source_run` d'un autre nom est refusé avant toute lecture du réservé. `rules_files` : clé =
    chemin tel que passé, empreinte sha256 de chaque fichier écrite.
    """
    session_dir, source_dir = Path(session_dir), Path(source_run)
    if not 0 < threshold <= 1:
        raise ValueError(f"seuil d'exactitude hors de ]0 ; 1] : {threshold!r}")
    if expected_source is not None and source_dir.name != expected_source:
        raise EvaluationRefused(
            EvalRefusalCode.FINGERPRINT_MISMATCH,
            f"source {source_dir.name} ≠ {expected_source} pré-enregistrée par la case",
        )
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
    payload = literal_payload(code)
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
        "threshold_source": threshold_source,
        **_prediction(session_dir, opened),
        "literal_payload": payload,
        "literal_payload_flag": payload["number_equivalent"] > MAX_NUMBERS,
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
    rule_hashes: dict[str, str] = {}
    for path in sorted(Path(p) for p in rules_files):
        key = path.as_posix()
        if key in rule_hashes:
            raise ValueError(f"règles B en double : {key}")
        data = path.read_bytes()
        rule_hashes[key] = hashlib.sha256(data).hexdigest()
        try:
            rules[key] = _run_rules(data.decode("utf-8"), examples, key)
        except measures.RulesFailed as exc:
            rule_errors[key] = str(exc)
    vs_network = agreement(program, net, labels)
    record.update(
        {
            "program": measures.metrics_of(program, labels, held),
            "network": measures.metrics_of(net, labels, held),
            "agreement_network": vs_network,
            "exact": vs_network["rate"] >= threshold,
            "agreement_rules": {n: agreement(program, p, labels) for n, p in rules.items()},
            "rules_errors": rule_errors,
            "rules_sha256": rule_hashes,
            "matrix": _matrix(labels, program, net, rules),
        }
    )
    return _write(session_dir, record)


def _write(session_dir: Path, record: dict) -> Path:
    out = session_dir / DECOMPILE_FILE
    data = json.dumps(_rounded(record), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    netio.atomic_write_bytes(out, data.encode("utf-8"))
    return out
