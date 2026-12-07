# Contributing

Richard Noragon maintains this project. Questions and contributions go through [GitHub](https://github.com/richardnoragon/kaiju-guardians).

## Setup

Create and activate a Python 3.10+ virtual environment as described in [README](README.md), then install:

```sh
python -m pip install -e ".[dev]"
python -m pip install -r requirements-dev.txt
pre-commit install
```

The requirements file supplies additional test plugins. See [Testing](TESTING.md).

## Branch and review workflow

1. Branch from current `main` with a descriptive name such as `feature/campaign-map` or `fix/profile-load`.
2. Keep changes focused and preserve unrelated work.
3. Add meaningful behavior and regression tests. For documentation, check content and links.
4. Update relevant documentation and the unreleased changelog.
5. Run relevant checks and manually exercise changed player flows.
6. Open a pull request describing the problem, resulting behavior, validation, and limitations.

Request maintainer review before merging. Branch-protection settings have not been verified. Use conventional commits such as `fix(profiles): preserve unlocks`; common types are `feat`, `fix`, `docs`, `style`, `refactor`, `test`, and `chore`.

## Standards

Use Black and isort with the repository's 88-character configuration, typed signatures, and useful public API docstrings. Pylint and mypy are configured in `pyproject.toml`. Run `make format-check` and `make lint` as appropriate and identify existing failures separately.

Keep gameplay logic testable without a display. Follow established asset conventions and document authorship and licensing of new assets. Check keyboard access, objective readability, shape cues, sound, and performance for player-facing changes.

## Pull request evidence

Include commands and results, screenshots when useful, save compatibility implications, and manual results for affected flows. No repository-wide coverage threshold is asserted here. Do not claim tests ran unless they did.

Report ordinary bugs with reproduction steps, commit, OS, and Python version. Remove personal information from logs. Follow [Security](SECURITY.md) and [Code of conduct](CODE_OF_CONDUCT.md). Priorities are in [Roadmap](ROADMAP.md).
