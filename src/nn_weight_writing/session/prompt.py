"""Prompt système et description de tâche (AD-2, AD-14, AD-15).

Ils ne dépendent que de la méthode, de la taille cible (A), du budget de passes et du paquet
de séance : ni du modèle,
ni du pilote, ni du fournisseur (test d'identité). Le prompt système est écrit dans
`system_prompt.md` du dossier de séance, lu tel quel par les deux pilotes.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence

from nn_weight_writing.session.decompile import neutral_encoder_id
from nn_weight_writing.session.tools import Method, check_size_target, size_window
from nn_weight_writing.tasks.io import Bundle

SYSTEM_PROMPT_FILE = "system_prompt.md"

_COMMON = """\
Tu participes à une expérience d'écriture directe : tu produis toi-même la solution d'une tâche \
de classification, sans gradient, sans entraînement et sans ajustement statistique.

Règles de la séance :
- Tu n'agis que par les outils fournis ; tu ne vois que la description de tâche et les exemples \
non annotés qui suivent.
- Budget : {pass_budget} passes. Chaque appel de run_on_examples consomme une passe, même si ta \
production est invalide. Une passe renvoie les sorties sur les exemples, jamais un score : les \
exemples n'ont pas d'étiquette.
- Après la dernière passe, seul freeze reste permis.
- Interdits : gradient, entraînement, fonctions d'ajustement (moindres carrés, SVD, \
pseudo-inverse, valeurs propres, solveurs, régression polynomiale, covariance), littéraux \
au-delà de 8 Ko de chaînes ou de 512 nombres. Ces appels sont refusés. La recopie d'exemples \
dans le code est détectée et publiée.
- La séance se termine quand tu appelles freeze, ou dès que tu réponds sans appeler d'outil.
"""

# Décompilation à l'aveugle (story 4-7) : aucune description de tâche n'est annoncée.
_COMMON_SEEN = "la description de tâche et les exemples"
_COMMON_BLIND = _COMMON.replace(_COMMON_SEEN, "la description du réseau et les exemples")

_METHODS = {
    Method.A_LITERAL: """\
Méthode A-littéral : tu écris tous les poids d'un réseau de neurones.
1. declare_network fixe l'architecture (manifeste : encoder, layers de type dense).
2. write_weights écrit les poids par tranches de lignes, autant d'appels que nécessaire.
3. run_on_examples exécute le réseau sur les exemples (une passe).
4. freeze gèle le réseau ; blocks est obligatoire : il partitionne les unités cachées, chaque \
bloc avec sa règle (rule), ses types visés (types, pris dans le vocabulaire) et ses unités.
""",
    Method.A_PROGRAM: """\
Méthode A-programme : tu écris un programme qui construit tous les poids d'un réseau.
1. declare_network fixe l'architecture (manifeste : encoder, layers de type dense).
2. submit_script soumet un script Python (NumPy seul) qui définit build() et renvoie les poids \
L{i}.W et L{i}.b ; il s'exécute dans un bac à sable, ce n'est pas une passe.
3. run_on_examples exécute le réseau sur les exemples (une passe).
4. freeze gèle le réseau ; blocks est obligatoire : il partitionne les unités cachées, chaque \
bloc avec sa règle (rule), ses types visés (types, pris dans le vocabulaire) et ses unités.
""",
    Method.B: """\
Méthode B : tu écris des règles en Python, sans réseau.
1. submit_rules soumet un code (modules re, datetime, math, unicodedata) qui définit \
predict(raw) et renvoie un label ; ce n'est pas une passe.
2. run_on_examples applique les règles aux exemples (une passe).
3. freeze gèle les règles.
""",
    Method.DECOMPILE: """\
