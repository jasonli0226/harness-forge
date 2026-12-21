# Changelog

## 1.3.1

- `parse_version` now accepts pre-release tags such as `1.4.0-rc.1` or
  `2.0.0-beta.2`. Previously these raised `ValueError`, which made the update
  checker crash as soon as we published a release candidate.

## 1.3.0

- Added `newer_than` for the update checker.
- Versions may be written with a leading `v` (`v1.2.3`).

## 1.2.0

- First release: `parse_version`, `sort_versions`, `latest`.
