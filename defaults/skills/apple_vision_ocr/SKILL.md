# Apple Vision OCR

## Purpose
Recognise text in images **on this Mac**, without a provider, an API key or a
network call. The output is the text found in the image in reading order - a
transcription, not an answer to a prompt.

Use it when the user needs the *characters* of an image (a scan, a screenshot,
a photographed document, a table someone pasted as a picture) and either no
vision model is assigned, the image must not leave the machine, or the model
result is not literal enough.

Part of the value: it is deterministic. The same image yields the same lines,
so it is the right tool for building a dataset or verifying what a vision
model reported.

## When NOT to use this skill
- The question is *about* the image ("what is shown here?", "read this chart",
  "describe the defect"): use the platform's `analyze_image` tool, which asks a
  vision model. This skill cannot interpret - it only transcribes.
- The image contains no text at all: an empty result is correct, not a bug.
- Handwriting, stylised lettering or a very low-resolution crop: recognition
  may return partial lines. Say so instead of presenting a guess as exact.

## Requirements
- **macOS.** The skill drives the system Vision framework; it does not exist on
  Linux or Windows. Check first:
  `python -c "import sys; print(sys.platform)"` must print `darwin`.
- **Swift compiler.** `swiftc` must be on PATH (Xcode command line tools).
  If it is missing, the runner says so and names the fix:
  `xcode-select --install`.

Do not try to install a compiler silently: tell the user what is missing and
let them decide.

## Files in this skill
- `scripts/ocr.py` - the runner: builds the helper once, runs it, returns JSON.
  Supports `--json`, `--languages`, `--fast`, `--cache-dir`, `--print-paths`.
- `scripts/ocr.swift` - the helper source. It reads the image, runs
  `VNRecognizeTextRequest` and prints the recognised lines in reading order.

The compiled binary lives in a per-user cache folder
(`~/Library/Caches/sagaai/apple_vision_ocr/` on macOS; override with
`SAGAAI_CACHE_DIR` or `--cache-dir`), named after a digest of the source. A
rebuilt source produces a new binary; the old one is simply not used.

## How to run it

1. Get the absolute path of `scripts/ocr.py` from the skill folder (the folder
   that contains this `SKILL.md`).
2. Run it through `run_code` with `path=<absolute path to scripts/ocr.py>` and
   the images as arguments - the tool returns the JSON on stdout:

   ```
   python <skill_folder>/scripts/ocr.py <image> [<image> ...] \
       [--languages ru-RU,en-US] [--fast] [--json]
   ```

   Omit `--json` to get plain text (easy to read back to the user); pass
   `--json` when you need the line array, the timing or the binary path.

3. Read the result:
   - `ok: true` - `text` holds the lines joined with newlines, `lines` holds
     them separately, `images` is how many were read.
   - `ok: false` - `error` explains the cause (no macOS, no `swiftc`, missing
     image, compile failure, timeout). Report it as is; the message already
     names the fix where one exists.

## Workflow

1. **Confirm the input.** The images must be files on disk. A dialog upload
   already lives in the thread's files folder - use its absolute path; do not
   copy it around.
2. **Check the platform** when the run is the first of the session; a non-macOS
   machine ends the attempt immediately with a clear message.
3. **Run the recogniser** on all images at once when they belong to one
   document: the helper prints their lines in order, which preserves the
   page sequence.
4. **Report the transcription** in a fenced block so the user can copy it, and
   state which image (or page) each part came from when several were read.
5. **Say what it is.** The result is recognised text: punctuation and digits
   are usually exact, but a smudged or handwritten fragment may be wrong.
   Flag low-confidence spots instead of silently repairing them.

## Choosing options
- `--languages ru-RU,en-US` - pass the languages actually present. Recognition
  is more accurate when the expected languages are named; a Cyrillic document
  read without `ru-RU` loses case and punctuation.
- `--fast` - use for a quick preview of a long document; the default accurate
  mode is what to report from.
- First call in a fresh cache costs a few seconds (Swift compiles the helper);
  later calls are a fraction of a second. Do not interpret the first-call delay
  as a hang.

## Limits worth stating to the user
- **Transcription only.** There is no prompt: the skill cannot summarise,
  translate or answer questions about the image. Combine it with a normal
  model call when the user wants both the text and an interpretation.
- **Reading order, not layout.** Lines come out top to bottom, with blocks of
  the same visual line read left to right. Columns, tables and sidebars are
  flattened - reconstruct a table yourself from the lines when the user needs
  the structure.
- **No confidence per line.** The helper returns the best candidate for each
  block and does not expose per-block confidence, so do not invent scores.
- **Nothing is stored.** No image, text or path is written anywhere except the
  compiled helper in the cache folder.

## Example task
User: "распознай текст на скриншоте `docs/invoice.png` и покажи его целиком".

Expected execution:
1. Confirm the file exists; note the platform is macOS.
2. Run `scripts/ocr.py` with that absolute path and `--languages ru-RU,en-US`.
3. Show the returned text in a fenced block, and mention that it is recognised
   text (digits verified by eye against the image when the user asks).
