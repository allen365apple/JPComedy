# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增畫面字卡 OCR 線索測試（過濾、合併、快取、優雅略過、prompt 注入）。
"""Screen-text OCR: filtering, merging, caching, graceful skip, prompt use."""

import asyncio
import json
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from services.fixed_glossary import FixedGlossary
from services.media import TimeRange
from services.ocr import (
    OcrLine,
    OcrUnavailableError,
    ScreenTextClue,
    build_clues,
    ensure_screen_text_clues,
    format_clues_for_pre_pass,
    load_clues,
    select_engine,
    slice_clues,
)
from services.ocr.clues import is_meaningful, normalize_text
from services.ocr.engines import TesseractEngine, VisionEngine, parse_tesseract_tsv
from services.srt import SrtBlock
from services.translate.assets import ChunkMediaAssets
from services.translate.chunk.chunk_worker import (
    _build_user_message as build_chunk_user_message,
)
from services.translate.chunk.prompts import (
    SCREEN_TEXT_CLUES_INSTRUCTION as CHUNK_OCR_INSTRUCTION,
)
from services.translate.pre_pass.pre_pass import (
    _build_user_message as build_pre_pass_user_message,
)
from services.translate.pre_pass.prompts import (
    SCREEN_TEXT_CLUES_INSTRUCTION as PRE_PASS_OCR_INSTRUCTION,
)
from services.translate.pre_pass.schema import PrePassResult, SegmentSummary

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


def _line(text, conf=0.9, top=0.8, height=0.06):
    return OcrLine(text=text, confidence=conf, top=top, height=height)


class FakeEngine:
    name = "fake"

    def __init__(self, per_frame=None, raises=None):
        self.per_frame = per_frame
        self.raises = raises
        self.calls = 0

    def recognize(self, images):
        self.calls += 1
        if self.raises:
            raise self.raises
        if self.per_frame is None:
            return [[_line("ミルクボーイ", top=0.5)] for _ in images]
        return [self.per_frame(i) for i in range(len(images))]


class NormalizeAndFilterTests(unittest.TestCase):
    def test_normalize_drops_ocr_spaces_between_cjk(self):
        self.assertEqual(normalize_text(" ミ ル ク  ボーイ "), "ミルクボーイ")
        self.assertEqual(normalize_text("ＭＩＬＫ　BOY"), "MILK BOY")

    def test_filters_low_confidence_tiny_short_symbol_and_clock(self):
        self.assertFalse(is_meaningful(_line("ミルクボーイ", conf=0.3)))
        self.assertFalse(is_meaningful(_line("ミルクボーイ", height=0.01)))
        self.assertFalse(is_meaningful(_line("あ")))
        self.assertFalse(is_meaningful(_line("12:34")))
        self.assertFalse(is_meaningful(_line("!!!・・")))
        self.assertFalse(is_meaningful(_line("TV")))
        self.assertTrue(is_meaningful(_line("駒場")))
        self.assertTrue(is_meaningful(_line("M-1 GRAND PRIX")))


