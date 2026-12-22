"""Méthode `decompile` (story 4-4) : le réseau source, ce que l'agent en voit, ses garde-fous.

L'agent traduit en Python un réseau gelé (`--source-run`). Il n'en voit que les poids : manifeste
sans `blocks` (règles déclarées au gel), tableaux de poids et codec `encode`, jamais le script
générateur ni le journal de la séance source, jamais un chemin de fichier. Ce module n'importe
pas torch ni `evaluation/` (frontière de la séance) : les empreintes sont vérifiées ici comme
`verify_frozen` le fait pour `retrain` (`baselines/train.py`), avec `network.io` seulement.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from nn_weight_writing import network
from nn_weight_writing.journal.reader import JournalError, find_freeze, find_last
from nn_weight_writing.network import io as netio
from nn_weight_writing.network.io import MANIFEST_NAME

FROZEN_DIR = "frozen"
JOURNAL_FILE = "journal.jsonl"


def neutral_encoder_id(encoder: str) -> str:
    """Identifiant d'encodeur sans préfixe de tâche (`legal.chars@1` -> `chars@1`), story 4-7.

    La décompilation à l'aveugle le montre à l'agent (message de tâche et MANIFEST d'exploration).
    """
    return encoder.split(".", 1)[-1]


def blind_manifest(manifest: dict) -> dict:
    """Manifeste d'exploration aveugle : même contenu, encodeur sous son identifiant neutre."""
    return {**manifest, "encoder": neutral_encoder_id(manifest["encoder"])}


class SourceRunRefused(ValueError):
    """Réseau source absent, non gelé, aux empreintes divergentes ou d'une autre tâche."""


@dataclass(frozen=True)
class SourceNetwork:
    """Réseau source vérifié ; `manifest` ne porte que `encoder` et `layers`."""

    run: str
    tree_sha256: str
    manifest: dict
    weights: dict[str, np.ndarray]

    @property
    def n_inputs(self) -> int:
        return int(self.manifest["layers"][0]["in"])

    @property
    def record(self) -> dict:
        """Ce que le journal garde de la source : nom de séance et empreinte d'arbre."""
        return {"session": self.run, "tree_sha256": self.tree_sha256}


def _verified_freeze(source_run: Path) -> tuple[dict, dict]:
    """Journal de la séance source : (`open`, `freeze`) dont les empreintes sont recalculées."""
    journal = source_run / JOURNAL_FILE
    try:
        opened = find_last(journal, "open") if journal.is_file() else None
        freeze = find_freeze(journal) if journal.is_file() else None
    except (JournalError, ValueError, OSError) as exc:
        raise SourceRunRefused(f"no_freeze_record : {exc}") from exc
    if opened is None or freeze is None:
        raise SourceRunRefused(f"no_freeze_record : {source_run.name} sans journal gelé")
    if freeze.get("valid") is not True:
        raise SourceRunRefused(f"invalid_freeze : le gel de {source_run.name} n'est pas valide")
    files, frozen = freeze.get("files"), source_run / FROZEN_DIR
    if not isinstance(files, dict) or MANIFEST_NAME not in files:
        raise SourceRunRefused(f"{source_run.name} : ce n'est pas un réseau (pas de manifeste)")
    present = {p.name for p in frozen.iterdir()} if frozen.is_dir() else set()
    if present != set(files):
        raise SourceRunRefused(
            f"fingerprint_mismatch : fichiers {sorted(present)} ≠ journal {sorted(files)}"
        )
    for name, digest in files.items():
        if netio.sha256_file(frozen / name) != digest:
            raise SourceRunRefused(f"fingerprint_mismatch : {name} modifié")
    if netio.tree_sha256(files) != freeze["tree_sha256"]:
        raise SourceRunRefused("fingerprint_mismatch : tree_sha256 divergent")
    return opened, freeze


def load_source(source_run: Path, task: str, encoder: str) -> SourceNetwork:
    """Vérifie les empreintes du dossier gelé (comme `verify_frozen`), puis charge son réseau."""
    source_run = Path(source_run)
    opened, freeze = _verified_freeze(source_run)
    if opened.get("task") != task:
        raise SourceRunRefused(f"réseau écrit pour {opened.get('task')!r}, séance de {task!r}")
    try:
        manifest, weights = network.load(source_run / FROZEN_DIR)
    except (network.NetworkError, ValueError, OSError) as exc:
        raise SourceRunRefused(f"{source_run.name} : réseau illisible : {exc}") from exc
    if manifest["encoder"] != encoder:
        raise SourceRunRefused(f"encodeur {manifest['encoder']!r} ≠ {encoder!r} de la tâche")
    return SourceNetwork(
        run=source_run.name,
        tree_sha256=freeze["tree_sha256"],
        manifest={"encoder": manifest["encoder"], "layers": manifest["layers"]},
        weights=weights,
    )


def raw_key(raw: object) -> str:
    """Clé de table d'encodage d'un exemple brut (même formule côté bac à sable)."""
    return json.dumps(raw, sort_keys=True, ensure_ascii=True)


def encoding_table(encode, raws: list) -> dict[str, list]:
    """Encodage creux `[[indice, valeur], ...]` de chaque exemple, clé = `raw_key`.

    Un exemple que le codec refuse est absent de la table : `encode` l'y refusera aussi.
    """
    table: dict[str, list] = {}
    for raw in raws:
        try:
            vector = np.asarray(encode(raw), dtype=np.float32)
        except ValueError, TypeError:
            continue
        indices = np.flatnonzero(vector)
        table[raw_key(raw)] = [[int(i), float(vector[i])] for i in indices]
    return table


def sandbox_payload(source: SourceNetwork, encode, raws: list, blind: bool = False) -> dict:
    """Charge utile d'exploration : poids, manifeste et codec, aucune donnée annotée.

    `blind` (story 4-7) : encodeur du manifeste sans préfixe de tâche.
    """
    return {
        "manifest": blind_manifest(source.manifest) if blind else source.manifest,
        "weights": {key: array.tolist() for key, array in source.weights.items()},
        "encodings": encoding_table(encode, raws),
        "n_inputs": source.n_inputs,
    }
