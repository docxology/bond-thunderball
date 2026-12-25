# Manuscript Status — thunderball (DISCO VOLANTE)

Repo type: PROJECT BOND film mission package (`thunderball` 0.1.0 — a
deterministic mission-software package for *Thunderball* (1965), mission
codename **DISCO VOLANTE**; Python).

Manuscript title: *Thunderball: DISCO VOLANTE — Special-Agent Mission Software*.

## Current record

The maintained manuscript source is this directory, `docs/manuscript/`, moved
from the former top-level location on 2026-12-11. At revision
`ed76a797a171ff60ae6730b7206194f2d9fea34c` it holds 18 tracked files: the
numbered sections `00_abstract.md` through `08_discussion.md` plus
`99_references.md`, `config.yaml` (paper metadata and `mission:` parameters),
`references.bib`, `preamble.md`, `config.yaml.example`, `layer_contract.yaml`,
and the render/editing guides `README.md`, `AGENTS.md`, and `SYNTAX.md`. It is
a technical report on the dive, convoy, sonar, navigation, and interdiction
models and their measured outputs, not a publication edition.

## Location

`docs/manuscript/` — canonical and maintained. The data-role counterpart is the
generated render tree `output/manuscript/`, written by
`scripts/render_manuscript.py` (token-hydrated sections, figures, and the
rendered PDF), which is git-ignored output and never a source copy; this
repository has no `_template_resources/` fixture.

## Evidence boundary

The report is derived from this package's own deterministic computation: every
measured number in the sections is a `{{TOKEN}}` produced by
`src/thunderball/manuscript_variables.py` from `docs/manuscript/config.yaml`
plus the same domain calls the mission makes, and resolved by
`scripts/z_generate_manuscript_variables.py`. No external dataset, survey, or
independent experiment is reported. The evidence for this record is the tracked
`docs/manuscript/` tree and `CITATION.cff` at the revision above; the package's
tests, not this record, are the authority on whether those numbers regenerate.

## Publication boundary

Unpublished and unsubmitted. The citation metadata declares the software
package; no DOI, target venue, edition, or archive record is declared for this
manuscript. Record the edition, venue, and source manifest here before adding
publication sources.
