"""Tests for the manuscript materialisation and Pandoc render pipeline."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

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
    guide = PROJECT_ROOT / "docs" / "manuscript" / "README.md"
    sections = re.findall(
        r"^\| \[.*?\]\(([0-9]{2}_[a-z_]+\.md)\) \|",
        guide.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert len(sections) == 10
    config = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))
    assert config["files"] == sections == [path.name for path in written]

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


def test_source_check_rejects_unknown_tokens(tmp_path: Path) -> None:
    """Validate real templates, then introduce an unknown token in a real section."""
    source = PROJECT_ROOT / "docs" / "manuscript"
    copy = shutil.copytree(source, tmp_path / "docs" / "manuscript")
    checker = PROJECT_ROOT / ".github" / "scripts" / "check_manuscript.py"

    def check() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(checker), "--root", str(tmp_path)],
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
            capture_output=True,
            text=True,
            check=False,
        )

    valid = check()
    assert valid.returncode == 0, valid.stdout + valid.stderr
    section = copy / "03_results.md"
    original = section.read_text(encoding="utf-8")
    assert "{{" in original
    section.write_text(original + "\n{{UNKNOWN_RESULT}}\n", encoding="utf-8")
    invalid = check()
    assert invalid.returncode == 1
    assert "manuscript.placeholders" in invalid.stderr
    assert section.name in invalid.stdout
