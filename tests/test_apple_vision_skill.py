"""Tests for the apple_vision_ocr skill (defaults/skills/apple_vision_ocr).

The skill is shipped content, not platform code: it drives the macOS Vision
framework through a bundled Swift helper. These tests pin the package layout,
the runner's argument and error contract, and - on a machine that can build the
helper - one live recognition.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "defaults" / "skills" / "apple_vision_ocr"
RUNNER = SKILL_DIR / "scripts" / "ocr.py"
HELPER = SKILL_DIR / "scripts" / "ocr.swift"

CAN_BUILD = sys.platform == "darwin" and shutil.which("swiftc") is not None


def _load_runner():
    """Import the skill runner from its shipped location."""
    spec = importlib.util.spec_from_file_location("apple_vision_ocr_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def runner():
    return _load_runner()


def _run(*args, timeout=240):
    """Run the shipped script the way an agent does and return the result."""
    return subprocess.run([sys.executable, str(RUNNER), *args],
                          capture_output=True, text=True, timeout=timeout)


class TestSkillPackage:
    def test_ships_instructions_and_scripts(self):
        assert (SKILL_DIR / "SKILL.md").is_file()
        assert HELPER.is_file()
        assert RUNNER.is_file()

    def test_helper_targets_the_vision_framework(self):
        source = HELPER.read_text(encoding="utf-8")
        assert "import Vision" in source
        assert "VNRecognizeTextRequest" in source
        assert "--languages" in source

    def test_instructions_state_the_requirement_and_the_limit(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        assert "macOS" in text
        assert "swiftc" in text
        # The skill transcribes; it must not be advertised as an image analyst.
        assert "analyze_image" in text
        assert "Transcription only" in text


class TestRunnerContract:
    def test_cache_folder_honours_the_environment(self, runner, monkeypatch, tmp_path):
        monkeypatch.setenv("SAGAAI_CACHE_DIR", str(tmp_path))
        assert runner.cache_root() == str(tmp_path / "apple_vision_ocr")

    def test_explicit_cache_dir_wins_over_the_default(self, runner, monkeypatch, tmp_path):
        monkeypatch.delenv("SAGAAI_CACHE_DIR", raising=False)
        assert runner.cache_root(str(tmp_path)) == str(tmp_path / "apple_vision_ocr")

    def test_digest_identifies_the_source(self, runner):
        digest = runner.source_digest()
        assert len(digest) == 16
        assert digest == runner.source_digest()

    def test_no_image_is_a_clear_refusal(self, runner):
        result = runner.recognise([])
        assert result["ok"] is False
        assert "No image" in result["error"]

    def test_missing_file_names_the_path(self, runner, tmp_path):
        missing = tmp_path / "absent.png"
        result = runner.recognise([str(missing)])
        assert result["ok"] is False
        assert "No such file" in result["error"]
        assert str(missing) in result["error"]

    def test_non_macos_refuses_before_building(self, runner, monkeypatch, tmp_path):
        monkeypatch.setattr(runner.sys, "platform", "linux")
        monkeypatch.setattr(runner, "cache_root", lambda explicit="": str(tmp_path))
        image = tmp_path / "doc.png"
        image.write_bytes(b"not really a png")
        result = runner.recognise([str(image)])
        assert result["ok"] is False
        assert "macOS" in result["error"]

    def test_print_paths_reports_the_folder_without_building(self, runner, tmp_path):
        result = runner.main(["--print-paths", "--json", "--cache-dir", str(tmp_path)])
        assert result == 0


class TestCli:
    def test_print_paths_is_json(self, tmp_path):
        completed = _run("--print-paths", "--json", "--cache-dir", str(tmp_path), timeout=60)
        assert completed.returncode == 0
        payload = json.loads(completed.stdout)
        assert payload["ok"] is True
        assert payload["source"].endswith("ocr.swift")
        assert payload["cache"] == str(tmp_path / "apple_vision_ocr")

    def test_no_arguments_prints_json_error(self, tmp_path):
        completed = _run("--json", "--cache-dir", str(tmp_path), timeout=60)
        assert completed.returncode == 1
        payload = json.loads(completed.stdout)
        assert payload["ok"] is False
        assert "No image" in payload["error"]


@pytest.mark.skipif(not CAN_BUILD, reason="needs macOS with the Swift compiler")
class TestLiveRecognition:
    def test_bilingual_document_is_transcribed(self, tmp_path):
        """A rendered document comes back line for line, and the second call
        reuses the compiled helper instead of rebuilding it."""
        from PIL import Image, ImageDraw, ImageFont

        lines = [
            "Счёт N 2026-11-30",
            "Плательщик: ООО «Ромашка»",
            "Сумма: 148 500 руб.",
            "Invoice total: 148 500 RUB",
        ]
        image = Image.new("RGB", (1100, 380), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)
        offset = 40
        for line in lines:
            draw.text((50, offset), line, fill="black", font=font)
            offset += 80
        path = tmp_path / "doc.png"
        image.save(path)

        cache = str(tmp_path / "cache")
        cold = _run(str(path), "--languages", "ru-RU,en-US", "--json",
                    "--cache-dir", cache)
        assert cold.returncode == 0, cold.stderr
        payload = json.loads(cold.stdout)
        assert payload["ok"] is True
        assert payload["lines"] == lines
        assert Path(payload["binary"]).is_file()

        warm = _run(str(path), "--languages", "ru-RU,en-US", "--json",
                    "--cache-dir", cache)
        payload2 = json.loads(warm.stdout)
        assert payload2["ok"] is True
        assert payload2["binary"] == payload["binary"]
        assert payload2["lines"] == lines
