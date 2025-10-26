# UX Beta Checklist Log

## Latest Check (2025-10-24 17:36 UTC)

- FEATURE_DIR: `C:\Users\HP1\kaiju-guardians\specs\002-ux-beta-readiness`
- AVAILABLE_DOCS:
  - `research.md`
  - `data-model.md`
  - `contracts/`
  - `quickstart.md`
  - `tasks.md`

## Python Environment Snapshot

- Version: `Python 3.12.10`
- `pip list --format=freeze` (excerpt):

  ```text
  pip==25.0.1
  ```

  _Excerpt shows full inventory; run pip list for details._

## Generation Metadata

- Source script: `scripts/ux/update_ux_checklist.py`
- Prerequisite JSON: `specs/002-ux-beta-readiness/checklists/raw/check_prerequisites.json`

## Dev Dependency Installation History

- 2025-10-25T20:33:03.228557Z — Ran `python -m pip install -r requirements-dev.txt` inside the project venv.
  - Initial attempt failed because `psutil==5.9.9` is unavailable on PyPI for Windows environments.
  - Adjusted `requirements-dev.txt` to pin `psutil==5.9.8`, re-ran the install, and confirmed a successful install.

## UX Report Directory History

- 2025-10-25T20:38:09.838496Z — Created `reports/ux/telemetry/`, `reports/ux/baselines/`, and `reports/ux/uploads/` with README placeholders documenting artifact expectations, retention rules, and validation hooks to unblock telemetry exporters and baseline collectors.
- 2025-10-25T20:46:10.277539Z — Updated `scripts/validation/validate_all.py` to fail fast when the UX report directories are missing so downstream structure checks do not continue with an invalid environment. A smoke run surfaced existing `UnicodeEncodeError` failures in `check_structure.py` and `check_assets.py` due to emoji output on Windows CP1252 consoles; follow-up needed under their respective tasks.
