"""Configuration : seul lecteur de `config/protocol.toml` (AD-6), `models.toml` et `pricing.toml`
(AD-10, AD-11)."""

from __future__ import annotations

import hashlib
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
PROTOCOL_PATH = CONFIG_DIR / "protocol.toml"
MODELS_PATH = CONFIG_DIR / "models.toml"
PRICING_PATH = CONFIG_DIR / "pricing.toml"
DRIVERS = frozenset({"claude_code", "api"})
PROVIDERS = frozenset({"subscription", "openrouter", "anthropic", "fake"})


@dataclass(frozen=True)
class ProtocolConfig:
    """Paramètres figés du protocole d'écriture."""

    pass_budget: int
    turn_limit: int
    exec_timeout_s: float
    session_timeout_s: float
    max_freeze_attempts: int
    journal_schema_version: int
    protocol_sha256: str
    max_session_usd: float
    project_cap_usd: float
    lot_caps_usd: dict[int, float]

    def lot_cap_usd(self, lot: int) -> float:
        if lot not in self.lot_caps_usd:
            raise ValueError(f"lot {lot} sans plafond dans protocol.toml")
        return self.lot_caps_usd[lot]


def _positive_int(table: dict, key: str) -> int:
    value = table.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"protocol.toml : {key} doit être un entier strictement positif")
    return value


def _positive_number(table: dict, key: str, where: str = "protocol.toml") -> float:
    value = table.get(key)
    if not isinstance(value, int | float) or isinstance(value, bool) or not value > 0:
        raise ValueError(f"{where} : {key} doit être un nombre strictement positif")
    return float(value)


def _budget(table: dict) -> tuple[float, float, dict[int, float]]:
    session = _positive_number(table, "max_session_usd")
    project = _positive_number(table, "project_cap_usd")
    raw = table.get("lot_caps_usd") or {}
    if not raw or not all(key.isdigit() for key in raw):
        raise ValueError(
            "protocol.toml : lot_caps_usd doit associer des lots (entiers) à des plafonds"
        )
    lots = {int(key): _positive_number(raw, key, "protocol.toml lot_caps_usd") for key in raw}
    if sum(lots.values()) > project + 1e-9:
        raise ValueError("protocol.toml : la somme des plafonds de lot dépasse project_cap_usd")
    if session > min(lots.values()):
        raise ValueError("protocol.toml : max_session_usd dépasse un plafond de lot")
    return session, project, lots


def load_protocol(path: Path | None = None) -> ProtocolConfig:
    """Lit et valide `protocol.toml` ; l'empreinte sha256 couvre les octets du fichier."""
    path = path or PROTOCOL_PATH
    raw = path.read_bytes()
    data = tomllib.loads(raw.decode("utf-8"))
    session = data.get("session", {})
    journal = data.get("journal", {})
    max_session, project_cap, lot_caps = _budget(data.get("budget", {}))
    return ProtocolConfig(
        pass_budget=_positive_int(session, "pass_budget"),
        turn_limit=_positive_int(session, "turn_limit"),
        exec_timeout_s=float(_positive_int(session, "exec_timeout_s")),
        session_timeout_s=_positive_number(session, "session_timeout_s"),
        max_freeze_attempts=_positive_int(session, "max_freeze_attempts"),
        journal_schema_version=_positive_int(journal, "schema_version"),
        protocol_sha256=hashlib.sha256(raw).hexdigest(),
        max_session_usd=max_session,
        project_cap_usd=project_cap,
        lot_caps_usd=lot_caps,
    )


@dataclass(frozen=True)
class ModelConfig:
    """Un modèle de séance : pilote, fournisseur, identifiant et réglages explicites."""

    name: str
    driver: str
    provider: str
    id: str
    effort: str | None = None
    max_tokens: int = 16000
    sampling: dict = field(default_factory=dict)
    provider_order: tuple[str, ...] = ()

    @property
    def billed(self) -> bool:
        """Faux par l'abonnement (0 $ facturé), vrai par une API (AD-11)."""
        return self.provider != "subscription"


def load_models(path: Path | None = None) -> dict[str, ModelConfig]:
    data = tomllib.loads((path or MODELS_PATH).read_text("utf-8")).get("models", {})
    models = {}
    for name, entry in data.items():
        model = ModelConfig(
            name=name,
            driver=entry["driver"],
            provider=entry["provider"],
            id=entry["id"],
            effort=entry.get("effort"),
            max_tokens=int(entry.get("max_tokens", 16000)),
            sampling=dict(entry.get("sampling", {})),
            provider_order=tuple(entry.get("provider_order", ())),
        )
        if model.driver not in DRIVERS or model.provider not in PROVIDERS:
            raise ValueError(f"models.toml : {name} : pilote ou fournisseur inconnu")
        if (model.driver == "claude_code") != (model.provider == "subscription"):
            raise ValueError(f"models.toml : {name} : claude_code va avec subscription, seul")
        models[name] = model
    return models


