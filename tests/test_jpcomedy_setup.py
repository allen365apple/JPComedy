# 最後更新：2026-12-06 18:47（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增 jpcomedy --setup／doctor 離線測試：三家後端、雙語與譯註開關、不覆蓋 .env、模型名稱校驗。
import os
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jpcomedy
from services.inference import model_catalog as cat
from settings import Settings

FAKE_KEY = "sk_fake_for_tests_only"
EXAMPLE = Path(jpcomedy.ROOT) / ".env.example"
STAGES = (
    ("AGENT_PREPASS_MODEL", "high"),
    ("AGENT_CHUNK_MODEL", "high"),
    ("AGENT_POSTPROCESS_MODEL", "medium"),
    ("AGENT_COMMON_MODEL", "medium"),
)


def _env_values(text: str) -> dict[str, str]:
    values = {}
    for line in text.splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


class SetupTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        shutil.copy(EXAMPLE, self.root / ".env.example")

    def tearDown(self):
        self._tmp.cleanup()

    def run_setup(self, *answers: str) -> str:
        with patch.object(jpcomedy, "getpass", return_value=FAKE_KEY), patch(
            "builtins.input", side_effect=list(answers)
        ), patch("builtins.print"):
            jpcomedy.setup(self.root)
        return (self.root / ".env").read_text("utf-8")

    def assert_stages(self, values, backend, model):
        for key, effort in STAGES:
            self.assertEqual(values[key], f"{backend}/{model}/{effort}", key)

    def test_enter_everywhere_is_chatgpt_codex_mono_no_notes(self):
        values = _env_values(self.run_setup("", "", "", ""))
        self.assert_stages(values, "codex", "gpt-6.2-sol")
        self.assertEqual(values["SUBTITLE_LAYOUT"], "mono")
        self.assertEqual(values["ENABLE_CULTURAL_ANNOTATIONS"], "false")
        self.assertEqual(values["ELEVENLABS_API_KEY"], FAKE_KEY)

    def test_claude_choice(self):
        values = _env_values(self.run_setup("2", "", "", ""))
        self.assert_stages(values, "claude", "claude-opus-5-5")

    def test_google_choice_uses_agy_neon_with_hydrogen_hint(self):
        text = self.run_setup("3", "", "", "")
        self.assert_stages(_env_values(text), "gemini-agy", "gemini-4-neon")
        self.assertIn("gemini-4-hydrogen", text)

    def test_provider_names_are_accepted(self):
        values = _env_values(self.run_setup("Claude", "", "", ""))
        self.assertEqual(values["AGENT_CHUNK_MODEL"], "claude/claude-opus-5-5/high")

    def test_custom_model_name(self):
        values = _env_values(self.run_setup("3", "gemini-4-hydrogen", "", ""))
        self.assert_stages(values, "gemini-agy", "gemini-4-hydrogen")

    def test_yes_enables_bilingual_and_notes(self):
        values = _env_values(self.run_setup("1", "", "y", "y"))
        self.assertEqual(values["SUBTITLE_LAYOUT"], "bilingual")
        self.assertEqual(values["ENABLE_CULTURAL_ANNOTATIONS"], "true")

    def test_generated_env_parses_into_settings(self):
        self.run_setup("2", "", "y", "")
        s = Settings(_env_file=self.root / ".env")
        self.assertEqual(s.agent_chunk_model.backend, "claude")
        self.assertEqual(s.agent_postprocess_model.reasoning_effort, "medium")
        self.assertEqual(s.subtitle_layout, "bilingual")
        self.assertFalse(s.enable_cultural_annotations)

    def test_env_is_private(self):
        self.run_setup("", "", "", "")
        mode = stat.S_IMODE(os.stat(self.root / ".env").st_mode)
        self.assertEqual(mode & 0o077, 0)

    def test_existing_env_is_not_overwritten(self):
        (self.root / ".env").write_text("KEEP=1\n", "utf-8")
        with patch.object(jpcomedy, "getpass", side_effect=AssertionError("asked")), patch(
            "builtins.input", side_effect=AssertionError("asked")
        ), patch("builtins.print"):
            jpcomedy.setup(self.root)
        self.assertEqual((self.root / ".env").read_text("utf-8"), "KEEP=1\n")

    def test_invalid_inputs_write_nothing(self):
        cases = [
            ("9", "", "", ""),  # unknown provider
            ("1", "gpt 6; rm", "", ""),  # bad characters
            ("3", "gemini-9-typo", "", ""),  # agy cannot resolve
            ("1", "", "maybe", ""),  # not y / Enter
        ]
        for answers in cases:
            with self.subTest(answers=answers), self.assertRaises(ValueError):
                self.run_setup(*answers)
            self.assertFalse((self.root / ".env").exists())

    def test_bad_api_key_rejected(self):
        with patch.object(jpcomedy, "getpass", return_value="has space"), patch(
            "builtins.input", side_effect=AssertionError("asked")
        ), self.assertRaises(ValueError):
            jpcomedy.setup(self.root)
        self.assertFalse((self.root / ".env").exists())

    def test_provider_defaults_follow_catalog(self):
        defaults = {p.backend: p.default_model for p in jpcomedy.providers()}
        self.assertEqual(defaults["codex"], cat.DEFAULT_CODEX_MODEL)
        self.assertEqual(defaults["claude"], cat.DEFAULT_CLAUDE_MODEL)
        self.assertEqual(defaults["gemini-agy"], cat.DEFAULT_GEMINI_MODEL)

    def test_example_template_has_no_key_and_current_defaults(self):
        values = _env_values(EXAMPLE.read_text("utf-8"))
        self.assertEqual(values["ELEVENLABS_API_KEY"], "")
        self.assert_stages(values, "codex", cat.DEFAULT_CODEX_MODEL)
        self.assertEqual(values["SUBTITLE_LAYOUT"], "mono")
        self.assertEqual(values["ENABLE_CULTURAL_ANNOTATIONS"], "false")


