# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增中日雙語版面、文化譯註排程／ASS／SRT、譯註階段與工作流程開關的測試。
"""Bilingual layout, cultural notes, the annotation stage, and its wiring."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from services.finalize.finalize import (
    ASS_HEADER,
    build_ass_header,
    finalize_and_export,
    japanese_subline,
)
from services.finalize.notes import (
    CulturalNote,
    clean_note_text,
    load_notes,
    save_notes,
    schedule_notes,
)
from services.srt import SrtBlock, parse_srt
from services.subtitle_burnin import (
    ocr_bottom_caption_ranges,
    write_dynamic_black_box_ass,
)

ZH = (
    "1\n00:00:01,000 --> 00:00:03,000\n大家好，我們是千鳥。\n\n"
    "2\n00:00:03,500 --> 00:00:05,000\n特色也太強烈了吧！\n\n"
    "3\n00:00:10,000 --> 00:00:12,000\n-你說什麼\n-沒事\n"
)
JA = (
    "1\n00:00:01,000 --> 00:00:03,000\nどうもー、千鳥です\n\n"
    "2\n00:00:03,500 --> 00:00:05,000\nクセがすごいんじゃ！{笑}\n\n"
    "3\n00:00:10,000 --> 00:00:12,000\n-何て？\n-別に\n"
)


def _blocks(text=ZH):
    return parse_srt(text)


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="bilingual_"))
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        self.zh = self.root / "video.cht.srt"
        self.ja = self.root / "video.ja.srt"
        self.zh.write_text(ZH, encoding="utf-8")
        self.ja.write_text(JA, encoding="utf-8")


class ScheduleNotesTests(unittest.TestCase):
    def test_window_starts_with_anchor_and_respects_min_and_max(self):
        kept, dropped = schedule_notes(
            [CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="千鳥是岡山出身的漫才組合", term="千鳥")],
            _blocks(),
        )
        self.assertEqual(dropped, [])
        self.assertEqual((kept[0].start, kept[0].end), (1.0, 3.5))
        kept, _ = schedule_notes(
            [CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="長", end_timecode="00:00:10,000 --> 00:00:12,000")],
            _blocks(),
        )
        self.assertEqual(kept[0].end, 7.0)  # capped at MAX_NOTE_SECONDS

    def test_overlaps_trim_previous_or_drop_next(self):
        notes = [
            CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="第一則", term="a"),
            CulturalNote(timecode="00:00:03,500 --> 00:00:05,000", note="第二則", term="b"),
        ]
        kept, dropped = schedule_notes(notes, _blocks())
        self.assertEqual([n.note for n in kept], ["第一則", "第二則"])
        self.assertAlmostEqual(kept[0].end, 3.4)
        tight = [
            CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="一", term="a"),
            CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="二", term="b"),
        ]
        kept, dropped = schedule_notes(tight, _blocks())
        self.assertEqual(len(kept), 1)
        self.assertIn("太近", dropped[0][1])

    def test_unknown_anchor_empty_and_duplicate_terms_are_dropped(self):
        notes = [
            CulturalNote(timecode="00:09:00,000 --> 00:09:01,000", note="x"),
            CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="  ", term="t"),
            CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="ok", term="千鳥"),
            CulturalNote(timecode="00:00:10,000 --> 00:00:12,000", note="again", term="千鳥"),
        ]
        kept, dropped = schedule_notes(notes, _blocks())
        self.assertEqual([n.note for n in kept], ["ok"])
        self.assertEqual(len(dropped), 3)

    def test_clean_note_text_strips_prefix_and_truncates(self):
        self.assertEqual(clean_note_text("【註：千鳥是漫才組合】"), "千鳥是漫才組合")
        self.assertEqual(len(clean_note_text("長" * 60)), 40)

    def test_save_and_load_roundtrip_and_corrupt_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".annotations" / "annotations.json"
            kept, dropped = schedule_notes(
                [CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="註解", term="t")], _blocks()
            )
            save_notes(path, kept, dropped, glossary_terms=[{"jp": "千鳥", "zh": "千鳥", "kind": "talent"}])
            self.assertEqual(load_notes(path)[0].note, "註解")
            path.write_text("{oops", encoding="utf-8")
            self.assertEqual(load_notes(path), [])


class FinalizeLayoutTests(TempDirCase):
    def _notes(self):
        kept, _ = schedule_notes(
            [CulturalNote(timecode="00:00:03,500 --> 00:00:05,000", note="大吉的招牌吐槽", term="クセがすごい")],
            _blocks(),
        )
        return kept

    def test_mono_without_notes_is_unchanged(self):
        out = self.root / "out.ass"
        finalize_and_export(self.zh, out)
        text = out.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(ASS_HEADER))
        self.assertNotIn("Style: JA", text)
        self.assertNotIn("Style: Note", text)
        self.assertEqual(build_ass_header(), ASS_HEADER)

    def test_bilingual_adds_small_japanese_line_in_same_event(self):
        out = self.root / "out.ass"
        srt = self.root / "final.srt"
        bi = self.root / "video.cht-ja.srt"
        finalize_and_export(
            self.zh, out, finalized_srt_path=srt, layout="bilingual",
            source_srt_path=self.ja, bilingual_srt_path=bi,
        )
        text = out.read_text(encoding="utf-8")
        self.assertIn("Style: Default,源泉圓體月 M,64,", text)
        self.assertIn("Style: JA,源泉圓體月 M,32,", text)  # 50% of 64
        dialogue = [l for l in text.splitlines() if l.startswith("Dialogue:")]
        self.assertTrue(dialogue[0].endswith("大家好，我們是千鳥\\N{\\rJA}どうもー、千鳥です"))
        # Japanese braces are escaped so they cannot become override tags.
        self.assertIn("クセがすごいんじゃ！｛笑｝", dialogue[1])
        self.assertIn("何て？　別に", dialogue[2])
        # Finalized SRT stays Chinese-only; the bilingual SRT carries both.
        self.assertNotIn("千鳥です", srt.read_text(encoding="utf-8"))
        self.assertIn("大家好，我們是千鳥\nどうもー、千鳥です", bi.read_text(encoding="utf-8"))

    def test_bilingual_without_source_falls_back_to_chinese_only_events(self):
        out = self.root / "out.ass"
        finalize_and_export(self.zh, out, layout="bilingual", source_srt_path=self.root / "missing.srt")
        self.assertNotIn("\\rJA", out.read_text(encoding="utf-8"))

    def test_notes_render_top_on_layer_one_with_note_style(self):
        out = self.root / "out.ass"
        finalize_and_export(self.zh, out, notes=self._notes())
        text = out.read_text(encoding="utf-8")
        style = next(l for l in text.splitlines() if l.startswith("Style: Note"))
        self.assertEqual(style.split(",")[18], "8")  # Alignment 8 = top centre
        self.assertIn("Dialogue: 1,0:00:03.50,0:00:06.00,Note,,0,0,0,,註：大吉的招牌吐槽", text)

    def test_annotation_srt_modes(self):
        notes = self._notes()
        srt = self.root / "final.srt"
        side = self.root / "video.notes.srt"
        finalize_and_export(self.zh, self.root / "a.ass", finalized_srt_path=srt, notes=notes,
                            annotation_srt_mode="separate", notes_srt_path=side)
        self.assertNotIn("註", srt.read_text(encoding="utf-8"))
        self.assertIn("註：大吉的招牌吐槽", side.read_text(encoding="utf-8"))
        side.unlink()
        finalize_and_export(self.zh, self.root / "b.ass", finalized_srt_path=srt, notes=notes,
                            annotation_srt_mode="inline", notes_srt_path=side)
        self.assertIn("特色也太強烈了吧！\n（註：大吉的招牌吐槽）", srt.read_text(encoding="utf-8"))
        self.assertFalse(side.exists())
        finalize_and_export(self.zh, self.root / "c.ass", finalized_srt_path=srt, notes=notes,
                            annotation_srt_mode="skip", notes_srt_path=side)
        self.assertNotIn("註", srt.read_text(encoding="utf-8"))
        self.assertFalse(side.exists())

    def test_invalid_options_raise(self):
        with self.assertRaises(ValueError):
            finalize_and_export(self.zh, self.root / "x.ass", layout="trilingual")
        with self.assertRaises(ValueError):
            finalize_and_export(self.zh, self.root / "x.ass", annotation_srt_mode="popup")

    def test_japanese_subline(self):
        self.assertEqual(japanese_subline("-何て？\n- 別に"), "何て？　別に")


class BurnInProfileTests(TempDirCase):
    def test_dynamic_profile_bilingual_and_notes_do_not_touch_bottom_above(self):
        out = self.root / "dyn.ass"
        kept, _ = schedule_notes(
            [CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="千鳥是漫才組合", term="千鳥")], _blocks()
        )
        ja = {b.timecode: japanese_subline(b.text) for b in parse_srt(JA)}
        text = write_dynamic_black_box_ass(
            self.zh, out, [(0.5, 2.0)], font_size=110, ja_by_timecode=ja, notes=kept
        ).read_text("utf-8")
        styles = {l.split(",")[0]: l.split(",") for l in text.splitlines() if l.startswith("Style:")}
        self.assertEqual(styles["Style: JA"][2], "55")       # 50% of 110
        self.assertEqual(styles["Style: JA"][15], "3")       # opaque box like Chinese
        self.assertEqual(styles["Style: Note"][18], "8")     # top
        self.assertEqual(styles["Style: Bottom"][18], "2")
        self.assertEqual(styles["Style: Above"][18], "2")
        dialogue = [l for l in text.splitlines() if l.startswith("Dialogue:")]
        self.assertIn(",Above,,0,0,230,,", dialogue[0])  # event MarginV pins Above
        self.assertIn(",Bottom,,0,0,52,,", dialogue[1])
        self.assertIn("\\N{\\rJA}どうもー、千鳥です", dialogue[0])
        self.assertTrue(dialogue[-1].startswith("Dialogue: 1,") and ",Note," in dialogue[-1])

    def test_dynamic_profile_mono_header_unchanged(self):
        a = write_dynamic_black_box_ass(self.zh, self.root / "a.ass", [], font_size=110).read_text("utf-8")
        self.assertNotIn("Style: JA", a)
        self.assertNotIn("Style: Note", a)
        self.assertIn(",1\n\n[Events]", a)

    def test_ocr_bottom_caption_ranges(self):
        clues = self.root / "ocr_clues.json"
        clues.write_text(json.dumps({"clues": [
            {"text": "テロップ", "start": 5.0, "end": 9.0, "position": "bottom", "confidence": 0.9, "hits": 2, "persistent": False, "variants": []},
            {"text": "ロゴ", "start": 0.0, "end": 600.0, "position": "bottom", "confidence": 0.9, "hits": 99, "persistent": True, "variants": []},
            {"text": "タイトル", "start": 1.0, "end": 3.0, "position": "top", "confidence": 0.9, "hits": 1, "persistent": False, "variants": []},
        ]}), encoding="utf-8")
        self.assertEqual(ocr_bottom_caption_ranges(clues), [(5.0, 9.0)])


class AnnotateStageTests(TempDirCase):
    def test_annotate_maps_indices_schedules_and_caches(self):
        from services.inference import InferenceResult
        import services.postprocess.annotate as annotate

        out = self.root / ".annotations" / "annotations.json"
        pre_pass = self.root / "pre_pass.json"
        pre_pass.write_text(json.dumps({"summary": "s", "characters": [{"name_jp": "千鳥", "name_zh": "千鳥"}]}), encoding="utf-8")
        reply = json.dumps({
            "annotations": [
                {"index": 2, "term": "クセがすごい", "note": "大吉的招牌吐槽"},
                {"index": 99, "term": "ghost", "note": "不存在"},
            ],
            "glossary_terms": [{"jp": "ノブ", "zh": "信", "kind": "talent", "note": ""}],
        }, ensure_ascii=False)
        captured = {}

        def fake(**kwargs):
            captured.update(kwargs)
            return InferenceResult(text=reply, cost=0.25)

        with patch.object(annotate, "run_inference", side_effect=fake):
            cost = annotate.annotate_subtitles(
                zh_srt_path=self.zh,
                ja_by_timecode={b.timecode: b.text for b in parse_srt(JA)},
                pre_pass_path=pre_pass,
                output_path=out,
                screen_text_digest="- [00:01–00:03 下方] 千鳥",
            )
        self.assertEqual(cost, 0.25)
        self.assertIs(captured["schema"], annotate.AnnotationResult)
        self.assertIn("2 | クセがすごいんじゃ！{笑} | 特色也太強烈了吧！", captured["prompt"])
        self.assertIn("OCR", captured["prompt"])
        self.assertNotIn("<!--", captured["system_prompt"])
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual([n["note"] for n in payload["notes"]], ["大吉的招牌吐槽"])
        self.assertEqual(payload["notes"][0]["timecode"], "00:00:03,500 --> 00:00:05,000")
        self.assertEqual(len(payload["dropped"]), 1)
        self.assertEqual(payload["glossary_terms"][0]["jp"], "ノブ")
        # Cache: an existing artifact skips the model entirely.
        with patch.object(annotate, "run_inference", side_effect=AssertionError("called")):
            self.assertEqual(
                annotate.annotate_subtitles(
                    zh_srt_path=self.zh, ja_by_timecode={}, pre_pass_path=pre_pass, output_path=out
                ),
                0.0,
            )


class WorkflowWiringTests(unittest.TestCase):
    def test_options_gate_annotation_by_flag_or_setting(self):
        from workflow.api import WorkflowOptions
        import workflow.api as api

        with patch.object(api.settings, "enable_cultural_annotations", False):
            self.assertFalse(WorkflowOptions().do_annotate)
            self.assertTrue(WorkflowOptions(enable_annotations=True).do_annotate)
        with patch.object(api.settings, "enable_cultural_annotations", True):
            self.assertTrue(WorkflowOptions().do_annotate)

    def test_resolve_layout(self):
        import workflow.stages.postprocess as stage

        with patch.object(stage.settings, "subtitle_layout", "mono"):
            self.assertEqual(stage.resolve_layout(), "mono")
            self.assertEqual(stage.resolve_layout(True), "bilingual")
        with patch.object(stage.settings, "subtitle_layout", "bilingual"):
            self.assertEqual(stage.resolve_layout(), "bilingual")

    def test_annotated_stage_sits_between_glossary_check_and_finalize(self):
        from project import ProgressStage

        order = list(ProgressStage)
        self.assertEqual(
            order.index(ProgressStage.ANNOTATED),
            order.index(ProgressStage.GLOSSARY_CHECKED) + 1,
        )
        self.assertEqual(order.index(ProgressStage.FINALIZED), order.index(ProgressStage.ANNOTATED) + 1)

    def test_finalize_stage_passes_layout_notes_and_writes_reports(self):
        import workflow.stages.postprocess as stage

        root = Path(tempfile.mkdtemp(prefix="stage_"))
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        project = MagicMock()
        project.id = "demo"
        project.project_path = root
        for name, rel in {
            "glossary_checked_srt_path": "video.cht.glossary_checked.srt",
            "refined_srt_path": "video.cht.refined.srt",
            "translated_path": "video.cht.srt",
            "srt_path": "video.ja.srt",
            "ass_path": "video.cht.ass",
            "finalized_srt_path": "video.cht.finalized.srt",
            "pre_pass_path": ".pre_pass/pre_pass.json",
            "annotations_path": ".annotations/annotations.json",
            "notes_srt_path": "video.notes.srt",
            "bilingual_srt_path": "video.cht-ja.srt",
            "glossary_candidates_json_path": "glossary_candidates.json",
            "glossary_candidates_md_path": "glossary_candidates.md",
            "qa_report_path": "qa_report.md",
            "ocr_clues_path": ".ocr/ocr_clues.json",
            "asr_filter_log_path": ".asr/filtered_segments.json",
        }.items():
            setattr(project, name, root / rel)
        (root / "video.cht.srt").write_text(ZH, encoding="utf-8")
        (root / "video.ja.srt").write_text(JA, encoding="utf-8")
        (root / ".pre_pass").mkdir()
        (root / ".pre_pass" / "pre_pass.json").write_text(json.dumps({
            "summary": "s", "characters": [{"name_jp": "架空コンビ太郎", "name_zh": "架空組合太郎", "role_note": "漫才組合"}],
            "proper_nouns": {}, "glossary": {}, "catchphrases": [], "tone_notes": "", "segment_summaries": [],
        }), encoding="utf-8")
        kept, dropped = schedule_notes(
            [CulturalNote(timecode="00:00:01,000 --> 00:00:03,000", note="千鳥是岡山出身的組合", term="千鳥")], _blocks()
        )
        save_notes(root / ".annotations" / "annotations.json", kept, dropped)
        with patch.object(stage.settings, "subtitle_layout", "mono"), \
             patch.object(stage.settings, "annotation_srt_mode", "separate"):
            stage.finalize_project_subtitles(project, bilingual=True)
        ass = (root / "video.cht.ass").read_text(encoding="utf-8")
        self.assertIn("\\rJA", ass)
        self.assertIn(",Note,", ass)
        self.assertTrue((root / "video.notes.srt").exists())
        self.assertTrue((root / "video.cht-ja.srt").exists())
        self.assertIn("架空組合太郎", (root / "glossary_candidates.md").read_text(encoding="utf-8"))
        report = (root / "qa_report.md").read_text(encoding="utf-8")
        self.assertIn("中日雙語", report)
        self.assertIn("千鳥是岡山出身的組合", report)

    def test_post_finalize_reports_never_raise(self):
        import workflow.stages.postprocess as stage

        project = MagicMock()
        project.finalized_srt_path = Path("/nonexistent/final.srt")
        project.annotations_path = Path("/nonexistent/a.json")
        stage.write_post_finalize_reports(project)  # logs warnings only


class CliTests(unittest.TestCase):
    def test_process_flags_reach_submit_project(self):
        import main as main_module

        with patch.object(main_module, "submit_project") as submit:
            main_module.main(["BV123", "--annotate", "--bilingual"])
        self.assertTrue(submit.call_args.kwargs["enable_annotations"])
        self.assertTrue(submit.call_args.kwargs["bilingual"])
        with patch.object(main_module, "submit_project") as submit:
            main_module.main(["BV123"])
        self.assertFalse(submit.call_args.kwargs["enable_annotations"])
        self.assertFalse(submit.call_args.kwargs["bilingual"])

    def test_restyle_refuses_missing_project_without_writing(self):
        import main as main_module

        with tempfile.TemporaryDirectory() as tmp, \
             patch("services.finalize.finalize_and_export") as finalize:
            main_module.main(["restyle", tmp])
            self.assertEqual(list(Path(tmp).iterdir()), [])
        finalize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
