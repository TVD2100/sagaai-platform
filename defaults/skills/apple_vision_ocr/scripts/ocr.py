"""ocr.py - recognise text in images on this Mac with the Vision framework.

Compiles the bundled Swift helper (``ocr.swift``, next to this file) once into
a per-user cache and runs it for every request. Nothing leaves the machine:
there is no key, no network call and no model prompt - the output is the text
found in the image, in reading order.

Usage::

    python ocr.py <image> [<image> ...] [--languages ru-RU,en-US]
                   [--fast] [--json] [--cache-dir DIR] [--print-paths]

With ``--json`` the result is one JSON object on stdout:
``{"ok": true, "text": ..., "lines": [...], "images": N, "binary": PATH}``;
a failure prints ``{"ok": false, "error": ...}`` and exits 1.

Requirements: macOS with the Vision framework and the Swift compiler
(``swiftc``, part of the Xcode command line tools).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HELPER_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr.swift")
BUILD_TIMEOUT = 180
RUN_TIMEOUT = 120
SWIFTC_HINT = "Install the Xcode command line tools: xcode-select --install"


def cache_root(explicit: str = "") -> str:
    """Return the folder that holds compiled helpers.

    ``SAGAAI_CACHE_DIR`` wins, then an explicit ``--cache-dir``, then the
    platform cache folder of the current user. The folder is created on
    demand; nothing here is user data, so deleting it only costs a rebuild.
    """
    for candidate in (os.environ.get("SAGAAI_CACHE_DIR", ""), explicit):
        if candidate:
            return os.path.join(candidate, "apple_vision_ocr")
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        base = os.path.join(home, "Library", "Caches")
    else:
        base = os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache")
    return os.path.join(base, "sagaai", "apple_vision_ocr")


def source_digest(path: str = HELPER_SOURCE) -> str:
    """Return a short digest that identifies one version of the helper source."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()[:16]


def is_available() -> tuple:
    """Report whether this machine can run the helper at all.

    :return: ``(ok, reason)`` - the reason names the missing piece and the
        command that installs it.
    """
    if sys.platform != "darwin":
        return False, ("On-device text recognition uses the macOS Vision "
                       "framework and runs on macOS only (this machine reports "
                       "%s)." % sys.platform)
    if shutil.which("swiftc") is None:
        return False, ("The Swift compiler is required and 'swiftc' is not on "
                       "PATH. " + SWIFTC_HINT)
    if not os.path.isfile(HELPER_SOURCE):
        return False, "The bundled helper source is missing: %s" % HELPER_SOURCE
    return True, "ready"


def ensure_binary(cache_dir: str = "") -> str:
    """Compile the helper once and return the path of the executable.

    The binary name carries the source digest, so a new helper version never
    reuses a stale build, and an interrupted build never leaves a half-written
    binary at the final path (it is staged and renamed).

    :raises RuntimeError: when the machine cannot build the helper; the
        message says why and what to install.
    """
    ok, reason = is_available()
    if not ok:
        raise RuntimeError(reason)
    root = cache_root(cache_dir)
    binary = os.path.join(root, "ocr-%s" % source_digest())
    if os.path.isfile(binary) and os.access(binary, os.X_OK):
        return binary
    os.makedirs(root, exist_ok=True)
    staging = binary + ".build"
    try:
        result = subprocess.run(
            ["swiftc", "-O", "-o", staging, HELPER_SOURCE],
            capture_output=True, text=True, timeout=BUILD_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise RuntimeError("The Swift helper did not compile within %d s." % BUILD_TIMEOUT)
    if result.returncode != 0:
        raise RuntimeError("The Swift helper failed to compile: %s"
                           % (result.stderr or result.stdout or "no output").strip())
    os.replace(staging, binary)
    return binary


def recognise(images: list, languages: str = "", fast: bool = False,
              cache_dir: str = "") -> dict:
    """Recognise text in the given image files.

    :param images: paths of the images to read; every path must exist.
    :param languages: comma-separated Vision language codes (``ru-RU,en-US``);
        empty means the framework picks its own.
    :param fast: trade accuracy for speed (``--fast`` in the helper).
    :param cache_dir: optional override of the compiled-helper folder.
    :return: ``{ok, text, lines, images, binary, duration_ms}``.
    """
    paths = [str(item) for item in images or []]
    missing = [p for p in paths if not os.path.isfile(p)]
    if not paths:
        return {"ok": False, "error": "No image was given."}
    if missing:
        return {"ok": False, "error": "No such file: %s" % ", ".join(missing)}
    try:
        binary = ensure_binary(cache_dir)
    except RuntimeError as exc:
        return {"ok": False, "error": str(exc)}

    command = [binary, *paths]
    if languages:
        command.extend(["--languages", languages])
    command.append("--fast" if fast else "--accurate")
    started = time.time()
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=RUN_TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"ok": False,
                "error": "Recognition did not finish within %d s." % RUN_TIMEOUT}
    elapsed = int((time.time() - started) * 1000)
    if result.returncode != 0:
        return {"ok": False, "error": (result.stderr or "the helper failed").strip()}

    text = result.stdout.rstrip("\n")
    lines = [line for line in text.splitlines() if line.strip()]
    return {"ok": True, "text": text, "lines": lines, "images": len(paths),
            "binary": binary, "duration_ms": elapsed}


def main(argv=None) -> int:
    """Run the helper from the command line; print JSON or plain text."""
    parser = argparse.ArgumentParser(description="Recognise text in images (macOS Vision).")
    parser.add_argument("images", nargs="*", help="image files to read")
    parser.add_argument("--languages", default="", help="comma-separated codes, e.g. ru-RU,en-US")
    parser.add_argument("--fast", action="store_true", help="faster, less accurate recognition")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--cache-dir", default="", help="where to keep the compiled helper")
    parser.add_argument("--print-paths", action="store_true",
                        help="report the helper source and cache folder, build nothing")
    args = parser.parse_args(argv)

    if args.print_paths:
        print(json.dumps({"ok": True, "source": HELPER_SOURCE,
                          "cache": cache_root(args.cache_dir)}, ensure_ascii=False))
        return 0

    result = recognise(args.images, languages=args.languages, fast=args.fast,
                       cache_dir=args.cache_dir)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif result.get("ok"):
        if result["text"]:
            print(result["text"])
    else:
        print(result.get("error", ""), file=sys.stderr)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
