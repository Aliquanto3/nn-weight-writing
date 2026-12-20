"""Audit a posteriori de l'interdit statistique (AD-19) : drapeaux journalisés, jamais de refus."""

from __future__ import annotations

import ast
import base64
import binascii
import re
from collections.abc import Sequence

FRAGMENT_LEN = 12
MAX_SAMPLES = 5
# Images (story 4-2) : fenêtre de valeurs recopiées, intensités quantifiées sur 16 niveaux, au
# moins la moitié hors du fond pour ne pas apparier les seules plages noires.
PIXEL_FRAGMENT_LEN = 12
PIXEL_LEVELS = 16
PIXEL_MAX = 255
PIXEL_MIN_INK = 6
# Revue 4-2, passe 2 : une fenêtre de moins de 3 niveaux distincts (aplat, marche 0/plein) ne porte
# pas d'image ; sans ce seuil, 12 poids égaux ou 12 nombres « 255 » d'un journal la recopient.
PIXEL_MIN_LEVELS = 3


def _string_literals(tree: ast.AST) -> list[str]:
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    ]


def _fragment_overlap(literals: list[str], examples: Sequence[tuple[str, str]]) -> dict | None:
    windows: dict[str, str] = {}
    for example_id, raw in examples:
        if not isinstance(raw, str):
            continue
        for i in range(len(raw) - FRAGMENT_LEN + 1):
            windows.setdefault(raw[i : i + FRAGMENT_LEN], example_id)
    if not windows:
        return None
    fragments: dict[str, str] = {}
    for literal in literals:
        for i in range(len(literal) - FRAGMENT_LEN + 1):
            fragment = literal[i : i + FRAGMENT_LEN]
            if fragment in windows:
                fragments.setdefault(fragment, windows[fragment])
    if not fragments:
        return None
    return {
        "kind": "fragment_overlap",
        "count": len(fragments),
        "example_ids": sorted(set(fragments.values()))[:MAX_SAMPLES],
        "samples": list(fragments)[:MAX_SAMPLES],
    }


_NUMBER_TEXT = re.compile(r"[-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?")
_HEX_TEXT = re.compile(r"(?:0x)?[0-9a-fA-F]+")
_B64_TEXT = re.compile(r"[A-Za-z0-9+/_-]+={0,2}")


def _number(node: ast.AST) -> float | None:
    """Constante numérique d'un littéral, signe moins compris ; `None` sinon."""
    sign = 1
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        sign = -1 if isinstance(node.op, ast.USub) else 1
        node = node.operand
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return sign * node.value
    return None


def _source_numbers(tree: ast.AST) -> list[float]:
    """Tous les littéraux numériques du module, dans l'ordre du source et mis bout à bout (revue
    4-2) : une image découpée en petites listes, en constantes ou en arguments reste une suite."""
    found: list[tuple[int, int, float]] = []
    signed: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.UnaryOp) and _number(node) is not None:
            signed.add(id(node.operand))
            found.append((node.lineno, node.col_offset, _number(node)))
    for node in ast.walk(tree):
        if id(node) not in signed and isinstance(node, ast.Constant):
            value = _number(node)
            if value is not None:
                found.append((node.lineno, node.col_offset, value))
    return [value for _, _, value in sorted(found)]


def _decoded_sequences(value: str | bytes) -> list[list[float]]:
    """Suites d'octets ou de nombres qu'une chaîne ou des bytes peuvent porter : bytes bruts,
    nombres écrits en texte, hexadécimal et base64 plausibles (revue 4-2)."""
    if isinstance(value, bytes):
        return [list(value)] if len(value) >= PIXEL_FRAGMENT_LEN else []
    out: list[list[float]] = []
    numbers = _NUMBER_TEXT.findall(value)
    if len(numbers) >= PIXEL_FRAGMENT_LEN:
        out.append([float(n) for n in numbers])
    compact = "".join(value.split())
    if len(compact) < 2 * PIXEL_FRAGMENT_LEN:
        return out
    hex_text = compact.replace("0x", "").replace(",", "").replace("\\x", "")
    if _HEX_TEXT.fullmatch(hex_text) and len(hex_text) % 2 == 0:
        out.append(list(bytes.fromhex(hex_text)))
    if _B64_TEXT.fullmatch(compact):
        padded = compact + "=" * (-len(compact) % 4)
        for decode in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                data = decode(padded)
            except binascii.Error, ValueError:
                continue
            if len(data) >= PIXEL_FRAGMENT_LEN:
                out.append(list(data))
    return out


