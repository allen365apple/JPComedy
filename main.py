# 最後更新：2026-12-06 19:55（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增 --annotate／--bilingual 選項與 restyle 指令（重新套用雙語／譯註版面）。
"""Command-line interface for the video captioning pipeline."""

from pathlib import Path
import sys

import typer
from loguru import logger
from typing_extensions import Annotated

from project import ProgressStage
from services.progress import create_progress_reporter
from services.package import package_project_directory, prepare_noise
from services.ytdlp import parse_section_time
from settings import settings
from workflow import submit_project


RESERVED_COMMANDS = {"package", "noise", "process", "restyle"}

legacy_app = typer.Typer(
    help=(
        "Owarai GrillMaster - Automatic transcription and translation for "
        "Japanese variety show videos"
    ),
    add_completion=False,
)
tools_app = typer.Typer(
    help="Owarai GrillMaster packaging tools",
    add_completion=False,
)
app = tools_app


def _run_process(
    source_str: str,
    translation_hint: str | None,
    break_after: ProgressStage | None,
    parent_project: str | None,
    refine: bool,
    glossary_check: bool,
    cover: bool,
    date_research: bool,
    remix: str | None,
    prefix: bool,
    start: str | None = None,
    to: str | None = None,
    annotate: bool = False,
    bilingual: bool = False,
) -> None:
    logger.info(
        f"CLI invoked with source_str={source_str}, "
        f"translation_hint={translation_hint}, break_after={break_after}, "
        f"parent_project={parent_project}, refine={refine}, "
        f"glossary_check={glossary_check}, cover={cover}, "
        f"date_research={date_research}, remix={remix}, "
        f"prefix={prefix}, start={start}, to={to}, "
        f"annotate={annotate}, bilingual={bilingual}"
    )

    if prefix and remix is None:
        logger.error("--prefix requires --remix")
        raise typer.Exit(code=1)

    try:
        section_start = parse_section_time(start) if start else None
        section_end = parse_section_time(to) if to else None
    except ValueError as e:
        logger.error(f"Invalid --start/--to value: {e}")
        raise typer.Exit(code=1)
    if (
        section_start is not None
        and section_end is not None
        and section_end <= section_start
    ):
        logger.error("--to must be later than --start")
        raise typer.Exit(code=1)

    try:
        submit_project(
            source_str=source_str,
            translation_hint=translation_hint,
            break_after=break_after,
            parent_project_path=parent_project,
            enable_refine=refine,
            enable_glossary_check=glossary_check,
            enable_cover=cover,
            enable_date_research=date_research,
            remix_noise_name=remix,
            remix_prefix=prefix,
            section_start=section_start,
            section_end=section_end,
            enable_annotations=annotate,
            bilingual=bilingual,
        )
        logger.success(f"Successfully completed processing for {source_str}")
    except Exception as e:
        logger.error(f"Failed to process video {source_str}: {e}")
        raise typer.Exit(code=1)


