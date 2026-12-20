"""Ligne de base « image moyenne par chiffre » (story 4-2, Goworek et al. § 3.1 : 82,0 %).

Plus proche centroïde, distance euclidienne, sur les entrées encodées de la tâche. Le
classifieur est exactement un réseau dense 784 → 10 sans couche cachée :
argmin ‖x − c_k‖² = argmax (2 c_k · x − ‖c_k‖²), d'où `W = 2 Cᵀ` et `b = −‖c_k‖²`. Il est gelé au
format commun (AD-3) et évalué par `nnww evaluate`, le même code que C. NumPy seul.

Sous-ensemble : les N premiers exemples de `data/<tâche>/train`, le même mécanisme que C
(`baselines/train.py`), dont l'ordre est déjà tiré par la graine de `datagen` (revue 4-2). Le
centroïde est déterministe : la graine ne change ni le tirage ni les poids, elle ne nomme que le
dossier ; une valeur par N suffit (graine 0). Une classe absente des N ne peut pas gagner (poids
nuls, biais `ABSENT_BIAS`).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from nn_weight_writing.baselines.common import freeze_run, run_id
from nn_weight_writing.evaluation.labels import read_labels
from nn_weight_writing.evaluation.score import check_alignment
from nn_weight_writing.evaluation.verify import evaluate
from nn_weight_writing.network.io import sha256_file
from nn_weight_writing.tasks.io import read_examples
from nn_weight_writing.tasks.registry import get_task

BASELINE = "centroid"
HELDOUT_DIR = "heldout"
ABSENT_BIAS = -1.0e6  # sous tout score atteignable par une classe présente


def centroid_network(
    inputs: np.ndarray, targets: np.ndarray, n_classes: int, encoder: str
) -> tuple[dict, dict[str, np.ndarray]]:
    """Manifeste et poids du plus proche centroïde (une couche dense, sortie identity)."""
    x = np.asarray(inputs, dtype=np.float64)
    y = np.asarray(targets, dtype=np.int64)
    if x.ndim != 2 or y.shape != (len(x),) or not len(x):
        raise ValueError("entrées (n × d) et cibles (n) non vides attendues")
    weights = np.zeros((x.shape[1], n_classes), dtype=np.float64)
    bias = np.full(n_classes, ABSENT_BIAS, dtype=np.float64)
    for k in range(n_classes):
        members = x[y == k]
        if len(members):
            centroid = members.mean(axis=0)
            weights[:, k] = 2.0 * centroid
            bias[k] = -float(centroid @ centroid)
    manifest = {
        "encoder": encoder,
        "layers": [{"type": "dense", "in": x.shape[1], "out": n_classes, "activation": "identity"}],
    }
    return manifest, {"L0.W": weights.astype(np.float32), "L0.b": bias.astype(np.float32)}


def subset(size: int, n: int) -> np.ndarray:
    """Indices des N premiers exemples, comme C (`examples[:n]`)."""
    if not 1 <= n <= size:
        raise ValueError(f"n={n} hors de 1..{size}")
    return np.arange(n)


def run_centroid(
    task_name: str, data_dir: Path, *, n: int, seed: int, runs_root: Path, lot: str
) -> Path:
    """Calcule, gèle et vérifie le témoin centroïde dans `<runs_root>/<lot>/train/<id>`."""
    task = get_task(task_name)
    data_dir = Path(data_dir)
    if HELDOUT_DIR in data_dir.resolve().parts:
        raise ValueError(f"jeu réservé refusé pour la ligne de base : {data_dir}")
    examples = read_examples(data_dir / "examples.jsonl")
    labels = read_labels(data_dir / "labels.jsonl")
    check_alignment(examples, labels)
    chosen = [examples[i] for i in subset(len(examples), n)]
    class_ids = [entry["id"] for entry in task.vocabulary]
    index = {cid: i for i, cid in enumerate(class_ids)}
    inputs = np.stack([task.codec.encode(e.raw) for e in chosen])
    targets = np.array([index[labels[e.id].label] for e in chosen], dtype=np.int64)
    manifest, weights = centroid_network(inputs, targets, len(class_ids), task.codec.encoder_id)
    run_dir = Path(runs_root) / lot / "train" / run_id(task_name, BASELINE, n, seed)
    dataset = {
        "path": "/".join(data_dir.resolve().parts[-3:]),
        "files": {
            name: sha256_file(data_dir / name) for name in ("examples.jsonl", "labels.jsonl")
        },
        "draw": "all" if n == len(examples) else "first(n)",
    }
    freeze_run(
        run_dir,
        manifest,
        weights,
        baseline=BASELINE,
        n=n,
        seed=seed,
        dataset=dataset,
        task=task_name,
    )
    evaluate(run_dir)
    return run_dir
