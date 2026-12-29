# Maintain the thunderball package

The distribution at this revision is `thunderball` 0.1.0, with
Python compatibility `>=3.11`. This checkout selects Python 3.15 in [`.python-version`](../.python-version).
[Project metadata](../pyproject.toml) declares the package and compatibility.
[The lockfile](../uv.lock) records resolved dependency versions and sources.

## Dependency provenance

- `bond-api` resolves to a sibling checkout at `../bond-api`. The
  lockfile records the relative path. A different checkout at that
  path can supply different source bytes. [CI](../.github/workflows/ci.yml)
  fetches and verifies `bond-api` 0.1.0 at
  [`75912c80c5c0`](https://github.com/docxology/bond-api/commit/75912c80c5c011af0a3902aefc7284cf5cae5187)
  before installing the locked environment. Use that revision in an isolated
  sibling directory to reproduce the CI dependency locally.

## Citation and release records

[Citation metadata](../CITATION.cff), [CodeMeta](../codemeta.json), and
[Zenodo metadata](../.zenodo.json) describe this package. Check the
version fields that are present against the project metadata. A repository
metadata file does not establish that a release has been deposited.

For a documentation review, run `git diff --check` and verify the relative
links added by the change against the tracked checkout. These checks
provide evidence about the documentation and package records.
