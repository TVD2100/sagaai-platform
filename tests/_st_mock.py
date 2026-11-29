"""
A lightweight Streamlit mock so we can execute ui/app.py and page render
functions headlessly (Streamlit itself is not installed in this environment).

It records widget calls, supports a controllable session_state, and lets a test
simulate a button click by pre-seeding which button keys/labels should return
True on the next render pass. A StopRerun exception models st.rerun().
"""
from __future__ import annotations

import sys
import types
from contextlib import contextmanager


class StopRerun(Exception):
    """Raised by mock st.rerun() / st.stop() to unwind the current render."""


class WidgetLockedError(Exception):
    """Modelled after streamlit.errors.StreamlitWidgetAlreadyInstantiatedError."""


class _SessionState(dict):
    """Session state that can refuse writes to an already-created widget key.

    Real Streamlit binds a widget to its ``key`` at creation time and rejects
    any later assignment to that key within the same script run. A plain dict
    accepts the write silently, so the bug reaches the user instead of a
    test: this mock reproduces the rejection when ``mock.lock_widgets`` is on.
    """

    def __init__(self, mock=None):
        super().__init__()
        self._mock = mock

    # allow attribute access like real st.session_state
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e

    def __setattr__(self, k, v):
        if k.startswith("_"):
            super().__setattr__(k, v)
            return
        self[k] = v

    def _guard(self, key) -> None:
        """Raise when *key* is a widget key already created in this run."""
        mock = self._mock
        if mock is not None and mock.lock_widgets and key in mock._locked_keys:
            raise WidgetLockedError(
                f"st.session_state['{key}'] cannot be modified after the "
                "widget with that key is instantiated. Assign it before "
                "creating the widget, or update it from an on_change or "
                "on_click callback. If this is a read-only session state "
                "key, store the value under a different key."
            )

    def __setitem__(self, key, value):
        self._guard(key)
        super().__setitem__(key, value)

    def widget_write(self, key, value) -> None:
        """Store a widget's own state, bypassing the post-instantiation guard.

        The guard protects a SCRIPT from writing into a widget key after the
        widget was created; a widget writing its own value at creation time is
        the normal Streamlit behaviour, not that mistake.
        """
        dict.__setitem__(self, key, value)

    def pop(self, key, *args):
        self._guard(key)
        return super().pop(key, *args)


