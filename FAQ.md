# Frequently asked questions

## What is playable?

The development runtime includes a Training Nexus and seven-zone local campaign for one to three players. The original two-level spec describes an earlier scope. See [User guide](USER_GUIDE.md).

## Do I need a server or online account?

Normal play uses local username profiles. Separate account and multiplayer modules do not make the default campaign an online game.

## Where are saves?

See [User guide](USER_GUIDE.md#saves). Continue with the same username. Completed-level checkpoints do not preserve every moment of an unfinished encounter.

## How do I test a later zone?

Enable `KAIJU_GUARDIANS_DEV_MODE=1`, use the profile screen's level picker, and press F10. Developer mode does not write player checkpoints.

## Why do documents disagree?

The repository contains design ambitions, historical reports, and earlier specifications. Start with the root guides and verify against current source and tests. Report inconsistencies with paths and the tested commit.

## How do I run the old framework?

Use `python -m kaiju_guardians --legacy --windowed`. It has a separate runtime path and needs separate validation.

## Is version 0.1.0 a verified public release?

That number comes from package metadata. No release date or platform guarantee is inferred. See [Changelog](CHANGELOG.md).

## Who maintains the project, and what is next?

Richard Noragon. Contact is through [GitHub](https://github.com/richardnoragon/kaiju-guardians). The priority is polishing and stabilizing local play; see [Roadmap](ROADMAP.md). For sensitive issues, read [Security](SECURITY.md) or [Code of conduct](CODE_OF_CONDUCT.md) before posting.
