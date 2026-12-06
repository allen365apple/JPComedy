# 最後更新：2026-12-06 18:30（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：Claude 預設改 claude-opus-5-5、Codex 預設改 gpt-6.2-sol，補上官方來源、查證日期與價目。
"""Single source of truth for model ids across every inference backend.

Everything that used to be scattered as hardcoded model strings lives here:
the recommended/default id per provider, agy display names + effort labels,
per-1M-token prices (gemini-api is the only metered backend), the official
docs link and verification date, and the fallback order used when the
*default* model is not available on the user's plan.

Maintenance contract (see AGENTS.md "Model selection"): an agent verifies the
providers' official model pages, proposes changes, and only edits this table
after the user agrees. User config (``AGENT_*_MODEL`` in ``.env``) always wins
over anything here; an explicitly configured model is never swapped.

Availability probing uses **local CLIs only** (``agy models``). It never calls
a Gemini / OpenAI / Anthropic cloud API to list models.

This module must stay import-light (no ``settings`` import at module level):
``settings.py`` defaults are checked against it by tests.
"""

from __future__ import annotations

import re
import shutil
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Iterable

from loguru import logger

VERIFIED_ON = "2026-12-06"

GEMINI_MODELS_DOC = "https://ai.google.dev/gemini-api/docs/models"
GEMINI_LATEST_DOC = "https://ai.google.dev/gemini-api/docs/latest-model"
OPENAI_MODELS_DOC = "https://developers.openai.com/api/docs/models"
# Codex-specific model page: lists the ids `codex --model` / `codex exec -m`
# accept (GPT-6.2 needs Codex CLI >= 0.166.0).
CODEX_MODELS_DOC = "https://learn.chatgpt.com/docs/models"
ANTHROPIC_MODELS_DOC = "https://docs.anthropic.com/en/docs/about-claude/models"

OFFICIAL_MODEL_DOCS: dict[str, str] = {
    "gemini": GEMINI_MODELS_DOC,
    "openai": CODEX_MODELS_DOC,
    "anthropic": ANTHROPIC_MODELS_DOC,
}

# backend value -> provider key in OFFICIAL_MODEL_DOCS
BACKEND_PROVIDER: dict[str, str] = {
    "gemini-api": "gemini",
    "gemini-cli": "gemini",
    "gemini-agy": "gemini",
    "codex": "openai",
    "claude": "anthropic",
}

# Model availability statuses.
RECOMMENDED = "recommended"  # current official recommendation
CURRENT = "current"  # listed officially, not our default
LEGACY = "legacy"  # kept for compatibility with old .env files; superseded
UNVERIFIED = "unverified"  # repo default not re-checked on VERIFIED_ON


@dataclass(frozen=True)
class Pricing:
    """USD per 1M tokens. ``cache_hit=None`` = no official cache price
    recorded; cost accounting then bills cached tokens at the input rate
    (conservative)."""

    input: float
    output: float
    cache_hit: float | None = None


@dataclass(frozen=True)
class ModelEntry:
    id: str
    provider: str
    display_name: str
    status: str
    docs_url: str
    verified_on: str | None = VERIFIED_ON
    pricing: Pricing | None = None
    # False = not on the free tier (e.g. Neon); None = unknown / n.a.
    free_tier: bool | None = None
    # agy bakes effort into its --model display string, e.g. "Gemini 4 Neon
    # (High)". Empty agy_efforts = agy does not expose this model.
    agy_display_name: str | None = None
    agy_efforts: tuple[str, ...] = ()
    note: str = ""


_G = "gemini"
_NEON_DOC = "https://ai.google.dev/gemini-api/docs/models/gemini-4-neon"
_HYDROGEN_DOC = "https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen"
_X4 = ("Low", "Medium", "High", "XHigh")