class BuildCluesTests(unittest.TestCase):
    def test_merges_consecutive_frames_into_one_timed_clue(self):
        frames = [
            (0.0, [_line("ミルクボーイ")]),
            (4.0, [_line("ミルクボーイ")]),
            (8.0, [_line("ミルクボーイ")]),
            (12.0, []),
            (16.0, []),
        ]
        clues = build_clues(frames, 4.0)
        self.assertEqual(len(clues), 1)
        self.assertEqual((clues[0].start, clues[0].end), (0.0, 12.0))
        self.assertEqual(clues[0].hits, 3)
        self.assertEqual(clues[0].position, "bottom")

    def test_tolerates_one_missed_frame_but_splits_longer_gaps(self):
        frames = [
            (0.0, [_line("内海崇")]),
            (4.0, []),
            (8.0, [_line("内海崇")]),
            (12.0, []),
            (16.0, []),
            (20.0, [_line("内海崇")]),
        ]
        clues = build_clues(frames, 4.0)
        self.assertEqual([(c.start, c.end) for c in clues], [(0.0, 12.0), (20.0, 24.0)])

    def test_ocr_jitter_variants_merge_and_best_text_wins(self):
        frames = [
            (0.0, [_line("ミルクボーイ駒場", conf=0.95)]),
            (4.0, [_line("ミルクボ一イ駒場", conf=0.6)]),
        ]
        clues = build_clues(frames, 4.0)
        self.assertEqual(len(clues), 1)
        self.assertEqual(clues[0].text, "ミルクボーイ駒場")
        self.assertEqual(clues[0].variants, ["ミルクボ一イ駒場"])

    def test_two_texts_in_one_frame_stay_separate(self):
        frames = [(0.0, [_line("ミルクボーイ", top=0.1), _line("ミルクボーイズ", top=0.8)])]
        self.assertEqual(len(build_clues(frames, 4.0)), 2)

    def test_long_running_text_is_flagged_persistent_not_dropped(self):
        frames = [(i * 4.0, [_line("ぺこぱ", top=0.5)] + ([_line("一瞬の字幕")] if i == 3 else [])) for i in range(12)]
        clues = build_clues(frames, 4.0)
        by_text = {c.text: c for c in clues}
        self.assertTrue(by_text["ぺこぱ"].persistent)
        self.assertFalse(by_text["一瞬の字幕"].persistent)
        self.assertEqual(by_text["ぺこぱ"].position, "middle")


class FormatAndSliceTests(unittest.TestCase):
    CLUES = [
        ScreenTextClue("ぺこぱ", 0, 600, "middle", 0.9, 150, persistent=True),
        ScreenTextClue("松陰寺太勇", 10, 18, "bottom", 0.9, 2),
        ScreenTextClue("シュウペイ", 62, 70, "bottom", 0.9, 2),
        ScreenTextClue("遠い字卡", 300, 304, "top", 0.9, 1),
    ]

    def test_pre_pass_digest_lists_persistent_first_then_time_order(self):
        text = format_clues_for_pre_pass(self.CLUES)
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith("常駐字樣"))
        self.assertIn("ぺこぱ", lines[0])
        self.assertIn("[00:10–00:18 下方] 松陰寺太勇", lines[1])
        self.assertIn("[05:00–05:04 上方] 遠い字卡", lines[3])

    def test_pre_pass_digest_respects_budget(self):
        many = [ScreenTextClue(f"字卡{i:03d}", i, i + 1, "top", 0.9, 1 + (i % 3)) for i in range(400)]
        text = format_clues_for_pre_pass(many)
        self.assertLessEqual(len(text.splitlines()), 162)
        self.assertIn("未列出", text)

    def test_empty_digest(self):
        self.assertEqual(format_clues_for_pre_pass([]), "")

    def test_slice_uses_padding_and_skips_persistent(self):
        selected = slice_clues(self.CLUES, 58.0 + 2.5, 80.0)
        self.assertEqual([c.text for c in selected], ["シュウペイ"])
        self.assertEqual([c.text for c in slice_clues(self.CLUES, 19.5, 30.0)], ["松陰寺太勇"])
        self.assertEqual(slice_clues(self.CLUES, 21.0, 30.0), [])


