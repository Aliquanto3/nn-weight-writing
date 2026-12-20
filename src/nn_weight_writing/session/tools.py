"""Catalogue d'outils unique (AD-15) : mêmes noms, schémas et méthodes pour tous les pilotes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from nn_weight_writing.providers.types import ToolSchema


class Method(StrEnum):
    """Méthodes de l'agent : A-programme, A-littéral, B (règles), décompilation (story 4-4)."""

    A_PROGRAM = "A-program"
    A_LITERAL = "A-literal"
    B = "B"
    DECOMPILE = "decompile"


A_METHODS = frozenset({Method.A_PROGRAM, Method.A_LITERAL})
# Méthodes qui soumettent un programme `predict(raw) -> label` (profil B du bac à sable).
PREDICT_METHODS = frozenset({Method.B, Method.DECOMPILE})
# Outils de B et de decompile : `decompile` n'a pas de colonne propre, il a le catalogue de B.
ALL_METHODS = frozenset({Method.A_PROGRAM, Method.A_LITERAL, Method.B})


def tool_family(method: Method | str) -> Method:
    """Méthode dont `decompile` partage le catalogue : B (programme `predict(raw) -> label`)."""
    method = Method(method)
    return Method.B if method is Method.DECOMPILE else method


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: dict
    methods: frozenset[Method]
    mutates_production: bool


def _object(properties: dict, required: tuple[str, ...] = ()) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": False,
    }


_CODE = {"type": "string", "minLength": 1, "maxLength": 200_000}

TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec(
        "declare_network",
        "Déclare l'architecture du réseau (manifeste : encoder, layers). Rejouable tant "
        "qu'aucun poids n'est écrit.",
        _object({"manifest": {"type": "object"}}, ("manifest",)),
        A_METHODS,
        True,
    ),
    ToolSpec(
        "write_weights",
        "Écrit une tranche de lignes d'un paramètre : W (forme in x out, une ligne par "
        "entrée) ou b (forme out, un nombre par ligne), à partir de row_start.",
        _object(
            {
                "layer": {"type": "integer", "minimum": 0},
                "param": {"enum": ["W", "b"]},
                "row_start": {"type": "integer", "minimum": 0},
                "rows": {"type": "array", "minItems": 1},
            },
            ("layer", "param", "row_start", "rows"),
        ),
        frozenset({Method.A_LITERAL}),
        True,
    ),
    ToolSpec(
        "submit_script",
        "Soumet un script Python (NumPy seul) qui définit build() -> dict des poids "
        "L{i}.W et L{i}.b ; exécuté dans le bac à sable. N'est pas une passe.",
        _object({"code": _CODE}, ("code",)),
        frozenset({Method.A_PROGRAM}),
        True,
    ),
    ToolSpec(
        "submit_rules",
        "Soumet des règles Python (re, datetime, math, unicodedata) qui définissent "
        "predict(raw) -> label. N'est pas une passe.",
        _object({"code": _CODE}, ("code",)),
        frozenset({Method.B}),
        True,
    ),
    ToolSpec(
        "run_on_examples",
        "Exécute la production courante sur tous les exemples du paquet et renvoie les "
        "sorties, jamais un score. Chaque appel consomme une passe, même invalide.",
        _object({}),
        ALL_METHODS,
        False,
    ),
    ToolSpec(
        "freeze",
        "Gèle la production et clôt la séance. Pour A, blocks est obligatoire : il partitionne "
        "les unités cachées, chaque bloc avec sa règle (rule), ses types visés (types, pris "
        "dans le vocabulaire) et ses unités (units, liste de [couche, unité]).",
        _object({"blocks": {"type": "array"}}),
        ALL_METHODS,
        False,
    ),
)

TOOLS_BY_NAME: dict[str, ToolSpec] = {tool.name: tool for tool in TOOLS}

# Tâche d'images (story 4-2) : les exemples se voient par cet outil, en tête du catalogue. Il
# renvoie des planches d'images au modèle ; le journal n'en garde que les identifiants.
SHOW_EXAMPLES = ToolSpec(
    "show_examples",
    "Montre les exemples non annotés du paquet en images : planches de 10 exemples côte à côte, "
    "de gauche à droite, dans l'ordre des identifiants renvoyés. N'est pas une passe.",
    _object({}),
    ALL_METHODS,
    False,
)

# Lot à fichier (story 4-1) : freeze exige l'exactitude attendue par l'agent sur le réservé.
PREDICTION_FIELD = "predicted_accuracy"
PREDICTION_MIN, PREDICTION_MAX = 0.0, 100.0
_PREDICTION_DESCRIPTION = (
    " Dans ce lot, predicted_accuracy est obligatoire : l'exactitude (en %, de 0 à 100) que tu "
    "attends sur le jeu d'évaluation réservé, que tu ne vois pas ; elle est journalisée avant "
    "le gel."
)
# Décompilation à l'aveugle (story 4-7) : même champ, mais un accord avec le réseau.
_PREDICTION_DESCRIPTION_BLIND = (
    " Dans ce lot, predicted_accuracy est obligatoire : l'accord prévu (en %, de 0 à 100) entre "
    "ton programme et le réseau sur des exemples inédits, que tu ne vois pas ; il est journalisé "
    "avant le gel."
)