_ENTRIES: tuple[ModelEntry, ...] = (
    # --- Gemini (official list verified 2026-12-06) -------------------------
    ModelEntry(
        "gemini-4-neon", _G, "Gemini 4 Neon", RECOMMENDED, _NEON_DOC,
        pricing=Pricing(input=3.00, output=15.00), free_tier=False,
        agy_display_name="Gemini 4 Neon", agy_efforts=_X4,
        note="Flagship reasoning; NOT on the free tier. Repo default for Gemini backends.",
    ),
    ModelEntry(
        "gemini-4-hydrogen", _G, "Gemini 4 Hydrogen", RECOMMENDED, _HYDROGEN_DOC,
        pricing=Pricing(input=1.50, output=7.50), free_tier=True,
        agy_display_name="Gemini 4 Hydrogen", agy_efforts=_X4,
        note="Official default general-purpose model; free + paid tiers. Fallback when Neon is unavailable.",
    ),
    ModelEntry(
        "gemini-4-carbon", _G, "Gemini 4 Carbon", CURRENT, GEMINI_MODELS_DOC,
        pricing=Pricing(input=4.00, output=20.00),
        agy_display_name="Gemini 4 Carbon", agy_efforts=("Low", "Medium", "High"),
        note="Strongest reasoning, most expensive; not a repo default.",
    ),
    ModelEntry(
        "gemini-3.5-flash-lite", _G, "Gemini 3.5 Flash-Lite", RECOMMENDED,
        GEMINI_MODELS_DOC, pricing=Pricing(input=0.30, output=2.50),
        note="Official high-volume / low-cost pick.",
    ),
    # --- Gemini legacy ids: still resolvable so old .env files keep working.
    ModelEntry(
        "gemini-3.5-flash", _G, "Gemini 3.5 Flash", LEGACY, GEMINI_MODELS_DOC,
        pricing=Pricing(input=1.50, output=9.00, cache_hit=0.15),
        agy_display_name="Gemini 3.5 Flash", agy_efforts=("Low", "Medium", "High"),
    ),
    ModelEntry(
        "gemini-3.1-pro", _G, "Gemini 3.1 Pro", LEGACY, GEMINI_MODELS_DOC,
        agy_display_name="Gemini 3.1 Pro", agy_efforts=("Low", "High"),
    ),
    ModelEntry(
        "gemini-3.1-pro-preview", _G, "Gemini 3.1 Pro Preview", LEGACY,
        GEMINI_MODELS_DOC,
        pricing=Pricing(input=2.00, output=12.00, cache_hit=0.20),
    ),
    ModelEntry(
        "gemini-3-flash-preview", _G, "Gemini 3 Flash Preview", LEGACY,
        GEMINI_MODELS_DOC,
        pricing=Pricing(input=0.50, output=3.00, cache_hit=0.10),
    ),
    # Flash-Lite / 2.5 Flash use the higher audio input rate for all input
    # tokens (the cost result only exposes aggregate prompt tokens).
    ModelEntry(
        "gemini-3.1-flash-lite", _G, "Gemini 3.1 Flash-Lite", LEGACY,
        GEMINI_MODELS_DOC,
        pricing=Pricing(input=0.50, output=1.50, cache_hit=0.05),
    ),
    ModelEntry(
        "gemini-3.1-flash-lite-preview", _G, "Gemini 3.1 Flash-Lite Preview",
        LEGACY, GEMINI_MODELS_DOC,
        pricing=Pricing(input=0.25, output=1.50, cache_hit=0.025),
    ),
    ModelEntry(
        "gemini-2.5-flash", _G, "Gemini 2.5 Flash", LEGACY, GEMINI_MODELS_DOC,
        pricing=Pricing(input=1.00, output=2.50, cache_hit=0.10),
    ),
    # --- OpenAI / Codex (subscription backend; API prices for reference) ----
    # Verified 2026-12-06 on CODEX_MODELS_DOC + the per-model API pages.
    ModelEntry(
        "gpt-6.2-sol", "openai", "GPT-6.2 Sol", RECOMMENDED, CODEX_MODELS_DOC,
        pricing=Pricing(input=2.00, output=10.00),
        note="Repo Codex default: everyday / cost-efficient (fewer credits per "
        "token than Astra). Needs Codex CLI >= 0.166.0. "
        "API page: https://developers.openai.com/api/docs/models/gpt-6.2-sol",
    ),
    ModelEntry(
        "gpt-6.2-astra", "openai", "GPT-6.2 Astra", CURRENT, CODEX_MODELS_DOC,
        pricing=Pricing(input=8.00, output=40.00),
        note="Flagship for hard tasks; supported by Codex CLI >= 0.166.0 but "
        "costs more credits per token than Sol, so not the repo default.",
    ),
    ModelEntry(
        "gpt-6-luna", "openai", "GPT-6 Luna", CURRENT, OPENAI_MODELS_DOC,
        note="Official high-volume model.",
    ),
    ModelEntry(
        "gpt-5.6-sol", "openai", "GPT-5.6 Sol", LEGACY, CODEX_MODELS_DOC,
        note="Previous repo Codex default; removed from most users' model "
        "picker on 2026-12-02, conversations auto-move to GPT-6.2 Sol from "
        "2026-12-23.",
    ),
    ModelEntry(
        "gpt-5.5", "openai", "GPT-5.5", LEGACY, CODEX_MODELS_DOC,
        note="Previous AGENT_COMMON_MODEL default; retired for ChatGPT-login "
        "Codex since 2026-10-14.",
    ),
    # --- Anthropic / Claude (verified 2026-12-06) -----------------------------
    ModelEntry(
        "claude-opus-5-5", "anthropic", "Claude Opus 5.5", RECOMMENDED,
        ANTHROPIC_MODELS_DOC, pricing=Pricing(input=4.00, output=20.00),
        note="Repo Claude default; Anthropic's suggested starting model.",
    ),
    ModelEntry(
        "claude-opus-4-8", "anthropic", "Claude Opus 4.8", CURRENT,
        ANTHROPIC_MODELS_DOC, pricing=Pricing(input=5.00, output=25.00),
        note="Previous repo Claude default; still listed officially.",
    ),
)

