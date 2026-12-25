"""Materialise and render the DISCO VOLANTE manuscript with Pandoc.

The canonical sections under ``docs/manuscript/`` carry ``{{TOKEN}}``
placeholders and relative ``figures/*.png`` paths. :func:`prepare_manuscript`
substitutes the live token map, renders the concept figures, and copies them
into a build tree under ``output/manuscript/``. :func:`render_manuscript` then
invokes Pandoc with ``pandoc-crossref``, ``--citeproc``, and
``--fail-if-warnings`` to produce the PDF.

Requires ``pandoc``, ``pandoc-crossref``, and a LaTeX engine on ``PATH`` for
the PDF step; :func:`prepare_manuscript` works without them.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path

from .figures import FIGURES_OUT, render_all_figures
from .manuscript_variables import generate_variables

__all__ = [
    "DEFAULT_OUT_DIR",
    "DEFAULT_PDF_ENGINE",
    "DEFAULT_PDF_NAME",
    "hydrate_section",
    "prepare_manuscript",
    "render_manuscript",
]

#: Matches ``{{UPPER_SNAKE}}`` tokens; the illustrative ``{{RESULT_*}}`` in
#: prose does not match because ``*`` is not a token character.
TOKEN_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
SECTION_GLOB = "[0-9]*.md"
DEFAULT_OUT_DIR = Path("output/manuscript")
DEFAULT_PDF_NAME = "working-draft.pdf"
DEFAULT_PDF_ENGINE = "xelatex"


def hydrate_section(text: str, variables: Mapping[str, str]) -> str:
    """Replace every ``{{TOKEN}}`` in ``text`` with its computed value.

    Raises:
        ValueError: If any token has no generated value.
    """
    missing: list[str] = []

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            missing.append(key)
            return match.group(0)
        return variables[key]

    hydrated = TOKEN_RE.sub(replace, text)
    if missing:
        raise ValueError(
            "unresolved manuscript token(s): " + ", ".join(sorted(set(missing)))
        )
    return hydrated


def prepare_manuscript(
    project_root: Path,
    out_dir: Path | None = None,
    variables: Mapping[str, str] | None = None,
    figures_dir: Path | None = None,
) -> list[Path]:
    """Write the token-hydrated manuscript tree and return the section paths.

    The build tree contains the numbered sections, the figures those sections
    reference at ``figures/<name>.png``, ``references.bib``, and
    ``config.yaml``.
    """
    root = Path(project_root).resolve()
    source = root / "docs" / "manuscript"
    target = Path(out_dir) if out_dir is not None else root / DEFAULT_OUT_DIR
    target.mkdir(parents=True, exist_ok=True)

    resolved_variables = (
        variables if variables is not None else generate_variables(project_root=root)
    )
    figs = Path(figures_dir) if figures_dir is not None else root / FIGURES_OUT
    render_all_figures(figures_out=str(figs))

    figure_target = target / "figures"
    figure_target.mkdir(parents=True, exist_ok=True)
    pngs = sorted(figs.glob("*.png"))
    if not pngs:
        raise FileNotFoundError(f"no figures rendered in {figs}")
    for png in pngs:
        shutil.copy2(png, figure_target / png.name)

    for sidecar in ("references.bib", "config.yaml"):
        shutil.copy2(source / sidecar, target / sidecar)

    sections = sorted(source.glob(SECTION_GLOB))
    if not sections:
        raise FileNotFoundError(f"no manuscript sections under {source}")
    written: list[Path] = []
    for section in sections:
        hydrated = hydrate_section(
            section.read_text(encoding="utf-8"), resolved_variables
        )
        destination = target / section.name
        destination.write_text(hydrated, encoding="utf-8")
        written.append(destination)
    return written


def render_manuscript(
    project_root: Path,
    out_dir: Path | None = None,
    pdf_name: str = DEFAULT_PDF_NAME,
    pdf_engine: str = DEFAULT_PDF_ENGINE,
    variables: Mapping[str, str] | None = None,
    figures_dir: Path | None = None,
) -> Path:
    """Materialise the manuscript tree and build the PDF with Pandoc.

    Raises:
        RuntimeError: If Pandoc or ``pandoc-crossref`` is missing, or if Pandoc
            exits non-zero (including ``--fail-if-warnings``).
    """
    root = Path(project_root).resolve()
    target = Path(out_dir) if out_dir is not None else root / DEFAULT_OUT_DIR
    sections = prepare_manuscript(
        root,
        out_dir=target,
        variables=variables,
        figures_dir=figures_dir,
    )
    pandoc = shutil.which("pandoc")
    if pandoc is None:
        raise RuntimeError("pandoc is required to render the manuscript")
    if shutil.which("pandoc-crossref") is None:
        raise RuntimeError("pandoc-crossref is required to render the manuscript")

    pdf_path = target / pdf_name
    command = [
        pandoc,
        "--standalone",
        "--fail-if-warnings",
        f"--pdf-engine={pdf_engine}",
        "--metadata-file=config.yaml",
        "--filter",
        "pandoc-crossref",
        "--citeproc",
        "--bibliography=references.bib",
        *[section.name for section in sections],
        "-o",
        str(pdf_path),
    ]
    result = subprocess.run(
        command, cwd=target, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(
            "pandoc failed to render the manuscript:\n" + result.stderr.strip()
        )
    return pdf_path
