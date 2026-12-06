# 最後更新：2026-12-06 18:12（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：run_inference 依模型目錄處理預設模型的 Neon→Hydrogen 自動退回與「模型不存在」清楚錯誤。
"""Unified model-inference layer.

`run_inference` is the single entry point; it dispatches to a concrete backend
(Gemini API / Gemini CLI / Codex CLI / Claude Agent SDK). See `base.py` for the
call contract — `schema`, `cwd`, and `audio` parameterize one call rather than
splitting it into separate "agentic" and "inference" functions.
"""

from __future__ import annotations

import tempfile
from contextlib import contextmanager, nullcontext
from pathlib import Path

from loguru import logger
from pydantic import BaseModel

from .base import (
    Backend,
    InferenceError,
    InferenceNotInstalledError,
    UnsupportedMediaError,
    backend_supports_audio,
    is_agent_backend,
    is_gemini_backend,
    truncate_middle,
)
from .result import InferenceResult
from .schema_enforce import (
    SchemaValidationError,
    enforce_schema,
    schema_instruction,
)
from .codex import (
    CodexInvocationError,
    CodexNotInstalledError,
    run_codex_exec,
)
from .claude_sdk import (
    ClaudeSDKExecError,
    ClaudeSDKNotInstalledError,
    ClaudeSDKRateLimitError,
    run_claude_sdk_exec,
)
from .gemini_api import GeminiApiError, run_gemini_api
from .gemini_cli import (
    GeminiCliError,
    GeminiCliNotInstalledError,
    GeminiCliQuotaError,
    run_gemini_cli,
)
from .gemini_agy import (
    GeminiAgyError,
    GeminiAgyNotInstalledError,
    GeminiAgyQuotaError,
    run_gemini_agy,
)
from . import model_catalog

__all__ = [
    "Backend",
    "InferenceError",
    "InferenceNotInstalledError",
    "InferenceResult",
    "SchemaValidationError",
    "UnsupportedMediaError",
    "backend_supports_audio",
    "is_agent_backend",
    "is_gemini_backend",
    "run_inference",
    "run_codex_exec",
    "run_claude_sdk_exec",
    "run_gemini_api",
    "run_gemini_cli",
    "run_gemini_agy",
    "CodexInvocationError",
    "CodexNotInstalledError",
    "ClaudeSDKExecError",
    "ClaudeSDKNotInstalledError",
    "ClaudeSDKRateLimitError",
    "GeminiApiError",
    "GeminiCliError",
    "GeminiCliNotInstalledError",
    "GeminiCliQuotaError",
    "GeminiAgyError",
    "GeminiAgyNotInstalledError",
    "GeminiAgyQuotaError",
    "ModelUnavailableError",
]


class ModelUnavailableError(InferenceError):
    """The configured model id cannot be used on this backend/account.

    The message names the ``AGENT_*_MODEL`` key(s) to edit and links the
    provider's official model list.
    """


_STAGE_SPEC_ENV_KEYS = {
    "agent_prepass_model": "AGENT_PREPASS_MODEL",
    "agent_chunk_model": "AGENT_CHUNK_MODEL",
    "agent_postprocess_model": "AGENT_POSTPROCESS_MODEL",
    "agent_common_model": "AGENT_COMMON_MODEL",
}


def _stage_specs() -> dict[str, object]:
    from settings import settings

    return {
        env: getattr(settings, name) for name, env in _STAGE_SPEC_ENV_KEYS.items()
    }


def _is_user_pinned(backend: Backend, model: str | None) -> bool:
    """True when the user explicitly configured this backend/model in .env
    (or Settings kwargs). Explicit choices are never swapped by fallback."""
    from settings import settings

    explicit = settings.model_fields_set
    for name in _STAGE_SPEC_ENV_KEYS:
        spec = getattr(settings, name)
        if (
            name in explicit
            and spec.backend == backend.value
            and spec.model == model
        ):
            return True
    return False


def _plan_model(backend: Backend, model: str | None) -> model_catalog.ModelPlan:
    from settings import settings

    return model_catalog.plan_model(
        backend.value,
        model,
        pinned=_is_user_pinned(backend, model),
        fallback_override=settings.gemini_model_fallbacks,
        probe=settings.enable_local_model_probe,
    )


@contextmanager
def _working_dir(cwd: Path | None):
    """Yield `cwd`, or a throwaway temp dir when none is supplied."""
    if cwd is not None:
        yield cwd
    else:
        with tempfile.TemporaryDirectory(prefix="inference_") as tmp:
            yield Path(tmp)


