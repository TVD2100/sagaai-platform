# -*- coding: utf-8 -*-
"""core.orchestrator_payload - the assistant card handed to the transport.

The card is the last stage of prompt assembly: it pairs the finished prompt
with the model, the temperature and the output limit, and it puts native
tool schemas on the wire for the models that accept them. Enablement travels
with catalog data (``native_tools_models``), so a new model joins the native
channel without a code change, and a provider without the declaration stays
on the text protocol.

The catalog reader is passed in rather than imported: the facade patches
``core.orchestrators._get_services`` in tests and during a settings edit, and
an injected callable keeps that patching in force.
"""
from typing import Any, Callable, Dict, Tuple

from core.orchestrator_strong import strong_pair
from core.services import (
    default_reasoning_effort,
    service_supports_reasoning_effort,
)


def resolve_reasoning_effort(cfg: dict, cfg_key: str, svc_def: dict,
                             strong: bool, model_id: str = "") -> str:
    """Return the reasoning effort to send, or '' when the provider has none.

    An explicit config value wins; otherwise the provider's default for the
    model is used, and a provider without the capability gets nothing.
    """
    raw = cfg.get(cfg_key, "")
    if isinstance(raw, str) and raw.strip():
        return raw.strip().lower()
    if service_supports_reasoning_effort(svc_def):
        return default_reasoning_effort(svc_def, strong=strong, model=model_id) or ""
    return ""


def native_tool_specs(orchestrator_slug: str, service: str, model: str,
                      get_services: Callable[[], Dict[str, Any]]) -> list:
    """Return native tool specs when *model* of *service* accepts them.

    Returns an empty list for a provider without the declaration, so the
    ordinary text protocol stays in force. The catalog is read here rather
    than at import time: the settings page edits it during a session.

    Enablement is per model, not per provider: a catalog that lists several
    families (Cloud.ru serves OpenAI, Anthropic and GigaChat side by side)
    declares the accepted prefixes, and only those models receive the
    argument schemas and the tools at all.
    """
    if not service or not model:
        return []
    try:
        from core.api_native_tools import build_native_tool_specs, native_tools_enabled
        from core.orchestrator_tools import build_tool_catalog
        from dev_agent.tool_catalog_data import WORKSPACE_TOOL_ARGS
        catalog = get_services().get(service) or {}
        if not native_tools_enabled(catalog, model):
            return []
        return build_native_tool_specs(build_tool_catalog(orchestrator_slug),
                                       WORKSPACE_TOOL_ARGS)
    except Exception:  # pragma: no cover - the text protocol always remains
        return []


def build_assistant_payload(prompt: str, cfg: dict, orchestrator_slug: str,
                            get_services: Callable[[], Dict[str, Any]]) -> Tuple[dict, dict]:
    """Build the strong assistant dict for *prompt* and copy it as the weak one.

    The weak alias receives an identical copy so that legacy single-model
    consumers keep working unchanged.
    """
    strong_svc, strong_mdl = strong_pair(cfg)
    strong = {
        "text": prompt,
        "service": strong_svc,
        "model": strong_mdl,
        "temperature": float(cfg.get("strong_temperature", 0.2) or 0.2),
    }
    effort = resolve_reasoning_effort(cfg, "strong_reasoning_effort",
                                      get_services().get(strong_svc, {}), True,
                                      strong_mdl)
    if effort:
        strong["reasoning_effort"] = effort
    max_tokens = int(cfg.get("strong_max_tokens", 0) or 0)
    if max_tokens > 0:
        strong["max_tokens"] = max_tokens
    # A model that accepts native tools receives them on the wire, but the
    # card marks the call as a passthrough: the loop keeps parsing the answer
    # as text and never hands the tools to the platform function loop.
    native_tools = native_tool_specs(orchestrator_slug, strong_svc, strong_mdl,
                                     get_services)
    if native_tools:
        strong["tools"] = native_tools
        strong["native_tools_passthrough"] = True
    return strong, dict(strong)

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
