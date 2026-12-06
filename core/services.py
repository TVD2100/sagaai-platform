"""
core.services - service discovery (JSON files in services/ directory).
No streamlit imports; uses functools.lru_cache instead of @st.cache_data.

Default provider definitions live in defaults/services/; the legacy services/
folders remains a fallback for installations created before the defaults/
layout. Discovered services are merged (defaults win on name conflicts).
"""
import json
import os
from functools import lru_cache
from typing import Optional

from core.paths import SERVICES_DIR


def _scan_dir(directory: str, result: dict) -> None:
    """Scan one directory for *.json service definitions and merge them in."""
    if not os.path.isdir(directory):
        return
    for fname in sorted(os.listdir(directory)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(directory, fname)
        try:
            with open(fpath, encoding="utf-8") as f:
                data = json.load(f)
            name = data.get("name", fname.replace(".json", ""))
            result[name] = data
        except Exception:
            pass


def discover_services() -> dict:
    """
    Scan the default and legacy service-definition directories for *.json
    files. Returns {service_name: service_data_dict}.
    """
    result: dict = {}
    # Legacy location first so defaults/ wins on name conflicts.
    _scan_dir(SERVICES_DIR, result)
    try:
        from core import defaults
        _scan_dir(defaults.services_dir(), result)
    except Exception:
        pass
    return result


def get_services() -> dict:
    """Return cached service definitions (TTL-less)."""
    return _cached_services()


@lru_cache(maxsize=1)
def _cached_services() -> dict:
    return discover_services()


def is_hidden_service(service) -> bool:
    """Return True when a service catalog entry declares the hidden flag.

    A hidden provider is quarantined for maintenance, not deleted: its entry
    keeps the transport, the key configuration and the per-model catalogs,
    and already-assigned entities keep reaching it. Only the NEW-selection
    pickers must not offer it (``visible_services``).
    """
    return bool(isinstance(service, dict) and service.get("hidden"))


def visible_services(services=None) -> dict:
    """Return the service registry without the entries marked hidden.

    *services* defaults to the full live registry: the execution paths keep
    reading ``get_services()`` itself, while the picker paths call this
    helper. A ``None`` registry yields an empty one.
    """
    registry = get_services() if services is None else services
    if not isinstance(registry, dict):
        return {}
    return {
        name: svc for name, svc in registry.items()
        if not is_hidden_service(svc)
    }


# ─── Display names ─────────────────────────────────────────────────────────

def service_label(service_name: str, svc=None, lang: str = "") -> str:
    """Return the human-readable name of a service.

    The registry key (the catalog's ``name``) is an identifier, not a title:
    orchestrator configs, environment key names and the ready-model table all
    refer to it, so it is never renamed for display. A catalog may carry a
    ``label`` with the title to show, either as a plain string or as a
    ``{"en": ..., "ru": ..., "zh-CN": ...}`` mapping - the same shape
    ``key_help`` and ``extra_fields[].label`` already use.

    :param service_name: registry key of the service.
    :param svc: catalog entry; when omitted the live registry is consulted.
    :param lang: UI language of the caller.
    :return: the declared label, or the registry key when none is declared,
        so a catalog without a label renders exactly as before.
    """
    if svc is None:
        registry = get_services()
        svc = registry.get(service_name) if isinstance(registry, dict) else None
    if not isinstance(svc, dict):
        return str(service_name or "")
    label = svc.get("label")
    if isinstance(label, dict):
        for key in (lang, "en"):
            value = label.get(key) if key else None
            if isinstance(value, str) and value.strip():
                return value
        return str(service_name or "")
    if isinstance(label, str) and label.strip():
        return label
    return str(service_name or "")


def service_formatter(services=None, lang: str = ""):
    """Return a ``format_func`` that titles service keys for display.

    Service pickers keep registry keys as their option VALUES: that value is
    written into a config and read back by the transport, so renaming it for
    display would break a saved assignment. Only the rendered text comes from
    the catalog ``label``. A key without a label renders as itself, and an
    option that is not a registry key at all (a translated "not assigned"
    entry) passes through unchanged.

    :param services: mapping of registry key to catalog entry; when omitted
        the live registry is consulted for every option.
    :param lang: UI language of the caller.
    :return: a one-argument callable suitable for ``format_func``.
    """
    def _format(name: str) -> str:
        svc = (services or {}).get(name) if services is not None else None
        return service_label(name, svc, lang)

    return _format


# ─── Reasoning-effort helpers ──────────────────────────────────────────────

def get_reasoning_effort_options(svc: dict) -> list:
    """Return the reasoning-effort options declared by a service (if any).

    Options come from the service definition's ``extra_fields`` entry with
    key ``reasoning_effort`` (type ``select``). Returns [] when the service
    does not support reasoning-effort control.
    """
    if not isinstance(svc, dict):
        return []
    for field in svc.get("extra_fields", []) or []:
        if not isinstance(field, dict):
            continue
        if field.get("key") == "reasoning_effort" and field.get("type") == "select":
            opts = field.get("options", []) or []
            return [str(o) for o in opts]
    return []


def _model_entry(svc: dict, model_id: str) -> dict:
    """Return the models[] entry of *svc* matching *model_id* (or {}).

    Handles both dict entries (the normal case) and legacy plain-string
    entries. Empty model ids never match.
    """
    if not isinstance(svc, dict) or not model_id:
        return {}
    for entry in svc.get("models", []) or []:
        if isinstance(entry, dict) and str(entry.get("id", "")) == str(model_id):
            return entry
        if isinstance(entry, str) and entry == str(model_id):
            return {"id": entry}
    return {}


def get_model_reasoning_effort_options(svc: dict, model_id: str) -> list:
    """Return the reasoning-effort options supported by a specific model.

    Reads the model entry's ``reasoning_effort_options`` field (a more
    precise per-model list added to services/*.json). A list declared by the
    model is authoritative even when EMPTY: a catalog marks a model that has
    no effort control with ``[]``, and such a model must not inherit the
    service-wide selector - the provider would receive a field it ignores at
    best and rejects at worst. Only a model entry WITHOUT the field falls
    back to the service-wide ``extra_fields`` selector (older presets and
    services without per-model restrictions). Returns [] when neither source
    is available.
    """
    entry = _model_entry(svc, model_id)
    opts = entry.get("reasoning_effort_options")
    if isinstance(opts, list):
        seen = []
        for opt in opts:
            val = str(opt)
            if val not in seen:
                seen.append(val)
        return seen
    return get_reasoning_effort_options(svc)


def service_supports_reasoning_effort(svc: dict) -> bool:
    """Return True when the service exposes a reasoning-effort selector."""
    return bool(get_reasoning_effort_options(svc))


def default_reasoning_effort(svc: dict, strong: bool = False, model: Optional[str] = None) -> str:
    """Return the default reasoning effort for a service (and model).

    *strong* (orchestrator's main model): ``max`` when the service supports
    it, otherwise ``high``. For all other roles (search models,
    assistants): ``high`` when available, otherwise the first supported
    option. When *model* is given and the model declares its own
    ``reasoning_effort_options``, only values supported by that model are
    considered.

    A catalog that declares ``reasoning_effort_default`` states its own
    default and is obeyed verbatim, the empty string included; that is how a
    provider offering the control stays on its built-in default until the
    owner picks a level. A catalog without the key keeps the historical rule
    (``max`` for the strong role, otherwise ``high``).

    Returns "" when the service does not support reasoning effort or when
    "" is the only allowed option.
    """
    opts = get_reasoning_effort_options(svc)
    if not opts:
        return ""
    model_opts = []
    if model:
        model_opts = _model_entry(svc, model).get("reasoning_effort_options")
    if isinstance(model_opts, list):
        opts = [str(o) for o in model_opts]
    if not opts:
        return ""
    # A catalog may state its own default explicitly, INCLUDING the empty
    # one: a provider that offers the control but behaves best on its own
    # built-in default must not be pushed into "high" just because the
    # option exists. Catalogs that state nothing keep the historical rule.
    declared = svc.get("reasoning_effort_default")
    if isinstance(declared, str):
        return declared if declared in opts else ""
    if strong:
        if "max" in opts:
            return "max"
    if "high" in opts:
        return "high"
    non_empty = [o for o in opts if o != ""]
    if non_empty:
        return non_empty[0]
    return ""


# ─── RAG models helpers ────────────────────────────────────────────────────

def get_embedding_models(svc: dict) -> list:
    """Return embedding/vectorization models declared by a service (if any).

    Each entry: {"id", "name", "dimension", "max_tokens", "label"} - matching
    the ``embedding_models`` block in the service JSON file. Returns [] when
    the service does not declare embedding models.
    """
    if not isinstance(svc, dict):
        return []
    models = svc.get("embedding_models", []) or []
    return [m for m in models if isinstance(m, dict)]


def get_rag_models(svc: dict) -> list:
    """Return models recommended for RAG generation by a service (if any).

    Each entry: {"id", "label"} - matching the ``rag_models`` block in the
    service JSON file. Returns [] when the service does not declare RAG
    models.
    """
    if not isinstance(svc, dict):
        return []
    models = svc.get("rag_models", []) or []
    return [m for m in models if isinstance(m, dict)]


def service_supports_embeddings(svc: dict) -> bool:
    """Return True when the service declares at least one embedding model.

    A RAG base can only be indexed/searched when its provider supports
    vectorization; this flag is what the storage UI uses to enable/disable
    indexing for a selected provider.
    """
    return bool(get_embedding_models(svc))


# ─── Multimodal model catalogs (vision / image generation) ────────────────

def get_vision_models(svc: dict) -> list:
    """Return vision (image recognition) models declared by a service.

    Each entry: {"id", "label"} - matching the ``vision_models`` block in
    the service JSON file. Returns [] when the service does not declare
    vision models (assigning a multimodal model is optional).
    """
    if not isinstance(svc, dict):
        return []
    models = svc.get("vision_models", []) or []
    return [m for m in models if isinstance(m, dict)]


def get_image_models(svc: dict) -> list:
    """Return image-generation models declared by a service (if any).

    Each entry: {"id", "label"} - matching the ``image_models`` block in
    the service JSON file. Returns [] when the service does not declare
    image-generation models.
    """
    if not isinstance(svc, dict):
        return []
    models = svc.get("image_models", []) or []
    return [m for m in models if isinstance(m, dict)]


def svc_supports_fetch(svc: dict) -> bool:
    """Return True when a service declares url-fetch models.

    Page fetching is a per-provider Search/Fetch API; a profile that lists
    no ``fetch_models`` cannot fetch pages, so the orchestrator settings
    page never offers it for that provider.
    """
    return bool(get_fetch_models(svc))


def get_fetch_models(svc: dict) -> list:
    """Return url-fetch models declared by a service (if any).

    Each entry: {"id", "label"} - matching the ``fetch_models`` block in
    the service JSON file. A service without this block does not support
    page fetching; assigning one of its models switches the ``url_fetch``
    tool on for the orchestrator.
    """
    if not isinstance(svc, dict):
        return []
    models = svc.get("fetch_models", []) or []
    return [m for m in models if isinstance(m, dict)]


# ─── Orchestrator-ready models ─────────────────────────────────────────────

#: ConfigKV key holding the models an orchestrator may be assigned.
ORCHESTRATOR_READY_MODELS_KEY = "orchestrator_ready_models"

#: Models measured to run an orchestrator's own tool loop reliably. A model
#: outside this list may answer, but the agent cycle is not guaranteed to
#: finish: it can imitate a call in prose, lose the arguments or repeat a
#: tool call after the result. The list is a starting point the owner edits
#: on the providers page - it is stored in the config, not in this module.
DEFAULT_ORCHESTRATOR_READY_MODELS: dict = {
    "DeepSeek": ["deepseek-flash", "deepseek-v4-pro"],
    "Cloud": [
        "deepseek-ai/DeepSeek-V4.1-Flash",
        "deepseek-ai/DeepSeek-V4-Pro",
        "GigaChat/GigaChat-4-708B-A41",
    ],
    "YandexAI": ["deepseek-v4.1-flash", "deepseek-v4-flash"],
    "gigachat_ai_studio": ["GigaChat-4-708B-A41B"],
}


def _clean_ready_mapping(raw) -> dict:
    """Return a normalised ``{service: [model, ...]}`` mapping.

    A mapping entry that is not a list of non-empty strings is dropped rather
    than repaired: a half-written value must not silently widen the choice.
    """
    result: dict = {}
    if not isinstance(raw, dict):
        return result
    for name, models in raw.items():
        service = str(name or "").strip()
        if not service or not isinstance(models, (list, tuple)):
            continue
        ids: list = []
        for model in models:
            value = str(model or "").strip()
            if value and value not in ids:
                ids.append(value)
        result[service] = ids
    return result


def default_orchestrator_ready_models() -> dict:
    """Return a copy of the bundled list of orchestrator-ready models."""
    return {name: list(models)
            for name, models in DEFAULT_ORCHESTRATOR_READY_MODELS.items()}


def get_orchestrator_ready_models() -> dict:
    """Return the stored ``{service: [model, ...]}`` mapping.

    An absent or unreadable value falls back to the bundled list, so a fresh
    installation starts with the measured models instead of an empty choice.
    A stored mapping is used as written - an empty list for a service means
    the owner removed every model of that provider.
    """
    try:
        from core.config import load_stored_config
        raw = load_stored_config().get(ORCHESTRATOR_READY_MODELS_KEY)
    except Exception:
        return default_orchestrator_ready_models()
    if not isinstance(raw, dict):
        return default_orchestrator_ready_models()
    return _clean_ready_mapping(raw)


def save_orchestrator_ready_models(mapping: dict) -> bool:
    """Persist the mapping without touching the rest of the configuration."""
    try:
        from core.config import load_config, save_config
        config = load_config() or {}
        config[ORCHESTRATOR_READY_MODELS_KEY] = _clean_ready_mapping(mapping)
        return bool(save_config(config))
    except Exception:
        return False


def reset_orchestrator_ready_models() -> bool:
    """Drop the stored mapping so the bundled list applies again."""
    try:
        from core.config import load_config, save_config
        config = load_config() or {}
        if ORCHESTRATOR_READY_MODELS_KEY not in config:
            return True
        config.pop(ORCHESTRATOR_READY_MODELS_KEY, None)
        return bool(save_config(config))
    except Exception:
        return False


def ready_model_ids(service_name: str, mapping=None) -> list:
    """Return the orchestrator-ready model ids of one provider."""
    table = get_orchestrator_ready_models() if mapping is None else _clean_ready_mapping(mapping)
    return list(table.get(str(service_name or ""), []) or [])


def has_ready_models_for(service_name: str, mapping=None) -> bool:
    """Tell whether a provider has an entry in the ready-models table.

    A provider WITHOUT an entry keeps its whole catalog: it was never
    configured, and hiding every model of it would take a working provider
    away from the picker. A provider WITH an entry is taken strictly, even
    when the owner emptied it.
    """
    table = get_orchestrator_ready_models() if mapping is None else _clean_ready_mapping(mapping)
    return str(service_name or "") in table


def is_ready_model(service_name: str, model: str, mapping=None) -> bool:
    """Tell whether *model* of *service_name* may run an orchestrator."""
    ids = ready_model_ids(service_name, mapping)
    return bool(ids) and str(model or "") in ids


def orchestrator_model_ids(svc_name: str, svc: dict, mapping=None) -> list:
    """Return the model ids of *svc* an orchestrator may be assigned.

    The filter applies only to providers present in the ready-models table
    (:func:`has_ready_models_for`), so a provider that was never configured
    keeps offering its whole catalog.
    """
    ids = [str(m.get("id") if isinstance(m, dict) else m)
           for m in (svc or {}).get("models", []) or [] if m]
    if not has_ready_models_for(svc_name, mapping):
        return ids
    allowed = ready_model_ids(svc_name, mapping)
    return [model for model in ids if model in allowed]

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
