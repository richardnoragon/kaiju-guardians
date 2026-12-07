# Changelog

Package metadata currently reads `0.1.0`. No local Git release tags were present during review; no published release date is inferred.

## Unreleased

### Added

- Root architecture, decisions, roadmap, testing, release process, security, conduct, license notes, FAQ, user guide, and document index (this documentation change).

### Changed

- README and contribution guidance describe the active campaign, actual Git remote, and confirmed maintainer and priorities (this documentation change).

### Fixed

- Preserve campaign completion when saving a replay of an earlier zone.
- Reject malformed reward containers and non-integer profile versions without replacing the original save.
- Align pointer hit testing with the rendered letterbox at fractional window scales.
- Distinguish clearing a zone from saving progress, label the map shortcut correctly, and keep lobby shortcuts visible.

- Restore final-zone credit from completed legacy profiles without an upgrade ledger.
- Fix the missing enemy action enum import and script-package collection collision; align stale combat/account-creation fixtures with their current contracts.

### Validation

- Expanded focused coverage from 128 to 151 gameplay tests, including training-to-finale checkpoint journeys for all party sizes.
- Added an installed-candidate smoke and frame-work measurement script. See the [validation report](reports/qa/local_campaign_2026_10_02/README.md); the full repository suite is not passing.

- Follow-up validation: 540 targeted tests pass; 151 gameplay tests pass from both installed wheel and source archive. Real X11 frame-work and limiter checks are recorded in the [latest report](reports/qa/local_campaign_followup_2026_10_02/README.md).

### Referenced development history

These commits identify existing implementation without assigning it to a published release:

- `9ada427`: Expand playable campaign with combat, world assets, and progression.
- `bd9e4e4`: Add named checkpoints and developer level access.
- `6ba236f`: Show exit beacon and add second playable level.
- `736e150`: Allow solo guardian movement with arrow keys.

At release, group verified changes under a version and date, link the tag, and use Added, Changed, Fixed, Deprecated, Removed, and Security categories as appropriate.
