# 最後更新：2026-12-06 18:45（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：Codex／Claude 預設改測 gpt-6.2-sol、claude-opus-5-5，並檢查 settings 與目錄一致、舊 id 仍可用。
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("AGENT_GEMINI_API_KEY", "test-key")

import services.inference as inf
from services.inference import Backend, InferenceResult, ModelUnavailableError, run_inference
from services.inference import gemini_agy as agy_mod
from services.inference import model_catalog as cat
from services.inference.gemini_api import GeminiApiError, calculate_cost
from services.inference.gemini_cli import GeminiCliQuotaError
from settings import Settings

AGY_LISTING = """\
⠋ Fetching available models...gemini-4-neon-high             Gemini 4 Neon (High)
gemini-4-neon-xhigh            Gemini 4 Neon (XHigh)
gemini-4-carbon-low            Gemini 4 Carbon (Low)
gemini-4-hydrogen-high         Gemini 4 Hydrogen (High)
gemini-4-hydrogen-xhigh        Gemini 4 Hydrogen (XHigh)
gemini-pro-orchestrator-neon   Orchestrator (Neon)
claude-opus-5-5-high           Claude Opus 5.5 (High)
"""

FREE_TIER_ERROR = (
    "429 RESOURCE_EXHAUSTED. Quota exceeded for metric: "
    "generativelanguage.googleapis.com/generate_content_free_tier_requests, "
    "limit: 0, model: gemini-4-neon"
)


def _ok(text="ok"):
    return InferenceResult(text=text, cost=0.0, requests=1)


class CatalogDataTests(unittest.TestCase):
    def test_settings_gemini_defaults_match_catalog(self):
        s = Settings(_env_file=None)
        self.assertEqual(s.agent_prepass_model.model, cat.DEFAULT_GEMINI_MODEL)
        self.assertEqual(s.agent_chunk_model.model, cat.DEFAULT_GEMINI_MODEL)
        self.assertEqual(cat.DEFAULT_GEMINI_MODEL, "gemini-4-neon")

    def test_codex_and_claude_defaults(self):
        from services.inference import claude_sdk, codex

        self.assertEqual(cat.DEFAULT_CODEX_MODEL, "gpt-6.2-sol")
        self.assertEqual(cat.DEFAULT_CLAUDE_MODEL, "claude-opus-5-5")
        self.assertEqual(codex._DEFAULT_MODEL, cat.DEFAULT_CODEX_MODEL)
        self.assertEqual(claude_sdk._DEFAULT_MODEL, cat.DEFAULT_CLAUDE_MODEL)

    def test_settings_codex_defaults_match_catalog(self):
        s = Settings(_env_file=None)
        for spec in (s.agent_postprocess_model, s.agent_common_model):
            self.assertEqual(spec.backend, "codex")
            self.assertEqual(spec.model, cat.DEFAULT_CODEX_MODEL)

    def test_defaults_are_verified_recommendations_with_prices(self):
        for model in (cat.DEFAULT_CODEX_MODEL, cat.DEFAULT_CLAUDE_MODEL, cat.DEFAULT_GEMINI_MODEL):
            entry = cat.CATALOG[model]
            self.assertEqual(entry.status, cat.RECOMMENDED)
            self.assertEqual(entry.verified_on, cat.VERIFIED_ON)
            self.assertIsNotNone(entry.pricing)
        self.assertEqual(cat.CATALOG["claude-opus-5-5"].pricing, cat.Pricing(4.00, 20.00))
        self.assertEqual(cat.CATALOG["gpt-6.2-sol"].pricing, cat.Pricing(2.00, 10.00))
        self.assertEqual(cat.CATALOG["gpt-6.2-astra"].pricing, cat.Pricing(8.00, 40.00))
        self.assertNotIn(cat.UNVERIFIED, {e.status for e in cat.CATALOG.values()})

    def test_old_ids_stay_resolvable(self):
        for old in ("gpt-5.6-sol", "gpt-5.5", "claude-opus-4-8"):
            self.assertIsNotNone(cat.get_entry(old))
        self.assertEqual(cat.CATALOG["gpt-5.6-sol"].status, cat.LEGACY)

    def test_neon_falls_back_to_hydrogen(self):
        self.assertEqual(cat.fallback_chain("gemini-4-neon"), ("gemini-4-hydrogen",))
        self.assertFalse(cat.CATALOG["gemini-4-neon"].free_tier)
        self.assertTrue(cat.CATALOG["gemini-4-hydrogen"].free_tier)

    def test_every_fallback_target_is_catalogued(self):
        for model, chain in cat.FALLBACK_CHAINS.items():
            self.assertIn(model, cat.CATALOG)
            for target in chain:
                self.assertIn(target, cat.CATALOG)

    def test_fallback_override(self):
        self.assertEqual(
            cat.fallback_chain("gemini-4-neon", "gemini-4-carbon, gemini-4-hydrogen"),
            ("gemini-4-carbon", "gemini-4-hydrogen"),
        )
        self.assertEqual(cat.fallback_chain("gemini-4-neon", ""), ())

    def test_parse_agy_models_output(self):
        ids = cat.parse_agy_models_output(AGY_LISTING)
        self.assertIn("gemini-4-neon", ids)
        self.assertIn("gemini-4-hydrogen", ids)
        self.assertIn("gemini-4-carbon", ids)
        self.assertNotIn("gemini-4-neon-high", ids)

    def test_neon_cost_uses_catalog_price(self):
        usage = SimpleNamespace(
            prompt_token_count=10_000,
            cached_content_token_count=2_000,
            candidates_token_count=3_000,
            thoughts_token_count=1_000,
        )
        # No official cache price recorded -> cached tokens billed at input.
        # 10k input * $3 + 4k output * $15 per 1M.
        self.assertAlmostEqual(calculate_cost(usage, "gemini-4-neon"), 0.09)
        self.assertAlmostEqual(calculate_cost(usage, "gemini-4-hydrogen"), 0.045)