CATALOG: dict[str, ModelEntry] = {e.id: e for e in _ENTRIES}

# Defaults used when a caller passes no model / for the settings defaults.
# settings.py repeats DEFAULT_GEMINI_MODEL as a literal (it cannot import this
# package without a cycle); tests/test_model_catalog.py keeps them in sync.
DEFAULT_GEMINI_MODEL = "gemini-4-neon"
DEFAULT_CODEX_MODEL = "gpt-6.2-sol"
DEFAULT_CLAUDE_MODEL = "claude-opus-5-5"

# Ordered fallbacks tried when a model is NOT explicitly configured by the user
# and turns out to be unavailable (local probe or a model-unavailable error).
# Overridable via GEMINI_MODEL_FALLBACKS in .env.
FALLBACK_CHAINS: dict[str, tuple[str, ...]] = {
    "gemini-4-neon": ("gemini-4-hydrogen",),
}

# Repo effort (low/medium/high/extra) -> agy effort label. "extra" prefers
# XHigh and clamps to High where a model has no XHigh.
_AGY_EFFORT_BY_REPO = {"low": "Low", "medium": "Medium", "high": "High", "extra": "XHigh"}


def get_entry(model: str) -> ModelEntry | None:
    return CATALOG.get(model.strip().lower())


def docs_url_for_backend(backend: str) -> str:
    return OFFICIAL_MODEL_DOCS[BACKEND_PROVIDER.get(str(backend), "gemini")]


# --- agy --------------------------------------------------------------------


class UnknownAgyModelError(ValueError):
    """Model id/effort not resolvable to an agy display string."""


def agy_model_label(model: str, reasoning_effort: str) -> str:
    """Map an id-form model + repo effort to agy's ``--model`` display string."""
    entry = get_entry(model)
    effort = _AGY_EFFORT_BY_REPO.get(reasoning_effort.strip().lower())
    if entry is not None and effort == "XHigh" and "XHigh" not in entry.agy_efforts:
        effort = "High"
    if entry is None or not entry.agy_efforts or effort not in entry.agy_efforts:
        supported = ", ".join(
            f"{e.id} ({'/'.join(lbl.lower() for lbl in e.agy_efforts)})"
            for e in _ENTRIES
            if e.agy_efforts and e.status != LEGACY
        )
        raise UnknownAgyModelError(
            f"unsupported gemini-agy model/effort: {model!r}/{reasoning_effort!r}. "
            f"Resolvable agy models: {supported}. "
            f"Run `agy models` to see what your account offers."
        )
    if entry.status == LEGACY:
        logger.warning(
            f"gemini-agy model {entry.id!r} is a legacy id (catalog {VERIFIED_ON}); "
            f"agy may no longer offer it. Current: {DEFAULT_GEMINI_MODEL}."
        )
    return f"{entry.agy_display_name} ({effort})"


