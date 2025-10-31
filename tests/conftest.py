"""Test configuration helpers, markers, and diagnostics logging."""

from __future__ import annotations

import inspect
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, cast

import pytest

# Ensure the project source directory is importable when running tests.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
EVENT_LOG_PATH = PROJECT_ROOT / "reports" / "ux" / "telemetry" / "test_run_events.log"
warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    module="websockets",
)
warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    message=r"websockets\.server\.WebSocketServerProtocol is deprecated",
)
warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    message=r"websockets\.legacy is deprecated",
)

project_root_str = str(PROJECT_ROOT)
if project_root_str not in sys.path:
    sys.path.insert(0, project_root_str)

src_path_str = str(SRC_PATH)
if src_path_str not in sys.path:
    sys.path.insert(0, src_path_str)


_PYTEST_MARKERS: tuple[tuple[str, str], ...] = (
    ("integration", "Run integration-level UX verification checks."),
    ("visual", "Run visual regression suites that require baseline assets."),
    ("performance", "Run performance measurements and timing assertions."),
)

_NON_TEST_CLASS_NAMES = {
    "TestResult",
    "TestCoverage",
    "TestEventHandler",
    "TestEvent",
    "TestConfigurationObserver",
    "TestConfigurationValidator",
}


def _write_event(event: str, **details: object) -> None:
    EVENT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **{key: details[key] for key in sorted(details)},
    }
    with EVENT_LOG_PATH.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(payload, ensure_ascii=False) + "\n")


def pytest_configure(
    config: pytest.Config,
) -> None:  # pragma: no cover
    for marker, description in _PYTEST_MARKERS:
        config.addinivalue_line("markers", f"{marker}: {description}")
    markers = [marker for marker, _ in _PYTEST_MARKERS]
    _write_event("session_configured", markers=markers, root=str(PROJECT_ROOT))


def pytest_sessionstart(session: pytest.Session) -> None:  # pragma: no cover
    session_name = session.name if session.name else "default"
    _write_event("session_start", session=session_name)


def pytest_sessionfinish(session: pytest.Session) -> None:  # pragma: no cover
    session_name = session.name if session.name else "default"
    _write_event("session_finish", session=session_name)


def pytest_runtest_setup(item: pytest.Item) -> None:  # pragma: no cover
    marker_names = sorted(item.keywords)
    _write_event("test_setup", nodeid=item.nodeid, markers=marker_names)


def pytest_runtest_logreport(
    report: pytest.TestReport,
) -> None:  # pragma: no cover
    _write_event(
        f"test_{report.when}",
        nodeid=report.nodeid,
        outcome=report.outcome,
        duration=getattr(report, "duration", 0.0),
    )


def pytest_runtest_teardown(item: pytest.Item) -> None:  # pragma: no cover
    _write_event("test_teardown", nodeid=item.nodeid)


def pytest_pycollect_makeitem(
    collector: pytest.Collector,
    name: str,
    obj: object,
) -> Optional[object]:
    del collector
    if inspect.isclass(obj) and name in _NON_TEST_CLASS_NAMES:
        return []
    return None


@pytest.fixture(scope="session")
def ux_reports_dir() -> Path:
    """Ensure the UX reports directory exists for test artifacts."""

    reports_dir = PROJECT_ROOT / "reports" / "ux"
    reports_dir.mkdir(parents=True, exist_ok=True)
    return reports_dir


@pytest.fixture(scope="session")
def ux_telemetry_dir(request: pytest.FixtureRequest) -> Path:
    """Provide the telemetry directory for tests that emit UX metrics."""

    reports_dir = cast(Path, request.getfixturevalue("ux_reports_dir"))
    telemetry_dir = reports_dir / "telemetry"
    telemetry_dir.mkdir(parents=True, exist_ok=True)
    return telemetry_dir


@pytest.fixture(scope="session")
def ux_visual_baseline_dir(request: pytest.FixtureRequest) -> Path:
    """Return the visual baseline directory, creating it if missing."""

    reports_dir = cast(Path, request.getfixturevalue("ux_reports_dir"))
    baseline_dir = reports_dir / "baselines"
    baseline_dir.mkdir(parents=True, exist_ok=True)
    return baseline_dir


@pytest.fixture(scope="session")
def ux_performance_log_dir(request: pytest.FixtureRequest) -> Path:
    """Return the performance report directory for timing artifacts."""

    reports_dir = cast(Path, request.getfixturevalue("ux_reports_dir"))
    performance_dir = reports_dir / "performance"
    performance_dir.mkdir(parents=True, exist_ok=True)
    return performance_dir


@pytest.fixture
def record_test_event() -> Callable[[str], None]:
    """Allow tests to append structured events to the shared log."""

    def _record(event: str, **details: object) -> None:
        _write_event(event, **details)

    return _record
