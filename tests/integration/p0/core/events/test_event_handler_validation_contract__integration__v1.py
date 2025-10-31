"""Contract validation tests for handler fixture scanning CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = (
    Path(__file__).resolve().parents[5]
    / "scripts"
    / "validation"
    / "scan_event_handler_fixtures.py"
)


@pytest.mark.integration
class TestEventHandlerValidationContract:
    """Verify contract enforcement for handler fixture validation."""

    def test_cli_flags_invalid_fixture(self) -> None:
        repo_root = Path(__file__).resolve().parents[5]
        fixtures_dir = (
            repo_root / "src" / "kaiju_guardians" / "core" / "events" / "fixtures"
        )
        temp_module = fixtures_dir / "__validation_tmp_fixture.py"

        temp_module.write_text(
            """
from kaiju_guardians.core.events.interfaces.i_event_handler import EventHandlerBase


class InvalidFixture(EventHandlerBase):
    def __init__(self) -> None:
        super().__init__("invalid_fixture", ["invalid.event"], is_async=False)

    def _process_event(self, event):
        return True
""".lstrip(),
            encoding="utf-8",
        )

        module_name = "kaiju_guardians.core.events.fixtures.__validation_tmp_fixture.InvalidFixture"

        try:
            result = subprocess.run(  # nosec B603
                [sys.executable, str(SCRIPT_PATH), "--paths", str(temp_module)],
                capture_output=True,
                text=True,
                check=False,
            )

            assert result.returncode == 1, result.stderr

            payload = json.loads(result.stdout)
            assert any(
                entry.get("fixture", "").endswith(module_name)
                for entry in payload.get("violations", [])
            ), payload

        finally:
            temp_module.unlink(missing_ok=True)
            sys.modules.pop(
                "kaiju_guardians.core.events.fixtures.__validation_tmp_fixture", None
            )
            pycache_dir = fixtures_dir / "__pycache__"
            if pycache_dir.exists():
                for cached in pycache_dir.glob("__validation_tmp_fixture*.pyc"):
                    cached.unlink(missing_ok=True)