def _with_prediction(tool: ToolSpec, blind: bool = False) -> ToolSpec:
    """freeze d'un lot à fichier : `predicted_accuracy` ajouté au schéma et à la description."""
    if tool.name != "freeze":
        return tool
    schema = {
        **tool.input_schema,
        "properties": {
            **tool.input_schema["properties"],
            PREDICTION_FIELD: {
                "type": "number",
                "minimum": PREDICTION_MIN,
                "maximum": PREDICTION_MAX,
            },
        },
        "required": [*tool.input_schema["required"], PREDICTION_FIELD],
    }
    return ToolSpec(
        tool.name,
        tool.description + (_PREDICTION_DESCRIPTION_BLIND if blind else _PREDICTION_DESCRIPTION),
        schema,
        tool.methods,
        tool.mutates_production,
    )


def tools_for(
    method: Method | str,
    prediction: bool = False,
    blind: bool = False,
    images: bool = False,
) -> tuple[ToolSpec, ...]:
    """Le catalogue est le même pour tous ; chaque outil déclare ses méthodes autorisées.

    `prediction` : séance d'un lot à fichier (freeze exige `predicted_accuracy`) ; `blind`
    (story 4-7) : cette prédiction est un accord prévu avec le réseau, pas une exactitude ;
    `images` : tâche d'images (4-2), `show_examples` en tête du catalogue.
    """
    family = tool_family(method)
    tools = tuple(tool for tool in TOOLS if family in tool.methods)
    if images:
        tools = (SHOW_EXAMPLES, *tools)
    if not prediction:
        return tools
    return tuple(_with_prediction(tool, blind) for tool in tools)


def catalogue(
    method: Method | str,
    prediction: bool = False,
    blind: bool = False,
    images: bool = False,
) -> tuple[ToolSchema, ...]:
    """Outils exposés au modèle, identiques pour le pilote API et le serveur MCP (AD-15)."""
    return tuple(
        ToolSchema(tool.name, tool.description, tool.input_schema)
        for tool in tools_for(method, prediction, blind, images)
    )


_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": int | float,
}


def argument_errors(schema: dict, arguments: object) -> list[str]:
    """Validation du sous-ensemble de JSON Schema employé par le catalogue."""
    if not isinstance(arguments, dict):
        return ["les arguments doivent être un objet"]
    properties = schema["properties"]
    errors = [f"argument inconnu : {key}" for key in arguments if key not in properties]
    errors += [f"argument manquant : {key}" for key in schema["required"] if key not in arguments]
    for key, rule in properties.items():
        if key not in arguments:
            continue
        value = arguments[key]
        if "enum" in rule and value not in rule["enum"]:
            errors.append(f"{key} : valeur hors de {rule['enum']}")
            continue
        expected = _TYPES.get(rule.get("type", ""))
        if expected and (not isinstance(value, expected) or isinstance(value, bool)):
            errors.append(f"{key} : type {rule['type']} attendu")
            continue
        if "minimum" in rule and value < rule["minimum"]:
            errors.append(f"{key} : minimum {rule['minimum']}")
        if "maximum" in rule and value > rule["maximum"]:
            errors.append(f"{key} : maximum {rule['maximum']}")
        if "minLength" in rule and len(value) < rule["minLength"]:
            errors.append(f"{key} : trop court")
        if "maxLength" in rule and len(value) > rule["maxLength"]:
            errors.append(f"{key} : trop long")
        if "minItems" in rule and len(value) < rule["minItems"]:
            errors.append(f"{key} : au moins {rule['minItems']} élément(s)")
    return errors


SIZE_TARGETS = (10_000, 100_000)


def check_size_target(method: Method | str, size_target: int | None) -> None:
    """Taille cible : obligatoire (10⁴ ou 10⁵) pour A, interdite pour B ; `ValueError` sinon."""
    method = Method(method)
    if method in PREDICT_METHODS:
        if size_target is not None:
            raise ValueError(f"la taille cible est interdite pour la méthode {method}")
        return
    if size_target is None:
        raise ValueError(f"la taille cible est obligatoire pour la méthode {method}")
    if type(size_target) is not int or size_target not in SIZE_TARGETS:
        allowed = ", ".join(str(s) for s in SIZE_TARGETS)
        raise ValueError(f"taille cible {size_target!r} refusée ; admises : {allowed}")


def size_window(size_target: int) -> tuple[int, int]:
    """Fenêtre d'une demi-décade `[N/√10, N·√10]`, bornes entières arrondies."""
    return round(size_target / 10**0.5), round(size_target * 10**0.5)


def size_label(size_target: int) -> str:
    """`1e4` pour 10 000 (identifiant de séance)."""
    return f"1e{len(str(size_target)) - 1}"
