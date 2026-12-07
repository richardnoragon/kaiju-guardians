# Release process

**Proposed working process.** Richard Noragon is the maintainer; target platforms, trial duration, and distribution channel still need to be chosen. This document does not establish automated publishing.

## 1. Scope and feature freeze

Select the roadmap scope, candidate commit, platforms, and known issues. Freeze new features for the candidate. Recheck affected behavior after fixes. Richard reviews the candidate before release.

## 2. Version and notes

`pyproject.toml` currently declares `0.1.0`. Review other version declarations before changing it. Apply major/minor/patch intent from the supplied versioning guidance, documenting pre-1.0 breaks explicitly. Use a Python-compatible candidate version such as `0.2.0rc1` and record the corresponding tag consistently.

Update [Changelog](CHANGELOG.md) with version, date, commits, known issues, and save compatibility. The supplied generic versioning documents are adoption guidance; automated enforcement has not been demonstrated.

## 3. Validate and build

Run [Testing](TESTING.md), including full regression and manual campaign/save checks on the agreed platforms. Review dependencies and asset provenance. Record failures and their disposition.

Build in a clean checkout or temporary worktree:

```sh
python -m pip install build
python -m build
```

The existing `make build` invokes `make clean`, which deletes `reports/`; the direct build command preserves that evidence. Install the wheel in a fresh environment and verify startup, packaged assets, training, and checkpoint continuation. Record artifact hashes and source revision.

## 4. Candidate trial and approval

Agree a trial period before distributing a candidate. Collect playtest feedback, complete usability checks, fix blockers, and rerun relevant validation. Richard reviews test evidence, known issues, save compatibility, and distribution contents before approving release. Historical beta reports do not substitute for this candidate's evidence.

## 5. Publish and recover

After approval, tag the reviewed commit and publish its verified artifacts and notes through the chosen channel. Verify installation from the published artifact. Do not substitute a different build under an existing release identifier.

For a defective release, stop recommending it, document the problem, and issue a corrected version. Preserve previous artifacts. Explain whether earlier builds can read new saves; back up profiles before rollback and do not assume reverse migration is safe.
