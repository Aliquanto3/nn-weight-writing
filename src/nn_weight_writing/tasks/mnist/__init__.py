"""Tâche MNIST du lot 2 (story 4-2) : chiffres manuscrits 28 × 28, codec `mnist.pixels@1`.

L'exemple brut (`raw`) est la liste des 784 intensités entières de 0 à 255, ligne par ligne ;
l'encodeur les divise par 255. Le décodeur prend l'argmax des 10 sorties (« 0 » à « 9 »). Les
exemples sont montrés à l'agent en images par l'outil `show_examples` ; le journal n'en garde que
les identifiants (`mnist:<jeu>:<index>`), jamais les pixels (licence MNIST, option B).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from nn_weight_writing.tasks.mnist import images

SIDE = 28
N_PIXELS = SIDE * SIDE
MAX_LEVEL = 255

DESCRIPTION = (
    "Chaque exemple est une image en niveaux de gris de 28 × 28 pixels d'un chiffre manuscrit, "
    "fond noir (0) et trait clair (jusqu'à 255). Dire quel chiffre de 0 à 9 elle représente ; "
    "les identifiants de sortie sont les chaînes '0' à '9', dans cet ordre. L'entrée brute (raw) "
    "d'un exemple est la liste des 784 intensités entières de 0 à 255, ligne par ligne de haut "
    "en bas ; l'encodeur du réseau les divise par 255. Tu vois les exemples en images par l'outil "
    "show_examples, jamais leurs valeurs. Construire des gabarits à partir des exemples (moyenne "
    "d'exemples, pixels recopiés ou découpés dans les poids ou dans le code) est une statistique "
    "qui produit des poids : c'est interdit, et la recopie de fragments de pixels est détectée par "
    "l'audit et publiée. Les formes que tu dessines de mémoire restent permises."
)


@dataclass(frozen=True)
class MnistTask:
    name: str = "mnist"
    description: str = DESCRIPTION
    encoder_name: str = "pixels"
    encoder_version: int = 1
    n_inputs: int = N_PIXELS
    image_shape: tuple[int, int] = (SIDE, SIDE)
    per_sheet: int = images.PER_SHEET

    @property
    def classes(self) -> tuple[tuple[str, str], ...]:
        return tuple((str(d), f"chiffre {d}") for d in range(10))

    @property
    def encoder_id(self) -> str:
        return f"{self.name}.{self.encoder_name}@{self.encoder_version}"

    @property
    def vocabulary(self) -> list[dict]:
        return [{"id": cid, "description": text} for cid, text in self.classes]

    @property
    def class_ids(self) -> tuple[str, ...]:
        return tuple(cid for cid, _ in self.classes)

    def pixels(self, raw: object) -> np.ndarray:
        """Image `uint8` 28 × 28 d'un exemple brut ; refuse tout autre contenu."""
        if not isinstance(raw, list) or len(raw) != N_PIXELS:
            raise ValueError(f"{self.name} : liste de {N_PIXELS} intensités attendue")
        if any(type(v) is not int or not 0 <= v <= MAX_LEVEL for v in raw):
            raise ValueError(f"{self.name} : intensités entières de 0 à {MAX_LEVEL} attendues")
        return np.asarray(raw, dtype=np.uint8).reshape(self.image_shape)

    def encode(self, raw: object) -> np.ndarray:
        return (self.pixels(raw).reshape(-1).astype(np.float32)) / np.float32(MAX_LEVEL)

    def decode(self, outputs: np.ndarray) -> str:
        """Chiffre de plus forte sortie (premier en cas d'égalité)."""
        scores = np.asarray(outputs, dtype=np.float32).reshape(-1)
        if scores.shape != (10,):
            raise ValueError(f"{self.name} : {scores.size} sorties, 10 attendues")
        return self.class_ids[int(np.argmax(scores))]

    def sheets(self, raws: Sequence[object]) -> list[bytes]:
        """Planches PNG des exemples, `per_sheet` par planche, dans l'ordre."""
        return images.sheets([self.pixels(raw) for raw in raws], self.per_sheet)


TASK = MnistTask()
TASKS: dict[str, MnistTask] = {TASK.name: TASK}

__all__ = ["TASK", "TASKS", "MnistTask"]