class StreamlitMock(types.ModuleType):
    #: Widget kinds that bind their ``key`` when they are created.
    _WIDGET_NAMES = frozenset({
        "button", "form_submit_button", "selectbox", "text_input",
        "text_area", "number_input", "date_input", "slider",
        "file_uploader", "chat_input", "checkbox", "multiselect", "radio",
        "tabs",
    })

    def __init__(self):
        super().__init__("streamlit")
        # ``lock_widgets`` is off by default so existing tests keep their
        # "seed state, then render" flow; the guard tests switch it on to
        # catch writes into an instantiated widget key.
        self.lock_widgets = False
        self._locked_keys = set()       # widget keys bound in this script run
        self._widget_signatures = {}    # key -> parameters of its last render
        self.session_state = _SessionState(self)
        self.calls = []                 # list of (fn_name, args, kwargs)
        self._buttons_true = set()      # keys/labels that should return True once
        self._selectbox_returns = {}    # key -> value to return
        self._text_returns = {}         # key -> value
        self._date_returns = {}         # key -> date value
        self._number_returns = {}       # key -> number value to return
        self._chat_returns = {}         # key -> st.chat_input return value
        self.rerun_count = 0
        self.errors = []                # st.error messages
        self.warnings = []              # st.warning messages
        self.query_params = {}          # dict-like st.query_params
        self.bottom = _NullCtx(self, "bottom")  # st.bottom is a container, not callable

    # ---- helpers for tests ------------------------------------------------
    def _rec(self, name, args, kwargs):
        self.calls.append((name, args, kwargs))
        # Every widget creation goes through here, so binding the key in one
        # place keeps the whole mock honest: a widget created inside a
        # container (``sidebar.text_input``) is locked exactly like a direct
        # one, and no widget method can forget to call ``_bind``.
        self._bind(str(name).rsplit(".", 1)[-1], kwargs)

    def _bind(self, name, kwargs) -> None:
        """Register a widget key as instantiated (when locking is on)."""
        if not self.lock_widgets:
            return
        if name not in self._WIDGET_NAMES:
            return
        key = kwargs.get("key")
        if key:
            self._locked_keys.add(key)

    def _identity_changed(self, name, key, kwargs, args) -> bool:
        """Return True when *key* was rendered with different parameters.

        Real Streamlit derives a widget identity from its type, its key and
        its parameters: when that identity changes the widget is a NEW one
        and the value stored for the old one is discarded. A mock that kept
        the value across such a change would hide exactly the bug where a
        caller passes an argument (``default``, ``index``, ...) on some
        render passes only - the widget then silently resets itself in the
        real app while every test stays green.
        """
        signature = (name,
                     tuple(sorted((k, repr(v)) for k, v in kwargs.items() if k != "key")),
                     repr(args))
        previous = self._widget_signatures.get(key)
        self._widget_signatures[key] = signature
        return previous is not None and previous != signature

    def click(self, *keys_or_labels):
        self._buttons_true = set(keys_or_labels)

    def reset_clicks(self):
        self._buttons_true = set()

    # ---- generic catch-all widget factory ---------------------------------
    def __getattr__(self, name):
        # Only called for attributes not set in __init__.
        def _stub(*args, **kwargs):
            self._rec(name, args, kwargs)
            return _NullCtx(self, name)
        return _stub

    # ---- explicitly modelled widgets --------------------------------------
    def button(self, label="", *args, **kwargs):
        self._rec("button", (label,), kwargs)
        key = kwargs.get("key")
        return (key in self._buttons_true) or (label in self._buttons_true)

    def form_submit_button(self, label="", *args, **kwargs):
        self._rec("form_submit_button", (label,), kwargs)
        key = kwargs.get("key")
        return (key in self._buttons_true) or (label in self._buttons_true)

    def selectbox(self, label="", options=None, *args, **kwargs):
        if options is not None:
            kwargs = dict(kwargs, options=options)
        self._rec("selectbox", (label,), kwargs)
        key = kwargs.get("key")
        if key in self._selectbox_returns:
            return self._selectbox_returns[key]
        idx = kwargs.get("index", 0) or 0
        opts = list(options or [])
        return opts[idx] if opts and idx < len(opts) else (opts[0] if opts else None)

    def text_input(self, label="", value="", *args, **kwargs):
        recorded = dict(kwargs)
        recorded.setdefault("value", value)
        self._rec("text_input", (label,), recorded)
        key = kwargs.get("key")
        return self._text_returns.get(key, kwargs.get("value", value))

    def text_area(self, label="", value="", *args, **kwargs):
        recorded = dict(kwargs)
        recorded.setdefault("value", value)
        self._rec("text_area", (label,), recorded)
        key = kwargs.get("key")
        return self._text_returns.get(key, kwargs.get("value", value))

    def number_input(self, label="", *args, **kwargs):
        self._rec("number_input", (label,), kwargs)
        key = kwargs.get("key")
        return self._number_returns.get(key, kwargs.get("value", kwargs.get("min_value", 0)))

    def date_input(self, label="", value=None, *args, **kwargs):
        self._rec("date_input", (label,), kwargs)
        key = kwargs.get("key")
        return self._date_returns.get(key, kwargs.get("value", value))

    def slider(self, label="", *args, **kwargs):
        self._rec("slider", (label,), kwargs)
        return kwargs.get("value", kwargs.get("min_value", 0))

    def file_uploader(self, label="", *args, **kwargs):
        self._rec("file_uploader", (label,), kwargs)
        return None

    def chat_input(self, placeholder="", *args, **kwargs):
        # ``accept_file`` (Streamlit >= 1.45) makes the widget return an
        # object exposing ``.text`` and ``.files``; tests seed that value via
        # ``_chat_returns`` (keyed by the widget key, ``None`` when absent).
        self._rec("chat_input", (placeholder,), kwargs)
        return self._chat_returns.get(kwargs.get("key"))

    def checkbox(self, label="", *args, **kwargs):
        key = kwargs.get("key")
        value = kwargs.get("value", False)
        if key is not None:
            if key not in self.session_state:
                self.session_state[key] = value
            value = self.session_state[key]
        # Record the EFFECTIVE value (like real Streamlit after the widget
        # reads its stateful slot) so tests can assert kwargs["value"].
        rec_kwargs = dict(kwargs)
        rec_kwargs["value"] = value
        self._rec("checkbox", (label,), rec_kwargs)
        return value

    def multiselect(self, label="", options=None, *args, **kwargs):
        if options is not None:
            kwargs = dict(kwargs, options=options)
        self._rec("multiselect", (label,), kwargs)
        # A widget with a key is stateful: after the user picks values the
        # mock must return them, not the declared default again. Tests seed
        # the key in session_state to model that.
        key = kwargs.get("key")
        if key is not None and key in self.session_state:
            return list(self.session_state[key] or [])
        opts = list(options or [])
        default = kwargs.get("default") or []
        return list(default) if default else (opts[:1] if opts else [])

    def radio(self, label="", options=None, *args, **kwargs):
        if options is not None:
            kwargs = dict(kwargs, options=options)
        self._rec("radio", (label,), kwargs)
        opts = list(options or [])
        key = kwargs.get("key")
        if key is not None and key in self.session_state:
            return self.session_state[key]
        idx = kwargs.get("index", 0) or 0
        return opts[idx] if opts and idx < len(opts) else (opts[0] if opts else None)

    def error(self, msg="", *a, **k):
        self._rec("error", (msg,), k)
        self.errors.append(msg)

    def warning(self, msg="", *a, **k):
        self._rec("warning", (msg,), k)
        self.warnings.append(msg)

    def rerun(self, *a, **k):
        self.rerun_count += 1
        raise StopRerun()

    def stop(self, *a, **k):
        raise StopRerun()

    # context-manager widgets
    def sidebar(self):  # property-like; real st.sidebar is an object, handled in install_streamlit_mock
        return _NullCtx(self, "sidebar")

    def columns(self, spec, *a, **k):
        n = spec if isinstance(spec, int) else len(spec)
        self._rec("columns", (spec,), k)
        return [_NullCtx(self, f"columns[{i}]") for i in range(n)]

    def tabs(self, labels, *a, **k):
        """Render tabs and reproduce whether they hold state at all.

        Real Streamlit creates a STATEFUL tab widget only when
        ``on_change`` is not ``"ignore"`` (or ``bind`` is given): the active
        label then lives in ``st.session_state[key]`` and ``default`` is
        honoured. A plain ``key=`` without ``on_change`` is only a CSS
        identity - the widget stores nothing and every rerun falls back to
        the first tab. Emulating both cases is what lets a test catch a
        pinned section that never opens.
        """
        self._rec("tabs", (labels,), k)
        labels = list(labels or [])
        key = k.get("key")
        stateful = k.get("on_change", "ignore") != "ignore" or "bind" in k
        if stateful and key is not None and self._identity_changed("tabs", key, k, labels):
            # A parameter set that changed means a different widget: the
            # active tab stored for the previous one is gone. Dropped with
            # ``dict.pop`` because this is the widget's own state, not a
            # script write into an instantiated key.
            dict.pop(self.session_state, key, None)
        default = k.get("default")
        default_label = default if default in labels else (labels[0] if labels else None)
        active = default_label
        if stateful and key is not None:
            stored = self.session_state.get(key)
            active = stored if stored in labels else default_label
            self.session_state.widget_write(key, active)
        self._active_tab = active
        self._bind("tabs", k)
        return [_NullCtx(self, f"tabs[{i}]") for i in range(len(labels))]

    def expander(self, *a, **k):
        self._rec("expander", a, k)
        return _NullCtx(self, "expander")

    def container(self, *a, **k):
        self._rec("container", a, k)
        return _NullCtx(self, "container")

    def form(self, *a, **k):
        self._rec("form", a, k)
        return _NullCtx(self, "form")

    def spinner(self, *a, **k):
        self._rec("spinner", a, k)
        return _NullCtx(self, "spinner")

    def chat_message(self, *a, **k):
        self._rec("chat_message", a, k)
        return _NullCtx(self, "chat_message")

    def empty(self, *a, **k):
        self._rec("empty", a, k)
        return _NullCtx(self, "empty")


