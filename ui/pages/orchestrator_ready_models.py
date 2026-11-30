# -*- coding: utf-8 -*-
"""ui.pages.orchestrator_ready_models - guards of the orchestrator model pickers.

The main model and the web-search model of an orchestrator are drawn from the
orchestrator-ready list of each provider (see ``core.services``): a provider
listed there offers only its measured models, a provider without an entry
keeps its whole catalog.

Two situations need a word to the user, and both are decided here so the page
module stays a rendering layer:

- a saved pair names a provider that is gone, a model that left the catalog,
  or a model the ready-models list no longer includes - the reason differs,
  so the advice differs;
- a provider that has an entry offers no model at all - an empty drop-down
  looks like a defect unless the page says why it is empty.
"""
from core.services import has_ready_models_for, is_ready_model, service_label
from ui.pages.orchestrator_shared import late, st_proxy
from ui.pages.orchestrator_text import _model_ids

st = st_proxy()
t = late("t")


def warn_unavailable_pair(lang: str, cfg: dict, svc_key: str, mdl_key: str,
                          service_names: list, services: dict) -> None:
    """Warn when the stored pair names a provider or model the page cannot offer.

    Three cases are told apart because the fix differs: the provider is gone
    (pick another provider), the model left the provider's catalog (pick
    another model), or the model is declared but not in the orchestrator-ready
    list (pick another model here, or add this one on the providers page).
    A pair that is simply empty stays silent: nothing is assigned, which is
    the normal state of a fresh orchestrator.
    """
    saved_svc = cfg.get(svc_key, "")
    saved_mdl = cfg.get(mdl_key, "")
    if saved_svc and saved_svc not in service_names:
        st.warning(t("orch_service_unavailable", lang=lang, service=saved_svc))
        return
    if not saved_svc or saved_svc not in service_names or not saved_mdl:
        return
    shown_svc = service_label(saved_svc, services.get(saved_svc), lang)
    if saved_mdl not in _model_ids(services.get(saved_svc, {})):
        st.warning(t("orch_model_unavailable", lang=lang, model=saved_mdl, service=shown_svc))
    elif has_ready_models_for(saved_svc) and not is_ready_model(saved_svc, saved_mdl):
        st.warning(t("orch_model_not_ready", lang=lang, model=saved_mdl, service=shown_svc))


def warn_when_no_ready_models(lang: str, svc_name: str, model_ids: list) -> None:
    """Explain an empty model drop-down of a provider that has a ready list.

    An empty ``model_ids`` together with an existing entry means the owner
    removed every model of that provider on the providers page. Without the
    note the empty selector reads as a broken catalog.
    """
    if model_ids or not svc_name or not has_ready_models_for(svc_name):
        return
    st.warning(t("orch_no_ready_models", lang=lang, service=service_label(svc_name, None, lang)))


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