class RuntimeFallbackTests(unittest.TestCase):
    def setUp(self):
        cat.probe_agy_models.cache_clear()

    def test_probe_switches_default_neon_to_hydrogen_on_agy(self):
        with patch("settings.settings", Settings(_env_file=None)), patch.object(
            cat, "probe_agy_models", return_value=frozenset({"gemini-4-hydrogen"})
        ), patch.object(inf, "run_gemini_agy") as m:
            m.return_value = SimpleNamespace(response="ok", requests=1)
            run_inference(backend=Backend.GEMINI_AGY, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_args.kwargs["model"], "gemini-4-hydrogen")

    def test_probe_keeps_neon_when_listed(self):
        with patch("settings.settings", Settings(_env_file=None)), patch.object(
            cat, "probe_agy_models",
            return_value=frozenset({"gemini-4-neon", "gemini-4-hydrogen"}),
        ), patch.object(inf, "run_gemini_agy") as m:
            m.return_value = SimpleNamespace(response="ok", requests=1)
            run_inference(backend=Backend.GEMINI_AGY, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_args.kwargs["model"], "gemini-4-neon")

    def test_probe_disabled_by_setting(self):
        s = Settings(_env_file=None, enable_local_model_probe=False)
        with patch("settings.settings", s), patch.object(
            cat, "probe_agy_models", side_effect=AssertionError("must not probe")
        ), patch.object(inf, "run_gemini_agy") as m:
            m.return_value = SimpleNamespace(response="ok", requests=1)
            run_inference(backend=Backend.GEMINI_AGY, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_args.kwargs["model"], "gemini-4-neon")

    def test_free_tier_error_retries_default_on_hydrogen(self):
        with patch("settings.settings", Settings(_env_file=None)), patch.object(
            inf, "run_gemini_api",
            side_effect=[GeminiApiError(FREE_TIER_ERROR), _ok()],
        ) as m:
            result = run_inference(
                backend=Backend.GEMINI_API, prompt="p", model="gemini-4-neon"
            )
        self.assertEqual(result.text, "ok")
        models = [c.kwargs["model"] for c in m.call_args_list]
        self.assertEqual(models, ["gemini-4-neon", "gemini-4-hydrogen"])

    def test_env_pinned_model_is_never_swapped(self):
        with patch.dict(os.environ, {"AGENT_CHUNK_MODEL": "gemini-api/gemini-4-neon/high"}):
            s = Settings(_env_file=None)
        self.assertIn("agent_chunk_model", s.model_fields_set)
        with patch("settings.settings", s), patch.object(
            inf, "run_gemini_api", side_effect=GeminiApiError(FREE_TIER_ERROR)
        ) as m:
            with self.assertRaises(ModelUnavailableError) as ctx:
                run_inference(backend=Backend.GEMINI_API, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_count, 1)
        msg = str(ctx.exception)
        self.assertIn("AGENT_CHUNK_MODEL", msg)
        self.assertIn(cat.GEMINI_MODELS_DOC, msg)
        self.assertIn("gemini-4-hydrogen", msg)

    def test_env_pinned_model_skips_probe(self):
        s = Settings(_env_file=None, agent_chunk_model="gemini-agy/gemini-4-neon/high")
        with patch("settings.settings", s), patch.object(
            cat, "probe_agy_models", side_effect=AssertionError("must not probe")
        ), patch.object(inf, "run_gemini_agy") as m:
            m.return_value = SimpleNamespace(response="ok", requests=1)
            run_inference(backend=Backend.GEMINI_AGY, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_args.kwargs["model"], "gemini-4-neon")

    def test_empty_fallback_override_disables_retry(self):
        s = Settings(_env_file=None, gemini_model_fallbacks="")
        with patch("settings.settings", s), patch.object(
            inf, "run_gemini_api", side_effect=GeminiApiError(FREE_TIER_ERROR)
        ) as m:
            with self.assertRaises(ModelUnavailableError):
                run_inference(backend=Backend.GEMINI_API, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_count, 1)

    def test_unrelated_errors_are_not_retried_or_rewrapped(self):
        with patch("settings.settings", Settings(_env_file=None)), patch.object(
            inf, "run_gemini_cli", side_effect=GeminiCliQuotaError("429 daily quota exhausted")
        ) as m:
            with self.assertRaises(GeminiCliQuotaError):
                run_inference(backend=Backend.GEMINI_CLI, prompt="p", model="gemini-4-neon")
        self.assertEqual(m.call_count, 1)

    def test_unknown_agy_model_gives_clear_error(self):
        s = Settings(_env_file=None, agent_postprocess_model="gemini-agy/gemini-9-typo/high")
        with patch("settings.settings", s), patch.object(
            agy_mod.shutil, "which", return_value="/usr/bin/agy"
        ), patch.object(agy_mod, "_run_under_pty", side_effect=AssertionError("must not spawn")):
            with self.assertRaises(ModelUnavailableError) as ctx:
                run_inference(backend=Backend.GEMINI_AGY, prompt="p", model="gemini-9-typo")
        msg = str(ctx.exception)
        self.assertIn("gemini-9-typo", msg)
        self.assertIn("AGENT_POSTPROCESS_MODEL", msg)
        self.assertIn(cat.GEMINI_MODELS_DOC, msg)

    def test_codex_model_not_found_names_openai_docs(self):
        s = Settings(_env_file=None, agent_common_model="codex/gpt-9-typo/medium")
        with patch("settings.settings", s), patch.object(
            inf, "run_codex_exec",
            side_effect=inf.CodexInvocationError("error: model 'gpt-9-typo' does not exist"),
        ):
            with self.assertRaises(ModelUnavailableError) as ctx:
                run_inference(backend=Backend.CODEX, prompt="p", model="gpt-9-typo")
        msg = str(ctx.exception)
        self.assertIn("AGENT_COMMON_MODEL", msg)
        self.assertIn(cat.CODEX_MODELS_DOC, msg)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        cat.probe_agy_models.cache_clear()

    def tearDown(self):
        cat.probe_agy_models.cache_clear()

    def test_probe_returns_none_without_agy(self):
        with patch.object(cat.shutil, "which", return_value=None):
            self.assertIsNone(cat.probe_agy_models())

    def test_probe_parses_local_listing(self):
        with patch.object(cat.shutil, "which", return_value="/usr/bin/agy"), patch.object(
            agy_mod, "_run_under_pty", return_value=AGY_LISTING
        ) as run:
            ids = cat.probe_agy_models()
        self.assertEqual(run.call_args.args[0][-1], "models")
        self.assertIn("gemini-4-neon", ids)

    def test_probe_failure_means_unknown(self):
        with patch.object(cat.shutil, "which", return_value="/usr/bin/agy"), patch.object(
            agy_mod, "_run_under_pty", side_effect=agy_mod.GeminiAgyError("timeout")
        ):
            self.assertIsNone(cat.probe_agy_models())

    def test_only_agy_is_probed(self):
        for backend in ("gemini-api", "gemini-cli", "codex", "claude"):
            self.assertIsNone(cat.probe_available_models(backend))


if __name__ == "__main__":
    unittest.main()
