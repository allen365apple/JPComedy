# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增畫面字卡 OCR 引擎（macOS Vision 輔助程式、Tesseract）與自動偵測。
"""Local OCR engines for on-screen telops and nameplates.

Every engine maps ``list[image path] -> list[list[OcrLine]]`` (one inner list
per image, same order). Engines never raise for a single unreadable image —
they return an empty list for it — but may raise ``OcrUnavailableError`` when
the engine itself cannot run, which the caller turns into a graceful skip.

- ``VisionEngine`` (macOS): compiles ``ocr_vision.m`` once with ``xcrun clang``
  into ``~/.cache/owarai-grillmaster/`` (keyed by the source hash) and runs it
  in batches. Needs the Xcode Command Line Tools; no Python dependency.
- ``TesseractEngine`` (any OS): the ``tesseract`` CLI with the ``jpn`` pack.
  Slower and weaker on stylized telops, so ``auto`` never picks it.
"""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from loguru import logger

_VISION_SOURCE = Path(__file__).with_name("ocr_vision.m")
_VISION_BATCH = 40
_BATCH_TIMEOUT_SECONDS = 600
_TESSERACT_TIMEOUT_SECONDS = 60


class OcrUnavailableError(RuntimeError):
    """The requested OCR engine cannot run on this machine."""


@dataclass(frozen=True)
class OcrLine:
    """One recognized text line; geometry normalized to the frame (top-left)."""

    text: str
    confidence: float
    top: float
    height: float


class OcrEngine(Protocol):
    name: str

    def recognize(self, images: list[Path]) -> list[list[OcrLine]]: ...


def _cache_root() -> Path:
    return Path.home() / ".cache" / "owarai-grillmaster"


