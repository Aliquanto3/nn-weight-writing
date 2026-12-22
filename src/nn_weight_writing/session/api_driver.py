"""Pilote API (`ApiLoopDriver`, AD-10) : boucle d'outils sur un `ModelProvider`.

Chaque réponse devient un `model_call` (usage, deux coûts, échange) transmis au service d'outils,
seul écrivain du journal ; chaque appel d'outil passe par `ToolService.call`. Fins : gel
(`frozen`), réponse sans appel d'outil (`pass_budget`, AD-6), plafond de séance atteint
(`money_budget`), plafond de tours (`turn_limit`), erreur du fournisseur, modèle servi différent
du demandé, refus du modèle, réponse tronquée ou délai de séance (`session_timeout_s`, contrôlé
avant chaque appel) dépassé (`error`).
"""

from __future__ import annotations

import json
import time

from nn_weight_writing.budget.cost import billed_usd, cost_equiv_usd
from nn_weight_writing.config import ModelConfig, Price
from nn_weight_writing.journal.schema import ModelCallEvent
from nn_weight_writing.journal.writer import json_safe
from nn_weight_writing.providers.types import (
    ChatRequest,
    ChatResponse,
    Message,
    ModelProvider,
    TextPart,
    message_to_json,
)
from nn_weight_writing.session.refusals import EndReason
from nn_weight_writing.session.served_model import same_model
from nn_weight_writing.session.service import ToolService
from nn_weight_writing.session.tools import catalogue

DRIVER = "api"


def decode_arguments(text: str) -> object:
    """Arguments d'un appel d'outil : JSON décodé, ou le texte brut s'il n'est pas du JSON.

    Le service refuse alors l'appel (`invalid_arguments`) sans faire tomber la séance.
    """
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError, RecursionError:
        return text


def model_call_event(
    response: ChatResponse,
    model: ModelConfig,
    price: Price,
    duration_s: float,
    exchange: dict,
) -> ModelCallEvent:
    usage = response.usage
    equiv = cost_equiv_usd(usage, price)
    return ModelCallEvent(
        input_tokens=usage.input,
        output_tokens=usage.output,
        cache_read_tokens=usage.cache_read,
        cache_write_tokens=usage.cache_write,
        cost_equiv_usd=equiv,
        billed_usd=billed_usd(model, equiv),
        provider_cost=usage.provider_cost,
        duration_s=round(duration_s, 6),
        exchange=exchange,
    )


CONTEXT_STOP = "model_context_window_exceeded"
TRUNCATED_STOPS = ("length", "max_tokens", CONTEXT_STOP)
# `content_filter` : équivalent du refus chez OpenRouter.
REFUSAL_STOPS = ("refusal", "content_filter")


class ApiLoopDriver:
    name = DRIVER

    def __init__(
        self,
        provider: ModelProvider,
        model: ModelConfig,
        price: Price,
        seed: int | None = None,
    ) -> None:
        self.seed = seed
        self.provider = provider
        self.model = model
        self.price = price

    def run(
        self,
        service: ToolService,
        system: str,
        task_text: str,
        max_session_usd: float,
    ) -> None:
        """Mène la séance jusqu'à sa fin ; `service.end` est toujours appelé."""
        reason, detail = self._loop(service, system, task_text, max_session_usd)
        if not service.ended:
            service.end(reason, detail)

    def _loop(
        self,
        service: ToolService,
        system: str,
        task_text: str,
        max_session_usd: float,
    ) -> tuple[EndReason, str | None]:
        tools = catalogue(
            service.method, service.requires_prediction, service.blind, service.shows_images
        )
        messages: list[Message] = [Message("user", (TextPart(task_text),))]
        sent = 0
        timeout_s = service.config.session_timeout_s
        session_start = time.monotonic()
        for turn in range(1, service.config.turn_limit + 1):
            if time.monotonic() - session_start >= timeout_s:
                return EndReason.ERROR, (
                    f"délai de séance dépassé ({timeout_s:g} s) avant le tour {turn}"
                )
            request = ChatRequest(
                model=self.model.id,
                system=system,
                messages=tuple(messages),
                tools=tools,
                max_tokens=self.model.max_tokens,
                sampling=dict(self.model.sampling),
                effort=self.model.effort,
                seed=self.seed,
            )
            started = time.perf_counter()
            try:
                response = self.provider.complete(request)
            except Exception as exc:  # noqa: BLE001 - toute panne du fournisseur clôt en erreur
                # Pas de nouvelle tentative : l'appel perdu a pu être facturé, sans usage connu.
                return EndReason.ERROR, (
                    f"fournisseur {self.provider.name} : {exc} "
                    "(coût de l'appel perdu inconnu, non compté)"
                )
            exchange = {
                "turn": turn,
                "sent": [message_to_json(m) for m in messages[sent:]],
                "response": message_to_json(response.message),
                "stop_reason": response.stop_reason,
                "served_by": response.served_by,
            }
            service.record_model_call(
                model_call_event(
                    response, self.model, self.price, time.perf_counter() - started, exchange
                )
            )
            messages.append(response.message)
            sent = len(messages)
            if response.model and not same_model(self.model.id, response.model):
                # Comme le pilote Claude Code : coût compté, aucun outil exécuté (donc aucun gel).
                # Avant le refus : celui d'un autre modèle n'est pas celui du modèle demandé.
                return EndReason.ERROR, (
                    f"modèle servi {response.model} différent du modèle demandé {self.model.id}"
                )
            if response.stop_reason in REFUSAL_STOPS:
                # Appels d'outil éventuels non exécutés ; l'agent n'a pas rendu la main : séance
                # perdue, à rejouer (AD-14). Prime sur le plafond de séance, coût déjà compté.
                category = response.stop_category
                suffix = f", catégorie {category}" if category else ""
                return EndReason.ERROR, f"refus du modèle ({response.stop_reason}{suffix})"
            if max_session_usd > 0 and service.totals["billed_usd"] >= max_session_usd:
                return EndReason.MONEY_BUDGET, f"plafond de séance {max_session_usd:.6f} $ atteint"
            if response.stop_reason in TRUNCATED_STOPS:
                # Réponse coupée par `max_tokens` (raisonnement non rendu compris), avec ou sans
                # appel d'outil (arguments possiblement partiels, non exécutés) : ce n'est pas
                # l'agent qui rend la main ; séance perdue par le harnais, à rejouer (AD-14).
                limit = (
                    " : fenêtre de contexte dépassée"
                    if response.stop_reason == CONTEXT_STOP
                    else f" à {self.model.max_tokens} jetons"
                )
                return EndReason.ERROR, f"réponse tronquée ({response.stop_reason}){limit}"
            if not response.message.tool_calls:
                # Réponse vide comprise (ni texte ni outil) : même classement que le pilote
                # Claude Code, une fin sans gel (protocole inchangé en cours de lot, revue 1-10).
                return EndReason.PASS_BUDGET, "l'agent a rendu la main sans geler"
            for call in response.message.tool_calls:
                result, images = service.call_media(call.name, decode_arguments(call.arguments))
                if service.ended:
                    return EndReason.FROZEN, None
                text = json.dumps(json_safe(result), ensure_ascii=False)
                # Images de `show_examples` (4-2) : journalisées sans leurs données.
                content = (TextPart(text), *images)
                messages.append(Message("tool", content, tool_call_id=call.id))
        return EndReason.TURN_LIMIT, f"{service.config.turn_limit} tours"
