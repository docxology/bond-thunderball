"""Tests for the manuscript materialisation and Pandoc render pipeline."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from thunderball.manuscript_render import (
    hydrate_section,
    prepare_manuscript,
    render_manuscript,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RENDER_SCRIPT = PROJECT_ROOT / "scripts" / "render_manuscript.py"


def test_hydrate_section_substitutes_every_occurrence() -> None:
    text = "limit {{RESULT_NDL_MINUTES}} and again {{RESULT_NDL_MINUTES}}"
    assert (
        hydrate_section(text, {"RESULT_NDL_MINUTES": "9.17"})
        == "limit 9.17 and again 9.17"
    )


def test_hydrate_section_rejects_an_unknown_token() -> None:
    with pytest.raises(ValueError, match="RESULT_MISSING"):
        hydrate_section("{{RESULT_MISSING}}", {})


def test_prepare_manuscript_writes_hydrated_sections_and_figures(tmp_path) -> None:
    out = tmp_path / "manuscript"
    written = prepare_manuscript(
        PROJECT_ROOT, out_dir=out, figures_dir=tmp_path / "figures"
    )
    assert len(written) >= 10
    names = [path.name for path in written]
    assert "00_abstract.md" in names
    assert "99_references.md" in names

    abstract = (out / "00_abstract.md").read_text(encoding="utf-8")
    assert "{{" not in abstract
    assert "DISCO VOLANTE" in abstract

    for figure in (
        "ndl_curve.png",
        "convoy_screen.png",
        "submersible_range.png",
        "transmission_loss.png",
        "drift_geometry.png",
    ):
        assert (out / "figures" / figure).exists()
    assert (out / "references.bib").exists()
    assert (out / "config.yaml").exists()


def test_render_script_hydrate_only_writes_the_tree(tmp_path) -> None:
    out = tmp_path / "manuscript"
    result = subprocess.run(
        [
            sys.executable,
            str(RENDER_SCRIPT),
            "--hydrate-only",
            "--out-dir",
            str(out),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (out / "00_abstract.md").exists()
    assert (out / "figures" / "ndl_curve.png").exists()


@pytest.mark.skipif(
    shutil.which("pandoc") is None
    or shutil.which("pandoc-crossref") is None
    or shutil.which("xelatex") is None,
    reason="Pandoc, pandoc-crossref, and XeLaTeX are required for the PDF build",
)
def test_render_manuscript_produces_a_warning_free_pdf(tmp_path) -> None:
    out = tmp_path / "manuscript"
    pdf = render_manuscript(PROJECT_ROOT, out_dir=out, figures_dir=tmp_path / "figures")
    assert pdf.exists()
    assert pdf.stat().st_size > 0
    assert pdf.name == "working-draft.pdf"

    pdftotext = shutil.which("pdftotext")
    if pdftotext is not None:
        text = subprocess.run(
            [pdftotext, str(pdf), "-"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        assert "@fig:" not in text
        assert "@sec:" not in text
        assert "Figure 1" in text
