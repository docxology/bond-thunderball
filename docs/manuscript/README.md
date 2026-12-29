# Manuscript — Thunderball (DISCO VOLANTE)

This directory holds the DISCO VOLANTE manuscript. Repository-wide agent
rules for this package live in `docs/agent_instructions.md`; this file covers
manuscript-specific editing (tokens, figures, cross-references).

## Sections

| File | Title |
|---|---|
| [`00_abstract.md`](00_abstract.md) | Abstract |
| [`01_introduction.md`](01_introduction.md) | Introduction |
| [`02_methodology.md`](02_methodology.md) | Methodology |
| [`03_results.md`](03_results.md) | Results |
| [`04_conclusion.md`](04_conclusion.md) | Conclusion |
| [`05_experimental_setup.md`](05_experimental_setup.md) | Experimental Setup |
| [`06_reproducibility.md`](06_reproducibility.md) | Reproducibility |
| [`07_scope_and_related_work.md`](07_scope_and_related_work.md) | Scope and Related Work |
| [`08_discussion.md`](08_discussion.md) | Discussion and Uncertainty |
| [`99_references.md`](99_references.md) | References |

The `files` list in [config.yaml](config.yaml) follows this order. To check
the DISCO VOLANTE sections with PyYAML installed, run
`PYTHONPATH=src python .github/scripts/check_manuscript.py` from the project
root. It checks substitutions in memory and hashes the original sources.
Use `python scripts/render_manuscript.py --hydrate-only` in the installed
project environment to build the section and figure tree without Pandoc.

## Sidecars

| File | Role |
|---|---|
| `config.yaml` | paper metadata + `mission:` parameters (source of truth for tokens) |
| `config.yaml.example` | reference copy of the config schema |
| `layer_contract.yaml` | layer-boundary validation |
| `references.bib` | BibTeX bibliography |
| `preamble.md` | LaTeX preamble injections |
| `SYNTAX.md` | token / figure / cross-reference syntax |
| `README.md`, `AGENTS.md` | this guide |

## `{{TOKEN}}` protocol

Every numeric result in prose is a `{{TOKEN}}` computed by
`src/thunderball/manuscript_variables.py::generate_variables()` from
`config.yaml` + the domain math. Never hardcode a metric. When adding a token,
add it to `generate_variables()` and update
`tests/test_manuscript_variables.py::test_all_manuscript_tokens_are_generated`
(the live cross-reference gate over `[0-9]*.md` sections).

## Figure protocol

Figures are rendered by `src/thunderball/figures.py` into `output/figures/`:

| Label | File |
|---|---|
| `{#fig:ndl}` | `output/figures/ndl_curve.png` |
| `{#fig:convoy}` | `output/figures/convoy_screen.png` |
| `{#fig:range}` | `output/figures/submersible_range.png` |
| `{#fig:sonar}` | `output/figures/transmission_loss.png` |
| `{#fig:drift}` | `output/figures/drift_geometry.png` |

Reference figures via Pandoc-crossref (`[@fig:ndl]`, `@fig:range`), never with
hardcoded numbers.

## Rendering

`scripts/z_generate_manuscript_variables.py` writes
`output/data/manuscript_variables.json` and renders the five figures into
`output/figures/`.

`scripts/render_manuscript.py` builds the PDF in one step:

```bash
uv run python scripts/render_manuscript.py
```

It materialises a token-hydrated tree under `output/manuscript/` — the
numbered sections, `figures/`, `references.bib`, and `config.yaml` — and
invokes Pandoc with `--fail-if-warnings`, `--filter pandoc-crossref`, and
`--citeproc` to produce `output/manuscript/working-draft.pdf`. Pass
`--hydrate-only` to write the hydrated tree without invoking Pandoc.

Prerequisites: Pandoc, `pandoc-crossref`, and a XeLaTeX installation.

Source links use the hydrated-tree path `figures/<name>.png`; deterministic
snapshots are committed under `docs/manuscript/figures/` so raw Markdown links
resolve in a clean checkout. Regenerate them with:

```bash
uv run python -c "from thunderball.figures import render_all_figures; render_all_figures(figures_out='docs/manuscript/figures')"
```

## Generated output and fixture roles

`output/manuscript/` is the generated render tree written by
`scripts/render_manuscript.py`: the token-hydrated section copies, the figures
they reference, and the rendered PDF. It is git-ignored, regenerable output
and never a source copy — edit the sections here, not there. This repository
carries no `_template_resources/` or other fixture manuscript tree.
