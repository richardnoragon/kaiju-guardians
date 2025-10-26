#!/usr/bin/env python3
"""Generate the UX beta test profile from the project template."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

TEMPLATE_FILENAME = "ux_beta.template.yaml"
OUTPUT_FILENAME = "ux_beta.yaml"
PLACEHOLDER_TIMESTAMP = "1970-01-01T00:00:00Z"


class BootstrapError(Exception):
    """Raised when the bootstrap process encounters a fatal issue."""


def repo_root() -> Path:
    """Return the repository root directory."""

    return Path(__file__).resolve().parents[2]


def load_template(path: Path) -> str:
    """Read the template file contents."""

    if not path.exists():
        raise BootstrapError(f"Template file not found: {path}")

    contents = path.read_text(encoding="utf-8")
    if PLACEHOLDER_TIMESTAMP not in contents:
        raise BootstrapError(
            "Template is missing the timestamp placeholder."
            f" Expected '{PLACEHOLDER_TIMESTAMP}'."
        )

    return contents


def render_profile(template: str, timestamp: str) -> str:
    """Return the profile YAML with the timestamp injected."""

    return template.replace(PLACEHOLDER_TIMESTAMP, timestamp)


def write_profile(path: Path, content: str, *, force: bool) -> None:
    """Persist the rendered profile to disk."""

    if path.exists() and not force:
        raise BootstrapError(
            f"Profile already exists at {path}. Use --force to overwrite."
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""

    parser = argparse.ArgumentParser(
        description="Bootstrap the UX beta tester profile from the template."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing ux_beta.yaml profile file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the rendered profile instead of writing to disk.",
    )
    return parser


def generate_timestamp() -> str:
    """Return an ISO-8601 timestamp in UTC."""

    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    root = repo_root()
    template_path = root / "config" / "test_profiles" / TEMPLATE_FILENAME
    output_path = root / "config" / "test_profiles" / OUTPUT_FILENAME

    try:
        template = load_template(template_path)
        timestamp = generate_timestamp()
        rendered = render_profile(template, timestamp)

        if args.dry_run:
            print(rendered)
            return

        write_profile(output_path, rendered, force=args.force)
    except BootstrapError as error:
        parser.error(str(error))

    print(
        "Generated ux_beta profile",
        f"at {output_path.relative_to(root)} with timestamp {timestamp}.",
    )


if __name__ == "__main__":
    main()