class EngineSelectionTests(unittest.TestCase):
    def test_off(self):
        self.assertEqual(select_engine("off")[0], None)

    def test_auto_skips_on_non_macos(self):
        with patch("services.ocr.engines.platform.system", return_value="Linux"):
            engine, reason = select_engine("auto")
        self.assertIsNone(engine)
        self.assertIn("tesseract", reason)

    def test_auto_picks_vision_on_macos(self):
        with patch("services.ocr.engines.platform.system", return_value="Darwin"):
            engine, _ = select_engine("auto")
        self.assertIsInstance(engine, VisionEngine)

    def test_explicit_tesseract(self):
        self.assertIsInstance(select_engine("tesseract")[0], TesseractEngine)

    def test_missing_tesseract_raises_unavailable(self):
        with patch("services.ocr.engines.shutil.which", return_value=None):
            with self.assertRaises(OcrUnavailableError):
                TesseractEngine().recognize([Path("x.jpg")])

    def test_vision_without_macos_raises_unavailable(self):
        with patch("services.ocr.engines.platform.system", return_value="Linux"):
            with self.assertRaises(OcrUnavailableError):
                VisionEngine().recognize([Path("x.jpg")])

    def test_parse_tesseract_tsv_groups_words_into_lines(self):
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
        rows = [
            header,
            "1\t1\t0\t0\t0\t0\t0\t0\t1280\t720\t-1\t",
            "5\t1\t1\t1\t1\t1\t100\t600\t50\t40\t90\tミルク",
            "5\t1\t1\t1\t1\t2\t150\t602\t50\t40\t80\tボーイ",
            "5\t1\t2\t1\t1\t1\t100\t50\t50\t30\t70\t駒場",
        ]
        lines = parse_tesseract_tsv("\n".join(rows))
        self.assertEqual(len(lines), 2)
        self.assertEqual(normalize_text(lines[0].text), "ミルクボーイ")
        self.assertAlmostEqual(lines[0].confidence, 0.85)
        self.assertAlmostEqual(lines[0].top, 600 / 720)

    def test_vision_engine_parses_helper_json_and_survives_bad_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            helper = Path(tmp) / "fake_helper"
            helper.write_text(
                "#!/bin/sh\n"
                "printf '[{\"image\":\"a\",\"items\":[{\"text\":\"駒場\",\"confidence\":0.9,\"top\":0.7,\"height\":0.05}]},{\"image\":\"b\",\"items\":[]}]'\n",
                encoding="utf-8",
            )
            helper.chmod(helper.stat().st_mode | stat.S_IEXEC)
            lines = VisionEngine(binary=helper).recognize([Path("a"), Path("b")])
            self.assertEqual(lines[0][0].text, "駒場")
            self.assertEqual(lines[1], [])
            # Wrong item count → every frame empty, never an exception.
            self.assertEqual(
                VisionEngine(binary=helper).recognize([Path("a")]), [[]]
            )


class EnsureCluesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_test_"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.cache = self.tmp / ".ocr"

    def _video(self, seconds=6) -> Path:
        video = self.tmp / "video.mp4"
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
             f"color=c=blue:s=320x240:d={seconds}", "-pix_fmt", "yuv420p",
             str(video)],
            check=True,
        )
        return video

    def test_mode_off_returns_none_without_touching_video(self):
        self.assertIsNone(
            ensure_screen_text_clues(
                self.tmp / "missing.mp4", self.cache, mode="off",
                interval_seconds=4, max_frames=10,
            )
        )
        self.assertFalse(self.cache.exists())

    def test_unavailable_engine_is_graceful(self):
        engine = FakeEngine(raises=OcrUnavailableError("no xcrun"))
        with patch("services.media.MediaProcessor.get_media_duration", return_value=10.0), \
             patch("services.ocr.clues._sample_frames", return_value=[(0.0, Path("a.jpg"))]):
            result = ensure_screen_text_clues(
                self.tmp / "video.mp4", self.cache, mode="auto",
                interval_seconds=4, max_frames=10, engine=engine,
            )
        self.assertIsNone(result)
        self.assertFalse((self.cache / "ocr_clues.json").exists())

    def test_missing_video_is_graceful(self):
        self.assertIsNone(
            ensure_screen_text_clues(
                self.tmp / "missing.mp4", self.cache, mode="auto",
                interval_seconds=4, max_frames=10, engine=FakeEngine(),
            )
        )

    def test_interval_widens_to_respect_max_frames(self):
        from services.ocr.clues import _effective_interval

        self.assertEqual(_effective_interval(3600, 4, 1200), 4.0)
        self.assertEqual(_effective_interval(7200, 4, 1200), 6.0)
        self.assertEqual(_effective_interval(10, 0.1, 100), 0.5)

    @unittest.skipUnless(FFMPEG, "ffmpeg not installed")
    def test_real_ffmpeg_sampling_then_cache_reuse(self):
        video = self._video(6)
        engine = FakeEngine()
        path = ensure_screen_text_clues(
            video, self.cache, mode="auto", interval_seconds=2,
            max_frames=100, engine=engine,
        )
        self.assertEqual(path, self.cache / "ocr_clues.json")
        clues = load_clues(path)
        self.assertEqual(len(clues), 1)
        self.assertEqual(clues[0].text, "ミルクボーイ")
        self.assertEqual(clues[0].start, 0.0)
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(payload["engine"], "fake")
        self.assertGreaterEqual(payload["frame_count"], 3)
        # Second call reuses the cache: the engine is not consulted again.
        again = FakeEngine()
        self.assertEqual(
            ensure_screen_text_clues(
                video, self.cache, mode="auto", interval_seconds=2,
                max_frames=100, engine=again,
            ),
            path,
        )
        self.assertEqual(again.calls, 0)

    @unittest.skipUnless(FFMPEG, "ffmpeg not installed")
    def test_frames_cache_rebuilds_clues_without_ocr(self):
        video = self._video(4)
        ensure_screen_text_clues(
            video, self.cache, mode="auto", interval_seconds=2,
            max_frames=100, engine=FakeEngine(),
        )
        (self.cache / "ocr_clues.json").unlink()
        engine = FakeEngine()
        self.assertIsNotNone(
            ensure_screen_text_clues(
                video, self.cache, mode="auto", interval_seconds=2,
                max_frames=100, engine=engine,
            )
        )
        self.assertEqual(engine.calls, 0)

    @unittest.skipUnless(FFMPEG, "ffmpeg not installed")
    def test_all_empty_ocr_is_not_cached(self):
        video = self._video(4)
        result = ensure_screen_text_clues(
            video, self.cache, mode="auto", interval_seconds=2,
            max_frames=100, engine=FakeEngine(per_frame=lambda i: []),
        )
        self.assertIsNone(result)
        self.assertFalse((self.cache / "frames.json").exists())

    def test_corrupt_clue_file_loads_as_empty(self):
        self.cache.mkdir(parents=True)
        bad = self.cache / "ocr_clues.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assertEqual(load_clues(bad), [])
        self.assertEqual(load_clues(None), [])


def _block(index, start, end, text):
    return SrtBlock(index=index, timecode=f"{start} --> {end}", text=text)


