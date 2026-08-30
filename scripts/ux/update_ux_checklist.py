#!/usr/bin/env python3
"""Refresh UX beta readiness checklist artifacts."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, cast

MAX_PIP_ROWS = 10


def repo_root() -> Path:
    """Return repository root directory."""
    return Path(__file__).resolve().parents[2]


def resolve_specify_feature(repo_path: Path | None = None) -> str:
    """Determine the feature directory to validate for checklist generation."""
    repo = repo_path or repo_root()

    env_feature = os.getenv("SPECIFY_FEATURE", "").strip()
    if env_feature:
        return env_feature

    git_result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"],
        check=False,
        capture_output=True,
        text=True,
    )
    branch = git_result.stdout.strip()
    if branch and re.match(r"^\d{3}-", branch):
        return branch

    specs_dir = repo / "specs"
    candidates = []
    if specs_dir.is_dir():
        for child in sorted(specs_dir.iterdir(), key=lambda p: p.name):
            if child.is_dir() and re.match(r"^\d{3}-", child.name):
                candidates.append(child.name)
    if candidates:
        return candidates[-1]
    return "002-ux-beta-readiness"


def check_prerequisites() -> dict[str, Any]:
    """Invoke SpecKit prerequisite script and return JSON payload."""
    root = repo_root()
    feature_dir_name = resolve_specify_feature(root)
    feature_dir = root / "specs" / feature_dir_name

    # GitHub Actions and CI can run from main/default branch; ensure the SpecKit tooling
    # resolves the intended feature directory instead of enforcing a feature branch name.
    if shutil.which("pwsh") is None:
        docs: list[str] = []
        for relative_name in ("research.md", "data-model.md", "quickstart.md", "tasks.md"):
            if (feature_dir / relative_name).exists():
                docs.append(relative_name)
        return {"FEATURE_DIR": str(feature_dir), "AVAILABLE_DOCS": docs}

    script = (
        root
        / "KaijuGuardians"
        / ".specify"
        / "scripts"
        / "powershell"
        / "check-prerequisites.ps1"
    )
    env = os.environ.copy()
    env["SPECIFY_FEATURE"] = feature_dir_name
    cmd = [
        "pwsh",
        "-NoProfile",
        "-File",
        str(script),
        "-Json",
        "-IncludeTasks",
        "-RequireTasks",
    ]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True, env=env)
    payload = result.stdout.strip()
    if not payload:
        raise RuntimeError("check-prerequisites.ps1 returned no JSON output")
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Unable to parse prerequisite JSON payload",
        ) from exc
    return cast(dict[str, Any], data)


def capture_pip_list(limit: int) -> tuple[list[str], int]:
    """Return pip freeze lines and total length."""
    cmd = [sys.executable, "-m", "pip", "list", "--format=freeze"]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return lines[:limit], len(lines)


def write_json(path: Path, data: dict[str, Any]) -> None:
    """Persist JSON data with indentation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def format_available_docs(docs: Iterable[str]) -> list[str]:
    """Return markdown bullet lines for docs."""
    return [f"  - `{doc}`" for doc in docs]


def render_markdown(
    feature_dir: str,
    docs: Iterable[str],
    python_version: str,
    pip_excerpt: Iterable[str],
    pip_count: int,
    timestamp: str,
) -> str:
    """Render markdown report for UX beta checklist."""
    doc_lines = "\n".join(format_available_docs(docs))
    pip_lines = "\n".join(f"  {line}" for line in pip_excerpt)
    truncated_note = (
        "full inventory"
        if pip_count <= MAX_PIP_ROWS
        else f"first {MAX_PIP_ROWS} of {pip_count} packages"
    )
    return (
        "# UX Beta Checklist Log\n\n"
        f"## Latest Check ({timestamp})\n\n"
        f"- FEATURE_DIR: `{feature_dir}`\n"
        "- AVAILABLE_DOCS:\n"
        f"{doc_lines}\n\n"
        "## Python Environment Snapshot\n\n"
        f"- Version: `{python_version}`\n"
        "- `pip list --format=freeze` (excerpt):\n\n"
        "  ```text\n"
        f"{pip_lines}\n"
        "  ```\n\n"
        f"  _Excerpt shows {truncated_note}; run pip list for details._\n\n"
        "## Generation Metadata\n\n"
        "- Source script: `scripts/ux/update_ux_checklist.py`\n"
        "- Prerequisite JSON: `specs/002-ux-beta-readiness/checklists/raw/"
        "check_prerequisites.json`\n"
    )


def main() -> None:
    data = check_prerequisites()
    feature_dir = data.get("FEATURE_DIR", "")
    available_docs = data.get("AVAILABLE_DOCS", [])
    json_path = (
        repo_root()
        / "specs"
        / "002-ux-beta-readiness"
        / "checklists"
        / "raw"
        / "check_prerequisites.json"
    )
    write_json(json_path, data)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    python_version = f"Python {sys.version.split()[0]}"
    pip_excerpt, pip_total = capture_pip_list(MAX_PIP_ROWS)

    markdown = render_markdown(
        feature_dir,
        available_docs,
        python_version,
        pip_excerpt,
        pip_total,
        timestamp,
    )
    md_path = (
        repo_root() / "specs" / "002-ux-beta-readiness" / "checklists" / "ux_beta.md"
    )
    md_path.write_text(markdown, encoding="utf-8")
    print(f"Updated UX beta checklist artifacts at {timestamp}.")


if __name__ == "__main__":
    main()
