# Visual Regression Pipeline

## Overview

The CI workflow `ux_verification.yml` runs the visual test suite in headless mode with `SDL_VIDEODRIVER=dummy`. Baselines are published as build artifacts to simplify triage and to keep a permanent record of the frames captured for each build.

## Pipeline Stages

1. **Environment bootstrap** – Install production and dev dependencies, activate the SDL dummy driver, and seed the UX reports directories (`reports/ux/baselines`, `reports/ux/telemetry`).
2. **Baseline sync** – Download the latest approved baselines from the artifact store. Local updates can be pushed with `python scripts/visual/capture_visual_baselines.py` (which invokes each visual test’s capture routine) or by running the suites with `--force-regen` and committing the resulting PNGs.
3. **Test execution** – Run `python -m pytest -m visual --image-regression`. Each test logs capture metadata (resolution, scale, mode) to `reports/ux/telemetry/test_run_events.log` for traceability.
4. **Artifact publication** – Upload diffs and the regenerated event log. CI retains both the raw frames and annotated diff overlays so reviewers can download them without rerunning the suite.

## Triage Guidelines

- Failing runs attach `*.png` diff images. Review these deltas locally or through GitHub Actions artifact previews.
- Cross-check the telemetry event log to identify which scenario triggered the differences. Events include the pytest node ID and contextual parameters (e.g., resolution, text scale, colorblind mode).
- If intentional changes were made to UI layouts or themes, regenerate baselines locally using the commands in the quickstart guide and commit them alongside the code change.
- Unexpected diffs should be logged in `reports/ux/telemetry/qa_visual_triage.md` (create if missing) with reproduction steps and owner assignment.

## Retention Policy

- CI keeps the most recent passing artifact set plus the last failing run for 14 days.
- Long-term baselines live under `reports/ux/baselines/visual/` in the repository to provide deterministic references for new contributors.
- Nightly builds append digests to the UX telemetry checklist to help track when baselines were last refreshed.

## Local Workflow Checklist

- [ ] Run `python -m pytest -m visual --image-regression` with `SDL_VIDEODRIVER=dummy` before opening a pull request.
- [ ] Inspect the per-test baseline directories (for example `tests/visual/test_resolution_layouts__visual__v1/`, `tests/visual/test_text_scaling__visual__v1/`, `tests/visual/test_accessibility_modes__visual__v1/`) after the run to verify only expected PNGs changed.
- [ ] Include the event log (`reports/ux/telemetry/test_run_events.log`) in any bug reports or triage notes.
- [ ] Re-run `scripts/validation/validate_wcag_contrast.py` whenever theme colors change to ensure visual differences do not degrade accessibility.
