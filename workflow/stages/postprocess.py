# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增文化譯註階段；finalize 支援雙語版面與譯註，完成後寫本地詞庫候選與 QA 報告。
"""Post-translation workflow stages."""

from pathlib import Path

from loguru import logger

from project import Project
from settings import settings
from services.finalize import finalize_and_export
from services.postprocess import (
    glossary_check_subtitles,
    refine_subtitles,
)


def refine_project_subtitles(project: Project) -> None:
    refine_subtitles(project)


def glossary_check_project_subtitles(project: Project) -> None:
    glossary_check_subtitles(project)


def final_input_srt(project: Project) -> Path:
    """Most-reviewed Chinese SRT: glossary-checked → refined → translated."""
    if project.glossary_checked_srt_path.exists():
        return project.glossary_checked_srt_path
    if project.refined_srt_path.exists():
        return project.refined_srt_path
    return project.translated_path


def _screen_text_digest(project: Project) -> str:
    from services.ocr import format_clues_for_pre_pass, load_clues

    return format_clues_for_pre_pass(load_clues(project.ocr_clues_path))


def annotate_project_subtitles(project: Project) -> None:
    from services.finalize.finalize import load_japanese_by_timecode
    from services.postprocess.annotate import annotate_subtitles

    cost = annotate_subtitles(
        zh_srt_path=final_input_srt(project),
        ja_by_timecode=load_japanese_by_timecode(project.srt_path),
        pre_pass_path=project.pre_pass_path,
        output_path=project.annotations_path,
        screen_text_digest=_screen_text_digest(project),
    )
    if cost > 0:
        project.add_cost("gemini", cost)


def resolve_layout(bilingual: bool = False) -> str:
    return "bilingual" if bilingual or settings.subtitle_layout == "bilingual" else "mono"


def finalize_project_subtitles(project: Project, bilingual: bool = False) -> None:
    from services.finalize.notes import load_notes

    layout = resolve_layout(bilingual)
    # A completed annotation artifact is always applied (its cost is paid);
    # `--no-notes` on the burn-in CLI / restyle can still leave it out.
    notes = load_notes(project.annotations_path)
    finalize_and_export(
        final_input_srt(project),
        project.ass_path,
        finalized_srt_path=project.finalized_srt_path,
        pre_pass_path=project.pre_pass_path,
        layout=layout,
        source_srt_path=project.srt_path,
        notes=notes,
        annotation_srt_mode=settings.annotation_srt_mode,
        notes_srt_path=project.notes_srt_path,
        bilingual_srt_path=project.bilingual_srt_path,
    )
    write_post_finalize_reports(project, layout=layout)


def write_post_finalize_reports(project: Project, layout: str = "mono") -> None:
    """Local glossary candidates + QA report. Best-effort: never fails finalize."""
    from services.finalize.notes import load_note_payload, load_notes

    if settings.enable_glossary_candidates:
        try:
            from services.fixed_glossary.candidates import write_glossary_candidates
            from services.ocr import load_clues

            write_glossary_candidates(
                project_id=project.id,
                project_dir=project.project_path,
                pre_pass_path=project.pre_pass_path,
                ja_srt_path=project.srt_path,
                zh_srt_path=project.finalized_srt_path,
                json_path=project.glossary_candidates_json_path,
                md_path=project.glossary_candidates_md_path,
                ocr_texts=[c.text for c in load_clues(project.ocr_clues_path)],
                extra_terms=load_note_payload(project.annotations_path).get(
                    "glossary_terms", []
                ),
            )
        except Exception as e:
            logger.warning(f"Glossary candidates skipped: {e}")

    if settings.enable_qa_report:
        try:
            from services.finalize.finalize import load_japanese_by_timecode
            from services.finalize.qa_report import build_qa_report

            project.qa_report_path.write_text(
                build_qa_report(
                    project_id=project.id,
                    finalized_srt_path=project.finalized_srt_path,
                    layout=layout,
                    ja_by_timecode=(
                        load_japanese_by_timecode(project.srt_path)
                        if layout == "bilingual"
                        else None
                    ),
                    notes=load_notes(project.annotations_path),
                    annotations_path=project.annotations_path,
                    glossary_candidates_path=project.glossary_candidates_json_path,
                    ocr_clues_path=project.ocr_clues_path,
                    asr_filter_log_path=project.asr_filter_log_path,
                ),
                encoding="utf-8",
            )
            logger.success(f"QA report written: {project.qa_report_path}")
        except Exception as e:
            logger.warning(f"QA report skipped: {e}")
