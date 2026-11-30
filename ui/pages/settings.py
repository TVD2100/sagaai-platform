"""
ui.pages.settings - API key configuration with per-service forms.
Uses st.session_state.draft_cfg to retain edits across rerenders.
Each service gets its own st.form with test + save buttons side by side.
Now supports extra_fields (select/text) per service definition.

Environment-variable section - a compact fallback block at the bottom of the
page that names SAGAAI_<SVC>_KEY variables and offers a status check.
Keys entered via the form are canonical and are always persisted on save;
environment variables are used only for fields left empty in the form.

Note: DevAgent settings, economy mode and instructions have been moved
into the DevAgent / Orchestrator page (ui.pages.orchestrator).

Saving a provider form shows a success message directly inside that
provider's expanded block, under the Save / Test buttons, so the user sees
exactly which provider was saved.

A folders-first sync section at the bottom reloads assistants, orchestrators
and instructions from the DATA_DIR folders into the DB cache. Use it after
editing entity files directly on disk.

All user-facing strings go through t(key, lang=lang).
"""
import streamlit as st

from core.api_layer import test_connection
from core.config import (
    env_key_fields_for_service,
    env_key_name_for_service,
    has_key,
    is_env_key_set_for_service,
    list_env_keys,
    load_stored_config,
    save_config,
)
from core.i18n import t
from core.services import get_services, service_label
from ui.components.flash import flash_success


def _resolve_label(label, lang, fallback):
    """Return translated label string.
    label can be a plain string or a dict like {"en": "...", "ru": "..."}.
    """
    if isinstance(label, dict):
        return label.get(lang, label.get("en", fallback))
    return label or fallback


def _render_extra_fields(svc, svc_name, draft, lang):
    """Render extra_fields defined in the service JSON.
    Returns a dict of {field_key: widget_value} for the current form.
    """
    extra = svc.get("extra_fields", [])
    if not extra:
        return {}

    st.markdown("---")
    st.caption(t("settings_extra_params", lang=lang))

    values = {}
    for field in extra:
        fkey = field["key"]
        # Reasoning effort is configured per-assistant and per-orchestrator,
        # not as a global service setting - skip it here.
        if fkey == "reasoning_effort":
            continue
        cfg_key = f"{svc_name}_{fkey}"
        default = field.get("default", "")
        label = _resolve_label(field.get("label", fkey), lang, fkey)
        help_text = _resolve_label(field.get("tooltip", {}), lang, None)

        current_val = draft.get(cfg_key, default)

        ftype = field.get("type", "text")
        if ftype == "select":
            options = field.get("options", [])
            # ensure current_val is in options (fallback to first)
            if current_val not in options:
                current_val = options[0] if options else ""
            values[fkey] = st.selectbox(
                label,
                options=options,
                index=options.index(current_val) if current_val in options else 0,
                key=f"cfg_{cfg_key}",
                help=help_text,
            )
        else:  # text
            values[fkey] = st.text_input(
                label,
                value=str(current_val),
                key=f"cfg_{cfg_key}",
                help=help_text,
            )
    st.markdown("---")
    return values


def _render_env_variables_section(lang):
    """Render the fallback environment-variables block.

    Shown at the bottom of the page: it NAMES the variables (no OS-specific
    how-to) and offers a status check. Form-entered keys are canonical;
    environment variables only fill fields left empty in the form.
    """
    st.markdown("---")
    st.header(t("settings_env_header", lang=lang))
    st.markdown(t("settings_env_desc", lang=lang))

    # List the variable names for the registered services.
    services = get_services()
    if services:
        var_names = []
        for svc_name, svc in services.items():
            for field in env_key_fields_for_service(svc_name):
                if svc.get(field):
                    var_names.append(env_key_name_for_service(svc_name, field))
        if var_names:
            st.code("\n".join(var_names), language="bash")

    if "env_keys_checked" not in st.session_state:
        st.session_state["env_keys_checked"] = False

    if st.button(t("settings_env_check_btn", lang=lang), key="check_env_keys"):
        st.session_state["env_keys_checked"] = True

    if st.session_state["env_keys_checked"]:
        info = list_env_keys()
        if not info:
            st.info(t("settings_env_no_services", lang=lang))
            return

        st.markdown("---")
        st.subheader(t("settings_env_status", lang=lang))
        for svc_name, data in info.items():
            status_parts = []
            for ev in data["env_keys"]:
                icon = "\u2705" if ev["set"] else "\u274c"
                status_parts.append(f"{icon} `{ev['var']}`")
            st.markdown(f"**{service_label(svc_name, None, lang)}**: {' \u00b7 '.join(status_parts)}")
            if data["env_set"] and not data["db_value_masked"]:
                st.info(
                    t("settings_env_in_use", lang=lang,
                      service=service_label(svc_name, None, lang))
                )
        st.caption(t("settings_env_footer", lang=lang))