_AGY_LIST_LINE = re.compile(r"^\s*([a-z0-9][a-z0-9.\-]*)\s{2,}(\S.*?)\s*$")
_AGY_EFFORT_SUFFIX = re.compile(r"-(low|medium|high|xhigh)$")


def parse_agy_models_output(text: str) -> set[str]:
    """Base model ids from ``agy models`` output.

    Lines look like ``gemini-4-neon-high   Gemini 4 Neon (High)``; the
    effort suffix is stripped so the result holds ``gemini-4-neon``.
    """
    ids: set[str] = set()
    for line in text.splitlines():
        m = _AGY_LIST_LINE.match(line)
        if m:
            ids.add(_AGY_EFFORT_SUFFIX.sub("", m.group(1)))
    return ids


@lru_cache(maxsize=1)
def probe_agy_models() -> frozenset[str] | None:
    """Model ids the local ``agy`` login offers, or None if undetectable.

    Local CLI only (agy lists models for the logged-in account itself). Any
    failure — not installed, timeout, unparsable — returns None, meaning
    "unknown: trust the configured value".
    """
    if shutil.which("agy") is None:
        return None
    try:
        from .gemini_agy import _run_under_pty, _scrubbed_env, clean_terminal_output

        raw = _run_under_pty(
            [shutil.which("agy") or "agy", "models"],
            cwd=None, env=_scrubbed_env(), timeout=45,
        )
    except Exception as exc:  # noqa: BLE001 - probe is best-effort
        logger.debug(f"agy models probe failed: {exc}")
        return None
    ids = parse_agy_models_output(clean_terminal_output(raw))
    return frozenset(ids) if ids else None


_probe_lock = threading.Lock()


def probe_available_models(backend: str) -> frozenset[str] | None:
    """Locally detectable model ids for ``backend``; None = cannot tell.

    Only gemini-agy has a local listing. gemini-cli has no documented
    non-interactive model list, and gemini-api / codex / claude would need a
    cloud call, which is forbidden here.
    """
    if str(backend) == "gemini-agy":
        # Concurrent chunk workers would otherwise all spawn `agy models`
        # before the lru_cache is filled.
        with _probe_lock:
            return probe_agy_models()
    return None


# --- runtime resolution -----------------------------------------------------


@dataclass
class ModelPlan:
    """Model to try first plus ordered fallbacks for one inference call."""

    model: str | None
    fallbacks: list[str] = field(default_factory=list)
    pinned: bool = False


def fallback_chain(model: str, override: str | None = None) -> tuple[str, ...]:
    """Fallbacks for ``model``; ``override`` (comma list) replaces the chain
    of the default Gemini model. An empty override disables fallback."""
    if override is not None and model == DEFAULT_GEMINI_MODEL:
        return tuple(m.strip() for m in override.split(",") if m.strip())
    return FALLBACK_CHAINS.get(model, ())


def plan_model(
    backend: str,
    model: str | None,
    *,
    pinned: bool,
    fallback_override: str | None = None,
    probe: bool = True,
) -> ModelPlan:
    """Decide which model to run first.

    * ``pinned`` (user wrote this exact backend/model in ``.env``): returned
      unchanged, no fallback — explicit choices are never swapped.
    * otherwise, if the model has a fallback chain and the local probe shows
      it is missing, switch to the first available fallback now (with a
      warning); remaining chain entries stay as runtime fallbacks.
    """
    if model is None:
        return ModelPlan(model=None, pinned=pinned)
    _warn_if_not_current(backend, model)
    if pinned:
        return ModelPlan(model=model, pinned=True)
    chain = list(fallback_chain(model, fallback_override))
    if not chain:
        return ModelPlan(model=model)
    available = probe_available_models(backend) if probe else None
    if available is not None and model not in available:
        for i, candidate in enumerate(chain):
            if candidate in available:
                logger.warning(fallback_notice(backend, model, candidate, "本機 `agy models` 清單沒有這個模型"))
                return ModelPlan(model=candidate, fallbacks=chain[i + 1 :])
    return ModelPlan(model=model, fallbacks=chain)