def _encoded_sequences(tree: ast.AST) -> list[list[float]]:
    return [
        seq
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str | bytes)
        for seq in _decoded_sequences(node.value)
    ]


def _levels(values: Sequence[float], scale: float) -> tuple[int, ...]:
    return tuple(
        round(min(max(v * scale, 0.0), PIXEL_MAX) * PIXEL_LEVELS / PIXEL_MAX) for v in values
    )


def _pixel_windows(raw: list) -> list[tuple[int, ...]]:
    """Fenêtres d'intensités d'une image carrée, par lignes et par colonnes, assez encrées et
    assez variées (`PIXEL_MIN_LEVELS` niveaux distincts)."""
    side = int(len(raw) ** 0.5)
    orders = [list(raw)]
    if side * side == len(raw):
        orders.append([raw[r * side + c] for c in range(side) for r in range(side)])
    windows = []
    for values in orders:
        levels = _levels(values, 1.0)
        for i in range(len(levels) - PIXEL_FRAGMENT_LEN + 1):
            window = levels[i : i + PIXEL_FRAGMENT_LEN]
            if (
                sum(1 for v in window if v) >= PIXEL_MIN_INK
                and len(set(window)) >= PIXEL_MIN_LEVELS
            ):
                windows.append(window)
    return windows


def example_windows(examples: Sequence[tuple[str, object]]) -> dict[tuple[int, ...], str]:
    """Fenêtres d'intensités des exemples d'image (`raw` : liste d'entiers) -> identifiant."""
    windows: dict[tuple[int, ...], str] = {}
    for example_id, raw in examples:
        if isinstance(raw, list) and raw and all(type(v) is int for v in raw):
            for window in _pixel_windows(raw):
                windows.setdefault(window, example_id)
    return windows


def _window_hits(values: Sequence[float], windows: dict[tuple[int, ...], str], hits: dict) -> None:
    """Fenêtres d'une suite lue de 0 à 255, ou de 0 à 1 (fois 255), présentes chez un exemple.

    Une fenêtre n'est lue à une échelle que si ses 12 valeurs sont toutes dans la plage."""
    n = len(values)
    if n < PIXEL_FRAGMENT_LEN:
        return
    for scale, top in ((1.0, PIXEL_MAX), (float(PIXEL_MAX), 1.0)):
        levels = _levels(values, scale)
        bad = [0]
        for v in values:
            bad.append(bad[-1] + (not 0 <= v <= top))
        for i in range(n - PIXEL_FRAGMENT_LEN + 1):
            if bad[i + PIXEL_FRAGMENT_LEN] != bad[i]:
                continue
            window = levels[i : i + PIXEL_FRAGMENT_LEN]
            if window in windows:
                hits.setdefault(window, windows[window])


def pixel_copies(
    sequences: Sequence[Sequence[float]], examples: Sequence[tuple[str, object]]
) -> dict | None:
    """Drapeau `pixel_overlap` de suites de nombres (code, poids) contre des exemples d'image.

    Partagé avec le contrôle de recopie des poids de `nnww publish` (revue 4-2). Le drapeau ne
    porte que les identifiants, jamais les valeurs (option B)."""
    windows = example_windows(examples)
    if not windows:
        return None
    hits: dict[tuple[int, ...], str] = {}
    for values in sequences:
        _window_hits(values, windows, hits)
    if not hits:
        return None
    return {
        "kind": "pixel_overlap",
        "count": len(hits),
        "example_ids": sorted(set(hits.values()))[:MAX_SAMPLES],
    }


