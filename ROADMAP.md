# Roadmap

Reviewed 2026-10-02. Maintainer: Richard Noragon. The confirmed priority is **polish and stabilize local play**. No delivery dates are committed.

## Implemented foundation

- Local playable with one to three guardian slots.
- Named profiles, checkpoint continuation, and developer level access (`bd9e4e4`).
- Seven-zone campaign, training, combat, world assets, and progression (`9ada427`).
- Focused gameplay tests under `tests/unit/p0/gameplay/`.
- Separate framework, account, and multiplayer infrastructure.

Implemented means present in source, not certified release-ready.

## Next milestone: stable local campaign

1. Validate training through final-zone completion and replay with solo and cooperative parties.
2. Exercise save compatibility, unlocks, upgrades, rewards, and checkpoint recovery.
3. Polish controls, objective clarity, sound, and window scaling using playtest feedback.
4. Resolve relevant regressions and measure performance on agreed target hardware.
5. Build and smoke-test an installable candidate in a clean environment.

Exit criteria: reproducible test evidence, completed manual campaign checks, documented known issues, and Richard's release decision.

## Validation progress — 2026-10-02

- [x] Automated training, seven-zone completion, checkpoint reload, and final replay for one, two, and three players.
- [x] Save validation, supported legacy translations, interrupted-write recovery, unlocks, upgrades, and rewards checked.
- [x] Fixed campaign completion loss on earlier-zone replay, malformed save acceptance, letterbox click mapping, misleading victory text, and an obscured lobby shortcut.
- [x] Captured headless frame-work measurements on this machine against the 60 FPS budget.
- [x] Built wheel and source distribution; installed and exercised the wheel outside the checkout.
- [x] Real X11 display frame-work and normal-limiter pacing checks on this machine.
- [x] Clean source-archive installation and 151 installed gameplay tests, as well as wheel validation.
- [ ] Hands-on campaign playthrough and audible sound assessment.
- [x] Richard confirmed local-campaign-only scope; account and legacy multiplayer failures are tracked separately.
- [ ] Confirm supported release platforms beyond the tested Linux environment.
- [ ] Richard's release decision after reviewing the remaining evidence.

See the [latest validation report](reports/qa/local_campaign_followup_2026_10_02/README.md) and [deferred wider failures](reports/qa/local_campaign_followup_2026_10_02/WIDER_TEST_FAILURES.md) for commands, results, limitations, and candidate artifacts. Automated campaign tests accelerate positioning and damage; they do not establish human playability or balance.

## Local campaign polish — 2026-10-03

- [x] Restarting an earlier zone preserves unlocked map access, cleared zones, rewards, and active party slots.
- [x] After the boss is defeated, objective guidance points to remaining foes, crystals, or the exit beacon.
- [x] Typing a profile name no longer toggles sound with V; sound toggles show in-game feedback and no longer appear as training save failures.
- [x] Missing or unknown combat cues are skipped so later valid sounds can still play.
- [x] Gameplay unit and integration checks: **160 passed**, including nine new regression cases in `tests/unit/p0/gameplay/test_local_campaign_polish.py`.

Reproduce: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m pytest tests/unit/p0/gameplay tests/integration/gameplay -q -o addopts=''`.
These checks use dummy audio/display drivers. Hands-on play and audible sound assessment remain open; the previously built candidates do not include this polish.

## Level outcome animations — 2026-10-03

- [x] Next-level keyboard and mouse actions play a 1.8-second beacon animation with a rising chime before entering the next zone.
- [x] Party defeat plays a fractured-beacon animation and descending cue once, then shows replay/map options.
- [x] Transitions pause gameplay, preserve progression, honor sound mute, and offer F6 skip and H reduced motion.
- [x] Gameplay unit and integration checks: **168 passed**, including eight transition regression cases. Real Pygame rendering and dummy-mixer playback were exercised; no audible listening assessment was performed.

## Later candidates

- Further content and accessibility improvements based on feedback.
- Consolidate duplicated framework and playable behavior where useful.
- Reassess online multiplayer and account integration after local stability.
- Broaden packaging and platform coverage.

These are unscheduled candidates. Historical beta reports are references, not current release evidence. See [Testing](TESTING.md) and [Release process](RELEASE_PROCESS.md).

## Maps and party position markers — 2026-10-03

- [x] Current campaign and seven zone SVG maps in `assets/maps/`, generated from campaign content. Static progress and player positions are labeled examples; original PNGs remain historical concepts.
- [x] Playable map shows build status, pending playtest/release review, live cleared/unlocked progress, and party location independently of the selected destination. Legend matches actual node states.
- [x] Stable P1 cyan, P2 amber, P3 violet badges follow active players in gameplay, training, and advance/defeat animations. Defeated players retain a DOWN badge; ability HUD colors match player slots.
- [x] Gameplay unit and integration suite: **172 passed**, including map location, transition position, inactive slot, reduced-motion, and edge visibility checks. Eight generated SVGs parsed successfully.
- [x] Inspected real Pygame frames using dummy display/audio drivers; captures in `reports/qa/map_markers_2026_10_03/`. Hands-on play and audible assessment remain pending.

Regenerate asset maps: `PYTHONPATH=src .venv/bin/python scripts/art_map_status.py`.