def _render_models_table(svc: dict, lang: str) -> None:
    """Render a compact table of available models with context window and max_tokens."""
    models = svc.get("models", [])
    if not models:
        return

    # Build rows: model ID, context_window, max_tokens
    rows = []
    for m in models:
        if isinstance(m, dict):
            mid = m.get("id", "?")
            ctx = m.get("context_window")
            mt = m.get("max_tokens")
        else:
            mid = str(m)
            ctx = None
            mt = None

        ctx_str = f"{ctx:,}" if ctx else "-"
        mt_str = f"{mt:,}" if mt else "-"
        rows.append((mid, ctx_str, mt_str))

    if not rows:
        return

    # Compact single-line captions per model
    label_cw = t("settings_table_ctx", lang=lang)
    label_mt = t("settings_table_max_tok", lang=lang)
    header = f"| Model | {label_cw} | {label_mt} |"
    sep    = "|---|---|---|"
    lines = [header, sep]
    for mid, ctx_str, mt_str in rows:
        lines.append(f"| `{mid}` | {ctx_str} | {mt_str} |")
    st.markdown("\n".join(lines))


def _provider_model_ids(svc: dict) -> list:
    """Return the declared model ids of one provider, in catalog order."""
    ids: list = []
    for entry in svc.get("models", []) or []:
        model = entry.get("id") if isinstance(entry, dict) else entry
        value = str(model or "").strip()
        if value and value not in ids:
            ids.append(value)
    return ids


def _render_ready_models(svc_name: str, svc: dict, lang) -> list:
    """Render the orchestrator-ready model selector of one provider.

    These are the models the orchestrator page offers for this provider: the
    owner keeps only the ids that were measured to run an agent loop. The
    returned list is what the enclosing form persists on save.
    """
    from core.services import get_orchestrator_ready_models, ready_model_ids

    options = _provider_model_ids(svc)
    if not options:
        return []
    mapping = get_orchestrator_ready_models()
    current = [model for model in ready_model_ids(svc_name, mapping) if model in options]
    st.markdown("---")
    selected = st.multiselect(
        t("settings_ready_models_label", lang=lang),
        options=options,
        default=current,
        key=f"ready_models_{svc_name}",
        help=t("settings_ready_models_help", lang=lang),
    )
    st.caption(t("settings_ready_models_caption", lang=lang))
    return list(selected)


def _save_ready_models(svc_name: str, selected: list) -> None:
    """Persist the ready-models choice of one provider.

    A provider that never had an entry and got nothing selected keeps its
    whole catalog: without a record the filter does not apply to it. A
    provider that already had one is written as chosen, so removing every
    model really does take the provider out of the orchestrator picker.
    """
    from core.services import (
        get_orchestrator_ready_models,
        has_ready_models_for,
        save_orchestrator_ready_models,
    )

    mapping = get_orchestrator_ready_models()
    if not selected and not has_ready_models_for(svc_name, mapping):
        return
    mapping[svc_name] = list(selected)
    save_orchestrator_ready_models(mapping)


def _reset_ready_models(svc_name: str) -> None:
    """Restore the bundled list of one provider (or drop its entry)."""
    from core.services import (
        default_orchestrator_ready_models,
        get_orchestrator_ready_models,
        reset_orchestrator_ready_models,
        save_orchestrator_ready_models,
    )

    mapping = get_orchestrator_ready_models()
    defaults = default_orchestrator_ready_models()
    if svc_name in defaults:
        mapping[svc_name] = list(defaults[svc_name])
    else:
        mapping.pop(svc_name, None)
        if not mapping:
            reset_orchestrator_ready_models()
            return
    save_orchestrator_ready_models(mapping)


