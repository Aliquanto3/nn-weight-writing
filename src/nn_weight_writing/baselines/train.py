"""Témoins C et F : entraînement PyTorch sur l'architecture de référence (CAP-7, AD-13, AD-17).

Importé seulement par import paresseux depuis `cli`. Le réseau entraîné est gelé au format de
AD-3 (`frozen/`) avec `run.json`, puis `evaluate` écrit `eval.json` : aucun évaluateur parallèle.
F est C avec les entrées préparées de la tâche (`prepared_encoder_id`). `retrain` réentraîne
l'architecture gelée d'une séance depuis des poids aléatoires (C « même réseau »).
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from torch import nn

from nn_weight_writing import network
from nn_weight_writing.baselines import torch_layers
from nn_weight_writing.baselines.common import freeze_run, run_id
from nn_weight_writing.config import CONFIG_DIR
from nn_weight_writing.evaluation.labels import read_labels
from nn_weight_writing.evaluation.score import check_alignment, run_task
from nn_weight_writing.evaluation.verify import FROZEN_DIR, evaluate, verify_frozen
from nn_weight_writing.network.io import MANIFEST_NAME, WEIGHTS_NAME, sha256_file
from nn_weight_writing.tasks.io import read_examples
from nn_weight_writing.tasks.legal import TASKS as LEGAL_TASKS
from nn_weight_writing.tasks.legal.task import LegalTask
from nn_weight_writing.tasks.mnist import TASKS as MNIST_TASKS
from nn_weight_writing.tasks.mnist import MnistTask
from nn_weight_writing.tasks.toy import TASKS as TOY_TASKS
from nn_weight_writing.tasks.toy import ToyTask

TRAIN_PATH = CONFIG_DIR / "train.toml"
BASELINE = "C"
BASELINE_PREPARED = "F"  # C avec entrées préparées (CAP-7)
INITS = ("random", "written")  # départ de `retrain` ; « written » = méthode E
SAMPLES = ("first", "seeded")  # exemples : les N premiers, ou N tirés selon la graine (lot 7)
HELDOUT_DIR = "heldout"  # AD-12 : jamais lu pour entraîner (protocole-ecriture.md)

AnyTask = ToyTask | LegalTask | MnistTask


@dataclass(frozen=True)
class TrainConfig:
    hidden: tuple[int, ...]
    learning_rate: float
    epochs: int
    batch_size: int
    n_values: tuple[int, ...]
    seeds: tuple[int, ...]


def get_task(name: str) -> AnyTask:
    """Tâche jouet ou juridique (`legal_s`, `legal_s_reserved`) qui porte ses encodeurs."""
    if name in TOY_TASKS:
        return TOY_TASKS[name]
    if name in LEGAL_TASKS:
        return LEGAL_TASKS[name]
    if name in MNIST_TASKS:  # lot 2 (4-2)
        return MNIST_TASKS[name]
    known = sorted([*TOY_TASKS, *LEGAL_TASKS, *MNIST_TASKS])
    raise KeyError(f"tâche inconnue : {name!r} (connues : {known})")


def load_train_config(task: str, path: Path | None = None) -> TrainConfig:
    data = tomllib.loads((path or TRAIN_PATH).read_text("utf-8"))
    defaults = data["defaults"]
    if defaults["optimizer"] != "adam":
        raise ValueError("train.toml : seul l'optimiseur adam est implémenté")
    try:
        spec = data["tasks"][task]
    except KeyError:
        raise KeyError(f"train.toml : pas d'architecture de référence pour {task!r}") from None
    return TrainConfig(
        hidden=tuple(spec["hidden"]),
        learning_rate=float(defaults["learning_rate"]),
        epochs=int(spec.get("epochs", defaults["epochs"])),
        batch_size=int(defaults["batch_size"]),
        n_values=tuple(spec.get("n_values", defaults["n_values"])),
        seeds=tuple(defaults["seeds"]),
    )


def _prepared(task: AnyTask) -> tuple[int, str]:
    if not hasattr(task, "encode_prepared"):
        raise ValueError(f"{task.name} : pas d'entrées préparées (témoin F)")
    return task.n_prepared_inputs, task.prepared_encoder_id


def _encode_for(task: AnyTask, encoder_id: str) -> Callable[[object], np.ndarray]:
    """Fonction d'encodage de la tâche qui porte cet identifiant d'encodeur."""
    if encoder_id == task.encoder_id:
        return task.encode
    if getattr(task, "prepared_encoder_id", None) == encoder_id:
        return task.encode_prepared
    legacy = getattr(task, "legacy_encoders", {})
    if encoder_id in legacy:
        return legacy[encoder_id]
    raise ValueError(f"{task.name} : encodeur {encoder_id!r} inconnu")


def reference_manifest(task: AnyTask, config: TrainConfig, *, prepared: bool = False) -> dict:
    """Couches cachées `relu`, sortie `identity` : une unité par classe.

    `prepared` : entrées du témoin F, mêmes couches cachées que C.
    """
    n_inputs, encoder = _prepared(task) if prepared else (task.n_inputs, task.encoder_id)
    sizes = [n_inputs, *config.hidden, len(task.classes)]
    layers = [
        {
            "type": "dense",
            "in": sizes[i],
            "out": sizes[i + 1],
            "activation": "relu" if i < len(sizes) - 2 else "identity",
        }
        for i in range(len(sizes) - 1)
    ]
    return {"encoder": encoder, "layers": layers}


def train_network(
    manifest: dict,
    inputs: np.ndarray,
    targets: np.ndarray,
    config: TrainConfig,
    seed: int,
    *,
    on_epoch: Callable[[int, nn.Module], None] | None = None,
    init_weights: dict[str, np.ndarray] | None = None,
) -> dict[str, np.ndarray]:
    """Entraîne depuis des poids aléatoires (graine `seed`), entropie croisée, Adam, CPU.

    `init_weights` : poids de départ (méthode E) à la place de l'initialisation aléatoire ; la
    graine ne règle alors que l'ordre des exemples.

    `on_epoch(époque, module)` après chaque époque (choix du nombre d'époques sur une validation
    tirée du jeu d'entraînement, `scripts/choix_epoques.py`) ; il ne doit pas modifier le module.
    """
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    module = torch_layers.build_module(manifest)
    if init_weights is not None:
        torch_layers.load_weights(module, init_weights)
    optimizer = torch.optim.Adam(module.parameters(), lr=config.learning_rate)
    loss_fn = nn.CrossEntropyLoss()
    x = torch.from_numpy(np.ascontiguousarray(inputs, dtype=np.float32))
    y = torch.from_numpy(np.ascontiguousarray(targets, dtype=np.int64))
    for epoch in range(1, config.epochs + 1):
        order = torch.randperm(len(x), generator=generator)
        for start in range(0, len(x), config.batch_size):
            batch = order[start : start + config.batch_size]
            optimizer.zero_grad()
            loss_fn(module(x[batch]), y[batch]).backward()
            optimizer.step()
        if on_epoch:
            on_epoch(epoch, module)
    return torch_layers.export_weights(module)


def _check_dataset_task(task: AnyTask, data_dir: Path) -> None:
    """Refuse un jeu d'une autre tâche : `legal_s` et `legal_s_reserved` ont le même encodeur."""
    meta_path = data_dir / "dataset.json"
    meta = json.loads(meta_path.read_text("utf-8")) if meta_path.is_file() else {}
    declared = (meta.get("composition") or {}).get("task")
    if declared is None and not isinstance(task, LegalTask):
        return  # jeux jouet : `dataset.json` sans tâche
    if declared != task.name:
        raise ValueError(f"jeu {data_dir} de la tâche {declared!r}, séance de {task.name!r}")


def _fit_and_freeze(
    task_name: str,
    manifest: dict,
    data_dir: Path,
    *,
    n: int,
    seed: int,
    run_dir: Path,
    baseline: str,
    config: TrainConfig,
    extra: dict | None = None,
    init_weights: dict[str, np.ndarray] | None = None,
    sample: str = "first",
) -> Path:
    if sample not in SAMPLES:
        raise ValueError(f"sample {sample!r} inconnu (attendu : {SAMPLES})")
    task = get_task(task_name)
    data_dir = Path(data_dir)
    if HELDOUT_DIR in data_dir.resolve().parts:
        raise ValueError(f"jeu réservé refusé pour l'entraînement : {data_dir}")
    _check_dataset_task(task, data_dir)
    examples = read_examples(data_dir / "examples.jsonl")
    labels = read_labels(data_dir / "labels.jsonl")
    check_alignment(examples, labels)
    if not 1 <= n <= len(examples):
        raise ValueError(f"n={n} hors de 1..{len(examples)} (taille du jeu {data_dir})")
    encode = _encode_for(task, manifest["encoder"])
    extra = dict(extra or {})
    if sample == "seeded":
        # Tirage sans remise fonction de (graine, N) seulement : identique pour E et aléatoire à
        # graine égale (appariement) ; l'ordre des lots suit aussi la graine (`train_network`).
        picked = np.sort(np.random.default_rng(seed).choice(len(examples), size=n, replace=False))
        chosen = [examples[int(i)] for i in picked]
        extra["sample"] = {
            "mode": "seeded",
            "seed": seed,
            "n": n,
            "indices_sha256": hashlib.sha256(picked.astype("<i8").tobytes()).hexdigest(),
        }
    else:
        chosen = examples[:n]
    inputs = np.stack([encode(e.raw) for e in chosen])
    index = {cid: i for i, cid in enumerate(task.class_ids)}
    targets = np.array([index[labels[e.id].label] for e in chosen], dtype=np.int64)
    weights = train_network(manifest, inputs, targets, config, seed, init_weights=init_weights)
    dataset = {
        "path": "/".join(data_dir.resolve().parts[-3:]),
        "files": {
            name: sha256_file(data_dir / name) for name in ("examples.jsonl", "labels.jsonl")
        },
        **extra,
    }
    freeze_run(
        run_dir,
        manifest,
        weights,
        baseline=baseline,
        n=n,
        seed=seed,
        dataset=dataset,
        task=task_name,
    )
    evaluate(run_dir)
    return run_dir


def train(
    task_name: str,
    data_dir: Path,
    *,
    n: int,
    seed: int,
    runs_root: Path,
    lot: str,
    config_path: Path | None = None,
    prepared: bool = False,
) -> Path:
    """Entraîne sur les `n` premiers exemples étiquetés de `data_dir`, gèle et évalue.

    `prepared` : témoin F (entrées préparées), sinon témoin C.
    """
    task = get_task(task_name)
    config = load_train_config(task_name, config_path)
    baseline = BASELINE_PREPARED if prepared else BASELINE
    manifest = reference_manifest(task, config, prepared=prepared)
    run_dir = Path(runs_root) / lot / "train" / run_id(task_name, baseline, n, seed)
    return _fit_and_freeze(
        task_name,
        manifest,
        data_dir,
        n=n,
        seed=seed,
        run_dir=run_dir,
        baseline=baseline,
        config=config,
    )


def retrain(
    session_dir: Path,
    data_dir: Path,
    *,
    n: int,
    seed: int,
    runs_root: Path,
    lot: str,
    config_path: Path | None = None,
    init: str = "random",
    sample: str = "first",
) -> Path:
    """C « même réseau » : réentraîne l'architecture gelée d'une séance, poids aléatoires.

    Les empreintes de la séance sont vérifiées d'abord ; seul le manifeste est gardé, jamais ses
    poids, sauf avec `init="written"` (méthode E) : l'entraînement part des poids gelés (copie
    en mémoire, la séance n'est jamais écrite). Dossier : `<runs_root>/<lot>/train/
    <séance>-retrain-n{N}-s{seed}` (aléatoire) ou `<séance>-written-n{N}-s{seed}`
    (`retrain_dir`). `sample="seeded"` (lot 7) : N exemples tirés selon la graine, tirage écrit
    dans `run.json` (`dataset.sample`) ; défaut `first` : les N premiers (lot 1).
    """
    if init not in INITS:
        raise ValueError(f"init {init!r} inconnu (attendu : {INITS})")
    session_dir = Path(session_dir)
    _, files, tree, _ = verify_frozen(session_dir)
    task_name = run_task(session_dir)
    if not task_name:
        raise ValueError(f"{session_dir} : tâche de la séance introuvable")
    # Empreintes vérifiées ci-dessus ; seul le manifeste est relu, jamais les poids.
    manifest = network.validate_manifest(
        json.loads((session_dir / FROZEN_DIR / MANIFEST_NAME).read_text("utf-8")), with_blocks=True
    )
    manifest.pop(
        "blocks", None
    )  # déclaration de séance (ablation) : le format d'un témoin est fermé
    config = load_train_config(task_name, config_path)
    init_weights = None
    extra = {"retrained_from": {"session": session_dir.name, "tree_sha256": tree}}
    if init == "written":
        _, init_weights = network.load(session_dir / FROZEN_DIR)
        extra["init"] = "written"
        extra["init_weights_sha256"] = files[WEIGHTS_NAME]
    run_dir = retrain_dir(runs_root, lot, session_dir.name, init, n, seed)
    return _fit_and_freeze(
        task_name,
        manifest,
        data_dir,
        n=n,
        seed=seed,
        run_dir=run_dir,
        baseline=BASELINE,
        config=config,
        extra=extra,
        init_weights=init_weights,
        sample=sample,
    )


def retrain_dir(runs_root: Path, lot: str, session: str, init: str, n: int, seed: int) -> Path:
    """Dossier d'un réentraînement : `<runs_root>/<lot>/train/<séance>-<retrain|written>-…`."""
    stem = "written" if init == "written" else "retrain"
    return Path(runs_root) / lot / "train" / f"{session}-{stem}-n{n}-s{seed}"
