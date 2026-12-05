# -*- coding: utf-8 -*-
"""Which form of the tool catalog an orchestrator's prompt receives.

The transport and the prompt must agree on the channel: a provider that
accepts a ``tools`` array already receives every description in
``tools[].description``, so repeating the same text in the system prompt
doubles the largest block of the prompt for no information. A provider on the
text protocol has no schema, and there the prompt IS the only description the
model gets.

Both decisions therefore read ONE declaration - ``native_tools_models`` on the
provider entry - and this module is the single place that reads it.
"""
from __future__ import annotations

# Resolved on the facade when called, never bound at import time: the prompt
# module patches these names on itself in tests, and the services table is
# reloaded when the user edits a provider.
from core.orchestrator_shared import late

_get_services = late("_get_services")
get_orchestrator = late("get_orchestrator")


def native_channel_active(orchestrator_slug: str, get_orch=None,
                         get_services=None) -> bool:
    """True when this orchestrator's model receives native tool schemas.

    Reads the same declaration the transport reads (``native_tools_models``
    on the provider catalog), so the prompt and the wire cannot disagree: a
    model without the declaration keeps the text protocol and needs the full
    descriptions in the prompt.

    *get_orch* and *get_services* let the caller supply its own resolved
    lookups. The prompt module passes its facade globals, so a patch installed
    on that module keeps reaching the decision.
    """
    lookup_orch = get_orch or get_orchestrator
    lookup_services = get_services or _get_services
    try:
        from core.api_native_tools import native_tools_enabled
        from core.orchestrator_strong import strong_pair
        orch = lookup_orch(orchestrator_slug)
        if not orch:
            # An unknown employee has no model of its own; the resolver would
            # answer with the platform default, which is not evidence about
            # THIS prompt. Keep the full block - the safe direction.
            return False
        cfg = orch.get("config", {}) or {}
        service, model = strong_pair(cfg)
        if not service or not model:
            return False
        return bool(native_tools_enabled(lookup_services().get(service) or {}, model))
    except Exception:
        return False


def extend_prompt_with_tools(prompt: str, orchestrator_slug: str, *, get_orch,
                             get_services, get_disabled, channel_active) -> str:
    """Append the '## Available tools' block to an orchestrator prompt.

    Lists every tool the orchestrator may call (system tools, enabled
    connection tools and custom functions), excluding the tools disabled via
    the ``disabled_tools`` config key. Returns the original prompt when the
    catalog is empty or unreadable (best effort).

    On the native tool channel the descriptions already travel in
    ``tools[].description``, so the prompt carries names and one-line purposes
    instead of the full text: the catalog is the largest block of the prompt,
    and sending it twice buys nothing. A provider on the text protocol keeps
    the full block - there the prompt IS the only description the model gets.

    Every lookup is a parameter rather than a module global: the caller owns
    the facade names, so a patch installed on the caller keeps reaching this
    function.
    """
    from core.orchestrator_tools import (
        render_available_tool_names_block,
        render_available_tools_block,
    )
    try:
        renderer = (render_available_tool_names_block
                    if channel_active(orchestrator_slug)
                    else render_available_tools_block)
        block = renderer(orchestrator_slug,
                         disabled=set(get_disabled(orchestrator_slug)))
        if not block:
            return prompt
        if prompt.strip():
            return f"{prompt}\n\n{block}"
        return block
    except Exception:
        return prompt


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
