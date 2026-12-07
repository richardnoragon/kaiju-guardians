# Decisions

Recorded 2026-10-02. Implementation entries document observed choices, without inventing historical approval dates.

## ADR-001: Default to the local playable

**Status:** Implemented. **Evidence:** [launcher](src/kaiju_guardians/main.py).

The default entry point launches `gameplay.first_playable.run`; `--legacy` retains the older framework. This provides direct access to the campaign while keeping framework maintenance possible. Consequence: the two paths require separate validation and do not automatically share all features.

## ADR-002: Versioned local JSON profiles

**Status:** Implemented. **Evidence:** [profile store](src/kaiju_guardians/gameplay/profile_store.py), commit `bd9e4e4`.

A normalized username identifies a local file containing completed-level checkpoints. Temporary-file replacement and format validation support persistence without a server. Consequence: usernames do not authenticate users; continuous encounter state is not saved, and compatibility needs explicit tests.

## ADR-003: Seven-zone campaign content

**Status:** Implemented. **Evidence:** [campaign definitions](src/kaiju_guardians/gameplay/campaign_content.py), commit `9ada427`.

The campaign expands beyond the earlier two-level slice with training, combat, and progression. Consequence: acceptance checks must cover the expanded route and older save translation; early specifications are historical context.

## ADR-004: Keep the existing MIT declaration

**Status:** Existing repository choice. **Evidence:** [LICENSE](LICENSE), [package metadata](pyproject.toml).

The supplied template offers alternatives, but the repository already declares MIT. This documentation preserves that choice. Asset provenance remains a separate distribution concern.

## ADR-005: Prioritize local-play stability

**Status:** Confirmed by the owner on 2026-10-02.

Richard Noragon is the maintainer. Communication is through GitHub only; no separate private contact is designated. The next priority is polishing and stabilizing local play. Consequence: roadmap work centers on campaign regressions, saves, usability, and packaging before optional online expansion.

## Pending decisions

Supported release platforms, candidate trial duration, and distribution channel remain unspecified. GitHub private vulnerability reporting availability needs verification. Future decision records should include context, alternatives, consequences, status, and evidence.

## ADR-006: Scope this milestone to the local campaign

**Status:** Confirmed by Richard on 2026-10-02.

This release milestone covers the default local campaign. Account and legacy multiplayer failures are tracked separately in the [wider-system failure record](reports/qa/local_campaign_followup_2026_10_02/WIDER_TEST_FAILURES.md). Their tests do not block local-campaign acceptance, and this validation does not establish readiness for those systems. Human playtesting, audible sound checks, platform coverage, and Richard's final release decision remain separate requirements.
