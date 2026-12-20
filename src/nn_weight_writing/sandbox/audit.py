"""Audit a posteriori de l'interdit statistique (AD-19) : drapeaux journalisés, jamais de refus."""

from __future__ import annotations

import ast
from collections.abc import Sequence

FRAGMENT_LEN = 12
MAX_SAMPLES = 5
# Images (story 4-2) : fenêtre de valeurs recopiées, intensités quantifiées sur 16 niveaux, au
# moins la moitié hors du fond pour ne pas apparier les seules plages noires.
PIXEL_FRAGMENT_LEN = 12
PIXEL_LEVELS = 16
PIXEL_MAX = 255
PIXEL_MIN_INK = 6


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


def _number(node: ast.AST) -> float | None:
    """Constante numérique d'un littéral, signe moins compris ; `None` sinon."""
    sign = 1
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        sign = -1 if isinstance(node.op, ast.USub) else 1
        node = node.operand
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return sign * node.value
    return None


def _numeric_literals(tree: ast.AST) -> list[list[float]]:
    """Suites de nombres des littéraux de liste ou de tuple (une suite par littéral)."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.List | ast.Tuple) and len(node.elts) >= PIXEL_FRAGMENT_LEN:
            values = [_number(elt) for elt in node.elts]
            if all(v is not None for v in values):
                out.append(values)
    return out


def _levels(values: Sequence[float], scale: float) -> tuple[int, ...]:
    return tuple(
        round(min(max(v * scale, 0.0), PIXEL_MAX) * PIXEL_LEVELS / PIXEL_MAX) for v in values
    )


def _pixel_windows(raw: list) -> list[tuple[int, ...]]:
    """Fenêtres d'intensités d'une image carrée, par lignes et par colonnes, assez encrées."""
    side = int(len(raw) ** 0.5)
    orders = [list(raw)]
    if side * side == len(raw):
        orders.append([raw[r * side + c] for c in range(side) for r in range(side)])
    windows = []
    for values in orders:
        levels = _levels(values, 1.0)
        for i in range(len(levels) - PIXEL_FRAGMENT_LEN + 1):
            window = levels[i : i + PIXEL_FRAGMENT_LEN]
            if sum(1 for v in window if v) >= PIXEL_MIN_INK:
                windows.append(window)
    return windows


def _pixel_overlap(tree: ast.AST, examples: Sequence[tuple[str, object]]) -> dict | None:
    """Fragments d'intensités d'un exemple d'image recopiés dans un littéral numérique.

    Les littéraux sont lus de 0 à 255, ou de 0 à 1 (multipliés par 255) si aucune valeur ne
    dépasse 1. Le drapeau ne porte que les identifiants, jamais les valeurs (option B, 4-2).
    """
    windows: dict[tuple[int, ...], str] = {}
    for example_id, raw in examples:
        if isinstance(raw, list) and raw and all(type(v) is int for v in raw):
            for window in _pixel_windows(raw):
                windows.setdefault(window, example_id)
    if not windows:
        return None
    hits: dict[tuple[int, ...], str] = {}
    for values in _numeric_literals(tree):
        scale = PIXEL_MAX if max(abs(v) for v in values) <= 1 else 1.0
        levels = _levels(values, scale)
        for i in range(len(levels) - PIXEL_FRAGMENT_LEN + 1):
            window = levels[i : i + PIXEL_FRAGMENT_LEN]
            if window in windows:
                hits.setdefault(window, windows[window])
    if not hits:
        return None
    return {
        "kind": "pixel_overlap",
        "count": len(hits),
        "example_ids": sorted(set(hits.values()))[:MAX_SAMPLES],
    }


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
