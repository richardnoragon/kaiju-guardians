# Local campaign follow-up — 2026-10-02

## Result

Continued the [first validation pass](../local_campaign_2026_10_02/README.md), fixing the identified combat/test-infrastructure blockers, a legacy save migration defect, and testing the rebuilt package on the real desktop display. **Not release-approved.** Human playability, audible sound checks, platform coverage and Richard’s release decision remain open. Richard confirmed that this milestone covers the local campaign only; [wider failures](WIDER_TEST_FAILURES.md) are tracked separately.

## Changes

- Imported the missing `ActionType` used by legacy enemy actions, fixing a real runtime NameError.
- Updated combat fixtures to use two distinct opponents instead of a single participant or two references to the same mock. Production's two-participant requirement remains intact.
- Updated the account-creation fixture to the current `AccountCreationResult(user, is_new, ...)` contract.
- Made repository `scripts` an explicit package so test collection does not resolve the competing `tests/scripts` package.
- Recognized “docs” in task prerequisite inference, resolving the script parser regression exposed after collection was repaired.
- Restored final-zone credit when loading completed legacy profiles that predate the upgrade ledger. Added a reproduction that failed before the fix: [log](legacy_before.txt).

No branches were merged, versions bumped, or artifacts published. Previous candidate files and evidence are preserved. [Manifest](manifest.json) hashes the new artifacts, source, scripts, and tests; gameplay Python files and the enemy fix were compared byte-for-byte with wheel contents.

## Tests and installation

| Check | Result | Evidence |
| --- | --- | --- |
| Scripts, account creation UI, all P0 unit tests, gameplay integration | **540 passed** | [Log](targeted_final.txt) |
| Gameplay tests using a clean source-archive installation | **151 passed** | [Log](source_installed_tests.txt) |
| Gameplay tests using the rebuilt installed wheel | **151 passed** | [Log](wheel_installed_tests.txt) |
| Build source archive and wheel | Passed | [Log](build.txt) |
| Source installation and dependency check | Passed | [Log](source_install.txt) |
| Wheel installation and dependency check | Passed | [Log](wheel_install.txt) |
| Full repository run, stop after 15 failures | 2,771 passed, 5 skipped, 15 failed | [Log](full_suite.txt) |
| Run excluding accounts, stop after 15 failures/errors | 78 passed, 9 failed, 6 errors | [Log](non_account_suite.txt) |

The six legacy combat failures and the script import/account-creation fixture blockers from the first report are resolved. Remaining account failures involve audit logging, validation, indexing, archival, and schema fixtures. The non-account run found legacy cooperative adapter/drop-in tests and multiplayer configuration errors. These stopped runs do not provide an exhaustive inventory; the repository-wide suite remains failing.

Installed tests were copied outside the checkout without its source-injecting conftest. The isolated environment was created with virtualenv; the source archive was installed first, tested, then replaced with the wheel and tested again. Python 3.14.4; [resolved dependencies](dependencies.txt). Older pinned requirements were not used for these checks.

## Desktop performance

Machine: AMD Ryzen 7 7840HS / Radeon 780M, Linux x86_64. User confirmed this machine and the existing 60 FPS target. SDL's **X11 driver successfully created real desktop windows**. Audio used the dummy driver throughout.

The installed-candidate smoke script rendered all seven zones and key screens at four sizes, decoded all 235 combat cues, round-tripped seven checkpoints, and entered/exited the real launch loop:

- Dummy display: worst p95 frame work **5.809 ms**. [Raw data](dummy/results.json), [log](dummy_smoke.txt).
- X11 display: worst p95 frame work **11.847 ms**. [Raw data](x11/results.json), [log](x11_smoke.txt).

These uncapped measurements include update, render, scaling, and flip. They do not measure compositor presentation timestamps or audio latency.

### Normal limiter measurements

The separate display check uses the game's `clock.tick(60)` limiter. Each of four cases has 60 warmup frames and 360 measured frames, three stationary guardians protected from damage, and the opening or final zone. It measures intervals between completed software display flips.

| Resolution | Zone | Mean FPS | p95 interval ms | Max interval ms | Intervals over 33.33 ms |
| --- | --- | --- | --- | --- | --- |
| 1280×720 | 1 | 62.22 | 17.61 | 19.23 | 0 |
| 1280×720 | 7 | 62.23 | 17.35 | 18.74 | 0 |
| 1920×1080 | 1 | 62.32 | 17.56 | 19.97 | 0 |
| 1920×1080 | 7 | 62.20 | 17.89 | 20.90 | 0 |

[Raw pacing data](display_pacing.json), [log](display_pacing.txt). Millisecond timer granularity means the nominal 60 FPS limiter can average slightly above 60. Some individual intervals exceed 16.67 ms; these samples do not certify a strict per-frame deadline. No sampled interval exceeded 33.33 ms. These short stationary cases do not cover all boss effects, long-session behavior, or worst-case combat load.

## Reproduce

From the checkout:

```sh
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m pytest tests/scripts tests/accounts/test_account_creation_screen.py tests/unit/p0 tests/integration/gameplay -q
.venv/bin/python -m build --outdir dist/local-campaign-followup
```

Create a separate environment and install either artifact below. From outside the repository, use its interpreter:

```sh
SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy /path/to/env/bin/python /path/to/repo/scripts/testing/check_local_campaign_candidate.py --output /tmp/kaiju-x11
SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy /path/to/env/bin/python /path/to/repo/scripts/testing/check_local_campaign_display.py --output /tmp/kaiju-pacing.json
```

The display check opens temporary windows; closing one cancels that check. For installed regression checks, copy `tests/unit/p0/gameplay` outside the checkout, install pytest in the isolated environment, and run that copy. Verify the package import path in the JSON results points into the environment.

## Reviewable artifacts

- [Updated wheel](../../../dist/local-campaign-followup/kaiju_guardians-0.1.0-py3-none-any.whl)
- [Updated source archive](../../../dist/local-campaign-followup/kaiju_guardians-0.1.0.tar.gz)
- [Desktop lobby capture](x11/splash.png)
- [Desktop final-zone capture](x11/zone_7.png)

Artifacts retain development version 0.1.0 and live in Git-ignored build output. Use the manifest hashes to identify this candidate, rather than the version alone.

## Remaining release checks

- Human solo/cooperative playthrough and replay using normal movement and damage, including the optional rhythm finale. Automated journeys accelerate positioning and damage.
- Audible sound mix and device behavior; no listening assessment was performed.
- Broader platform decision; only Linux was tested. Windows remains untested.
- Account and legacy multiplayer are explicitly excluded from this milestone; retain their [separate failure record](WIDER_TEST_FAILURES.md).
- Richard's release decision after reviewing the exact candidate and remaining limitations.