@legacy_app.command()
@tools_app.command("process")
def process(
    source_str: Annotated[
        str,
        typer.Argument(
            help=(
                "Video source, id or url (e.g., 'BV1ZArvBaEqL', "
                "'https://www.bilibili.com/video/BV1ZArvBaEqL', "
                "'https://youtu.be/dQw4w9WgXcQ', 'v=dQw4w9WgXcQ')."
                " AcFun URLs such as "
                "'https://www.acfun.cn/v/ac48119302_2' are also supported."
            ),
            show_default=False,
        ),
    ],
    translation_hint: Annotated[
        str | None,
        typer.Argument(
            help=(
                "Translation hint for the video. If not provided, uses "
                "video title."
            ),
            show_default=False,
        ),
    ] = None,
    break_after: Annotated[
        ProgressStage | None,
        typer.Option(
            "--break-after",
            "--break",
            "-break",
            help=(
                "Stop after reaching the given workflow stage. "
                "Example: is_asr_completed."
            ),
            show_default=False,
        ),
    ] = None,
    parent_project: Annotated[
        str | None,
        typer.Option(
            "--parent-project",
            help=(
                "Path to a parent project directory whose pre_pass.json "
                "should seed this project's pre-pass for cross-episode "
                "consistency."
            ),
            show_default=False,
        ),
    ] = None,
    refine: Annotated[
        bool,
        typer.Option(
            "--refine",
            help=(
                "Force-enable subtitle refinement stage for this run. "
                "Overrides ENABLE_POSTPROCESS_REFINE setting."
            ),
        ),
    ] = False,
    glossary_check: Annotated[
        bool,
        typer.Option(
            "--glossary-check",
            help=(
                "Force-enable the fixed-glossary localization check stage "
                "for this run."
            ),
        ),
    ] = False,
    cover: Annotated[
        bool,
        typer.Option(
            "--cover",
            help=(
                "Force-enable async cover image generation for this run. "
                "Skipped entirely when --break-after is also set."
            ),
        ),
    ] = False,
    date_research: Annotated[
        bool,
        typer.Option(
            "--date-research",
            help=(
                "Force-enable the async broadcast-date research agent for "
                "this run. Overrides ENABLE_BROADCAST_DATE_AGENT_FALLBACK. "
                "Skipped entirely when --break-after is also set."
            ),
        ),
    ] = False,
    remix: Annotated[
        str | None,
        typer.Option(
            "--remix",
            help="Use a prepared noise set for remix packaging.",
            show_default=False,
        ),
    ] = None,
    prefix: Annotated[
        bool,
        typer.Option(
            "--prefix",
            help="Write a standalone noise output before remix videos.",
        ),
    ] = False,
    start: Annotated[
        str | None,
        typer.Option(
            "--start",
            help=(
                "Process only from this time onward (e.g., '90', '1:30', "
                "'0:01:30'). The full video is still downloaded and kept as "
                "video.full.mp4; video.mp4 is cut locally with ffmpeg."
            ),
            show_default=False,
        ),
    ] = None,
    to: Annotated[
        str | None,
        typer.Option(
            "--to",
            help=(
                "Process only up to this time (e.g., '600', '10:00'). "
                "See --start for how the cut is made."
            ),
            show_default=False,
        ),
    ] = None,
    annotate: Annotated[
        bool,
        typer.Option(
            "--annotate",
            help=(
                "Force-enable the cultural-notes stage (short notes at the "
                "top of the screen). Overrides ENABLE_CULTURAL_ANNOTATIONS."
            ),
        ),
    ] = False,
    bilingual: Annotated[
        bool,
        typer.Option(
            "--bilingual",
            help=(
                "Finalize with a small Japanese source line under the "
                "Chinese subtitle. Overrides SUBTITLE_LAYOUT=mono."
            ),
        ),
    ] = False,
) -> None:
    """Submit and process an online video for captioning and translation."""
    _run_process(
        source_str=source_str,
        translation_hint=translation_hint,
        break_after=break_after,
        parent_project=parent_project,
        refine=refine,
        glossary_check=glossary_check,
        cover=cover,
        date_research=date_research,
        remix=remix,
        prefix=prefix,
        start=start,
        to=to,
        annotate=annotate,
        bilingual=bilingual,
    )


