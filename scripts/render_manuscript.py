"""Render the hydrated DISCO VOLANTE manuscript to a PDF.

Materialises ``output/manuscript/`` from the canonical sections and renders
``output/manuscript/working-draft.pdf`` with Pandoc, pandoc-crossref, and
XeLaTeX. Requires those executables on ``PATH``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from thunderball.manuscript_render import (
    DEFAULT_OUT_DIR,
    DEFAULT_PDF_ENGINE,
    DEFAULT_PDF_NAME,
    prepare_manuscript,
    render_manuscript,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    """Materialise the hydrated manuscript tree and optionally build the PDF."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=PROJECT_ROOT / DEFAULT_OUT_DIR,
        help="directory for the hydrated sections and rendered PDF",
    )
    parser.add_argument(
        "--pdf-engine",
        default=DEFAULT_PDF_ENGINE,
        help="Pandoc PDF engine (default: xelatex)",
    )
    parser.add_argument(
        "--hydrate-only",
        action="store_true",
        help="write the hydrated section tree without invoking Pandoc",
    )
    args = parser.parse_args(argv)

    if args.hydrate_only:
        sections = prepare_manuscript(PROJECT_ROOT, out_dir=args.out_dir)
        print(f"wrote {len(sections)} hydrated sections to {args.out_dir}")
        return 0

    pdf = render_manuscript(
        PROJECT_ROOT,
        out_dir=args.out_dir,
        pdf_name=DEFAULT_PDF_NAME,
        pdf_engine=args.pdf_engine,
    )
    print(f"wrote {pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
