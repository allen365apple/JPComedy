# 最後更新：2026-12-06 21:00（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增 ASR 幻覺過濾表、漫才停頓切句、mlx-whisper 備援（mock）與轉檔階段的測試。
"""ASR cleanup table, manzai pause segmentation, optional Whisper backend."""

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from services.asr_cleanup import (
    TimedWord,
    apply_asr_cleanup,
    clean_source_blocks,
    collapse_repeats,
    segment_words,
)
from services.srt import SrtBlock, parse_srt


def _b(i, text, start=None):
    start = start if start is not None else i * 2
    return SrtBlock(index=i, timecode=f"00:00:{start:02d},000 --> 00:00:{start + 1:02d},000", text=text)


class HallucinationFilterTests(unittest.TestCase):
    def test_whisper_outro_dropped_only_for_whisper(self):
        blocks = [_b(1, "どうも"), _b(2, "ご視聴ありがとうございました")]
        whisper = clean_source_blocks(blocks, "whisper")
        self.assertEqual([b.text for b in whisper.blocks], ["どうも"])
        self.assertEqual(whisper.removed[0]["rule"], "whisper_outro_thanks")
        eleven = clean_source_blocks(blocks, "elevenlabs")
        self.assertEqual(len(eleven.blocks), 2)

    def test_containing_a_phrase_is_not_enough_to_drop(self):
        blocks = [_b(1, "今日はご視聴ありがとうございましたって言うてたやん")]
        self.assertEqual(len(clean_source_blocks(blocks, "whisper").blocks), 1)

    def test_symbol_and_sound_only_blocks_dropped_for_all_engines(self):
        blocks = [_b(1, "♪〜"), _b(2, "（拍手）"), _b(3, "-(笑)"), _b(4, "はい")]
        result = clean_source_blocks(blocks, "elevenlabs")
        self.assertEqual([b.text for b in result.blocks], ["はい"])
        self.assertEqual([b.index for b in result.blocks], [1])

    def test_runaway_repeats_collapse_but_natural_ones_stay(self):
        self.assertEqual(collapse_repeats("あああああああああああ"), "あああ…")
        self.assertEqual(collapse_repeats("ははは"), "ははは")
        self.assertEqual(collapse_repeats("すごいすごいすごいすごいすごい"), "すごいすごいすごい…")
        result = clean_source_blocks([_b(1, "ぎゃあああああああああ")], "elevenlabs")
        self.assertEqual(result.rewritten[0]["new_text"], "ぎゃあああ…")

    def test_whisper_consecutive_duplicate_loop(self):
        blocks = [_b(i, "そうですね") for i in range(1, 6)]
        result = clean_source_blocks(blocks, "whisper")
        self.assertEqual(len(result.blocks), 2)
        self.assertEqual(len(clean_source_blocks(blocks, "elevenlabs").blocks), 5)

    def test_apply_writes_log_and_never_empties_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = Path(tmp) / "video.ja.srt"
            log = Path(tmp) / ".asr" / "filtered_segments.json"
            srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nどうも\n\n2\n00:00:03,000 --> 00:00:04,000\n♪\n", encoding="utf-8")
            apply_asr_cleanup(srt, log, "elevenlabs")
            self.assertEqual(len(parse_srt(srt.read_text(encoding="utf-8"))), 1)
            self.assertEqual(json.loads(log.read_text(encoding="utf-8"))["removed"][0]["rule"], "symbol_only")
            only_noise = "1\n00:00:01,000 --> 00:00:02,000\n♪\n"
            srt.write_text(only_noise, encoding="utf-8")
            apply_asr_cleanup(srt, log, "elevenlabs")
            self.assertEqual(srt.read_text(encoding="utf-8"), only_noise)


class ManzaiSegmenterTests(unittest.TestCase):
    def test_splits_at_pause_and_never_starts_before_first_word(self):
        words = [
            TimedWord("僕", 0.0, 0.2), TimedWord("な", 0.2, 0.3), TimedWord("、", 0.3, 0.3),
            TimedWord("パン", 0.3, 0.6), TimedWord("屋", 0.6, 0.8),
            TimedWord("なんで", 1.5, 1.8), TimedWord("やねん", 1.8, 2.1),
        ]
        segments = segment_words(words)
        self.assertEqual([s.text for s in segments], ["僕な、パン屋", "なんでやねん"])
        self.assertEqual(segments[1].start, 1.5)  # the tsukkomi is not early
        self.assertLess(segments[0].end, segments[1].start)

    def test_tsukkomi_cue_splits_even_after_short_gap(self):
        words = [
            TimedWord("ボケ", 0.0, 0.5), TimedWord("です", 0.5, 0.8),
            TimedWord("いや", 1.0, 1.2), TimedWord("いや", 1.2, 1.4),
        ]
        self.assertEqual([s.text for s in segment_words(words)], ["ボケです", "いやいや"])
        no_cue = [TimedWord("ボケ", 0.0, 0.5), TimedWord("です", 0.5, 0.8), TimedWord("ね", 1.0, 1.2)]
        self.assertEqual([s.text for s in segment_words(no_cue)], ["ボケですね"])

    def test_max_chars_and_min_display(self):
        words = [TimedWord("あいうえお", i * 0.3, i * 0.3 + 0.3) for i in range(6)]
        segments = segment_words(words)
        self.assertTrue(all(len(s.text) <= 25 for s in segments))
        lone = segment_words([TimedWord("え", 0.0, 0.1)])
        self.assertAlmostEqual(lone[0].end, 0.65)