class PromptInjectionTests(unittest.TestCase):
    def _pre_pass(self):
        return PrePassResult(
            summary="s", characters=[], proper_nouns={}, glossary={},
            catchphrases=[], tone_notes="t",
            segment_summaries=[SegmentSummary(from_index=1, to_index=1, summary="seg")],
        )

    def _assets(self):
        return ChunkMediaAssets(
            video_path=Path("video.mp4"),
            time_range=TimeRange(start_seconds=58.0, end_seconds=70.0),
            audio=None, frames=[], manifest_path=Path("chunk.json"),
            response_dir=Path("."),
        )

    def test_pre_pass_message_includes_ocr_section_only_when_given(self):
        chunk = [_block(1, "00:00:01,000", "00:00:03,000", "こんにちは")]
        args = ("desc", None, None, None, FixedGlossary(), False, "SRT", [chunk], [])
        self.assertNotIn("OCR 線索", build_pre_pass_user_message(*args))
        message = build_pre_pass_user_message(*args, screen_text_context="- [00:10–00:18 下方] 松陰寺太勇")
        self.assertIn("【畫面字卡／名牌 OCR 線索", message)
        self.assertIn("松陰寺太勇", message)
        self.assertLess(message.index("OCR 線索"), message.index("【Chunk 邊界】"))

    def test_chunk_message_injects_only_overlapping_clues(self):
        chunk = [_block(1, "00:01:00,000", "00:01:02,000", "どうも")]
        clues = [
            ScreenTextClue("シュウペイ", 62, 70, "bottom", 0.9, 2),
            ScreenTextClue("範囲外", 300, 304, "top", 0.9, 1),
        ]
        message = build_chunk_user_message(
            chunk, 0, 1, self._pre_pass(), self._assets(), screen_text_clues=clues
        )
        self.assertIn("シュウペイ", message)
        self.assertNotIn("範囲外", message)
        plain = build_chunk_user_message(chunk, 0, 1, self._pre_pass(), self._assets())
        self.assertNotIn("OCR 線索", plain)

    def test_instruction_blocks_loaded_without_maintenance_header(self):
        for text in (PRE_PASS_OCR_INSTRUCTION, CHUNK_OCR_INSTRUCTION):
            self.assertTrue(text.startswith("### ON-SCREEN TEXT CLUES"))
            self.assertNotIn("<!--", text)

    def test_chunk_worker_appends_ocr_instruction_when_clues_present(self):
        import services.translate.chunk.chunk_worker as cw
        from services.inference import InferenceResult
        from settings import ModelSpec

        tmp = Path(tempfile.mkdtemp(prefix="ocr_chunk_"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        assets = self._assets().model_copy(update={"response_dir": tmp, "manifest_path": tmp / "m.json", "video_path": tmp / "video.mp4"})
        chunk = [_block(1, "00:01:00,000", "00:01:02,000", "どうも")]
        captured = {}

        def fake_run_inference(**kwargs):
            captured.update(kwargs)
            return InferenceResult(text="1\n00:01:00,000 --> 00:01:02,000\n你好\n", cost=0.0)

        with patch.object(cw, "run_inference", side_effect=fake_run_inference), \
             patch.object(cw.settings, "agent_chunk_model", ModelSpec(backend="gemini-api", model="m")):
            asyncio.run(cw.translate_chunk(
                assets, chunk, 0, 1, self._pre_pass(),
                screen_text_clues=[ScreenTextClue("シュウペイ", 62, 70, "bottom", 0.9, 2)],
            ))
        self.assertIn("ON-SCREEN TEXT CLUES", captured["system_prompt"])
        self.assertIn("シュウペイ", captured["prompt"])


class FacadeAndWorkflowWiringTests(unittest.TestCase):
    def test_make_translation_request_includes_clue_path_when_present(self):
        from workflow.stages.translation import make_translation_request

        project = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            clues = Path(tmp) / "ocr_clues.json"
            project.ocr_clues_path = clues
            project.official_subtitle_path = Path(tmp) / "none.srt"
            for attr in ("srt_path", "video_path", "audio_path", "translated_path",
                         "pre_pass_path", "pre_pass_cache_dir", "chunks_cache_dir"):
                setattr(project, attr, Path(tmp) / attr)
            project.translation_hint = None
            project.source_metadata_context.return_value = None
            project.parent_pre_pass_context.return_value = None
            self.assertIsNone(make_translation_request(project).screen_text_clues_path)
            clues.write_text("{}", encoding="utf-8")
            self.assertEqual(make_translation_request(project).screen_text_clues_path, clues)

    def test_stage_runs_ocr_before_pre_pass_and_never_raises(self):
        import workflow.stages.translation as stage

        project = MagicMock()
        order = []
        with patch.object(stage, "ensure_screen_text_clues", side_effect=lambda *a, **k: order.append("ocr")), \
             patch.object(stage, "make_translation_request", return_value=MagicMock()), \
             patch.object(stage, "Translate") as translate_cls:
            translate_cls.return_value.run_pre_pass.side_effect = lambda req: order.append("pre") or MagicMock(total_cost=0.0)
            stage.run_pre_pass(project)
        self.assertEqual(order, ["ocr", "pre"])


if __name__ == "__main__":
    unittest.main()