def _cfg(backend: str, **extra):
    spec = SimpleNamespace(backend=backend)
    base = dict(
        elevenlabs_api_key="x",
        agent_prepass_model=spec,
        agent_chunk_model=spec,
        agent_postprocess_model=spec,
        agent_common_model=spec,
        enable_cover_generation=False,
        agent_gemini_api_key=None,
    )
    base.update(extra)
    return SimpleNamespace(**base)


class DoctorTests(unittest.TestCase):
    def run_doctor(self, cfg, present, sdk=True):
        def which(name):
            return f"/usr/bin/{name}" if name in present else None

        ok = SimpleNamespace(returncode=0, stdout="subtitles")
        with patch.object(jpcomedy.shutil, "which", side_effect=which), patch.object(
            jpcomedy.subprocess, "run", return_value=ok
        ) as run, patch.object(
            jpcomedy.importlib.util, "find_spec", return_value=object() if sdk else None
        ), patch("builtins.print"):
            ready = jpcomedy.doctor(cfg)
        called = {c.args[0][0] for c in run.call_args_list}
        return ready, called

    def test_claude_does_not_require_codex(self):
        ready, called = self.run_doctor(_cfg("claude"), {"ffmpeg", "ffprobe", "claude"})
        self.assertTrue(ready)
        self.assertNotIn("/usr/bin/codex", called)

    def test_claude_missing_cli_fails(self):
        ready, _ = self.run_doctor(_cfg("claude"), {"ffmpeg", "ffprobe", "codex"})
        self.assertFalse(ready)

    def test_google_checks_agy(self):
        self.assertTrue(self.run_doctor(_cfg("gemini-agy"), {"ffmpeg", "ffprobe", "agy"})[0])
        self.assertFalse(self.run_doctor(_cfg("gemini-agy"), {"ffmpeg", "ffprobe", "codex"})[0])

    def test_codex_checks_login(self):
        ready, called = self.run_doctor(_cfg("codex"), {"ffmpeg", "ffprobe", "codex"})
        self.assertTrue(ready)
        self.assertIn("/usr/bin/codex", called)

    def test_cover_generation_still_needs_codex(self):
        cfg = _cfg("claude", enable_cover_generation=True)
        self.assertFalse(self.run_doctor(cfg, {"ffmpeg", "ffprobe", "claude"})[0])

    def test_gemini_api_needs_key(self):
        self.assertFalse(self.run_doctor(_cfg("gemini-api"), {"ffmpeg", "ffprobe"})[0])
        cfg = _cfg("gemini-api", agent_gemini_api_key="k")
        self.assertTrue(self.run_doctor(cfg, {"ffmpeg", "ffprobe"})[0])


if __name__ == "__main__":
    unittest.main()
