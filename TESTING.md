# Testing

## Environment

In an activated Python 3.10+ virtual environment:

```sh
python -m pip install -e ".[dev]"
python -m pip install -r requirements-dev.txt
```

The requirements file includes pytest-asyncio and additional plugins. Coverage commands also need `python -m pip install pytest-cov`.

## Automated checks

```sh
# Focused playable checks
python -m pytest tests/unit/p0/gameplay -q

# Full suite
python -m pytest

# Directory-based selections
python -m pytest tests/unit
python -m pytest tests/integration

# Static checks and structure
make format-check
make lint
make validate-all
```

The Makefile's `test-unit` and `test-integration` targets select markers; directory selection also includes tests without those markers. On POSIX, prefix headless runs with `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`. These cannot verify real display, sound, or input behavior.

The existing launch guide supplies a synchronous focused fallback:

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/unit/p0/gameplay -q -o addopts=''
```

Disabling plugin autoload is unsuitable for async/plugin-dependent suites. Record configuration warnings; a focused pass is not a full-suite pass.

## Manual acceptance

Use a disposable `KAIJU_GUARDIANS_SAVE_DIR`. Record commit, OS, Python, resolution, and results.

1. Create a valid username; test invalid input and the reserved developer name.
2. Select one, two, and three guardians and complete training.
3. Play the seven-zone route, checking objectives, chambers, bosses, and final completion.
4. Exercise join/leave, solo switching, knockout, defeat, and restart.
5. Open map, training, journal, NPC interactions, and upgrades; return to play.
6. Save at victory, quit, and continue. Verify party, unlocks, upgrades, rewards, and completion.
7. Check supported older saves and corrupt/unsupported files without overwriting originals.
8. Use developer level access and verify ordinary player saves remain untouched.
9. Check keyboard usability, objective cues, sound, and multiple window sizes on real hardware.

## Regression and evidence

Focused tests cover campaign expansion, profiles, map, training, combat, audio, sprites, and cutscenes. Broader guidance is in [testing documentation](docs/development/testing/README.md).

The UX workflow selects integration, visual, and performance suites; its existence does not prove they pass. Inspect results and marker configuration. Store dated results tied to candidate revisions, with failures and known issues, before applying [Release process](RELEASE_PROCESS.md).

## Installed candidate validation

Run `scripts/testing/check_local_campaign_candidate.py` with a clean environment's Python after installing the wheel, from a directory outside this checkout:

```sh
/path/to/candidate-env/bin/python /path/to/repo/scripts/testing/check_local_campaign_candidate.py --output /tmp/kaiju-candidate-results
```

The script uses dummy SDL drivers by default, renders all seven zones and key screens, decodes the combat sound bank, exercises checkpoints and the actual launch loop, and records update/render/scale/flip timings. It does not add the source tree to the import path. Check `package_path` in its JSON output to verify the installed package is being exercised. These measurements exclude real display and audio latency and do not replace manual playtesting.

See the [2026-10-02 evidence](reports/qa/local_campaign_2026_10_02/README.md) for this milestone's results and unresolved checks.

The [follow-up report](reports/qa/local_campaign_followup_2026_10_02/README.md) adds installed source-archive coverage and real X11 measurements. `scripts/testing/check_local_campaign_display.py` measures windowed frame intervals with the existing `clock.tick(60)` limiter. It opens temporary windows and uses dummy audio. Wider account/legacy multiplayer failures are outside this milestone's confirmed local-campaign scope and are [tracked separately](reports/qa/local_campaign_followup_2026_10_02/WIDER_TEST_FAILURES.md).
