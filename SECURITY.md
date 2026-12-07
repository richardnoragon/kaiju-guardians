# Security

## Version support

The project is in development with package version `0.1.0`. A supported-release matrix and security maintenance window have not been established. Include the affected commit when reporting an issue.

## Reporting

Richard Noragon maintains the project. Reports use [GitHub](https://github.com/richardnoragon/kaiju-guardians) only; no email or other private contact is designated.

For vulnerabilities, use the repository's Security tab to report privately **if that feature is enabled**. Its availability has not been verified. If unavailable, open a minimal issue requesting a GitHub reporting route without publishing exploit details or personal data. Ordinary public issues are not confidential. No acknowledgement or fix deadline is established.

A useful vulnerability report includes affected commit and component, impact, minimal reproduction, and mitigation if known.

## Local data

The default playable stores JSON profiles in `KAIJU_GUARDIANS_SAVE_DIR` when set, otherwise `$XDG_DATA_HOME/kaiju-guardians/profiles`, or `~/.local/share/kaiju-guardians/profiles` when XDG_DATA_HOME is unset. The code uses this fallback rather than a Windows-specific location.

Profiles contain usernames, training completion, and campaign checkpoints. They are neither authenticated online accounts nor encrypted storage. Filesystem access allows reading or changing them. `KAIJU_GUARDIANS_DEV_MODE=1` enables local developer access; it does not write player checkpoints.

Account, telemetry, and crash-reporting components elsewhere in the repository need their own configuration and data-flow review before use. Their presence does not establish a privacy or security guarantee for a build.

## Backup and recovery

Close the game and copy the profile directory to a separate backup before replacing builds or testing migrations. Restore with the game closed and retain the original until continuation is verified. Use disposable profile directories for testing. Temporary-file replacement is not a backup.

See [Architecture](ARCHITECTURE.md) and [Release process](RELEASE_PROCESS.md).
