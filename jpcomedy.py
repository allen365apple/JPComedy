# 最後更新：2026-12-06 18:40（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：setup 可選 ChatGPT／Claude／Google 三家後端與雙語、譯註開關，doctor 只檢查實際選用的後端。
"""Beginner-friendly setup, dependency checks, and interactive translation."""

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from getpass import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Stage -> reasoning effort written by --setup. Translation / pre-pass get
# "high"; post-processing and the lightweight utility agents get "medium".
STAGE_EFFORTS: dict[str, str] = {
    "AGENT_PREPASS_MODEL": "high",
    "AGENT_CHUNK_MODEL": "high",
    "AGENT_POSTPROCESS_MODEL": "medium",
    "AGENT_COMMON_MODEL": "medium",
}

BACKEND_LABELS: dict[str, str] = {
    "codex": "ChatGPT（Codex）",
    "claude": "Claude（Claude Code）",
    "gemini-agy": "Google（Antigravity）",
    "gemini-cli": "Google（Gemini CLI）",
    "gemini-api": "Google（Gemini API，依用量計費）",
}

_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_YES = ("y", "yes", "是", "要", "好")
_NO = ("", "n", "no", "否", "不要")


@dataclass(frozen=True)
class Provider:
    key: str
    label: str
    backend: str
    default_model: str
    aliases: tuple[str, ...]


def providers() -> tuple[Provider, ...]:
    """The three beginner choices; default models come from the model catalog."""
    from services.inference.model_catalog import (
        DEFAULT_CLAUDE_MODEL,
        DEFAULT_CODEX_MODEL,
        DEFAULT_GEMINI_MODEL,
    )

    return (
        Provider("1", "ChatGPT（Codex）", "codex", DEFAULT_CODEX_MODEL,
                 ("chatgpt", "codex", "openai")),
        Provider("2", "Claude（Claude Code）", "claude", DEFAULT_CLAUDE_MODEL,
                 ("claude", "anthropic")),
        Provider("3", "Google（Gemini／Antigravity）", "gemini-agy",
                 DEFAULT_GEMINI_MODEL, ("google", "gemini", "agy", "antigravity")),
    )


def _choose_provider() -> Provider:
    options = providers()
    print("要用哪一家 AI 翻譯？（跟你登入的服務一致）")
    for p in options:
        print(f"  {p.key}. {p.label}")
    answer = input("輸入編號 [1]：").strip().lower() or "1"
    for p in options:
        if answer == p.key or answer in p.aliases:
            return p
    raise ValueError("請輸入 1、2 或 3")


def _validate_model(provider: Provider, model: str) -> str:
    if not _MODEL_NAME.match(model):
        raise ValueError("模型名稱格式不正確（只能有英數字、-、.、_）")
    if provider.backend == "gemini-agy":
        from services.inference.model_catalog import UnknownAgyModelError, agy_model_label

        try:
            agy_model_label(model, "high")
        except UnknownAgyModelError as exc:
            raise ValueError(
                f"Antigravity 不認得模型 {model}；可用 gemini-4-neon 或 gemini-4-hydrogen"
            ) from exc
    return model


def _ask_yes_no(prompt: str) -> bool:
    answer = input(prompt).strip().lower()
    if answer in _YES:
        return True
    if answer in _NO:
        return False
    raise ValueError("請輸入 y 或直接按 Enter")


def _set_env_line(text: str, key: str, value: str) -> str:
    """Replace the uncommented ``KEY=...`` line, or append one."""
    pattern = re.compile(rf"^{re.escape(key)}=.*$", re.MULTILINE)
    line = f"{key}={value}"
    if pattern.search(text):
        return pattern.sub(lambda _m: line, text, count=1)
    return text.rstrip("\n") + f"\n{line}\n"


def build_env_text(
    template: str,
    *,
    api_key: str,
    provider: Provider,
    model: str,
    bilingual: bool,
    annotations: bool,
) -> str:
    text = _set_env_line(template, "ELEVENLABS_API_KEY", api_key)
    for key, effort in STAGE_EFFORTS.items():
        text = _set_env_line(text, key, f"{provider.backend}/{model}/{effort}")
    note = f"# --setup 選擇：{provider.label}，模型 {model}。\n"
    if provider.backend == "gemini-agy":
        note += (
            "# 這裡寫明的模型會照用、不會自動替換。帳號沒有 Neon（不在免費方案）時，\n"
            "# 請把四行的 gemini-4-neon 改成 gemini-4-hydrogen。\n"
        )
    text = re.sub(r"^(?=AGENT_PREPASS_MODEL=)", lambda _m: note, text, count=1, flags=re.MULTILINE)
    text = _set_env_line(text, "SUBTITLE_LAYOUT", "bilingual" if bilingual else "mono")
    return _set_env_line(
        text, "ENABLE_CULTURAL_ANNOTATIONS", "true" if annotations else "false"
    )


def setup(root: Path = ROOT) -> None:
    """Create a local configuration without replacing an existing one."""
    target = root / ".env"
    if target.exists():
        print("已有 .env，保留原設定。請用文字編輯器開啟它調整。")
        return
    key = getpass("貼上 ElevenLabs API Key（輸入不會顯示）：").strip()
    if not key or any(c in key for c in "\r\n\"' "):
        raise ValueError("API Key 不可空白或包含空白、換行、引號")
    provider = _choose_provider()
    model = input(f"{provider.label} 模型名稱 [{provider.default_model}]：").strip()
    model = _validate_model(provider, model or provider.default_model)
    if provider.backend == "gemini-agy" and model == "gemini-4-neon":
        print("提醒：gemini-4-neon 不在免費方案；帳號沒有時請把 .env 裡的 neon 改成 gemini-4-hydrogen。")
    bilingual = _ask_yes_no("要中日雙語字幕嗎（中文下方加小字日文）？[y/N]：")
    annotations = _ask_yes_no("要文化哏譯註嗎（畫面上方加 25 字內註解）？[y/N]：")
    text = build_env_text(
        (root / ".env.example").read_text("utf-8"),
        api_key=key,
        provider=provider,
        model=model,
        bilingual=bilingual,
        annotations=annotations,
    )
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"設定完成：{provider.label}／{model}。金鑰只存在你電腦的 .env。")


