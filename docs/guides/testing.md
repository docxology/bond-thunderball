# Testing

Tests live under `tests/` and run with:

```bash
python -m pytest -q
```

[CI](../../.github/workflows/ci.yml) defines the test and coverage gate.
[Manuscript validation](../../.github/workflows/manuscript-validation.yml)
checks the configured sections. Hosted runs depend on Actions being enabled.
Verify both locally using [the project instructions](../../AGENTS.md) and
[the manuscript guide](../manuscript/README.md). Keep tests deterministic
and offline, using real files or temporary fixtures.
