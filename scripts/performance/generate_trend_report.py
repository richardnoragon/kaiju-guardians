#!/usr/bin/env python3
"""Generate UI performance trend reports against a stored baseline."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple, cast

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVENT_LOG_PATH = PROJECT_ROOT / "reports" / "ux" / "telemetry" / "test_run_events.log"
BASELINE_DIR = PROJECT_ROOT / "reports" / "ux" / "baselines"
TREND_DIR_DEFAULT = PROJECT_ROOT / "reports" / "ux" / "performance" / "trends"


def _json_safe(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return str(value)


def _write_event(event: str, **details: Any) -> None:
    EVENT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": str(event),
    }
    for key, value in sorted(details.items()):
        payload[str(key)] = _json_safe(value)
    line = json.dumps(payload, ensure_ascii=True)
    with EVENT_LOG_PATH.open("a", encoding="ascii") as stream:
        stream.write(line + "\n")


def _load_json(path: Path) -> Dict[str, Any]:
    try:
        return cast(
            Dict[str, Any],
            json.loads(path.read_text(encoding="utf-8")),
        )
    except FileNotFoundError as exc:  # noqa: BLE001
        raise SystemExit(f"Baseline/profile file not found: {path}") from exc


def _find_latest_baseline(directory: Path) -> Path:
    candidates: List[Tuple[int, str, Path]] = []
    for path in sorted(directory.glob("ui_render_baseline_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            runs = int(data.get("runs", 0))
            captured = str(data.get("captured_at", ""))
        except (ValueError, json.JSONDecodeError):  # noqa: BLE001
            runs = 0
            captured = ""
        candidates.append((runs, captured, path))

    if not candidates:
        raise SystemExit(f"No baseline files found in {directory}")
    candidates.sort(key=lambda item: (item[0], item[1], str(item[2])))
    return candidates[-1][2]


def _select_resolutions(
    baseline: Dict[str, Any],
    profile: Dict[str, Any],
    preset: str,
) -> Iterable[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
    presets = baseline.get("presets", {})
    if preset not in presets:
        raise SystemExit(f"Preset '{preset}' not found in baseline file")

    baseline_resolutions = presets[preset]
    profile_resolutions = profile.get("resolutions", {})
    intersection = sorted(set(baseline_resolutions) & set(profile_resolutions))
    if not intersection:
        raise SystemExit("No overlapping resolutions between baseline and profile")

    for resolution in intersection:
        yield (
            resolution,
            baseline_resolutions[resolution],
            profile_resolutions[resolution],
        )


def _build_resolution_summary(
    resolution: str,
    baseline_entry: Dict[str, Any],
    profile_entry: Dict[str, Any],
    budget_ms: float,
) -> Dict[str, Any]:
    baseline_summary = baseline_entry.get("summary", {})
    current_metrics = profile_entry

    baseline_avg = float(baseline_summary.get("avg_frame_ms", {}).get("mean", 0.0))
    baseline_p95 = float(baseline_summary.get("p95_frame_ms", {}).get("max", 0.0))
    baseline_over_budget = float(
        baseline_summary.get("over_budget_pct", {}).get("max", 0.0)
    )

    current_avg = float(current_metrics.get("avg_frame_ms", 0.0))
    current_p95 = float(current_metrics.get("p95_frame_ms", 0.0))
    current_over_budget = float(current_metrics.get("over_budget_pct", 0.0))

    delta_avg = current_avg - baseline_avg
    delta_p95 = current_p95 - baseline_p95
    delta_over_budget = current_over_budget - baseline_over_budget

    pct_change_avg = (
        ((current_avg - baseline_avg) / baseline_avg * 100.0) if baseline_avg else None
    )

    return {
        "resolution": resolution,
        "baseline": {
            "avg_frame_ms_mean": baseline_avg,
            "p95_frame_ms_max": baseline_p95,
            "over_budget_pct_max": baseline_over_budget,
        },
        "current": {
            "avg_frame_ms": current_avg,
            "p95_frame_ms": current_p95,
            "over_budget_pct": current_over_budget,
            "over_budget_frames": current_metrics.get("over_budget_frames", 0),
            "frame_count": current_metrics.get("frame_count", 0),
            "frame_budget_ms": budget_ms,
        },
        "delta": {
            "avg_frame_ms": delta_avg,
            "p95_frame_ms": delta_p95,
            "over_budget_pct": delta_over_budget,
            "avg_frame_ms_pct_change": pct_change_avg,
        },
    }


def _append_event(summary: Dict[str, Any]) -> None:
    details = {
        "resolution": summary["resolution"],
        "baseline_avg": summary["baseline"]["avg_frame_ms_mean"],
        "current_avg": summary["current"]["avg_frame_ms"],
        "delta_avg": summary["delta"]["avg_frame_ms"],
        "baseline_p95": summary["baseline"]["p95_frame_ms_max"],
        "current_p95": summary["current"]["p95_frame_ms"],
        "delta_p95": summary["delta"]["p95_frame_ms"],
        "baseline_over_budget_pct": summary["baseline"]["over_budget_pct_max"],
        "current_over_budget_pct": summary["current"]["over_budget_pct"],
        "delta_over_budget_pct": summary["delta"]["over_budget_pct"],
    }
    _write_event("performance_trend_summary", **details)


def _run(args: argparse.Namespace) -> None:
    if args.baseline:
        baseline_path = Path(args.baseline)
    else:
        baseline_path = _find_latest_baseline(BASELINE_DIR)
    profile_path = Path(args.profile)

    baseline_path = baseline_path.resolve()
    profile_path = profile_path.resolve()
    output_dir = Path(args.output_dir or TREND_DIR_DEFAULT)
    output_dir.mkdir(parents=True, exist_ok=True)

    baseline_data = _load_json(baseline_path)
    profile_data = _load_json(profile_path)

    budget_ms = float(profile_data.get("frame_budget_ms", 16.67))
    results: List[Dict[str, Any]] = []
    for resolution, baseline_entry, profile_entry in _select_resolutions(
        baseline_data, profile_data, args.preset
    ):
        summary = _build_resolution_summary(
            resolution,
            baseline_entry,
            profile_entry,
            budget_ms,
        )
        results.append(summary)
        _append_event(summary)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = output_dir / f"trend_{args.preset}_{timestamp}.json"
    try:
        baseline_display = str(baseline_path.relative_to(PROJECT_ROOT))
    except ValueError:
        baseline_display = str(baseline_path)

    try:
        profile_display = str(profile_path.relative_to(PROJECT_ROOT))
    except ValueError:
        profile_display = str(profile_path)

    payload = {
        "generated_at": timestamp,
        "baseline_file": baseline_display,
        "profile_file": profile_display,
        "preset": args.preset,
        "resolutions": results,
    }
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate performance trend reports comparing profile output to" " baseline"
        ),
    )
    parser.add_argument(
        "--profile",
        required=True,
        help="Path to the profile JSON file produced by profile_ui_rendering",
    )
    parser.add_argument(
        "--baseline",
        help=(
            "Optional path to a baseline JSON file. Defaults to the latest"
            " baseline in reports/ux/baselines"
        ),
    )
    parser.add_argument(
        "--output-dir",
        help=(
            "Directory to store the generated trend report (default:"
            " reports/ux/performance/trends)"
        ),
    )
    parser.add_argument(
        "--preset",
        default="settings_menu",
        help="Preset name used for comparison (default: settings_menu)",
    )
    return parser


def main(argv: List[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    _run(args)


if __name__ == "__main__":
    main()
