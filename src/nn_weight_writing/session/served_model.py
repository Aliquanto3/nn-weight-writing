"""Modèle servi contre modèle demandé, contrôle commun aux deux pilotes."""

from __future__ import annotations

import re

# Alias de famille : seul le nom de la famille est comparé au modèle servi. Les autres alias
# (`default`, `best`, `opusplan`) ne disent pas quel modèle attendre.
MODEL_FAMILIES = frozenset({"fable", "haiku", "opus", "sonnet"})
# Suffixes sans effet sur l'identité du modèle : variante de routage (`:free`, `:nitro`), fenêtre
# d'un million, date de version.
MODEL_SUFFIXES = re.compile(r"(:[^/]*)?(\[1m\])?([-@](\d{8}|\d{4}-\d{2}-\d{2}))?(\[1m\])?$")
# Mots d'un identifiant qui désignent un mode de service ou un alias, pas un autre modèle.
MODE_WORDS = frozenset({"fast", "latest", "thinking"})


def _bare_model(name: str) -> str:
    """`anthropic/claude-sonnet-5.5:nitro` et `claude-sonnet-5-5-20261101` : `claude-sonnet-5-5`."""
    return MODEL_SUFFIXES.sub("", name.lower().rsplit("/", 1)[-1]).replace(".", "-")


def _words_and_version(name: str) -> tuple[list[str], list[str]]:
    """Mots triés (leur ordre varie : `claude-4.5-sonnet`) et nombres dans leur ordre."""
    tokens = [token for token in name.split("-") if token not in MODE_WORDS]
    words = sorted(token for token in tokens if not token.isdigit())
    return words, [token for token in tokens if token.isdigit()]


def same_model(requested: str, served: str) -> bool:
    """Faux seulement quand `served` est à coup sûr un autre modèle que `requested`.

    Seuls les Claude et les alias de famille sont contrôlés : le nom servi d'un autre modèle peut
    différer du nom demandé sans que le modèle change.
    """
    wanted, got = _bare_model(requested), _bare_model(served)
    if wanted in MODEL_FAMILIES:
        return wanted in got.split("-")
    if not wanted.startswith("claude-"):
        return True
    words, version = _words_and_version(wanted)
    got_words, got_version = _words_and_version(got)
    # Alias sans numéro de version (`claude-sonnet-latest`) : la famille seule est comparée.
    return got_words == words and (not version or got_version == version)