@tools_app.command("restyle")
def restyle_command(
    project_dir: Annotated[
        Path,
        typer.Argument(
            help="Path to an already-finalized project directory.",
            show_default=False,
        ),
    ],
    bilingual: Annotated[
        bool | None,
        typer.Option(
            "--bilingual/--mono",
            help="Layout to regenerate (default: SUBTITLE_LAYOUT).",
            show_default=False,
        ),
    ] = None,
    notes: Annotated[
        bool,
        typer.Option(
            "--notes/--no-notes",
            help="Include cultural notes from .annotations/ when present.",
        ),
    ] = True,
) -> None:
    """Regenerate video.cht.ass / SRT outputs with another layout (no model calls)."""
    from project import PROJECT_FILE_NAME, Project
    from services.finalize.notes import load_notes
    from services.fixed_glossary.sync import project_glossary
    from workflow.stages.postprocess import (
        final_input_srt,
        resolve_layout,
        write_post_finalize_reports,
    )
    from services.finalize import finalize_and_export

    project_json = project_dir / PROJECT_FILE_NAME
    if not project_json.exists():
        logger.error(f"project.json not found: {project_json}")
        raise typer.Exit(code=1)
    project = Project.model_validate_json(project_json.read_text(encoding="utf-8"))
    if not project.is_finalized:
        logger.error("Project is not finalized yet; run the pipeline first")
        raise typer.Exit(code=1)
    if project.project_path.resolve() != project_dir.resolve():
        # Project paths are derived from projects/<id>; refuse to write
        # restyled files into a different (e.g. archived) directory.
        logger.error(f"restyle only supports {project.project_path}; got {project_dir}")
        raise typer.Exit(code=1)
    layout = (
        resolve_layout()
        if bilingual is None
        else ("bilingual" if bilingual else "mono")
    )
    with project_glossary(project.project_path):
        finalize_and_export(
            final_input_srt(project),
            project.ass_path,
            finalized_srt_path=project.finalized_srt_path,
            pre_pass_path=project.pre_pass_path,
            layout=layout,
            source_srt_path=project.srt_path,
            notes=load_notes(project.annotations_path) if notes else [],
            annotation_srt_mode=settings.annotation_srt_mode,
            notes_srt_path=project.notes_srt_path,
            bilingual_srt_path=project.bilingual_srt_path,
        )
        write_post_finalize_reports(project, layout=layout)
    logger.success(f"Restyled {project.id} ({layout}, notes={'on' if notes else 'off'})")


@tools_app.command("package")
def package_command(
    project_dir: Annotated[
        Path,
        typer.Argument(
            help="Path to an already-finalized project directory.",
            show_default=False,
        ),
    ],
    remix: Annotated[
        str | None,
        typer.Option(
            "--remix",
            help="Use a prepared noise set for remix packaging.",
            show_default=False,
        ),
    ] = None,
    prefix: Annotated[
        bool,
        typer.Option(
            "--prefix",
            help="Write a standalone noise output before remix videos.",
        ),
    ] = False,
) -> None:
    """Run only the package step for an existing project directory."""
    if prefix and remix is None:
        logger.error("--prefix requires --remix")
        raise typer.Exit(code=1)
    if settings.package_path is None:
        logger.error("PACKAGE_PATH is not set; cannot package project")
        raise typer.Exit(code=1)
    try:
        with create_progress_reporter() as progress:
            package_project_directory(
                project_dir=project_dir,
                package_root=settings.package_path,
                remix_noise_name=remix,
                remix_prefix=prefix,
                progress=progress,
            )
    except Exception as e:
        logger.error(f"Failed to package project {project_dir}: {e}")
        raise typer.Exit(code=1)


@tools_app.command("noise")
def noise_command(
    noise_name: Annotated[
        str,
        typer.Argument(
            help="Noise source name under PACKAGE_PATH/noise.",
            show_default=False,
        ),
    ],
    chunk_duration: Annotated[
        int,
        typer.Option(
            "--chunk-duration",
            help="Prepared noise chunk length in seconds.",
        ),
    ] = 300,
) -> None:
    """Prepare normalized noise chunks from PACKAGE_PATH/noise/NAME.webm."""
    if settings.package_path is None:
        logger.error("PACKAGE_PATH is not set; cannot prepare noise")
        raise typer.Exit(code=1)
    try:
        with create_progress_reporter() as progress:
            prepare_noise(
                package_root=settings.package_path,
                noise_name=noise_name,
                chunk_duration_seconds=chunk_duration,
                progress=progress,
            )
    except Exception as e:
        logger.error(f"Failed to prepare noise {noise_name}: {e}")
        raise typer.Exit(code=1)


def main(argv: list[str] | None = None) -> None:
    """Entry point for the CLI application."""
    args = sys.argv[1:] if argv is None else argv
    standalone_mode = argv is None
    if args and args[0] in RESERVED_COMMANDS:
        tools_app(args=args, standalone_mode=standalone_mode)
        return
    legacy_app(args=args, standalone_mode=standalone_mode)


if __name__ == "__main__":
    main()
