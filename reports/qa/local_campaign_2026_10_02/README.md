# Local campaign validation — 2026-10-02

## Result

The focused local campaign checks pass in the checkout and against an installed wheel. The candidate is **not release-approved**: hands-on campaign validation, real-display performance, audible sound quality, platform scope, and broader-suite failures remain unresolved. Richard retains the release decision.

## Candidate identity and environment

- Base commit: `fc2ab915039b7c21cd20f3565e6a5d7830f75b8f`, plus uncommitted fixes and tests from this work. Nothing was committed, tagged, or published.
- [Manifest](manifest.json) records hashes of artifacts, gameplay Python sources, tests, and the validation script. The three changed runtime files were compared byte-for-byte with their wheel contents.
- Linux x86_64, AMD Ryzen 7 7840HS with Radeon 780M, Python 3.14.4, pygame-ce 2.5.8 / SDL 2.32.10. CPU information was read from `lscpu`; GPU/display performance was not measured.
- User confirmed the existing 60 FPS target and this machine for measurement. Linux was used while the broader platform preference remains unconfirmed.
- [Candidate dependency versions](candidate_dependencies.txt); [clean installation](clean_install.txt); [final reinstall and dependency check](clean_install_final.txt).
- The host lacked `ensurepip`; the isolated environment was created using `virtualenv`. It does not inherit system packages. Package imports came from its `site-packages`, outside the checkout.

## Fixes and regressions

1. Saving an earlier zone after campaign completion cleared the completion flag. Completion now follows the cleared-zone record. [Reproduction](replay_before_fix.txt).
2. Reward strings/dictionaries were silently converted into tuples, and boolean/float profile versions compared equal to integer version 1. Both now produce validation errors without modifying saves.
3. Letterbox hit testing truncated negative coordinates and used fractional bounds different from the rendered rectangle. It now uses matching integer bounds and rejects outside clicks.
4. Victory text now says “CLEARED!” rather than implying a checkpoint has already been saved; M is labeled as map.
5. Screenshot review found the lobby's map shortcut obscured by a button. Instructions now occupy two lines to the left of the buttons.

[Pre-fix tests](new_regressions_before_fix.txt) include the save and pointer reproductions. Two initial cooperative journey failures were a test-helper limitation: the finale requires every living guardian to enter its form. The helper now performs that cooperative action; no game rule was relaxed.

## Automated evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Existing gameplay baseline | 128 passed; two missing-plugin configuration warnings | [Log](gameplay_baseline.txt) |
| Final focused suite | 150 passed, no warnings | [Log](gameplay_final.txt) |
| Same focused tests copied outside checkout, using installed wheel | 150 passed | [Log](installed_gameplay_tests.txt) |
| Related P0 and gameplay integration suite | 450 passed, 6 failed in separate legacy combat tests | [Log](related_suite.txt) |
| Full repository attempt | Collection blocked by script import errors after missing dependencies were installed | [Log](full_suite_retry.txt) |
| Broader run excluding script tests | 14 passed, 8 account fixture errors; stopped at configured limit | [Log](broad_suite.txt) |
| Wheel and source distribution | Built successfully; setuptools license-metadata deprecation warnings | [Log](build.txt) |
| Installed runtime and asset smoke | Passed; 235 combat sounds decoded, seven checkpoint round trips, launch/render/quit | [Log](candidate_smoke.txt) |
| Source compilation and whitespace | Passed for changed runtime/script files; `git diff --check` passed | Run during this work |

The new journey tests complete training and all seven zones for one, two, and three active players, save and reopen after each zone, retain upgrades/rewards/unlocks, and replay the finale without farming points. They use deterministic positioning and accelerated damage, including the optional rhythm skip. They establish rules and persistence behavior, not human difficulty or timing. Additional checks cover five legacy level translations, rejected malformed saves, interrupted replacement preserving the previous checkpoint, and successful retry.

### Broader failures still open