class WhisperBackendTests(unittest.TestCase):
    def test_missing_mlx_whisper_gives_clear_error(self):
        from services.whisper import WhisperUnavailableError, transcribe_with_mlx_whisper

        with patch.dict(sys.modules, {"mlx_whisper": None}):
            with self.assertRaises(WhisperUnavailableError) as ctx:
                transcribe_with_mlx_whisper(Path("a.ogg"), Path("out.json"), "m")
        self.assertIn("uv pip install mlx-whisper", str(ctx.exception))

    def test_transcribe_writes_marker_payload_and_converts(self):
        from services.whisper import is_whisper_payload, transcribe_with_mlx_whisper, whisper_payload_to_srt

        fake = types.ModuleType("mlx_whisper")
        fake.transcribe = MagicMock(return_value={"segments": [
            {"start": 0.0, "end": 2.1, "text": "僕な、パン屋なんでやねん", "words": [
                {"word": "僕な、", "start": 0.0, "end": 0.3}, {"word": "パン屋", "start": 0.3, "end": 0.8},
                {"word": "なんでやねん", "start": 1.5, "end": 2.1},
            ]},
        ]})
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"mlx_whisper": fake}):
            out = Path(tmp) / ".asr" / "asr.json"
            transcribe_with_mlx_whisper(Path(tmp) / "audio.ogg", out, "mlx-community/whisper-large-v3-turbo")
            payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(is_whisper_payload(payload))
        kwargs = fake.transcribe.call_args.kwargs
        self.assertFalse(kwargs["condition_on_previous_text"])
        self.assertTrue(kwargs["word_timestamps"])
        blocks = parse_srt(whisper_payload_to_srt(payload))
        self.assertEqual([b.text for b in blocks], ["僕な、パン屋", "なんでやねん"])


class TranscriptionStageTests(unittest.TestCase):
    def _project(self, tmp: Path):
        project = MagicMock()
        project.asr_path = tmp / ".asr" / "asr.json"
        project.srt_path = tmp / "video.ja.srt"
        project.audio_path = tmp / ".asr" / "audio.ogg"
        project.asr_filter_log_path = tmp / ".asr" / "filtered_segments.json"
        project.asr_path.parent.mkdir(parents=True)
        return project

    def test_whisper_payload_routes_to_segmenter_then_cleanup(self):
        import workflow.stages.transcription as stage

        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(Path(tmp))
            project.asr_path.write_text(json.dumps({"engine": "mlx-whisper", "segments": [
                {"start": 0.0, "end": 1.0, "text": "どうも", "words": []},
                {"start": 5.0, "end": 6.0, "text": "ご視聴ありがとうございました", "words": []},
            ]}, ensure_ascii=False), encoding="utf-8")
            with patch.object(stage, "convert_file", side_effect=AssertionError("elevenlabs path")), \
                 patch.object(stage.settings, "enable_asr_hallucination_filter", True):
                stage.convert_asr_to_srt(project)
            self.assertEqual([b.text for b in parse_srt(project.srt_path.read_text(encoding="utf-8"))], ["どうも"])
            self.assertTrue(project.asr_filter_log_path.exists())

    def test_elevenlabs_path_unchanged_and_filter_can_be_disabled(self):
        import workflow.stages.transcription as stage

        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(Path(tmp))
            project.asr_path.write_text(json.dumps({"words": []}), encoding="utf-8")

            def fake_convert(src, dst):
                Path(dst).write_text("1\n00:00:01,000 --> 00:00:02,000\n♪\n\n2\n00:00:03,000 --> 00:00:04,000\nはい\n", encoding="utf-8")

            with patch.object(stage, "convert_file", side_effect=fake_convert), \
                 patch.object(stage.settings, "enable_asr_hallucination_filter", False):
                stage.convert_asr_to_srt(project)
            self.assertEqual(len(parse_srt(project.srt_path.read_text(encoding="utf-8"))), 2)
            self.assertFalse(project.asr_filter_log_path.exists())

    def test_run_asr_uses_whisper_when_selected(self):
        import workflow.stages.transcription as stage

        project = MagicMock()
        with patch.object(stage.settings, "asr_backend", "mlx-whisper"), \
             patch("services.whisper.transcribe_with_mlx_whisper") as transcribe, \
             patch.object(stage, "ElevenLabsASR", side_effect=AssertionError("paid API")):
            stage.run_asr(project)
        transcribe.assert_called_once()
        project.add_cost.assert_not_called()


if __name__ == "__main__":
    unittest.main()
