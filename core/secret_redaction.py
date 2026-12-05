# -*- coding: utf-8 -*-
"""Remove credential values from text before it leaves the process.

A child process can read what it was given and print it. Two places then
carry that text further than the child:

* a tool result travels into the conversation, into the stored history and to
  the model provider;
* the complete output is written to a log file on disk, where it outlives the
  dialog and is readable by anything that can read the runtime directory.

Both paths go through the same function, so a value that is hidden in one is
hidden in the other. The rules cover three shapes:

* a field assignment whose NAME ends with a credential word, which is how the
  platform's own settings are named;
* a known credential shape (a provider prefix followed by a long random
  body);
* the key formats that carry their own recognisable header - a Fernet key, a
  Yandex Cloud / Google OAuth token, a GitHub token, a PEM private key block.

The marker keeps the finding (which field leaked) without the value: a
redacted log still explains what the child did.
"""
from __future__ import annotations

import re

#: ``NAME=value`` / ``name: value`` where the name ends with a credential word.
_SECRET_ENV_RE = re.compile(
    r"(?im)(\b[A-Za-z_][A-Za-z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIALS?))"
    r"[ \t]*[:=][ \t]*(\S{4,})"
)

#: The same field shape in prose (``api key: abc``), where the name may be two
#: words. Kept separate so the environment rule stays anchored on one token.
_SECRET_FIELD_RE = re.compile(
    r"(?i)((?:api[_-]?key|access[_-]?key|auth[_-]?token|token|secret|password|passwd)"
    r"\s*[:=]\s*)([^\s'\",;]{8,})"
)

#: A provider key: a known prefix followed by a long opaque body.
_SECRET_SHAPE_RE = re.compile(
    r"\b(?:sk|pk|ghp|gho|ghs|ghu|github_pat|xoxb|xoxp|AKIA|tvly|AQVN|ya29)"
    r"[._-]?[A-Za-z0-9_\-./]{16,}"
)

#: A Fernet key: 32 bytes, urlsafe-base64, so exactly 44 characters ending in
#: ``=``. It decays into a very recognisable shape without a prefix, which is
#: why it needs its own rule rather than the generic one.
_FERNET_RE = re.compile(r"(?<![A-Za-z0-9_=-])[A-Za-z0-9_-]{43}=(?!=)")

#: A PEM private key block, including the body lines that follow the header.
_PEM_RE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
)


def redact_secrets(text: str) -> str:
    """Return *text* with credential values replaced by ``[REDACTED]``.

    The function is idempotent: a marker contains no secret, so a second pass
    changes nothing. It never raises on odd input - a redaction failure must
    not turn a successful run into a broken tool result.
    """
    if not text:
        return text
    redacted = str(text)
    # The PEM block goes first: its body would otherwise be shredded line by
    # line by the shape rules, leaving a header with no marker at all.
    redacted = _PEM_RE.sub("-----BEGIN PRIVATE KEY-----[REDACTED]-----END PRIVATE KEY-----", redacted)
    redacted = _FERNET_RE.sub("[REDACTED]", redacted)
    redacted = _SECRET_ENV_RE.sub(lambda m: m.group(1) + "=[REDACTED]", redacted)
    redacted = _SECRET_FIELD_RE.sub(lambda m: m.group(1) + "[REDACTED]", redacted)
    return _SECRET_SHAPE_RE.sub("[REDACTED]", redacted)


def redact_bytes(raw: bytes, encoding: str = "utf-8") -> bytes:
    """Return *raw* with credential values replaced, for a log written as bytes.

    The child's output is decoded with ``errors="replace"``: a log must never
    fail to be written because one byte of output was not valid text.
    """
    if not raw:
        return raw
    return redact_secrets(bytes(raw).decode(encoding, errors="replace")).encode(encoding, errors="replace")

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