def _render_api_keys(lang):
    """Render the API keys configuration."""
    # Use a session-state draft so edits survive intermediate rerenders
    if "draft_cfg" not in st.session_state:
        st.session_state.draft_cfg = load_stored_config()
    draft = st.session_state.draft_cfg

    services = get_services()
    if not services:
        st.info(t("settings_no_services", lang=lang))
        return

    # --- Provider forms (keys entered here are canonical) ------------------

    for svc_name, svc in services.items():
        key1_label = svc.get("key_label", "API Key")
        key2_label = svc.get("key2_label", "")
        key1_field = svc.get("config_key", "")
        key2_field = svc.get("config_key2", "")
        key1_help = _resolve_label(svc.get("key_help"), lang, None)
        key2_help = _resolve_label(svc.get("key2_help"), lang, None)

        # Check if keys are set via environment variables (fallback only; the
        # form stays editable and wins when a value is entered).
        key1_from_env = bool(key1_field) and is_env_key_set_for_service(svc_name, "config_key")
        key2_from_env = bool(key2_field) and is_env_key_set_for_service(svc_name, "config_key2")
        key1_env_name = env_key_name_for_service(svc_name, "config_key") if key1_field else ""
        key2_env_name = env_key_name_for_service(svc_name, "config_key2") if key2_field else ""

        with st.expander(f"\U0001f527 {service_label(svc_name, svc, lang)}", expanded=not has_key(svc)):
            # Per-service form to isolate widget state
            with st.form(key=f"settings_form_{svc_name}", clear_on_submit=False):
                # --- Key 1 -------------------------------------------------------
                val1 = st.text_input(
                    key1_label,
                    value=draft.get(key1_field, ""),
                    type="password",
                    key=f"cfg_{key1_field}",
                    help=key1_help,
                )
                if key1_from_env and not draft.get(key1_field):
                    st.caption(
                        t("settings_key_env_fallback", lang=lang,
                          var=key1_env_name)
                    )

                # --- Key 2 (optional) --------------------------------------------
                if key2_field and key2_label:
                    val2 = st.text_input(
                        key2_label,
                        value=draft.get(key2_field, ""),
                        key=f"cfg_{key2_field}",
                        help=key2_help,
                    )
                    if key2_from_env and not draft.get(key2_field):
                        st.caption(
                            t("settings_key_env_fallback", lang=lang,
                              var=key2_env_name)
                        )

                # --- Models table (context window + max_tokens) ------------------
                _render_models_table(svc, lang)

                # Render extra_fields (e.g., deepseek thinking/reasoning)
                extra_vals = _render_extra_fields(svc, svc_name, draft, lang)

                # Which models of this provider the orchestrator page offers.
                ready_models = _render_ready_models(svc_name, svc, lang)

                # Two buttons side by side: Test Connection | Save
                col_test, col_save = st.columns([2, 2])

                with col_test:
                    test_clicked = st.form_submit_button(
                        t("btn_test_conn", lang=lang),
                        use_container_width=True,
                    )
                with col_save:
                    save_clicked = st.form_submit_button(
                        t("btn_save_settings", lang=lang),
                        type="primary",
                        use_container_width=True,
                        key=f"settings_save_{svc_name}",
                    )

                if save_clicked:
                    # Persist the current form values into draft. The form is
                    # canonical: entered values are ALWAYS saved (they override
                    # environment variables).
                    draft[key1_field] = val1
                    if key2_field and key2_label:
                        draft[key2_field] = val2
                    # Save extra_fields (they are never set via env vars)
                    for fkey, fval in extra_vals.items():
                        draft[f"{svc_name}_{fkey}"] = fval
                    if save_config(dict(draft)):
                        st.session_state.draft_cfg = dict(draft)
                        _save_ready_models(svc_name, ready_models)
                        # Show confirmation directly under this provider's buttons.
                        st.success(t("settings_saved", lang=lang))

                if test_clicked:
                    # Build a config dict from the form values (may not be saved yet)
                    test_cfg = dict(draft)
                    test_cfg[key1_field] = val1
                    if key2_field and key2_label:
                        test_cfg[key2_field] = val2
                    # Include extra_fields in test config
                    for fkey, fval in extra_vals.items():
                        test_cfg[f"{svc_name}_{fkey}"] = fval
                    with st.spinner(t("testing_conn", lang=lang)):
                        ok, msg = test_connection(svc_name, test_cfg)
                    if ok:
                        st.success(t("settings_tested_ok", lang=lang, msg=msg))
                    else:
                        st.error(t("settings_tested_fail", lang=lang, msg=msg))

            # Reset lives OUTSIDE the form: it writes the bundled list at once,
            # so it must not be sent together with the unsaved key fields.
            if _provider_model_ids(svc) and st.button(
                    t("settings_ready_models_reset", lang=lang),
                    key=f"ready_models_reset_{svc_name}"):
                _reset_ready_models(svc_name)
                st.session_state.pop(f"ready_models_{svc_name}", None)
                st.success(t("settings_ready_models_reset_ok", lang=lang))
                st.rerun()

    # --- Environment variables (fallback) - bottom of the page ---------------
    _render_env_variables_section(lang)