class VisionEngine:
    """macOS Vision via a tiny compiled Objective-C helper."""

    name = "vision"

    def __init__(self, binary: Path | None = None):
        self._binary = binary

    @staticmethod
    def is_platform_supported() -> bool:
        return platform.system() == "Darwin"

    def _ensure_binary(self) -> Path:
        if self._binary is not None:
            return self._binary
        if not self.is_platform_supported():
            raise OcrUnavailableError("macOS Vision is only available on macOS")
        digest = hashlib.sha256(_VISION_SOURCE.read_bytes()).hexdigest()[:12]
        target = _cache_root() / f"ocr_vision-{digest}"
        if not target.exists():
            if shutil.which("xcrun") is None:
                raise OcrUnavailableError(
                    "xcrun not found; install Xcode Command Line Tools "
                    "(xcode-select --install) to enable Vision OCR"
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            command = [
                "xcrun", "clang", "-fobjc-arc", "-O2",
                "-framework", "Foundation", "-framework", "Vision",
                "-framework", "ImageIO", "-framework", "CoreGraphics",
                str(_VISION_SOURCE), "-o", str(target),
            ]
            result = subprocess.run(
                command, capture_output=True, text=True, timeout=180
            )
            if result.returncode != 0 or not target.exists():
                raise OcrUnavailableError(
                    f"compiling the Vision OCR helper failed: "
                    f"{result.stderr.strip()[:300]}"
                )
            logger.info(f"[ocr] Compiled Vision OCR helper: {target}")
        self._binary = target
        return target

    def recognize(self, images: list[Path]) -> list[list[OcrLine]]:
        binary = self._ensure_binary()
        out: list[list[OcrLine]] = []
        for start in range(0, len(images), _VISION_BATCH):
            batch = images[start:start + _VISION_BATCH]
            out.extend(self._run_batch(binary, batch))
        return out

    def _run_batch(self, binary: Path, batch: list[Path]) -> list[list[OcrLine]]:
        try:
            result = subprocess.run(
                [str(binary), *map(str, batch)],
                capture_output=True,
                text=True,
                timeout=_BATCH_TIMEOUT_SECONDS,
            )
            payload = json.loads(result.stdout) if result.returncode == 0 else None
        except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as e:
            logger.warning(f"[ocr] Vision batch failed ({e}); frames left empty")
            payload = None
        if not isinstance(payload, list) or len(payload) != len(batch):
            if payload is not None:
                logger.warning("[ocr] Vision helper returned a mismatched batch")
            return [[] for _ in batch]
        return [_parse_vision_items(entry) for entry in payload]


def _parse_vision_items(entry: object) -> list[OcrLine]:
    if not isinstance(entry, dict):
        return []
    lines: list[OcrLine] = []
    for item in entry.get("items") or []:
        try:
            lines.append(
                OcrLine(
                    text=str(item["text"]),
                    confidence=float(item.get("confidence", 0.0)),
                    top=float(item.get("top", 0.0)),
                    height=float(item.get("height", 0.0)),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return lines


class TesseractEngine:
    """Tesseract CLI (``jpn`` pack, sparse-text page segmentation)."""

    name = "tesseract"

    def __init__(self, languages: str | None = None):
        self._languages = languages

    def _languages_or_raise(self) -> str:
        if self._languages is not None:
            return self._languages
        if shutil.which("tesseract") is None:
            raise OcrUnavailableError("tesseract is not installed")
        result = subprocess.run(
            ["tesseract", "--list-langs"], capture_output=True, text=True,
            timeout=30,
        )
        available = set(result.stdout.split()) | set(result.stderr.split())
        if "jpn" not in available:
            raise OcrUnavailableError(
                "tesseract has no 'jpn' language pack installed"
            )
        self._languages = "jpn+jpn_vert" if "jpn_vert" in available else "jpn"
        return self._languages

    def recognize(self, images: list[Path]) -> list[list[OcrLine]]:
        languages = self._languages_or_raise()
        out: list[list[OcrLine]] = []
        for image in images:
            try:
                result = subprocess.run(
                    ["tesseract", str(image), "stdout", "-l", languages,
                     "--psm", "11", "tsv"],
                    capture_output=True,
                    text=True,
                    timeout=_TESSERACT_TIMEOUT_SECONDS,
                )
                out.append(
                    parse_tesseract_tsv(result.stdout)
                    if result.returncode == 0
                    else []
                )
            except (subprocess.TimeoutExpired, OSError) as e:
                logger.warning(f"[ocr] tesseract failed on {image.name}: {e}")
                out.append([])
        return out


def parse_tesseract_tsv(tsv: str) -> list[OcrLine]:
    """Group Tesseract word rows into lines with normalized geometry."""
    rows = [line.split("\t") for line in tsv.splitlines()]
    if not rows or len(rows[0]) < 12:
        return []
    header = rows[0]
    try:
        col = {name: header.index(name) for name in (
            "level", "block_num", "par_num", "line_num", "top", "height",
            "conf", "text",
        )}
    except ValueError:
        return []
    page_height = 0
    grouped: dict[tuple[str, str, str], list[list[str]]] = {}
    for row in rows[1:]:
        if len(row) < len(header):
            continue
        if row[col["level"]] == "1":
            page_height = int(row[col["height"]] or 0)
            continue
        if row[col["level"]] != "5" or not row[col["text"]].strip():
            continue
        key = (row[col["block_num"]], row[col["par_num"]], row[col["line_num"]])
        grouped.setdefault(key, []).append(row)
    if page_height <= 0:
        return []
    lines: list[OcrLine] = []
    for words in grouped.values():
        confidences = [max(0.0, float(w[col["conf"]])) for w in words]
        tops = [int(w[col["top"]]) for w in words]
        bottoms = [int(w[col["top"]]) + int(w[col["height"]]) for w in words]
        lines.append(
            OcrLine(
                text=" ".join(w[col["text"]].strip() for w in words),
                confidence=sum(confidences) / len(confidences) / 100.0,
                top=min(tops) / page_height,
                height=(max(bottoms) - min(tops)) / page_height,
            )
        )
    return lines


def select_engine(mode: str) -> tuple[OcrEngine | None, str]:
    """Resolve the ``SCREEN_OCR`` setting to an engine, or (None, reason).

    ``auto`` only picks Vision (fast, good on telops); Tesseract must be
    requested explicitly. Availability problems surface later as
    ``OcrUnavailableError`` from ``recognize`` (e.g. missing Xcode CLT).
    """
    if mode == "off":
        return None, "SCREEN_OCR=off"
    if mode in ("auto", "vision"):
        if VisionEngine.is_platform_supported():
            return VisionEngine(), "macOS Vision"
        if mode == "vision":
            return None, "SCREEN_OCR=vision but this machine is not macOS"
        return None, (
            "no automatic OCR engine on this platform (macOS Vision only); "
            "set SCREEN_OCR=tesseract to use an installed Tesseract"
        )
    if mode == "tesseract":
        return TesseractEngine(), "tesseract"
    return None, f"unknown SCREEN_OCR value {mode!r}"
