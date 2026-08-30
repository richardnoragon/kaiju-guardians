#!/usr/bin/env python3
"""Collect repeated UI rendering profiles to establish regression baselines."""

from __future__ import annotations

import argparse
import gc
import json
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Optional,
    Sequence,
    Tuple,
)

from scripts.performance.profile_ui_rendering import (
    DEFAULT_RESOLUTIONS,
    ProfileSubject,
    ProfilingError,
    _create_preset_subject,
    _json_safe,
    _parse_clear_color,
    _profile_once,
)

PRESETS_DEFAULT: Tuple[str, ...] = (
    "main_menu",
    "settings_menu",
    "hud",
    "tutorial_entry",
)

DEFAULT_OUTPUT_DIR = Path("reports/ux/baselines")


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


class EventCollector:
    """Capture structured events emitted during profiling runs."""

    def __init__(self, preset: str, resolution: Tuple[int, int]) -> None:
        self._events: List[Dict[str, Any]] = []
        self._preset = preset
        self._resolution = f"{resolution[0]}x{resolution[1]}"
        self._run_index = -1

    def __call__(self, event: str, **details: Any) -> None:
        payload: Dict[str, Any] = {
            "event": str(event),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "preset": self._preset,
            "resolution": self._resolution,
            "run_index": self._run_index,
        }
        for key, value in details.items():
            payload[str(key)] = _json_safe(value)
        self._events.append(payload)

    def start_run(self, run_index: int) -> None:
        self._run_index = run_index

    @property
    def events(self) -> List[Dict[str, Any]]:
        return list(self._events)


def _subject_factory_builder(
    preset: str,
    collector: EventCollector,
) -> Callable[[Tuple[int, int]], ProfileSubject]:
    def _factory(resolution: Tuple[int, int]) -> ProfileSubject:
        return _create_preset_subject(preset, resolution, collector)

    return _factory


def _aggregate_metric_series(values: Iterable[float]) -> Dict[str, float]:
    series = list(values)
    if not series:
        return {
            "mean": 0.0,
            "min": 0.0,
            "max": 0.0,
        }
    return {
        "mean": statistics.fmean(series),
        "min": min(series),
        "max": max(series),
    }


def _summarise_runs(runs: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    metrics: Dict[str, List[float]] = {
        "avg_frame_ms": [],
        "max_frame_ms": [],
        "p95_frame_ms": [],
        "over_budget_pct": [],
    }
    for run in runs:
        metrics["avg_frame_ms"].append(float(run["avg_frame_ms"]))
        metrics["max_frame_ms"].append(float(run["max_frame_ms"]))
        metrics["p95_frame_ms"].append(float(run["p95_frame_ms"]))
        metrics["over_budget_pct"].append(float(run["over_budget_pct"]))
    return {key: _aggregate_metric_series(values) for key, values in metrics.items()}


def _collect_for_preset(
    *,
    preset: str,
    runs: int,
    resolutions: Sequence[Tuple[int, int]],
    frames: int,
    warmup_frames: int,
    delta_time: float,
    budget_ms: float,
    fps_cap: int,
    clear_color: Tuple[int, int, int],
    headless: bool,
) -> Dict[str, Any]:
    preset_results: Dict[str, Any] = {}
    for resolution in resolutions:
        width, height = resolution
        resolution_key = f"{width}x{height}"
        run_results: List[Dict[str, Any]] = []
        event_collector = EventCollector(preset, resolution)

        for run_index in range(runs):
            if headless:
                os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
                os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

            event_collector.start_run(run_index)
            subject_factory = _subject_factory_builder(preset, event_collector)
            metrics = _profile_once(
                subject_factory=subject_factory,
                resolution=resolution,
                frames=frames,
                warmup_frames=warmup_frames,
                delta_time=delta_time,
                budget_ms=budget_ms,
                fps_cap=fps_cap,
                clear_color=clear_color,
            )
            run_results.append(
                {
                    "run_index": run_index,
                    "avg_frame_ms": metrics["avg_frame_ms"],
                    "max_frame_ms": metrics["max_frame_ms"],
                    "p95_frame_ms": metrics["p95_frame_ms"],
                    "over_budget_pct": metrics["over_budget_pct"],
                    "recent_events": metrics.get("recent_events", []),
                }
            )
            gc.collect()

        preset_results[resolution_key] = {
            "runs": run_results,
            "summary": _summarise_runs(run_results),
            "events": event_collector.events,
        }
    return preset_results


def _parse_presets(values: Optional[Sequence[str]]) -> Tuple[str, ...]:
    if not values:
        return PRESETS_DEFAULT
    unknown = sorted(set(values) - set(PRESETS_DEFAULT))
    if unknown:
        raise ProfilingError("Unknown presets requested: " + ", ".join(unknown))
    return tuple(values)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=("Collect repeated UI rendering profiles for regression baselines"),
    )
    parser.add_argument(
        "--presets",
        nargs="*",
        help=(
            "Preset list to profile (default: main_menu settings_menu hud "
            "tutorial_entry)"
        ),
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=30,
        help="Number of iterations per preset/resolution (default: 30)",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=240,
        help="Measured frames per run (default: 240)",
    )
    parser.add_argument(
        "--warmup-frames",
        type=int,
        default=60,
        help="Warmup frames before measurement begins (default: 60)",
    )
    parser.add_argument(
        "--delta-time",
        type=float,
        default=1.0 / 60.0,
        help="Delta time passed to each update (default: 1/60)",
    )
    parser.add_argument(
        "--budget-ms",
        type=float,
        default=16.67,
        help="Frame budget threshold in milliseconds (default: 16.67)",
    )
    parser.add_argument(
        "--fps-cap",
        type=int,
        default=0,
        help="Optional FPS cap enforced via pygame clock (default: 0)",
    )
    parser.add_argument(
        "--clear-color",
        default="10,12,28",
        help=("RGB tuple used to clear the surface each frame (default: " "10,12,28)"),
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help=(
            "Directory to store the aggregated baseline JSON (default: "
            "reports/ux/baselines)"
        ),
    )
    parser.add_argument(
        "--build-label",
        default=os.environ.get("GITHUB_SHA", "local"),
        help="Identifier for the build or commit associated with this capture",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Force SDL dummy video drivers to enable headless capture",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    presets = _parse_presets(args.presets)
    clear_color = _parse_clear_color(args.clear_color)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    resolutions: Tuple[Tuple[int, int], ...] = DEFAULT_RESOLUTIONS

    captures: Dict[str, Any] = {}
    try:
        for preset in presets:
            captures[preset] = _collect_for_preset(
                preset=preset,
                runs=max(1, int(args.runs)),
                resolutions=resolutions,
                frames=max(1, int(args.frames)),
                warmup_frames=max(0, int(args.warmup_frames)),
                delta_time=float(args.delta_time),
                budget_ms=float(args.budget_ms),
                fps_cap=int(args.fps_cap),
                clear_color=clear_color,
                headless=bool(args.headless),
            )
    except ProfilingError as exc:
        parser.error(str(exc))

    payload: Dict[str, Any] = {
        "profile": "ux_rendering_baseline",
        "build": str(args.build_label),
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "runs": int(args.runs),
        "frames": int(args.frames),
        "warmup_frames": int(args.warmup_frames),
        "delta_time": float(args.delta_time),
        "budget_ms": float(args.budget_ms),
        "fps_cap": int(args.fps_cap),
        "clear_color": clear_color,
        "presets": captures,
    }

    output_path = output_dir / f"ui_render_baseline_{_timestamp()}.json"
    with output_path.open("w", encoding="ascii") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")

    print(f"✓ Baseline written to {output_path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