class _NullCtx:
    """Acts as a no-op context manager AND a no-op callable/attr holder.

    Attribute access returns a callable bound to the dotted child path
    (e.g. ``sidebar.title``); calling it logs that path into the owning
    mock's ``calls`` list and returns another ``_NullCtx`` for deeper chains.
    """
    def __init__(self, mock=None, path=""):
        self._mock = mock
        self._path = path

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __call__(self, *a, **k):
        if self._mock is not None and self._path:
            self._mock._rec(self._path, a, k)
        return _NullCtx(self._mock, self._path)

    def __getattr__(self, name):
        child_path = f"{self._path}.{name}" if self._path else name

        def _stub(*a, **k):
            if self._mock is not None:
                self._mock._rec(child_path, a, k)
            if name in ("columns", "tabs"):
                spec = a[0] if a else (k.get("spec") or k.get("labels"))
                if name == "columns":
                    n = spec if isinstance(spec, int) else len(spec or [])
                else:
                    n = len(spec or [])
                return [_NullCtx(self._mock, f"{child_path}[{i}]") for i in range(n)]
            return _NullCtx(self._mock, child_path)

        return _stub


@contextmanager
def install_streamlit_mock():
    """Install the mock into sys.modules for the duration of the context.

    Saves the original ``streamlit`` module FIRST, so the mock (which replaces
    it) never shadows the real package after the context exits.  Custom
    components are not stubbed: the render helpers use ``st.html``, which is a
    regular mock attribute, so a test that still reaches for
    ``streamlit.components`` fails loudly instead of silently passing.
    """
    saved = sys.modules.get("streamlit")

    mock = StreamlitMock()
    mock.sidebar = _NullCtx(mock, "sidebar")   # st.sidebar must behave like a context manager

    sys.modules["streamlit"] = mock
    try:
        yield mock
    finally:
        if saved is not None:
            sys.modules["streamlit"] = saved
        else:
            sys.modules.pop("streamlit", None)