_warned: set[tuple[str, str]] = set()


def _warn_if_not_current(backend: str, model: str) -> None:
    key = (str(backend), model)
    if key in _warned:
        return
    entry = get_entry(model)
    if entry is None:
        _warned.add(key)
        logger.info(
            f"Model {model!r} ({backend}) is not in services/inference/model_catalog.py "
            f"(verified {VERIFIED_ON}); using it as configured. "
            f"Official list: {docs_url_for_backend(backend)}"
        )
    elif entry.status == LEGACY:
        _warned.add(key)
        logger.warning(
            f"Model {model!r} ({backend}) is a legacy id; the provider may have "
            f"retired it. See {entry.docs_url}"
        )


def env_keys_for(backend: str, model: str | None, specs: dict[str, object]) -> list[str]:
    """``AGENT_*_MODEL`` keys whose spec uses this backend/model (all keys if none)."""
    hits = [
        key for key, spec in specs.items()
        if getattr(spec, "backend", None) == str(backend) and getattr(spec, "model", None) == model
    ]
    return hits or list(specs)


def fallback_notice(backend: str, model: str, fallback: str, reason: str) -> str:
    entry = get_entry(model)
    plan_hint = ""
    if entry is not None and entry.free_tier is False:
        plan_hint = f"（{entry.display_name} 不在免費方案；Antigravity Free/Plus 等方案也可能沒有）"
    return (
        f"預設模型 {model} 目前無法使用：{reason}{plan_hint}。"
        f"這次改用 {fallback}（{backend}）。想固定用某個模型，請在 .env 寫明，例如 "
        f"AGENT_CHUNK_MODEL={backend}/{fallback}/high；明確指定的模型不會被自動替換。"
        f"官方模型清單：{docs_url_for_backend(backend)}"
    )


def model_unavailable_message(
    backend: str, model: str | None, env_keys: Iterable[str], detail: str
) -> str:
    keys = "、".join(env_keys)
    suggestion = (
        f"{backend}/{DEFAULT_GEMINI_MODEL}/high 或 {backend}/gemini-4-hydrogen/high"
        if BACKEND_PROVIDER.get(str(backend)) == "gemini"
        else f"{backend}/<官方清單上的模型 id>"
    )
    detail = detail.strip().splitlines()[-1][:300] if detail.strip() else ""
    return (
        f"模型 {model!r} 在 {backend} 後端無法使用（不存在、帳號方案沒有、或名稱打錯）。"
        f"請改 .env 的 {keys}，例如 {suggestion}。"
        f"官方模型清單：{docs_url_for_backend(backend)}"
        + (f"｜原始錯誤：{detail}" if detail else "")
    )


# Error text that specifically means "this model id is not usable here".
# Deliberately narrow: generic failures must NOT trigger a fallback retry
# (agent backends would re-spend subscription quota).
_UNAVAILABLE_PATTERNS = re.compile(
    r"model[^\n]{0,60}?(not found|does not exist|not available|unavailable|not supported|"
    r"unknown|invalid|is not accessible|no access)"
    r"|(unknown|invalid|unsupported|unrecognized)[^\n]{0,30}?model"
    r"|free[_ ]tier"
    r"|NOT_FOUND",
    re.IGNORECASE,
)


def is_model_unavailable_error(exc: BaseException) -> bool:
    return bool(_UNAVAILABLE_PATTERNS.search(str(exc)))


__all__ = [
    "CATALOG",
    "DEFAULT_CLAUDE_MODEL",
    "DEFAULT_CODEX_MODEL",
    "DEFAULT_GEMINI_MODEL",
    "FALLBACK_CHAINS",
    "ModelEntry",
    "ModelPlan",
    "OFFICIAL_MODEL_DOCS",
    "Pricing",
    "UnknownAgyModelError",
    "VERIFIED_ON",
    "agy_model_label",
    "docs_url_for_backend",
    "env_keys_for",
    "fallback_chain",
    "fallback_notice",
    "get_entry",
    "is_model_unavailable_error",
    "model_unavailable_message",
    "parse_agy_models_output",
    "plan_model",
    "probe_agy_models",
    "probe_available_models",
]