def backends_in_use(cfg) -> set[str]:
    """Backends the configured stages actually call (cover is always Codex)."""
    used = {
        str(spec.backend)
        for spec in (
            cfg.agent_prepass_model,
            cfg.agent_chunk_model,
            cfg.agent_postprocess_model,
            cfg.agent_common_model,
        )
    }
    if cfg.enable_cover_generation:
        used.add("codex")
    return used


def _check_backend(backend: str, cfg) -> bool:
    if backend == "codex":
        found = shutil.which("codex")
        if not found:
            print("✗ codex（ChatGPT Codex CLI）尚未安裝")
            return False
        print("✓ codex 已找到")
        result = subprocess.run([found, "login", "status"], capture_output=True, check=False)
        if result.returncode:
            print("✗ 請先執行 codex login 登入")
            return False
        return True
    if backend == "claude":
        ok = True
        if importlib.util.find_spec("claude_agent_sdk") is None:
            print("✗ 缺少 claude-agent-sdk，請在專案資料夾執行 uv sync")
            ok = False
        if shutil.which("claude"):
            print("✓ claude（Claude Code）已找到；若還沒登入，請先執行 claude 依指示登入")
        else:
            print("✗ claude（Claude Code）尚未安裝")
            ok = False
        return ok
    if backend == "gemini-agy":
        if shutil.which("agy"):
            print("✓ agy（Antigravity）已找到；若還沒登入，請先開 Antigravity 登入 Google 帳號")
            return True
        print("✗ agy（Antigravity）尚未安裝")
        return False
    if backend == "gemini-cli":
        if shutil.which("gemini"):
            print("✓ gemini（Gemini CLI）已找到")
            return True
        print("✗ gemini（Gemini CLI）尚未安裝")
        return False
    if backend == "gemini-api":
        if cfg.agent_gemini_api_key:
            print("✓ 已設定 AGENT_GEMINI_API_KEY")
            return True
        print("✗ gemini-api 需要在 .env 設定 AGENT_GEMINI_API_KEY")
        return False
    print(f"✗ 不認得的 AI 後端：{backend}")
    return False


def doctor(cfg=None) -> bool:
    """Check dependencies without running paid transcription or translation."""
    ready = True
    for name in ("ffmpeg", "ffprobe"):
        found = shutil.which(name)
        print(f"{'✓' if found else '✗'} {name} {'已找到' if found else '尚未安裝'}")
        ready = ready and bool(found)
        if found:
            result = subprocess.run(
                [found, "-version"], capture_output=True, check=False
            )
            if result.returncode:
                print(f"✗ {name} 無法啟動，請依 README 設定 ffmpeg-full 的 PATH")
                ready = False
    if shutil.which("ffmpeg"):
        filters = subprocess.run(
            ["ffmpeg", "-hide_banner", "-filters"],
            capture_output=True,
            text=True,
            check=False,
        )
        print(
            "字幕燒錄："
            + ("支援" if "subtitles" in filters.stdout else "需要含 libass 的 FFmpeg")
        )
    if cfg is None:
        from settings import settings as cfg

    if not cfg.elevenlabs_api_key:
        print("✗ 請先執行 --setup 設定 ElevenLabs 金鑰")
        ready = False
    for backend in sorted(backends_in_use(cfg)):
        ready = _check_backend(backend, cfg) and ready
    return ready


def translate(source: str | None) -> None:
    """Confirm service charges before submitting a video through the pipeline."""
    if not doctor():
        raise ValueError("請依 README 完成安裝／登入後再試")
    from settings import settings

    source = source or input("貼上影片網址，或本機影片完整路徑：").strip()
    if not source:
        raise ValueError("請提供影片")
    hint = input("節目、人物或其他翻譯提示（可直接按 Enter）：").strip()
    services = "、".join(
        BACKEND_LABELS.get(b, b) for b in sorted(backends_in_use(settings))
    )
    print(
        "語音辨識使用 ElevenLabs，會依你的帳號方案計費／扣額度；"
        f"翻譯會使用你在 .env 設定的 AI 服務額度：{services}。"
    )
    print("費率請先確認：https://elevenlabs.io/pricing/api")
    if input("確定開始？輸入 YES：").strip() != "YES":
        print("已取消。")
        return
    from project import Project
    from workflow import submit_project

    submit_project(source, hint or None, enable_refine=True, enable_glossary_check=True)
    project = Project.from_source_str(source)
    print(f"字幕完成：{project.finalized_srt_path.resolve()}")
    if input("要再燒成黑底中文字幕影片嗎？[y/N]：").strip().lower() == "y":
        from services.subtitle_burnin import render_project

        ranges = input("日文字卡避讓時段 JSON 路徑（空白＝維持下方）：").strip()
        print(render_project(project.project_path, Path(ranges) if ranges else None))


def main() -> None:
    """Run local onboarding or the interactive translation launcher."""
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description="JPComedy：日本搞笑影片翻譯")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--setup", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("source", nargs="?")
    args = parser.parse_args()
    try:
        if args.setup:
            setup()
        elif args.check:
            if not doctor():
                raise SystemExit(1)
        else:
            translate(args.source)
    except (ValueError, OSError) as exc:
        print(f"無法繼續：{exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
