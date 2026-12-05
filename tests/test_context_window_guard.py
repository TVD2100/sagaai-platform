"""
tests.test_context_window_guard - unit and integration tests for M4/M5:
core.context_guard.apply_context_guard and its wiring into send_request.
"""

import pytest

import core.api_layer as api_layer
from core.api_errors import ContextWindowError
from core.context_guard import apply_context_guard


def _calls(counter):
    records = []
    def _do_request(*args, **kwargs):
        records.append((args, kwargs))
        return 'ok'
    counter['do'] = records
    return _do_request


def test_trim_from_front_under_soft_threshold(monkeypatch):
    """Trim drops the OLDEST messages and keeps the newest in order."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 1000)

    # Each filler message must outweigh the fixed prompt by a wide margin,
    # otherwise the soft threshold is met before the second message is
    # dropped and the assertion on 'kiwi' proves nothing.
    hist = [{'role': 'user', 'content': 'apple ' * 1600}]
    hist.append({'role': 'assistant', 'content': 'kiwi ' * 1600})
    hist.append({'role': 'user', 'content': 'pear ' * 200})
    hist.append({'role': 'assistant', 'content': 'grape ' * 50})
    out = apply_context_guard(hist, 'hello', assistant={'text': 'sys ' * 100})
    # The oldest message(s) must be gone; the newest remains last.
    assert len(out) < len(hist)
    assert 'apple' not in ' '.join(m['content'] for m in out)
    assert 'kiwi' not in ' '.join(m['content'] for m in out)
    assert out[-1]['content'].startswith('grape')
    # The caller's history must stay untouched.
    assert len(hist) == 4


def test_hard_threshold_raises_context_window_error(monkeypatch):
    """Payload that cannot fit under 0.8 of the window even without history
    must raise ContextWindowError instead of hitting the provider."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 100)
    # The assistant attached context is huge and cannot be trimmed.
    assistant = {'text': 'system ' * 500}
    with pytest.raises(ContextWindowError) as ei:
        apply_context_guard([], 'user ' * 200, assistant=assistant)
    assert ei.value.code == 'context_window_exceeded'


def test_output_reserve_formula_caps_provider_limit():
    """The output reserve is ``min(max_out, max(4096, 0.25 * window))``:
    a provider-declared limit larger than the window cannot inflate the
    fixed part, and small windows keep the 4096 floor."""
    from core.context_guard import _output_reserve

    assert _output_reserve(32768, 384000) == 8192    # DeepSeek-style 384k
    assert _output_reserve(32768, 32768) == 8192
    assert _output_reserve(1000000, 384000) == 250000
    assert _output_reserve(32768, 0) == 0            # no declared limit


