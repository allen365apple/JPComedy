# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增本地詞庫候選與 QA 報告的測試（只寫本專案檔、不碰共用詞庫）。
"""Local glossary candidates and the QA report."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services.finalize.notes import CulturalNote
from services.finalize.qa_report import analyze_blocks, build_qa_report
from services.fixed_glossary import FixedGlossary, TalentUnit
from services.fixed_glossary.candidates import (
    build_glossary_candidates,
    write_glossary_candidates,
)
from services.srt import parse_srt

GLOSSARY = FixedGlossary(
    talents=(
        TalentUnit(group=(["千鳥"], "千鳥"), members=((["ノブ"], "信"),)),
    ),
    others=((["M-1グランプリ"], "M-1 大賽"),),
)

PRE_PASS = {
    "summary": "s",
    "characters": [
        {"name_jp": "ノブ", "name_zh": "信", "role_note": "千鳥成員"},
        {"name_jp": "架空太郎", "name_zh": "架空太郎", "role_note": "新人"},
    ],
    "proper_nouns": {"エムワン": "M-1", "M-1グランプリ": "M-1 大獎賽"},
    "glossary": {"ネタ合わせ": "對段子"},
    "catchphrases": [],
    "tone_notes": "",
    "segment_summaries": [],
}


class BuildCandidatesTests(unittest.TestCase):
    def test_new_terms_conflicts_and_known_entries(self):
        candidates = build_glossary_candidates(
            PRE_PASS,
            GLOSSARY,
            ja_text="架空太郎です。ネタ合わせしよう。架空太郎！",
            zh_text="我是架空太郎。來對段子吧",
            ocr_texts=["架空太郎"],
        )
        by_jp = {c.jp: c for c in candidates}
        self.assertNotIn("ノブ", by_jp)  # same rendering as the glossary
        self.assertEqual(by_jp["M-1グランプリ"].status, "conflict")
        self.assertEqual(by_jp["M-1グランプリ"].existing_zh, "M-1 大賽")
        self.assertEqual(candidates[0].jp, "M-1グランプリ")  # conflicts first
        taro = by_jp["架空太郎"]
        self.assertEqual((taro.kind, taro.ja_occurrences, taro.zh_occurrences), ("talent", 2, 1))
        self.assertTrue(taro.ocr_seen)
        self.assertEqual(by_jp["ネタ合わせ"].kind, "term")

    def test_extra_terms_merge_and_short_or_empty_entries_skip(self):
        candidates = build_glossary_candidates(
            {"characters": [], "proper_nouns": {"あ": "啊", "空": ""}, "glossary": {}},
            GLOSSARY,
            extra_terms=[
                {"jp": "架空太郎", "zh": "架空太郎", "kind": "talent", "note": "註"},
                {"jp": "ｶｸｳﾀﾛｳ", "zh": "架空太郎", "kind": "weird"},
            ],
        )
        self.assertEqual(len(candidates), 2)
        self.assertEqual({c.kind for c in candidates}, {"talent", "term"})
        self.assertTrue(all(c.sources == ["annotations"] for c in candidates))

    def test_no_pre_pass_yields_no_candidates(self):
        self.assertEqual(build_glossary_candidates(None, GLOSSARY), [])


class WriteCandidatesTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="cand_"))
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        (self.root / ".pre_pass").mkdir()
        (self.root / ".pre_pass" / "pre_pass.json").write_text(
            json.dumps(PRE_PASS, ensure_ascii=False), encoding="utf-8"
        )
        (self.root / ".glossary").mkdir()
        (self.root / ".glossary" / "snapshot.json").write_text(
            json.dumps({"source": "owner/jpcomedy-glossary", "revision": "abc123def4567890"}),
            encoding="utf-8",
        )

    def test_writes_project_local_files_with_patch_and_review_sheet(self):
        json_path = self.root / "glossary_candidates.json"
        md_path = self.root / "glossary_candidates.md"
        with patch("services.fixed_glossary.sync.latest_remote", side_effect=AssertionError("network")):
            write_glossary_candidates(
                project_id="demo", project_dir=self.root,
                pre_pass_path=self.root / ".pre_pass" / "pre_pass.json",
                ja_srt_path=None, zh_srt_path=None,
                json_path=json_path, md_path=md_path, glossary=GLOSSARY,
            )
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertIn("不會推到共用詞庫", payload["about"])
        self.assertEqual(payload["compared_against"]["source"], "owner/jpcomedy-glossary")
        patch_ = payload["fixed_glossary_patch"]
        self.assertEqual(patch_["talents"][0]["members"][0]["zh"], "架空太郎")
        self.assertTrue(all(o["jp"] != ["M-1グランプリ"] for o in patch_["others"]))  # conflicts stay out
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("⚠️ 譯法不同", md)
        self.assertIn("開啟漫才詞庫管理", md)
        self.assertIn("abc123def456", md)

    def test_does_not_touch_the_bundled_glossary(self):
        from services.fixed_glossary.fixed_glossary import FIXED_GLOSSARY_PATH

        before = FIXED_GLOSSARY_PATH.read_bytes()
        write_glossary_candidates(
            project_id="demo", project_dir=self.root,
            pre_pass_path=self.root / ".pre_pass" / "pre_pass.json",
            ja_srt_path=None, zh_srt_path=None,
            json_path=self.root / "c.json", md_path=self.root / "c.md",
        )
        self.assertEqual(FIXED_GLOSSARY_PATH.read_bytes(), before)


SRT = (
    "1\n00:00:01,000 --> 00:00:01,300\n太短\n\n"
    "2\n00:00:02,000 --> 00:00:10,000\n顯示太久\n\n"
    "3\n00:00:11,000 --> 00:00:12,000\n這一行字數真的太長了已經超過十六個字\n\n"
    "4\n00:00:13,000 --> 00:00:15,000\n一\n二\n三\n"
)


class QaReportTests(unittest.TestCase):
    def test_analyze_blocks_flags_each_rule(self):
        findings = analyze_blocks(parse_srt(SRT))
        self.assertEqual(len(findings["short"]), 1)
        self.assertEqual(len(findings["long"]), 1)
        self.assertEqual(len(findings["long_lines"]), 1)
        self.assertEqual(len(findings["too_many_lines"]), 1)
        self.assertGreaterEqual(len(findings["fast"]), 1)

    def test_report_sections_and_optional_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            srt = root / "final.srt"
            srt.write_text(SRT, encoding="utf-8")
            (root / "asr.json").write_text(json.dumps({
                "removed": [{"timecode": "00:59:58,000 --> 00:59:59,000", "text": "ご視聴ありがとうございました", "rule": "whisper_outro"}],
                "rewritten": [{"timecode": "00:00:01,000 --> 00:00:02,000", "text": "ああああああああ", "new_text": "あああ…", "rule": "runaway_repeat"}],
            }, ensure_ascii=False), encoding="utf-8")
            (root / "ocr.json").write_text(json.dumps({"engine": "vision", "interval": 4, "frame_count": 10, "clues": [
                {"text": "ぺこぱ", "start": 0, "end": 40, "position": "middle", "persistent": True},
                {"text": "松陰寺", "start": 4, "end": 8, "position": "bottom", "persistent": False},
            ]}, ensure_ascii=False), encoding="utf-8")
            report = build_qa_report(
                project_id="demo", finalized_srt_path=srt, layout="bilingual",
                ja_by_timecode={"00:00:01,000 --> 00:00:01,300": "短い"},
                notes=[CulturalNote(timecode="t", note="這是一則超過二十五個字的很長很長很長很長很長的譯註喔", term="x", start=1, end=4)],
                ocr_clues_path=root / "ocr.json",
                asr_filter_log_path=root / "asr.json",
                glossary_candidates_path=root / "missing.json",
            )
        self.assertIn("字幕數：4", report)
        self.assertIn("找不到對應日文原文的字幕：3", report)
        self.assertIn("⚠️", report)
        self.assertIn("常駐字樣：ぺこぱ", report)
        self.assertIn("松陰寺", report)
        self.assertIn("ご視聴ありがとうございました", report)
        self.assertIn("あああ…", report)


if __name__ == "__main__":
    unittest.main()