def _render_personal_memory(lang):
    """Render the owner-profile editor (the always-injected part of memory).

    This file is read by every employee's prompt assembly, so it is the one
    place where a rule stated once applies everywhere. Only the four
    canonical sections are rendered into the prompt; text without headings is
    still stored and shown here, which is why the editor is a plain text area.
    """
    from core import personal_memory as pm

    st.markdown("---")
    st.header(t("settings_memory_title", lang=lang))
    st.markdown(t("settings_memory_desc", lang=lang))

    try:
        data = pm.read_memory(pm.SCOPE_USER)
    except Exception as exc:
        st.error(t("settings_memory_save_error", lang=lang, error=str(exc)))
        return

    st.caption(t("orch_memory_size", lang=lang, bytes=data.get("bytes", 0),
                 max=data.get("max_bytes", 0), revision=data.get("revision", 0)))
    if not data.get("exists"):
        st.caption(t("orch_memory_empty", lang=lang))

    text = st.text_area(
        t("settings_memory_title", lang=lang),
        value=str(data.get("body") or ""),
        height=280,
        key="settings_memory_text",
        label_visibility="collapsed",
    )
    if st.button(t("settings_memory_save_btn", lang=lang),
                 key="settings_memory_save", type="primary"):
        try:
            pm.write_memory(pm.SCOPE_USER, text, updated_by="ui")
        except Exception as exc:
            st.error(t("settings_memory_save_error", lang=lang, error=str(exc)))
        else:
            flash_success(t("settings_memory_saved", lang=lang))
            st.rerun()


def _render_folder_sync(lang):
    """Render the folders-to-DB sync section (folders-first model).

    Reloads assistants, orchestrators and instructions from the DATA_DIR
    folders into the DB cache. Useful after editing entity files directly
    on disk (e.g. with DevAgent or an external editor).
    """
    from core.entity_sync import ensure_entity_folders_sync

    st.markdown("---")
    st.subheader(t("sync_folders_btn", lang=lang))
    st.caption(t("sync_folders_desc", lang=lang))
    if st.button(t("sync_folders_btn", lang=lang), key="sync_folders_button"):
        try:
            result = ensure_entity_folders_sync()
            assistants = result.get("assistants", {})
            orchestrators = result.get("orchestrators", {})
            summary_parts = []
            if assistants:
                summary_parts.append(f"assistants: {len(assistants)}")
            if orchestrators:
                summary_parts.append(f"orchestrators: {len(orchestrators)}")
            st.success(
                t("sync_folders_done", lang=lang,
                  summary=", ".join(summary_parts) if summary_parts else "ok")
            )
        except Exception as exc:
            st.error(t("sync_folders_error", lang=lang, error=str(exc)))


def page_settings():
    """Settings page - API keys configuration + folders-first sync.

    DevAgent/Orchestrator settings (models, prompt, economy, instructions,
    export/import) have been moved into the orchestrator page itself
    (ui.pages.orchestrator). The folders sync section reloads entity
    content from DATA_DIR folders into the DB.
    """
    lang = st.session_state.get("ui_lang")
    st.title(f"\u2699\ufe0f {t('nav_settings', lang=lang)}")
    _render_api_keys(lang)
    _render_personal_memory(lang)
    _render_folder_sync(lang)
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