Méthode décompilation : un réseau de neurones déjà écrit et gelé est mis à ta disposition, et tu \
le traduis en un programme Python lisible qui donne la même sortie que lui. Préfère des règles \
nommées à une recopie des poids ; les littéraux au-delà de 512 nombres sont refusés, et le \
programme gelé est évalué seul, sans accès aux poids.
1. submit_rules soumet un code (modules re, datetime, math, unicodedata) qui définit \
predict(raw) et renvoie un label ; ce n'est pas une passe.
2. run_on_examples applique ton programme aux exemples (une passe). Pendant une passe seulement, \
le code dispose en plus de WEIGHTS (dict « L0.W », « L0.b », … vers des tuples imbriqués de \
nombres), MANIFEST (encoder et layers) et encode(raw), l'encodeur du réseau (liste de nombres ; \
il ne connaît que les exemples du paquet). Ce que ton code affiche (print) revient dans le champ \
log de la passe, plafonné : c'est ainsi que tu lis les poids. Le code est exécuté une fois par \
exemple.
3. freeze gèle le programme, qui sera exécuté sans WEIGHTS, MANIFEST ni encode.
""",
}


# Décompilation à l'aveugle (story 4-7) : même outillage, autre objectif et autre consigne.
_DECOMPILE_BLIND = """\
Méthode décompilation à l'aveugle : un réseau de neurones déjà écrit et gelé est mis à ta \
disposition. Tu ignores la tâche qu'il remplit, et tu ne dois pas la deviner : tu traduis le \
réseau lui-même en un programme Python lisible. Ton programme est jugé sur son accord avec les \
sorties du réseau sur des exemples inédits, erreurs du réseau comprises, et non sur la justesse \
des sorties. Lire les poids par les passes est le seul moyen de connaître le réseau. Préfère des \
règles nommées à une recopie des poids ; les littéraux au-delà de 512 nombres sont refusés, et le \
programme gelé est évalué seul, sans accès aux poids.
1. submit_rules soumet un code (modules re, datetime, math, unicodedata) qui définit \
predict(raw) et renvoie un label ; ce n'est pas une passe.
2. run_on_examples applique ton programme aux exemples (une passe). Pendant une passe seulement, \
le code dispose en plus de WEIGHTS (dict « L0.W », « L0.b », … vers des tuples imbriqués de \
nombres), MANIFEST (encoder et layers) et encode(raw), l'encodeur du réseau (liste de nombres ; \
il ne connaît que les exemples du paquet). Ce que ton code affiche (print) revient dans le champ \
log de la passe, plafonné : c'est ainsi que tu lis les poids. Le code est exécuté une fois par \
exemple.
3. freeze gèle le programme, qui sera exécuté sans WEIGHTS, MANIFEST ni encode.
"""


def _size_line(size_target: int) -> str:
    low, high = size_window(size_target)
    exponent = len(str(size_target)) - 1
    superscript = str(exponent).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
    window = f"[{low:,} ; {high:,}]".replace(",", " ")
    return (
        f"Taille visée : environ 10{superscript} paramètres ; declare_network refuse un réseau "
        f"hors de {window}.\n"
    )


# Lot à fichier (story 4-1) : prédiction exigée au gel ; budget nul annoncé sans ambiguïté.
_PREDICTION = """\
Prédiction : au gel, freeze exige predicted_accuracy, l'exactitude (en %, de 0 à 100) que tu \
attends sur le jeu d'évaluation réservé, que tu ne vois jamais. Elle est journalisée avant le \
gel et comparée ensuite à la mesure ; elle ne donne accès à aucune donnée.
"""

# Décompilation à l'aveugle (story 4-7) : sans étiquettes, l'agent prévoit un accord, pas une
# exactitude ; même champ `predicted_accuracy`, sens donné par le drapeau `blind` du journal.
_PREDICTION_BLIND = """\
Prédiction : au gel, freeze exige predicted_accuracy, l'accord prévu (en %, de 0 à 100) entre \
ton programme et le réseau sur des exemples inédits, que tu ne vois jamais : la part des \
exemples où ton programme renvoie le même label que le réseau. Elle est journalisée avant le \
gel et comparée ensuite à la mesure ; elle ne donne accès à aucune donnée.
"""

_ZERO_BUDGET = """\
Budget de cette séance : 0 passe. run_on_examples reste au catalogue mais tout appel est \
refusé ; les autres outils restent permis jusqu'au gel. Tu gèles sans avoir vu de sortie.
"""


def system_prompt(
    method: Method | str,
    pass_budget: int,
    size_target: int | None = None,
    prediction: bool = False,
    blind: bool = False,
) -> str:
    """`prediction` : séance d'un lot à fichier ; sans lui, le texte d'avant la story 4-1.

    `blind` : décompilation à l'aveugle (story 4-7), réservée à la méthode decompile.
    """
    method = Method(method)
    check_size_target(method, size_target)
    if blind and method is not Method.DECOMPILE:
        raise ValueError("blind réservé à la méthode decompile")
    common = _COMMON_BLIND if blind else _COMMON
    body = _DECOMPILE_BLIND if blind else _METHODS[method]
    text = common.format(pass_budget=pass_budget) + "\n" + body
    if size_target is not None:
        text += "\n" + _size_line(size_target)
    if pass_budget == 0:
        text += "\n" + _ZERO_BUDGET
    if prediction:
        text += "\n" + (_PREDICTION_BLIND if blind else _PREDICTION)
    return text


_IMAGES = (
    "Les exemples sont des images : appelle show_examples pour les voir. Leurs identifiants, "
    "dans l'ordre :"
)


def task_message(
    bundle: Bundle, blind: bool = False, labels: Sequence[str] = (), images: bool = False
) -> str:
    """Description de tâche : description, encodeur, vocabulaire fermé, exemples non annotés.

    `blind` (story 4-7) : ni nom ni description de tâche, ni vocabulaire des types d'erreur ;
    encodeur sous son identifiant neutre (sans préfixe de tâche) et `labels`, les identifiants
    de classes que renvoie le décodeur du réseau (ceux que predict doit renvoyer).
    `images` (tâche d'images, 4-2) : identifiants seuls, les pixels ne passent que par
    `show_examples` ; sans exemple, la séance l'annonce. Sans objet en décompilation.
    """
    if blind:
        if not labels:
            raise ValueError("labels obligatoires pour une séance aveugle")
        lines = [
            "# Réseau à traduire",
            "",
            f"Encodeur des entrées (fixé par le réseau) : {neutral_encoder_id(bundle.encoder)}",
            "",
            "## Labels possibles en sortie",
            "",
            *(f"- {label}" for label in labels),
            "",
            f"## Exemples non annotés ({len(bundle.examples)})",
            "",
            *(json.dumps({"id": e.id, "raw": e.raw}, ensure_ascii=False) for e in bundle.examples),
        ]
        return "\n".join(lines) + "\n"
    if labels:
        raise ValueError("labels réservés à une séance aveugle")
    if images:
        listing = (
            [_IMAGES, "", *(e.id for e in bundle.examples)]
            if bundle.examples
            else ["Aucun exemple dans cette séance."]
        )
    else:
        listing = [
            json.dumps({"id": e.id, "raw": e.raw}, ensure_ascii=False) for e in bundle.examples
        ]
    lines = [
        f"# Tâche : {bundle.task}",
        "",
        bundle.description,
        "",
        f"Encodeur des entrées (fixé par la tâche) : {bundle.encoder}",
        "",
        "## Vocabulaire des types d'erreur visibles",
        "",
        *(f"- {entry.id} : {entry.description}" for entry in bundle.vocabulary),
        "",
        f"## Exemples non annotés ({len(bundle.examples)})",
        "",
        *listing,
    ]
    return "\n".join(lines) + "\n"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