@dataclass(frozen=True)
class Price:
    """Tarif daté d'un modèle, en dollars par million de jetons (AD-11)."""

    input: float
    output: float
    cache_read: float
    cache_write: float
    date: str = ""
    source: str = ""
    # Écriture du cache en tranche d'une heure ; absente, celle de 5 minutes (`cache_write`).
    cache_write_1h: float | None = None


def load_pricing(path: Path | None = None) -> dict[str, Price]:
    data = tomllib.loads((path or PRICING_PATH).read_text("utf-8")).get("models", {})
    prices = {}
    for model_id, entry in data.items():
        values = {}
        for key in ("input", "output", "cache_read", "cache_write"):
            value = entry.get(key)
            if not isinstance(value, int | float) or isinstance(value, bool) or value < 0:
                raise ValueError(f"pricing.toml : {model_id} : {key} invalide")
            values[key] = float(value)
        if "cache_write_1h" in entry:
            value = entry["cache_write_1h"]
            if not isinstance(value, int | float) or isinstance(value, bool) or value < 0:
                raise ValueError(f"pricing.toml : {model_id} : cache_write_1h invalide")
            values["cache_write_1h"] = float(value)
        if not entry.get("date") or not entry.get("source"):
            raise ValueError(f"pricing.toml : {model_id} : date et source obligatoires")
        prices[model_id] = Price(**values, date=str(entry["date"]), source=entry["source"])
    return prices


# --- publish (story 1-14 : AD-18, constat 1-3) --------------------------------------------------

PUBLISH_PATH = CONFIG_DIR / "publish.toml"
_TASK_NAME = re.compile(r"[a-z0-9_]+")


@dataclass(frozen=True)
class PublishConfig:
    r_republish: bool
    r_tasks: tuple[str, ...]


def load_publish(path: Path | None = None) -> PublishConfig:
    """`r_republish` vaut `true` seulement s'il est le booléen `true` ; `r_tasks` est une liste
    de noms de tâche valides, obligatoire."""
    data = tomllib.loads((path or PUBLISH_PATH).read_text("utf-8"))
    tasks = data.get("r_tasks")
    if not isinstance(tasks, list) or not all(
        isinstance(t, str) and _TASK_NAME.fullmatch(t) for t in tasks
    ):
        raise ValueError("publish.toml : r_tasks doit être une liste de noms de tâche")
    return PublishConfig(r_republish=data.get("r_republish") is True, r_tasks=tuple(tasks))


# --- fin du bloc publish -------------------------------------------------------------------------


# --- fichiers de lot (story 4-1 : pré-enregistrement, prédiction scellée) -----------------------

LOTS_DIR = CONFIG_DIR / "lots"
LOT_METHODS = frozenset({"A-program", "A-literal", "B", "decompile"})
_CASE_ID = re.compile(r"[A-Za-z0-9._-]+")


@dataclass(frozen=True)
class LotCase:
    """Une case pré-enregistrée : séances attendues, budget de passes, prévision humaine."""

    id: str
    task: str
    dataset: str
    method: str
    model: str
    attempts: int
    predicted_accuracy: float
    size: int | None = None
    pass_budget: int | None = None
    # Méthode `decompile` (story 4-4) : nom du dossier de la séance source, sans chemin.
    source_run: str | None = None
    # Décompilation à l'aveugle (story 4-7) : sans description de tâche ni du vocabulaire.
    blind: bool = False

    def effective_pass_budget(self, protocol: ProtocolConfig) -> int:
        return protocol.pass_budget if self.pass_budget is None else self.pass_budget


@dataclass(frozen=True)
class LotConfig:
    """`config/lots/lot-N.toml`, commité avant la première séance du lot."""

    id: int
    title: str
    cap_usd: float
    thresholds: dict
    cases: tuple[LotCase, ...]
    sha256: str

    def case(self, case_id: str) -> LotCase | None:
        return next((c for c in self.cases if c.id == case_id), None)


def _lot_int(table: dict, key: str, where: str, minimum: int) -> int:
    value = table.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{where} : {key} doit être un entier ≥ {minimum}")
    return value