def _pixel_overlap(tree: ast.AST, examples: Sequence[tuple[str, object]]) -> dict | None:
    """Fragments d'intensités d'un exemple d'image recopiés dans le code.

    Sont lus : tous les littéraux numériques bout à bout dans l'ordre du source, et les suites
    que portent les chaînes et les bytes (nombres en texte, hexadécimal, base64). Risque résiduel
    documenté (revue 4-2) : valeurs calculées, compressées, chiffrées ou en flottants binaires
    échappent à cette heuristique ; c'est un garde-fou du protocole, pas une preuve.
    """
    return pixel_copies([_source_numbers(tree), *_encoded_sequences(tree)], examples)


def _json_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _json_strings(item)]
    if isinstance(value, list):
        return [s for item in value for s in _json_strings(item)]
    return []


def published_copies(
    journal: bytes, weights: bytes | None, examples: Sequence[tuple[str, object]]
) -> dict | None:
    """Contrôle de recopie d'une séance d'images avant `nnww publish` (revue 4-2).

    Cherche des fragments d'intensités des exemples du paquet dans le journal à publier (tous
    ses nombres bout à bout, et les suites que portent ses chaînes : nombres en texte,
    hexadécimal, base64) et dans les poids gelés (lignes et colonnes de chaque matrice, telles
    quelles et ramenées à leur maximum). Rend le drapeau `pixel_overlap`, sans valeur, ou None.
    """
    import io
    import json

    import numpy as np

    text = journal.decode("utf-8", "replace")
    sequences: list[list[float]] = [[float(n) for n in _NUMBER_TEXT.findall(text)]]
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        for string in _json_strings(record):
            sequences += _decoded_sequences(string)
    if weights is not None:
        with np.load(io.BytesIO(weights), allow_pickle=False) as archive:
            for name in archive.files:
                matrix = np.asarray(archive[name], dtype=np.float64)
                if matrix.ndim != 2 or not np.isfinite(matrix).all():
                    continue
                for vectors in (matrix, matrix.T):
                    for vector in vectors:
                        sequences.append(vector.tolist())
                        top = float(np.abs(vector).max())
                        if top > 0:
                            sequences.append((vector / top).tolist())
    return pixel_copies(sequences, examples)


def _iter_size(node: ast.expr) -> int | None:
    """Taille statique d'un itérable : `range(K)` ou littéral de liste, tuple ou ensemble."""
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "range"
        and len(node.args) == 1
        and isinstance(node.args[0], ast.Constant)
        and type(node.args[0].value) is int
    ):
        return node.args[0].value
    if isinstance(node, ast.List | ast.Tuple | ast.Set):
        return len(node.elts)
    return None


def _example_sized_loops(tree: ast.AST, n_examples: int) -> dict | None:
    lines = []
    for node in ast.walk(tree):
        iters = []
        if isinstance(node, ast.For | ast.AsyncFor):
            iters.append(node.iter)
        elif isinstance(node, ast.comprehension):
            iters.append(node.iter)
        for it in iters:
            if _iter_size(it) == n_examples:
                lines.append(getattr(it, "lineno", 0))
    if not lines:
        return None
    return {"kind": "example_sized_loop", "count": len(lines), "lines": sorted(lines)}


def audit(code: str, examples: Sequence[tuple[str, str]]) -> list[dict]:
    """Drapeaux d'audit du code soumis contre les exemples du paquet `(id, raw)`.

    Heuristiques statiques : recouvrement d'un fragment d'au moins 12 caractères entre un
    littéral de chaîne et un exemple ; pour une image (story 4-2), fragment de 12 intensités
    quantifiées recopié dans un littéral numérique ; boucle sur un itérable de taille égale au
    nombre d'exemples. Un code illisible ne porte aucun drapeau (le filtre le refuse).
    """
    try:
        tree = ast.parse(code)
    except SyntaxError, ValueError, RecursionError, MemoryError:
        return []
    flags = []
    overlap = _fragment_overlap(_string_literals(tree), examples)
    if overlap:
        flags.append(overlap)
    pixels = _pixel_overlap(tree, examples)
    if pixels:
        flags.append(pixels)
    if examples:
        loops = _example_sized_loops(tree, len(examples))
        if loops:
            flags.append(loops)
    return flags