- Three `tests/scripts` modules cannot resolve `scripts.common`, `scripts._shared`, or `scripts.ux.update_ux_checklist` during whole-suite collection. Trying importlib mode did not resolve this. See [alternate collection](full_suite_importlib.txt).
- Account UI fixtures supply `session_id` to `AccountCreationResult`, whose current constructor rejects it.
- Six legacy combat tests fail around turn-manager actions/advancement, enemy AI, and combat-system participant assumptions. These are outside the default campaign runtime and were not modified.
- Whole-suite runs stopped at collection errors or eight failures, so these are known blockers rather than an exhaustive failure inventory.
- Initial missing dependencies included aiohttp, websockets, PyYAML, and test plugins; installation logs are retained. This environment uses current compatible packages rather than the older pinned requirements set, which is another limit on interpreting broad-suite failures.

## Frame-work measurements

The installed candidate ran 28 cases: seven zones, three active guardians, four window sizes. Each case warmed up for 60 frames and measured 180 frames. Timings include event pumping, encounter update, rendering, smooth scaling, and display flip; no frame limiter sleep. Stationary guardians were protected from damage to keep encounters active. Boss-phase rendering is covered separately by tests; this timing sample does not cover every combat effect or phase.

SDL used dummy video and audio. These are CPU frame-work measurements, not observed monitor FPS or audio latency. The reference budget is 16.67 ms per frame at 60 FPS. Values below summarize the worst case across the seven zones at each resolution.

| Resolution | Worst median ms | Worst p95 ms | Maximum ms | Frames over budget |
| --- | --- | --- | --- | --- |
| 320×240 | 1.492 | 2.710 | 3.824 | 0 |
| 1280×720 | 3.034 | 3.860 | 4.642 | 0 |
| 1920×1080 | 5.024 | 6.337 | 9.238 | 0 |
| 1001×701 | 2.113 | 3.131 | 3.479 | 0 |

See [raw measurements](candidate/results.json), including the installed import path and screenshot hashes. Timing maxima can include host scheduling pauses; repeat on the real display before release.

## Visual and audio evidence

Captured seven zone views and profile, lobby, map, journal, upgrades, and training screens. Reviewed profile, lobby, training, and Sky Rift captures; identified and fixed the lobby text overlap. Captures demonstrate rendering, not interactive usability across all states.

- [Lobby](candidate/splash.png)
- [Training](candidate/training.png)
- [Sky Rift](candidate/zone_7.png)

All 235 combat WAV files decoded through Pygame's mixer with dummy output. Audible mix, device reconnection, and perceived loudness still require a listening check.

## Reproduction

From the repository, with development dependencies available:

```sh
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m pytest tests/unit/p0/gameplay -q
.venv/bin/python -m build --outdir dist/local-campaign-candidate
```

Create a separate environment, install the wheel, and run from outside the repository:

```sh
/path/to/clean-env/bin/python -m pip install /path/to/repo/dist/local-campaign-candidate/kaiju_guardians-0.1.0-py3-none-any.whl
/path/to/clean-env/bin/python -m pip check
/path/to/clean-env/bin/python /path/to/repo/scripts/testing/check_local_campaign_candidate.py --output /tmp/kaiju-candidate-results
```

For the installed regression run, copy only `tests/unit/p0/gameplay/` to a temporary directory outside the repository, install pytest in the candidate environment, and run that copy. Do not copy the root conftest, which injects the checkout source path. The candidate's dependency check and runtime smoke were performed before adding pytest.

## Artifacts and release checklist

- [Wheel](../../../dist/local-campaign-candidate/kaiju_guardians-0.1.0-py3-none-any.whl)
- [Source archive](../../../dist/local-campaign-candidate/kaiju_guardians-0.1.0.tar.gz)

Both retain the existing development version `0.1.0`; they are local artifacts, not a tagged release. Build output is Git-ignored. The wheel was exercised; the source archive built successfully but was not separately installed.

Remaining acceptance:

- [ ] Richard or a tester completes training through finale and replay with real keyboard input, solo and cooperative parties.
- [ ] Assess balance, objective comprehension, the optional rhythm finale, and save/continue usability without accelerated tests.
- [ ] Measure real-display pacing at the 60 FPS target and listen to the sound mix.
- [ ] Confirm release platforms and test each; Windows has not been run here.
- [ ] Resolve or explicitly disposition the broader test failures.
- [ ] Review this exact candidate and make a release decision; if code changes, rebuild and retest.
