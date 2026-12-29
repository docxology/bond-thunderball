# Changelog

All notable changes to `bond-thunderball` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Pin the CI protocol dependency to the reviewed `bond-api` 0.1.0 revision
  and verify its commit before installing the locked environment.
- Restored the ten DISCO VOLANTE sections in publication order and removed
  two generic sections from the render tree. The manuscript checker now
  validates computed substitutions while retaining source hashes.

## [0.1.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
