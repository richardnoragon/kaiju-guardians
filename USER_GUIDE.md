# User guide

## Start

Follow [installation](README.md#install-and-play), then run:

```sh
python -m kaiju_guardians --resolution 1280x720
```

Enter a username of 3–24 characters, starting with a letter, using letters, numbers, underscores, or hyphens. Names are normalized to lowercase. `developer` is reserved.

Choose Create / New Game, select your guardians, complete the Training Nexus, and enter the campaign. On party selection, use 1–3 for player count, Tab for the selected slot, Left/Right for its guardian, and Enter to begin. Follow contextual prompts on screen.

## Controls

| Action | Key |
| --- | --- |
| Player 1 movement / pulse | WASD / Space; arrows also work solo |
| Player 2 movement / pulse | Arrow keys / Right Ctrl |
| Player 3 movement / pulse | IJKL / Enter |
| Player 1 powers | Q / E / Z / X |
| Join or leave | 1 / 2 / 3; one guardian stays active |
| Solo guardian switch | Tab |
| Interact | F |
| Upgrades | U |
| Campaign map during mission | M |
| Training | T |
| Guardian guide | B |
| Sound toggle | V |
| Restart encounter | R |
| Save after victory | S or Save Progress |
| Advance after victory | N or Enter |
| Quit | Escape |

Controls depend on the active screen. C opens the campaign map from the opening screen. Training, dialogue, and special encounters display additional prompts. Complete zone objectives and reach the ready exit beacon to progress.

## Saves

Select Save Progress after victory. Later, enter the same username and select Continue Save (F5). Checkpoints restore the party and progression at a level boundary, rather than movement or damage midway through a fight.

Profile directory precedence:

1. `KAIJU_GUARDIANS_SAVE_DIR`, if set.
2. `$XDG_DATA_HOME/kaiju-guardians/profiles`, if XDG_DATA_HOME is set.
3. `~/.local/share/kaiju-guardians/profiles` otherwise.

Close the game before copying or restoring profiles. Local usernames are not password-protected accounts.

## Developer level selection

On a POSIX shell:

```sh
KAIJU_GUARDIANS_DEV_MODE=1 python -m kaiju_guardians
```

In PowerShell, set `$env:KAIJU_GUARDIANS_DEV_MODE="1"` before launching. Choose a level and select Start Dev Level or F10. Developer play does not write player checkpoints.

## Troubleshooting

- **Module not found:** activate the intended environment and reinstall with `python -m pip install -e .`.
- **Invalid resolution:** use `WIDTHxHEIGHT`, at least 320×240.
- **Continue unavailable:** check username and save-directory override. A new profile may not have a completed-level checkpoint.
- **Unreadable save:** preserve the original, report the error, and restore a known-good backup.
- **Environment broke after moving the project:** recreate it; see the [development launch guide](docs/PLAY_AND_DEVELOP.md).

Report bugs through the GitHub link in [README](README.md), including OS, Python version, commit, and reproduction steps.

### Player position markers and map status

P1 is cyan, P2 amber, and P3 violet regardless of the assigned guardian.
Position badges follow active players during play and training, remain visible
through level outcome animations, and show DOWN for fallen guardians.
On the campaign map, badges identify the party's current zone. The white ring
selects a destination; moving that selection does not move the party.
Green nodes are available, gold nodes cleared, and gray nodes locked.
Build status and upcoming playtest/release review appear separately from your
saved campaign progress. Current reference maps are in `assets/maps/`; their
progress and positions are illustrative examples.