def _dispatch(
    *,
    backend: Backend,
    prompt: str,
    system_prompt: str | None = None,
    cwd: Path | None = None,
    images: list[Path] | None = None,
    audio: list[Path] | None = None,
    schema: type[BaseModel] | None = None,
    model: str | None = None,
    reasoning_effort: str = "high",
    output_last_message_path: Path | None = None,
    timeout: int | None = None,
    web_search: bool = False,
) -> InferenceResult:
    """One backend call with an already-resolved model (see `run_inference`).

    Two shapes only:

    * **gemini-api** enforces a schema natively (`response_json_schema`) and is
      the sole metered backend, so it has its own branch.
    * **gemini-cli / gemini-agy / codex / claude** are single-shot text
      generators. Schema handling is identical for all four and lives HERE (not
      in the backends): the JSON-Schema instruction is appended once and
      `enforce_schema` runs the shared validate-and-repair loop. Each backend's
      only job is `prompt → text`.

    See `services.inference.base` for the full contract. When `schema` is given
    the result `.text` is guaranteed-parseable JSON for that model.
    """

    if audio and not backend_supports_audio(backend):
        raise UnsupportedMediaError(
            f"backend {backend.value!r} cannot ingest audio "
            f"({len(audio)} file(s) given)"
        )

    if is_gemini_backend(backend) and not model:
        raise InferenceError(
            f"backend {backend.value!r} requires an explicit model"
        )

    if web_search and not is_agent_backend(backend):
        raise InferenceError(
            f"backend {backend.value!r} has no built-in web-search tool"
        )

    # gemini-api: native schema + metered cost + raw system_instruction.
    if backend == Backend.GEMINI_API:
        result = run_gemini_api(
            prompt=prompt,
            system_prompt=system_prompt,
            images=images,
            audio=audio,
            schema=schema,
            model=model,
            reasoning_effort=reasoning_effort,
            timeout=timeout,
        )
    else:
        # Prompt-based backends (gemini-cli / codex / claude): one concatenated
        # prompt, schema (if any) enforced uniformly via enforce_schema below.
        full_prompt = (
            f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        )
        # codex/claude need a working dir for their file tools; the gemini CLI is
        # an agent too but manages its own media tempdir, so it gets no work dir.
        needs_workdir = backend in (Backend.CODEX, Backend.CLAUDE)
        work_ctx = _working_dir(cwd) if needs_workdir else nullcontext(None)
        with work_ctx as work:

            def invoke_once(p: str) -> tuple[str, int]:
                if backend == Backend.GEMINI_CLI:
                    cli = run_gemini_cli(
                        p,
                        model=model,
                        media_files=[*(audio or []), *(images or [])],
                        cwd=cwd,
                        timeout=timeout,
                        web_search=web_search,
                    )
                    return cli.response, cli.requests
                if backend == Backend.GEMINI_AGY:
                    # agy cannot ingest audio (capability-gated above); it sees
                    # images only, and the prompt is staged to a file. model +
                    # effort are mapped to agy's --model string inside the wrapper.
                    agy = run_gemini_agy(
                        p,
                        model=model,
                        reasoning_effort=reasoning_effort,
                        images=images,
                        cwd=cwd,
                        timeout=timeout,
                    )
                    return agy.response, agy.requests
                runner = (
                    run_codex_exec
                    if backend == Backend.CODEX
                    else run_claude_sdk_exec
                )
                text = runner(
                    prompt=p,
                    cwd=work,
                    images=images,
                    model=model,
                    reasoning_effort=reasoning_effort,
                    output_last_message_path=output_last_message_path,
                    timeout=timeout,
                    web_search=web_search,
                )
                return text, 1

            if schema is None:
                text, requests = invoke_once(full_prompt)
            else:
                text, requests = enforce_schema(
                    invoke_once,
                    schema=schema,
                    base_prompt=full_prompt + schema_instruction(schema),
                )
        result = InferenceResult(text=text, cost=0.0, requests=requests)

    return result


def run_inference(
    *,
    backend: Backend,
    prompt: str,
    system_prompt: str | None = None,
    cwd: Path | None = None,
    images: list[Path] | None = None,
    audio: list[Path] | None = None,
    schema: type[BaseModel] | None = None,
    model: str | None = None,
    reasoning_effort: str = "high",
    output_last_message_path: Path | None = None,
    timeout: int | None = None,
    web_search: bool = False,
) -> InferenceResult:
    """Run `prompt` through `backend`, returning an `InferenceResult`.

    ``web_search=True`` ensures the backend's built-in web tools are enabled
    for this call (agent backends only): codex gets ``tools.web_search=true``,
    gemini-cli gets the web tools allow-listed in its policy, and
    claude/gemini-agy already expose them under their permission bypass.

    Model selection goes through ``model_catalog``: a model the user pinned
    in ``.env`` runs as-is; a repo default with a fallback chain (Neon ->
    Hydrogen) is switched when the local ``agy models`` probe lacks it, or
    retried on the next fallback when the backend reports the model as
    unavailable. A model-unavailable failure with no fallback left raises
    ``ModelUnavailableError`` naming the ``AGENT_*_MODEL`` key to edit.
    """
    backend = Backend(backend)
    plan = _plan_model(backend, model)
    current = plan.model
    remaining = list(plan.fallbacks)
    while True:
        try:
            result = _dispatch(
                backend=backend,
                prompt=prompt,
                system_prompt=system_prompt,
                cwd=cwd,
                images=images,
                audio=audio,
                schema=schema,
                model=current,
                reasoning_effort=reasoning_effort,
                output_last_message_path=output_last_message_path,
                timeout=timeout,
                web_search=web_search,
            )
            break
        except (UnsupportedMediaError, SchemaValidationError):
            raise
        except Exception as exc:
            if current is None or not model_catalog.is_model_unavailable_error(exc):
                raise
            if remaining and not plan.pinned:
                nxt = remaining.pop(0)
                logger.warning(
                    model_catalog.fallback_notice(
                        backend.value, current, nxt, f"後端回報模型不可用（{str(exc)[-200:]}）"
                    )
                )
                current = nxt
                continue
            keys = model_catalog.env_keys_for(backend.value, model, _stage_specs())
            raise ModelUnavailableError(
                model_catalog.model_unavailable_message(
                    backend.value, current, keys, str(exc)
                )
            ) from exc

    # ONE final-message log site for every backend. Each backend's only job is
    # `prompt -> text`; logging (with middle-truncation so large SRT/JSON output
    # doesn't flood the log) lives here, not duplicated and diverging per backend.
    logger.debug(
        f"{backend.value} final message:\n{truncate_middle(result.text)}"
    )
    return result