def _lot_str(table: dict, key: str, where: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{where} : {key} doit être une chaîne non vide")
    return value


def _lot_case(entry: object, where: str, models: dict | None) -> LotCase:
    if not isinstance(entry, dict):
        raise ValueError(f"{where} : [[case]] doit être une table")
    case_id = entry.get("id")
    if not isinstance(case_id, str) or not _CASE_ID.fullmatch(case_id):
        raise ValueError(f"{where} : case.id doit suivre [A-Za-z0-9._-]+")
    where = f"{where} case {case_id}"
    method = _lot_str(entry, "method", where)
    if method not in LOT_METHODS:
        raise ValueError(f"{where} : method {method!r} hors de {sorted(LOT_METHODS)}")
    model = _lot_str(entry, "model", where)
    if models is not None and model not in models:
        raise ValueError(f"{where} : model {model!r} absent de models.toml")
    prediction = entry.get("predicted_accuracy")
    if (
        not isinstance(prediction, int | float)
        or isinstance(prediction, bool)
        or not 0 <= prediction <= 100
    ):
        raise ValueError(f"{where} : predicted_accuracy doit être un nombre de 0 à 100")
    known = {
        "id",
        "task",
        "dataset",
        "method",
        "model",
        "size",
        "attempts",
        "pass_budget",
        "predicted_accuracy",
        "source_run",
        "blind",
    }
    unknown = sorted(set(entry) - known)
    if unknown:
        raise ValueError(f"{where} : champs inconnus {unknown}")
    source_run = entry.get("source_run")
    if method == "decompile":
        source_run = _lot_str(entry, "source_run", where)
        if not _CASE_ID.fullmatch(source_run) or source_run.strip(".") == "":
            raise ValueError(f"{where} : source_run doit être un nom de dossier, sans chemin")
    elif source_run is not None:
        raise ValueError(f"{where} : source_run réservé à la méthode decompile")
    blind = entry.get("blind", False)
    if not isinstance(blind, bool):
        raise ValueError(f"{where} : blind doit être un booléen")
    if blind and method != "decompile":
        raise ValueError(f"{where} : blind réservé à la méthode decompile")
    return LotCase(
        id=case_id,
        task=_lot_str(entry, "task", where),
        dataset=_lot_str(entry, "dataset", where),
        method=method,
        model=model,
        attempts=_lot_int(entry, "attempts", where, 1),
        predicted_accuracy=float(prediction),
        size=_lot_int(entry, "size", where, 1) if "size" in entry else None,
        pass_budget=_lot_int(entry, "pass_budget", where, 0) if "pass_budget" in entry else None,
        source_run=source_run,
        blind=blind,
    )


def lot_path(lot: int, lots_dir: Path | None = None) -> Path:
    return Path(lots_dir or LOTS_DIR) / f"lot-{lot}.toml"


def load_lot(
    lot: int,
    lots_dir: Path | None = None,
    models: dict | None = None,
    protocol: ProtocolConfig | None = None,
) -> LotConfig | None:
    """`lot-N.toml` validé, ou `None` si le lot n'a pas de fichier (lot 1, jouet).

    `models` : noms admis pour `case.model` (défaut : `models.toml`). `protocol` (défaut :
    `protocol.toml`) borne `case.pass_budget` (≤ son `pass_budget`) et `[lot].cap_usd`
    (≤ `project_cap_usd`). `ValueError` qui nomme le champ fautif si le fichier est invalide.
    """
    path = lot_path(lot, lots_dir)
    if not path.is_file():
        return None
    raw = path.read_bytes()
    where = path.name
    data = tomllib.loads(raw.decode("utf-8"))
    head = data.get("lot")
    if not isinstance(head, dict):
        raise ValueError(f"{where} : table [lot] absente")
    lot_id = _lot_int(head, "id", where, 1)
    if lot_id != lot:
        raise ValueError(f"{where} : [lot].id = {lot_id} ≠ lot {lot}")
    thresholds = data.get("thresholds", {})
    if not isinstance(thresholds, dict):
        raise ValueError(f"{where} : [thresholds] doit être une table")
    entries = data.get("case")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{where} : au moins une [[case]]")
    if models is None:
        models = load_models()
    if protocol is None:
        protocol = load_protocol()
    cases = tuple(_lot_case(entry, where, models) for entry in entries)
    for case in cases:
        if case.pass_budget is not None and case.pass_budget > protocol.pass_budget:
            raise ValueError(
                f"{where} case {case.id} : pass_budget {case.pass_budget} > "
                f"{protocol.pass_budget} (pass_budget de protocol.toml)"
            )
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            raise ValueError(f"{where} : case.id {case.id!r} en double")
        seen.add(case.id)
    cap_usd = _positive_number(head, "cap_usd", where)
    if cap_usd > protocol.project_cap_usd:
        raise ValueError(
            f"{where} : cap_usd {cap_usd} > {protocol.project_cap_usd} "
            "(project_cap_usd de protocol.toml)"
        )
    return LotConfig(
        id=lot_id,
        title=_lot_str(head, "title", where),
        cap_usd=cap_usd,
        thresholds=dict(thresholds),
        cases=cases,
        sha256=hashlib.sha256(raw).hexdigest(),
    )


# --- fin du bloc fichiers de lot -----------------------------------------------------------------