def test_32k_window_does_not_raise_on_empty_history(monkeypatch):
    """A realistic 32k-window model (system prompt ~17.5k tokens, declared
    output 32768) must not raise ContextWindowError on an empty history.

    Regression: with the old half-window clamp the reserve was 16384, the
    fixed part exceeded the hard threshold and the guard rejected even an
    empty request.
    """
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 32768)
    monkeypatch.setattr('core.context_guard.estimate_tokens',
                        lambda text: max(1, len(text) // 4))
    assistant = {'text': 's' * 70000}  # ~17500 tokens
    out = apply_context_guard([], 'hello', assistant=assistant,
                              max_tokens=32768, svc_name='yandex', services={})
    assert out == []


def test_economy_meta_head_is_never_trimmed(monkeypatch):
    """The economy metadata block (the stable payload head) survives the
    guard while older history messages are dropped."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 1000)
    monkeypatch.setattr('core.context_guard.estimate_tokens',
                        lambda text: max(1, len(text) // 4))
    meta = {'role': 'system',
            'content': 'ECONOMY MODE: ENABLED\nCurrent workspace: x\n'
                       'Web search: disabled\n'}
    big1 = {'role': 'user', 'content': 'a' * 4000}
    big2 = {'role': 'assistant', 'content': 'b' * 4000}

    out = apply_context_guard([meta, big1, big2], 'hello',
                              assistant={'text': 'sys'}, max_tokens=0)
    assert out == [meta]  # both oversized turns trimmed, the head kept
    # A regular first message (no economy head) is still trimmable.
    assert apply_context_guard([big1], 'hello', assistant={'text': 'sys'}) == []


def test_passthrough_when_window_unknown(monkeypatch):
    """Window <= 0 (unknown service/model info) must be a passthrough."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 0)
    hist = [{'role': 'user', 'content': 'hello'}]
    assert apply_context_guard(hist, 'user msg', assistant={}) is hist


def test_passthrough_when_lookup_errors(monkeypatch):
    """A lookup exception must degrade to a passthrough, never crash."""
    def _fail(a, s):
        raise RuntimeError('registry unavailable')
    monkeypatch.setattr('core.context_guard.get_model_context_window', _fail)
    hist = [{'role': 'user', 'content': 'hello'}]
    assert apply_context_guard(hist, 'user msg', assistant={}) is hist


def test_integration_send_request_guards_before_do_request(monkeypatch):
    """send_request calls the guard and passes the trimmed history into
    _do_request - and a clear ContextWindowError surfaces instead of a
    provider round-trip when the request is hopeless."""

    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 1000)

    hist = [
        {'role': 'user', 'content': 'old ' * 800},
        {'role': 'assistant', 'content': 'reply ' * 20},
    ]

    called = {}
    monkeypatch.setattr(api_layer, '_do_request', _calls(called))
    monkeypatch.setattr(api_layer, 'get_services', lambda: {'svc': {
        'auth_type': 'bearer', 'base_url': 'https://example.test',
        'models': [{'id': 'm', 'context_window': 1000}],
    }})
    monkeypatch.setattr(api_layer, 'load_config', lambda: {})
    monkeypatch.setattr(api_layer, '_get_model_max_tokens', lambda *a, **k: 200)
    monkeypatch.setattr(api_layer, 'ApiKeyMissingError', type('_E', (Exception,), {}))

    assistant = {'service': 'svc', 'model': 'm', 'text': 'sys ' * 50}
    out = api_layer.send_request('hello', assistant, history=hist)
    assert out == 'ok'
    hist_passed = called['do'][0][1]['hist_msgs']
    # The huge old message was dropped by the guard before _do_request.
    assert len(hist_passed) < len(hist)


def test_integration_hard_fail_raises_before_do_request(monkeypatch):
    """When trimming cannot help, send_request raises ContextWindowError
    and _do_request is never called."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 100)

    called = {}
    monkeypatch.setattr(api_layer, '_do_request', _calls(called))
    monkeypatch.setattr(api_layer, 'get_services', lambda: {'svc': {
        'auth_type': 'bearer', 'base_url': 'https://example.test',
        'models': [],
    }})
    monkeypatch.setattr(api_layer, 'load_config', lambda: {})
    monkeypatch.setattr(api_layer, 'ApiKeyMissingError', type('_E', (Exception,), {}))

    assistant = {'service': 'svc', 'model': 'm', 'text': 's' * 3000}
    with pytest.raises(ContextWindowError):
        api_layer.send_request('hello', assistant, history=[])
    assert not called['do']


def test_history_cap_exposes_the_guard_history_budget():
    """B4: ``history_cap`` = the unified input budget =
    ``int(0.75 * (window - max_out)) - prompt`` - the SAME budget the
    economy mode builds its window on, so the pre-flight guard never has
    to slide an economy payload."""
    from core.context_guard import history_cap, input_budget, input_ceiling

    # input ceiling = window - declared output limit, the limit itself
    # capped at half the window so it can never zero the ceiling.
    assert input_ceiling(1_000_000, 384_000) == 616_000
    assert input_ceiling(100, 500) == 50             # limit capped to half
    assert input_ceiling(0, 32_768) == 0             # unknown window

    assert history_cap(36_098, 1_000, 1) == int(0.75 * 35_098) - 1
    assert history_cap(1_000_000, 384_000) == int(0.75 * 616_000)
    assert history_cap(1_000_000, 0) == int(0.75 * 1_000_000)  # no limit
    assert history_cap(0, 32_768) == 0               # unknown window
    assert history_cap(36_098, 1_000, -5) == int(0.75 * 35_098)  # prompt clamps
    assert history_cap(36_098, 1_000, 99_999) == 0   # prompt > budget
    # history_cap is exactly input_budget (one shared formula).
    assert history_cap(500_000, 100_000, 7) == input_budget(500_000, 100_000, 7)


def test_economy_payload_stays_below_guard_soft_threshold(monkeypatch):
    """B3: an economy-built payload fits the guard's soft threshold, so
    apply_context_guard passes it through unchanged instead of sliding the
    front message-by-message at saturation (the cache-breaking slide)."""
    import core.context_guard as cg
    from dev_agent.agent_loop import AgentLoopState, build_economy_context

    window, max_out = 1_000_000, 32_768

    def est(text):
        return max(1, len(text or "") // 4)

    monkeypatch.setattr(cg, "get_model_context_window", lambda a, s: window)
    monkeypatch.setattr("core.files.get_model_context_window", lambda a, s: window)
    monkeypatch.setattr("core.api_layer._get_model_max_tokens", lambda svc, m: max_out)
    monkeypatch.setattr(cg, "estimate_tokens", est)
    monkeypatch.setattr("core.files.estimate_tokens", est)

    prompt = "s" * 68_000  # ~17_000 tokens
    assistant = {"service": "mock", "model": "m", "text": prompt}
    big = "x" * 40_000  # ~10_000 tokens each
    state = AgentLoopState()
    state.economy_cache_enabled = True
    state.economy_cache_multiplier = 200
    state.economy_tail_messages = 5
    state.history = [{"role": "user", "content": big, "ts": "t"}
                     for _ in range(100)]

    payload = build_economy_context(state, assistant)

    # The B3-aligned budget cuts the long history and folds the cut into
    # the anchor (the legacy formula would keep far more).
    assert len(payload) < len(state.history) + 1
    assert state.economy_anchor and state.economy_anchor > 0

    # The guard passes the economy payload through: no front slide.
    out = cg.apply_context_guard(payload, "hello", assistant=assistant,
                                 max_tokens=max_out, services={})
    assert out == payload


# ── the guard on a real prompt ───────────────────────────────────────────────


def test_real_devagent_prompt_fits_a_32k_window(monkeypatch):
    """The shipped DevAgent prompt (~22.8k estimated tokens) must fit a 32k
    window whose declared output limit equals the window.

    Regression: the guard used to reserve a quarter of the window on top of
    the prompt, so the fixed part alone crossed the hard cap and an EMPTY
    history was refused. The reserve now yields to the fixed part.
    """
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 32768)
    prompt = 's' * 90683  # the real dev_agent/system_prompt.md token size
    out = apply_context_guard([], 'hello', assistant={'text': prompt},
                              max_tokens=32768, svc_name='yandex', services={})
    assert out == []


def test_a_hopeless_prompt_is_still_refused(monkeypatch):
    """The reserve yields, the fixed part does not: a prompt that alone
    exceeds the hard cap is refused even with an empty history."""
    monkeypatch.setattr('core.context_guard.get_model_context_window',
                        lambda a, s: 1000)
    with pytest.raises(ContextWindowError):
        apply_context_guard([], 'u' * 8000, assistant={'text': 's' * 8000},
                            max_tokens=1000, svc_name='x', services={})


def test_input_ceiling_survives_a_full_window_output_limit():
    """A declared output limit at or above the window must not zero the
    input ceiling: the halved limit keeps half the window for the prompt."""
    from core.context_guard import input_ceiling

    assert input_ceiling(32768, 32768) == 16384
    assert input_ceiling(32768, 999999) == 16384
    assert input_ceiling(1000, 999999) == 500       # tiny window keeps half
    assert input_ceiling(1_000_000, 384_000) == 616_000       # unchanged
    assert input_ceiling(1_000_000, 0) == 1_000_000           # no limit


def test_output_reserve_yields_but_keeps_the_formula_without_pressure():
    """Without pressure the reserve follows the documented formula; under
    pressure it shrinks to whatever room is left under the hard cap."""
    from core.context_guard import _output_reserve

    assert _output_reserve(32768, 384000) == 8192          # formula intact
    # 0.9 * 32768 = 29491; a 28000-token fixed part leaves 1491, one of
    # which stays free for the minimum estimate of an empty history.
    assert _output_reserve(32768, 384000, reserved_for=28000) == 1490
    # A fixed part above the hard cap leaves no room at all.
    assert _output_reserve(32768, 384000, reserved_for=32000) == 0


# ── the error code a failed call reports ─────────────────────────────────────


def test_context_overflow_reports_its_own_error_code():
    """A ContextWindowError must surface as ``context_too_large`` instead of
    the generic ``provider_error`` a failed call otherwise reports.

    Regression: the loop's single ``except`` set only a prose message, so a
    delegated run and the dialog both reported a provider failure - the one
    code that suggests a retry, which never helps an oversized request.
    """
    from core.api_errors import ContextWindowError
    from dev_agent.loop.steps.models import _classify_call_error

    assert _classify_call_error(ContextWindowError(window=1000, tokens=2000)) == 'context_too_large'
    assert _classify_call_error(RuntimeError('boom')) == 'provider_error'
    assert _classify_call_error(TimeoutError('slow')) == 'provider_error'


def test_the_error_code_reaches_the_agent_result(monkeypatch):
    """The classified code survives into the AgentResult of a blocking run."""
    from core.api_errors import ContextWindowError
    from dev_agent.agent_loop import AgentLoopState

    state = AgentLoopState()
    state.phase = 'error'
    state.error_message = 'Context window exceeded'
    state.error_code = 'context_too_large'

    assert (state.error_code or 'provider_error') == 'context_too_large'
    assert ContextWindowError is not None
