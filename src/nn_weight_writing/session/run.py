"""Une séance complète (`nnww session`, Structural Seed) : réservation au registre, paquet,
prompt système, service d'outils, pilote, puis clôture au registre, même en erreur (AD-11).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from nn_weight_writing.budget import ledger
from nn_weight_writing.config import LotConfig, ModelConfig, Price, ProtocolConfig
from nn_weight_writing.journal.reader import find_last, freeze_counts
from nn_weight_writing.providers.types import ModelProvider
from nn_weight_writing.session import prompt
from nn_weight_writing.session.api_driver import ApiLoopDriver
from nn_weight_writing.session.claude_code import ClaudeCodeDriver
from nn_weight_writing.session.decompile import load_source
from nn_weight_writing.session.refusals import EndReason
from nn_weight_writing.session.service import (
    BUNDLE_DIR,
    JOURNAL_FILE,
    OpenInfo,
    ToolService,
    make_session_id,
)
from nn_weight_writing.session.tools import Method, check_size_target
from nn_weight_writing.tasks.io import materialize_bundle
from nn_weight_writing.tasks.registry import TaskSpec

RUNS_DIR = Path(__file__).resolve().parents[3] / "runs"


@dataclass(frozen=True)
class SessionOutcome:
    session_id: str
    run_dir: Path
    reason: str
    detail: str | None
    billed_usd: float
    cost_equiv_usd: float


# Délai par appel du pilote OpenRouter : un appel de 131072 jetons de sortie dure jusqu'à ~30 min.
OPENROUTER_TIMEOUT_S = 3600.0
# Délai par appel du pilote Anthropic (défaut de l'adaptateur).
ANTHROPIC_TIMEOUT_S = 600.0
PROVIDER_TIMEOUT_S = {"openrouter": OPENROUTER_TIMEOUT_S, "anthropic": ANTHROPIC_TIMEOUT_S}


def make_provider(model: ModelConfig) -> ModelProvider:
    """Adaptateur du pilote API selon `models.toml` ; `fake` ne s'obtient qu'en test."""
    if model.provider == "openrouter":
        from nn_weight_writing.providers.openrouter import OpenRouterProvider

        return OpenRouterProvider(
            provider_order=model.provider_order, timeout_s=OPENROUTER_TIMEOUT_S
        )
    if model.provider == "anthropic":
        from nn_weight_writing.providers.anthropic import AnthropicProvider

        return AnthropicProvider(timeout_s=ANTHROPIC_TIMEOUT_S)
    raise ValueError(f"aucun adaptateur réel pour le fournisseur {model.provider}")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class CaseAlreadyFrozen(ValueError):
    """Lot à fichier : la tentative de cette case a déjà une séance gelée (story 4-1)."""


def frozen_case_session(lot_dir: Path, case_id: str, attempt: int) -> str | None:
    """Séance gelée de `lot_dir` pour cette case et cette tentative, ou `None`.

    Une séance en erreur, même après un `freeze`, ne compte pas : elle peut être rejouée,
    comme au lot 1. Lecture tolérante : un journal tronqué par une panne ne bloque pas la
    recherche.
    """
    for journal in sorted(Path(lot_dir).glob(f"*/{JOURNAL_FILE}")):
        opened = frozen = False
        end = None
        with journal.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if record.get("type") == "open":
                    if record.get("case_id") != case_id or record.get("attempt") != attempt:
                        break
                    opened = True
                elif record.get("type") == "freeze":
                    frozen = True
                elif record.get("type") == "end":
                    end = record
        if opened and frozen and freeze_counts(end):
            return journal.parent.name
    return None


def run_session(
    *,
    task: TaskSpec,
    dataset: str,
    examples: Path,
    method: str,
    model: ModelConfig,
    price: Price,
    protocol: ProtocolConfig,
    attempt: int,
    seed: int,
    lot: int,
    runs_dir: Path | None = None,
    ledger_path: Path | None = None,
    provider: ModelProvider | None = None,
    claude_executable: Sequence[str] = ("claude",),
    claude_config_dir: Path | None = None,
    claude_cwd_root: Path | None = None,
    now: datetime | None = None,
    size_target: int | None = None,
    lot_config: LotConfig | None = None,
    case_id: str | None = None,
    source_run: Path | None = None,
) -> SessionOutcome:
    """Mène une séance ; `ledger.BudgetRefused` si les plafonds refusent l'ouverture.

    `lot_config` (lot à fichier, story 4-1) : `case_id` obligatoire ; budget de passes de la
    case, prédiction exigée au gel, plafond `cap_usd` du fichier.
    """
    check_size_target(method, size_target)
    # Méthode `decompile` (story 4-4) : réseau source vérifié avant toute réservation au registre ;
    # `SourceRunRefused` (ValueError) si absent, non gelé, d'empreintes divergentes ou étranger.
    if (source_run is None) == (str(method) == Method.DECOMPILE):
        raise ValueError("--source-run obligatoire pour decompile, interdit sinon")
    source = None
    if source_run is not None:
        source = load_source(source_run, task.name, task.codec.encoder_id)
    case = None
    if lot_config is not None:
        if lot_config.id != lot:
            raise ValueError(f"fichier du lot {lot_config.id} pour le lot {lot}")
        case = lot_config.case(case_id) if case_id else None
        if case is None:
            raise ValueError(f"case inconnue du lot {lot} : {case_id!r}")
        given = None if source is None else source.run
        if given != case.source_run:
            raise ValueError(
                f"source {given!r} ≠ {case.source_run!r} attendue par la case {case.id}"
            )
    elif case_id is not None:
        raise ValueError(f"lot {lot} sans fichier : pas de case")
    blind = case is not None and case.blind
    lot_runs_dir = Path(runs_dir or RUNS_DIR) / str(lot)
    if case is not None and (done := frozen_case_session(lot_runs_dir, case.id, attempt)):
        raise CaseAlreadyFrozen(
            f"case {case.id}, tentative {attempt} : déjà gelée par la séance {done}"
        )
    pass_budget = protocol.pass_budget if case is None else case.effective_pass_budget(protocol)
    session_id = make_session_id(
        task.name, method, model.name, attempt, now or datetime.now(UTC), size_target
    )
    run_dir = lot_runs_dir / session_id
    max_session = protocol.max_session_usd if model.billed else 0.0
    lot_cap = None if lot_config is None else lot_config.cap_usd
    ledger.reserve(session_id, lot, max_session, protocol, ledger_path, lot_cap_usd=lot_cap)
    service: ToolService | None = None
    detail: str | None = None
    try:
        allow_empty = dataset in task.empty_datasets
        bundle = materialize_bundle(
            examples,
            run_dir / BUNDLE_DIR,
            task=task.name,
            description=task.description,
            encoder=task.codec.encoder_id,
            vocabulary=list(task.vocabulary),
            allow_empty=allow_empty,
        )
        system = prompt.system_prompt(
            method, pass_budget, size_target, prediction=lot_config is not None, blind=blind
        )
        system_path = run_dir / prompt.SYSTEM_PROMPT_FILE
        system_path.write_bytes(system.encode("utf-8"))
        provider_name = provider.name if provider is not None else model.provider
        api = model.driver != "claude_code"
        if not api:
            call_timeout = None
        elif provider is not None:
            call_timeout = getattr(provider, "timeout_s", None)
        else:
            call_timeout = PROVIDER_TIMEOUT_S.get(model.provider)
        info = OpenInfo(
            task=task.name,
            dataset=dataset,
            dataset_sha256=_sha256_file(examples),
            method=method,
            model=model.id,
            driver=model.driver,
            provider=provider_name,
            attempt=attempt,
            seed=seed,
            system_prompt_sha256=prompt.sha256_text(system),
            sampling=dict(model.sampling),
            effort=model.effort,
            size_target=size_target,
            max_tokens=model.max_tokens if api else None,
            call_timeout_s=call_timeout,
            lot_file_sha256=None if lot_config is None else lot_config.sha256,
            case_id=None if case is None else case.id,
            pass_budget=None if case is None else pass_budget,
            source_run=None if source is None else source.record,
            blind=blind,
        )
        service = ToolService(
            run_dir, task.codec, info, protocol, source=source, allow_empty=allow_empty
        )
        # Aveugle (story 4-7) : labels = classes du décodeur du réseau, pas le vocabulaire.
        labels = tuple(task.codec.class_ids) if blind else ()
        task_text = prompt.task_message(
            bundle, blind=blind, labels=labels, images=service.shows_images
        )
        if model.driver == "claude_code":
            ClaudeCodeDriver(
                model,
                price,
                executable=claude_executable,
                config_dir=claude_config_dir,
                cwd_root=claude_cwd_root,
            ).run(service, system_path, task_text)
        else:
            ApiLoopDriver(provider or make_provider(model), model, price, seed=seed).run(
                service, system, task_text, max_session
            )
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"
        if service is not None and not service.ended:
            # Production déjà gelée : la séance reste `frozen`, la cause est consignée.
            service.end(EndReason.FROZEN if service.frozen else EndReason.ERROR, detail)
        raise
    finally:
        totals = service.totals if service is not None else {}
        billed = float(totals.get("billed_usd", 0.0))
        equiv = float(totals.get("cost_equiv_usd", 0.0))
        ledger.close(session_id, lot, billed, equiv, ledger_path)
    end = find_last(run_dir / JOURNAL_FILE, "end") or {}
    return SessionOutcome(
        session_id, run_dir, end.get("reason", ""), end.get("detail"), billed, equiv
    )
