"""Credential values must not reach the log file or the tool result.

The child process can read what it was given and print it. Two places carry
that text further than the child: the tool result (the conversation, the
stored history, the provider) and the complete log on disk (which outlives
the dialog). Both are checked here through the real execution path, not by
calling the redaction helper alone.
"""
import pytest

from core.secret_redaction import redact_bytes, redact_secrets

#: A structurally valid Fernet key: 32 bytes, urlsafe-base64, 44 characters.
FERNET_KEY = "kZ1nQx7pLdV3bR9tYwJcSgHmEaUfNiOvXqZ2lPkT0s4="

#: The other shapes the audit named.
TOKENS = {
    "yandex_cloud": "AQVNabcdefghijklmnopqrstuvwxyz0123456789",
    "google_oauth": "ya29.a0AfH6SMBexampleexampleexample",
    "github": "ghp_abcdefghijklmnopqrstuvwxyz0123456789",
    "openai": "sk-abcdefghijklmnopqrstuvwxyz0123456789",
}

PRIVATE_KEY = (
    "-----BEGIN RSA PRIVATE KEY-----\n"
    "MIIEowIBAAKCAQEA1234567890abcdefghijklmnopqrstuvwxyz\n"
    "-----END RSA PRIVATE KEY-----"
)


# ─── the redaction helper ───────────────────────────────────────────────────


@pytest.mark.parametrize("secret", list(TOKENS.values()) + [FERNET_KEY])
def test_a_credential_shape_is_replaced(secret):
    """Each named format is recognised on its own, with no field around it."""
    redacted = redact_secrets(f"value is {secret} here")

    assert secret not in redacted
    assert "[REDACTED]" in redacted


def test_a_private_key_block_is_replaced_whole():
    """A PEM block must not survive line by line as unrecognisable fragments."""
    redacted = redact_secrets(PRIVATE_KEY)

    assert "MIIEowIBAAKCAQEA" not in redacted
    assert "BEGIN RSA PRIVATE KEY" not in redacted
    assert "[REDACTED]" in redacted


def test_redaction_is_idempotent():
    """Running it twice must not reveal or mangle anything further."""
    once = redact_secrets(f"SAGAAI_ENCRYPTION_KEY={FERNET_KEY}")

    assert redact_secrets(once) == once


def test_ordinary_output_is_untouched():
    """A redactor that eats ordinary text makes every log useless."""
    text = "processed 42 rows in 1.2s; reading /var/www/app/config.yaml"

    assert redact_secrets(text) == text


def test_bytes_redaction_handles_invalid_utf8():
    """A log must still be written when one byte of output is not text."""
    raw = b"ok\xff\xfe" + TOKENS["github"].encode()

    redacted = redact_bytes(raw)

    assert TOKENS["github"].encode() not in redacted
    assert b"[REDACTED]" in redacted


# ─── the real execution path ────────────────────────────────────────────────


def _run(executor, code):
    return executor.run_code(code=code)


def test_the_log_file_carries_no_secret():
    """The decisive property for the on-disk copy.

    The child prints every shape the audit named; the log is then read back
    from disk and must contain none of them. Without this the log would be a
    permanent copy of exactly what the redaction was added to protect.
    """
    from dev_agent.tool_executor import ToolExecutor

    executor = ToolExecutor()
    executor._safety_enabled = False
    prints = "\n".join([
        f"print('SAGAAI_ENCRYPTION_KEY={FERNET_KEY}')",
        *[f"print('{name} {value}')" for name, value in TOKENS.items()],
        "print('''" + PRIVATE_KEY + "''')",
    ])

    result = _run(executor, prints)
    assert result["ok"] is True, result
    log_path = result.get("log_path")
    assert log_path, "the run must have written a log"

    with open(log_path, encoding="utf-8", errors="replace") as handle:
        logged = handle.read()

    for secret in list(TOKENS.values()) + [FERNET_KEY]:
        assert secret not in logged, f"{secret} leaked into {log_path}"
    assert "MIIEowIBAAKCAQEA" not in logged
    # The log still explains what happened: it is redacted, not emptied.
    assert "SAGA" in logged or "[REDACTED]" in logged


def test_the_tool_result_carries_no_secret():
    """The same values must not reach the model context either."""
    from dev_agent.tool_executor import ToolExecutor

    executor = ToolExecutor()
    executor._safety_enabled = False
    code = f"print('SAGAAI_ENCRYPTION_KEY={FERNET_KEY}')\nprint('{TOKENS['github']}')\n"

    result = _run(executor, code)

    assert result["ok"] is True
    assert FERNET_KEY not in result.get("stdout", "")
    assert TOKENS["github"] not in result.get("stdout", "")
    assert "[REDACTED]" in result.get("stdout", "")


def test_a_normal_run_is_still_reported_in_full():
    """Redaction must not cost the model the output it needs."""
    from dev_agent.tool_executor import ToolExecutor

    executor = ToolExecutor()
    executor._safety_enabled = False

    result = _run(executor, "print('row 1: 42 items')\nprint('row 2: 43 items')\n")

    assert result["ok"] is True
    assert "row 1: 42 items" in result["stdout"]
    assert "row 2: 43 items" in result["stdout"]
