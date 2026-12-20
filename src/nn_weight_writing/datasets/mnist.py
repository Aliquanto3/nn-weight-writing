"""Jeux MNIST du lot 2 (story 4-2, AD-16) : `nnww datagen mnist --seed S`.

Les quatre fichiers IDX d'origine sont pris dans un cache local hors dépôt, téléchargés au besoin
depuis le miroir public de torchvision, et contrôlés par sha256 (empreintes relevées le
2026-12-20 ; leurs md5 sont ceux de torchvision). Sorties sous `root` :

- `data/mnist/train` : les 60 000 images d'entraînement, étiquetées (témoins C et centroïde
  seulement), dans un ordre tiré par la graine ;
- `data/mnist/session` : 100 images de l'entraînement tirées par la graine, sans étiquette ;
- `data/mnist/noexamples` : jeu vide, condition sans exemple « à la Goworek » ;
- `heldout/mnist/eval` : les 10 000 images de test, étiquetées.

Identifiants `mnist:<train|test>:<index d'origine>` : une référence, jamais les pixels, est ce
que les journaux et les archives portent (licence MNIST, option B du constat 1-4).
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np

from nn_weight_writing.datasets.io import (
    EXAMPLES_FILE,
    META_FILE,
    Row,
    write_dataset,
)
from nn_weight_writing.network.io import atomic_write_bytes, sha256_bytes

GENERATOR = "mnist"
GENERATOR_VERSION = 1
TASK = "mnist"
MIRROR = "https://ossci-datasets.s3.amazonaws.com/mnist/"
DEFAULT_CACHE = Path.home() / ".cache" / "nn-weight-writing" / "mnist"
N_SESSION = 100
DOWNLOAD_TIMEOUT_S = 120

# Fichier -> sha256 de l'archive .gz du miroir (vérifiés le 2026-12-20).
FILES: dict[str, str] = {
    "train-images-idx3-ubyte.gz": (
        "440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609"
    ),
    "train-labels-idx1-ubyte.gz": (
        "3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c"
    ),
    "t10k-images-idx3-ubyte.gz": (
        "8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6"
    ),
    "t10k-labels-idx1-ubyte.gz": (
        "f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6"
    ),
}
SPLITS = {
    "train": ("train-images-idx3-ubyte.gz", "train-labels-idx1-ubyte.gz"),
    "test": ("t10k-images-idx3-ubyte.gz", "t10k-labels-idx1-ubyte.gz"),
}

Downloader = Callable[[str, Path], None]


def _download(url: str, target: Path) -> None:
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_S) as response:  # noqa: S310
        with open(target, "wb") as handle:
            shutil.copyfileobj(response, handle)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(
    cache_dir: Path,
    *,
    checksums: Mapping[str, str] = FILES,
    download: Downloader = _download,
    mirror: str = MIRROR,
) -> dict[str, Path]:
    """Chemins des fichiers du cache, téléchargés s'ils manquent ; sha256 contrôlé dans tous les
    cas. Un fichier téléchargé dont l'empreinte diffère est supprimé (`ValueError`)."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, expected in checksums.items():
        path = cache_dir / name
        if not path.is_file():
            partial = path.with_name(name + ".part")
            download(mirror + name, partial)
            os.replace(partial, path)
        actual = _sha256_file(path)
        if actual != expected:
            path.unlink()
            raise ValueError(f"{name} : sha256 {actual} ≠ {expected} attendu (fichier supprimé)")
        paths[name] = path
    return paths


def read_idx(path: Path) -> np.ndarray:
    """Tableau `uint8` d'un fichier IDX compressé (images : n × 28 × 28 ; étiquettes : n)."""
    data = gzip.decompress(Path(path).read_bytes())
    if len(data) < 4 or data[:2] != b"\x00\x00" or data[2] != 0x08:
        raise ValueError(f"{path.name} : en-tête IDX uint8 attendu")
    ndim = data[3]
    header = 4 + 4 * ndim
    shape = tuple(int.from_bytes(data[4 + 4 * i : 8 + 4 * i], "big") for i in range(ndim))
    if len(data) - header != int(np.prod(shape)):
        raise ValueError(f"{path.name} : taille {len(data) - header} ≠ forme {shape}")
    return np.frombuffer(data, dtype=np.uint8, offset=header).reshape(shape)


