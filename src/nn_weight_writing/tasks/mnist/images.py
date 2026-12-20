"""Planches PNG des exemples d'image montrés à l'agent (story 4-2), sans dépendance externe.

Une planche aligne jusqu'à `PER_SHEET` exemples de gauche à droite, chacun agrandi `SCALE` fois
(plus proche voisin) et séparés par une bande grise. Les octets PNG ne sont jamais journalisés :
seul le modèle les reçoit (licence MNIST, option B du constat 1-4).
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Sequence

import numpy as np

PER_SHEET = 10
SCALE = 4
GAP = 4
GAP_LEVEL = 128
MEDIA_TYPE = "image/png"


def _chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def png_gray(pixels: np.ndarray) -> bytes:
    """PNG 8 bits en niveaux de gris d'un tableau `uint8` (hauteur × largeur)."""
    image = np.asarray(pixels)
    if image.ndim != 2 or image.dtype != np.uint8 or 0 in image.shape:
        raise ValueError("tableau uint8 à deux dimensions non vide attendu")
    height, width = image.shape
    rows = b"".join(b"\x00" + image[r].tobytes() for r in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(rows, 9))
        + _chunk(b"IEND", b"")
    )


def sheet_pixels(images: Sequence[np.ndarray], scale: int = SCALE, gap: int = GAP) -> np.ndarray:
    """Images `uint8` de même forme côte à côte, agrandies, séparées par une bande grise."""
    if not images:
        raise ValueError("planche vide")
    height, width = images[0].shape
    big = [np.kron(img, np.ones((scale, scale), dtype=np.uint8)) for img in images]
    total = len(big) * width * scale + (len(big) - 1) * gap
    out = np.full((height * scale, total), GAP_LEVEL, dtype=np.uint8)
    for i, img in enumerate(big):
        start = i * (width * scale + gap)
        out[:, start : start + width * scale] = img
    return out


def sheets(images: Sequence[np.ndarray], per_sheet: int = PER_SHEET) -> list[bytes]:
    """PNG des planches successives, `per_sheet` images chacune (la dernière peut être courte)."""
    return [
        png_gray(sheet_pixels(images[i : i + per_sheet])) for i in range(0, len(images), per_sheet)
    ]