def load_split(paths: Mapping[str, Path], split: str) -> tuple[np.ndarray, np.ndarray]:
    images_name, labels_name = SPLITS[split]
    images = read_idx(paths[images_name])
    labels = read_idx(paths[labels_name])
    if images.ndim != 3 or labels.ndim != 1 or len(images) != len(labels):
        raise ValueError(f"{split} : {images.shape} images pour {labels.shape} étiquettes")
    return images, labels


def _rows(split: str, images: np.ndarray, labels: np.ndarray, order) -> list[Row]:
    return [
        Row(
            f"mnist:{split}:{int(i)}",
            images[i].reshape(-1).tolist(),
            str(int(labels[i])),
            str(int(labels[i])),
        )
        for i in order
    ]


def write_unlabeled(directory: Path, rows: list[Row], *, seed: int, composition: dict) -> Path:
    """`examples.jsonl` et `dataset.json` seulement : aucune étiquette pour la séance."""
    directory = Path(directory)
    if directory.exists() and any(directory.iterdir()):
        raise FileExistsError(f"jeu déjà présent : {directory}")
    directory.mkdir(parents=True, exist_ok=True)
    examples = "".join(json.dumps({"id": r.id, "raw": r.raw}) + "\n" for r in rows).encode()
    atomic_write_bytes(directory / EXAMPLES_FILE, examples)
    meta = {
        "generator": GENERATOR,
        "version": GENERATOR_VERSION,
        "seed": seed,
        "n": len(rows),
        "files": {EXAMPLES_FILE: sha256_bytes(examples)},
        "composition": composition,
    }
    text = json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    atomic_write_bytes(directory / META_FILE, text.encode("utf-8"))
    return directory


def generate(
    *,
    seed: int,
    root: Path,
    cache_dir: Path = DEFAULT_CACHE,
    n_session: int = N_SESSION,
    checksums: Mapping[str, str] = FILES,
    download: Downloader = _download,
) -> list[Path]:
    """Écrit les quatre jeux sous `root` ; refuse un jeu déjà présent (`FileExistsError`)."""
    root = Path(root)
    targets = {
        "train": root / "data" / TASK / "train",
        "session": root / "data" / TASK / "session",
        "noexamples": root / "data" / TASK / "noexamples",
        "eval": root / "heldout" / TASK / "eval",
    }
    for path in targets.values():
        if path.exists() and any(path.iterdir()):
            raise FileExistsError(f"jeu déjà présent : {path}")
    paths = fetch(cache_dir, checksums=checksums, download=download)
    train_images, train_labels = load_split(paths, "train")
    test_images, test_labels = load_split(paths, "test")
    if not 1 <= n_session <= len(train_images):
        raise ValueError(f"n_session={n_session} hors de 1..{len(train_images)}")
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(train_images))
    session_order = sorted(rng.choice(len(train_images), size=n_session, replace=False))
    source = {"mirror": MIRROR, "files": dict(checksums)}
    base = {"task": TASK, "source": source}
    write_dataset(
        targets["train"],
        _rows("train", train_images, train_labels, order),
        generator=GENERATOR,
        version=GENERATOR_VERSION,
        seed=seed,
        composition={**base, "split": "train", "order": "permutation(seed)"},
    )
    write_unlabeled(
        targets["session"],
        _rows("train", train_images, train_labels, session_order),
        seed=seed,
        composition={**base, "split": "train", "draw": "choice(seed)", "labels": False},
    )
    write_unlabeled(
        targets["noexamples"], [], seed=seed, composition={**base, "split": None, "labels": False}
    )
    write_dataset(
        targets["eval"],
        _rows("test", test_images, test_labels, range(len(test_images))),
        generator=GENERATOR,
        version=GENERATOR_VERSION,
        seed=seed,
        composition={**base, "split": "test"},
    )
    return list(targets.values())
