#!/usr/bin/env python3
"""Profile UI rendering workloads across target resolutions."""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Protocol,
    Sequence,
    Tuple,
    cast,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_PATH = PROJECT_ROOT / "src"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

DEFAULT_RESOLUTIONS: Tuple[Tuple[int, int], ...] = (
    (1280, 720),
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
    (3440, 1440),
    (5120, 1440),
)
EVENT_LOG_PATH = PROJECT_ROOT / "reports" / "ux" / "telemetry" / "test_run_events.log"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "reports" / "ux" / "performance"

_SETTINGS_MENU_MANAGER_CACHE: Dict[Tuple[int, int], Any] = {}


@dataclass
class ProfileSubject:
    """Container describing a renderable subject."""

    name: str
    update: Callable[[float], Any]
    render: Callable[[Any], Any]
    teardown: Optional[Callable[[], Any]] = None
    event_collector: Optional[Callable[[Dict[str, Any]], Any]] = None
    history_getter: Optional[Callable[[], List[Dict[str, Any]]]] = None


class EventWriter(Protocol):
    """Callable signature for structured event logging."""

    def __call__(self, event: str, **details: object) -> None: ...


class ProfilingError(RuntimeError):
    """Raised when profiling cannot be completed."""


def _parse_resolution(token: str) -> Tuple[int, int]:
    try:
        width_str, height_str = token.lower().split("x", 1)
        width = int(width_str)
        height = int(height_str)
    except ValueError as exc:  # noqa: BLE001
        raise argparse.ArgumentTypeError(
            f"Invalid resolution '{token}'. Use WIDTHxHEIGHT."
        ) from exc
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError(
            f"Resolution must be positive (got {width}x{height})."
        )
    return width, height


def _prepare_event_logger() -> EventWriter:
    def _write(event: str, **details: object) -> None:
        EVENT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
        }
        for key in sorted(details):
            payload[str(key)] = _json_safe(details[key])
        line = json.dumps(payload, ensure_ascii=True)
        with EVENT_LOG_PATH.open("a", encoding="ascii") as stream:
            stream.write(line + "\n")

    return _write


def _json_safe(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return str(value)


def _percentile(values: Sequence[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = lower + 1
    if upper >= len(ordered):
        return ordered[-1]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _compute_metrics(
    frame_times_ms: Sequence[float],
    budget_ms: float,
) -> Dict[str, Any]:
    if not frame_times_ms:
        return {
            "frame_count": 0,
            "avg_frame_ms": 0.0,
            "min_frame_ms": 0.0,
            "max_frame_ms": 0.0,
            "p50_frame_ms": 0.0,
            "p95_frame_ms": 0.0,
            "p99_frame_ms": 0.0,
            "avg_fps": 0.0,
            "over_budget_frames": 0,
            "over_budget_pct": 0.0,
        }

    total = sum(frame_times_ms)
    frame_count = len(frame_times_ms)
    avg = total / frame_count
    over_budget = sum(1 for value in frame_times_ms if value > budget_ms)
    over_budget_pct = (over_budget / frame_count) * 100.0
    return {
        "frame_count": frame_count,
        "avg_frame_ms": avg,
        "min_frame_ms": min(frame_times_ms),
        "max_frame_ms": max(frame_times_ms),
        "p50_frame_ms": _percentile(frame_times_ms, 0.50),
        "p95_frame_ms": _percentile(frame_times_ms, 0.95),
        "p99_frame_ms": _percentile(frame_times_ms, 0.99),
        "avg_fps": 1000.0 / avg if avg > 0 else 0.0,
        "over_budget_frames": over_budget,
        "over_budget_pct": over_budget_pct,
    }


def _load_callable(dotted_path: str) -> Callable[..., Any]:
    module_name, _, attribute = dotted_path.rpartition(".")
    if not module_name:
        raise ProfilingError(f"Expected dotted path for callable, got '{dotted_path}'.")
    module = import_module(module_name)
    try:
        return cast(Callable[..., Any], getattr(module, attribute))
    except AttributeError as exc:  # noqa: BLE001
        raise ProfilingError(
            f"Callable '{attribute}' not found in '{module_name}'."
        ) from exc


def _create_preset_subject(
    preset: str,
    resolution: Tuple[int, int],
    event_writer: EventWriter,
) -> ProfileSubject:
    if preset == "main_menu":
        from kaiju_guardians.ui.menus.main_menu import MainMenu

        def _collect(event: Dict[str, Any]) -> None:
            event_writer("ui_profile_menu_event", **_json_safe(event))

        def _on_event(evt: Any) -> None:
            _collect(evt.to_dict())

        menu = MainMenu(resolution, event_logger=_on_event)
        return ProfileSubject(
            name="main_menu",
            update=menu.update,
            render=menu.render,
            history_getter=menu.get_event_history,
        )

    if preset == "settings_menu":
        from pygame_gui import UIManager

        from kaiju_guardians.ui.menus.settings_menu import SettingsMenu

        def _collect_settings(event: Dict[str, Any]) -> None:
            event_writer(
                "ui_profile_settings_event",
                **cast(Dict[str, Any], _json_safe(event)),
            )

        manager = _SETTINGS_MENU_MANAGER_CACHE.get(resolution)
        if manager is None:
            manager = UIManager(resolution)
            _SETTINGS_MENU_MANAGER_CACHE[resolution] = manager

        settings_menu = SettingsMenu(
            resolution,
            manager=manager,
            event_logger=_collect_settings,
        )
        return ProfileSubject(
            name="settings_menu",
            update=settings_menu.update,
            render=settings_menu.render,
            teardown=settings_menu.dispose,
            history_getter=settings_menu.get_event_history,
        )

    if preset == "hud":
        from kaiju_guardians.ui.hud.game_hud import GameHUD

        def _collect_hud(event: Dict[str, Any]) -> None:
            event_writer("ui_profile_hud_event", **_json_safe(event))

        def _on_hud_event(evt: Any) -> None:
            try:
                payload = evt.to_dict()
            except AttributeError:
                payload = dict(evt)
            _collect_hud(payload)

        hud = GameHUD(resolution, event_logger=_on_hud_event)
        return ProfileSubject(
            name="game_hud",
            update=hud.update,
            render=hud.render,
            history_getter=hud.get_event_history,
        )

    if preset == "tutorial_entry":
        from kaiju_guardians.ui.menus.main_menu import MainMenu, MenuAction

        def _collect_tutorial(event: Dict[str, Any]) -> None:
            event_writer("ui_profile_menu_event", **_json_safe(event))

        def _on_event(evt: Any) -> None:
            _collect_tutorial(evt.to_dict())

        menu = MainMenu(
            resolution,
            callbacks={MenuAction.TUTORIAL: lambda: False},
            event_logger=_on_event,
        )
        try:
            # Trigger placeholder view to match the UX tutorial entry handoff.
            menu._on_action_invoked(MenuAction.TUTORIAL)  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            raise ProfilingError(
                "Failed to activate tutorial entry placeholder"
            ) from exc
        return ProfileSubject(
            name="tutorial_entry",
            update=menu.update,
            render=menu.render,
            history_getter=menu.get_event_history,
        )

    raise ProfilingError(f"Unknown preset '{preset}'.")


def _profile_once(
    *,
    subject_factory: Callable[[Tuple[int, int]], ProfileSubject],
    resolution: Tuple[int, int],
    frames: int,
    warmup_frames: int,
    delta_time: float,
    budget_ms: float,
    fps_cap: int,
    clear_color: Tuple[int, int, int],
) -> Dict[str, Any]:
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    try:
        import pygame
    except Exception as exc:  # noqa: BLE001
        raise ProfilingError(f"Failed to import pygame: {exc}") from exc

    def _call(func: Any) -> None:
        if callable(func):
            func()

    display_quit = getattr(pygame.display, "quit", None)
    game_init = getattr(pygame, "init", None)
    font_init = getattr(getattr(pygame, "font", None), "init", None)

    _call(display_quit)
    _call(game_init)
    _call(font_init)

    try:
        surface = pygame.display.set_mode(resolution)
    except Exception as exc:  # noqa: BLE001
        _call(display_quit)
        raise ProfilingError(
            f"Unable to initialise display {resolution}: {exc}"
        ) from exc

    subject = subject_factory(resolution)
    clock = pygame.time.Clock()

    try:
        for _ in range(max(warmup_frames, 0)):
            pygame.event.pump()
            subject.update(delta_time)
            surface.fill(clear_color)
            subject.render(surface)
            pygame.display.flip()
            if fps_cap > 0:
                clock.tick(fps_cap)

        frame_times: List[float] = []
        for _ in range(frames):
            pygame.event.pump()
            start = time.perf_counter()
            subject.update(delta_time)
            surface.fill(clear_color)
            subject.render(surface)
            pygame.display.flip()
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            frame_times.append(elapsed_ms)
            if fps_cap > 0:
                clock.tick(fps_cap)

        metrics = _compute_metrics(frame_times, budget_ms)
        metrics["sample_frame_times_ms"] = [
            round(value, 4) for value in frame_times[: min(5, len(frame_times))]
        ]

        history: List[Dict[str, Any]] = []
        if subject.history_getter:
            events: List[Dict[str, Any]] = []
            with suppress(Exception):
                candidate = subject.history_getter()
                if isinstance(candidate, list):
                    events = candidate
            history = [
                {str(key): _json_safe(value) for key, value in event.items()}
                for event in events[-5:]
                if isinstance(event, dict)
            ]
        metrics["recent_events"] = history
        return metrics
    finally:
        if subject.teardown:
            with suppress(Exception):
                subject.teardown()
        gc.collect()
        _call(getattr(pygame.display, "quit", None))


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Profile UI rendering across target resolutions",
    )
    parser.add_argument(
        "--preset",
        choices=["main_menu", "settings_menu", "hud", "tutorial_entry"],
        help="Preconfigured UI surface to profile",
    )
    parser.add_argument(
        "--callable",
        help=(
            "Dotted path to a factory returning a " "ProfileSubject-compatible object"
        ),
    )
    parser.add_argument(
        "--resolutions",
        nargs="*",
        type=_parse_resolution,
        help="Override default resolution list (WIDTHxHEIGHT)",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=240,
        help="Number of measured frames per resolution (default: 240)",
    )
    parser.add_argument(
        "--warmup-frames",
        type=int,
        default=60,
        help="Frames to render before measurement (default: 60)",
    )
    parser.add_argument(
        "--delta-time",
        type=float,
        default=1.0 / 60.0,
        help="Delta time passed to update calls (default: 1/60)",
    )
    parser.add_argument(
        "--budget-ms",
        type=float,
        default=16.67,
        help="Frame budget threshold in ms (default: 16.67)",
    )
    parser.add_argument(
        "--fps-cap",
        type=int,
        default=0,
        help="Optional fps cap applied via pygame clock (0 disables)",
    )
    parser.add_argument(
        "--clear-color",
        default="10,12,28",
        help="RGB tuple used to clear the surface each frame",
    )
    parser.add_argument(
        "--output",
        help=(
            "Output JSON file (defaults to " "reports/ux/performance/<timestamp>.json)"
        ),
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Force SDL to use the dummy video driver",
    )
    return parser.parse_args(argv)


def _parse_clear_color(token: str) -> Tuple[int, int, int]:
    parts = token.split(",")
    if len(parts) != 3:
        raise ProfilingError(
            f"Clear color '{token}' must be formatted as R,G,B",
        )
    try:
        components = tuple(int(value.strip()) for value in parts)
    except ValueError as exc:  # noqa: BLE001
        raise ProfilingError(f"Invalid RGB values in '{token}'") from exc
    if any(channel < 0 or channel > 255 for channel in components):
        raise ProfilingError(
            "Clear color components must be in 0-255 range " f"(got {components})",
        )
    return cast(Tuple[int, int, int], components)


def _resolve_resolutions(
    custom: Optional[Sequence[Tuple[int, int]]],
) -> List[Tuple[int, int]]:
    return list(custom) if custom else list(DEFAULT_RESOLUTIONS)


def _determine_output_path(
    path_arg: Optional[str],
    preset: Optional[str],
    timestamp: str,
) -> Path:
    if path_arg:
        output_path = Path(path_arg)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        return output_path
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    preset_fragment = preset or "custom"
    return DEFAULT_OUTPUT_DIR / (f"ui_profile_{preset_fragment}_{timestamp}.json")


def _write_output(path: Path, payload: Dict[str, Any]) -> None:
    with path.open("w", encoding="ascii") as stream:
        json.dump(_json_safe(payload), stream, indent=2)
        stream.write("\n")


def _build_subject_factory(
    preset: Optional[str],
    callable_path: Optional[str],
    event_writer: EventWriter,
) -> Callable[[Tuple[int, int]], ProfileSubject]:
    if preset:

        def _preset_factory(resolution: Tuple[int, int]) -> ProfileSubject:
            return _create_preset_subject(preset, resolution, event_writer)

        return _preset_factory

    if not callable_path:
        raise ProfilingError("No preset or callable provided.")

    factory_callable = _load_callable(callable_path)

    def _factory(resolution: Tuple[int, int]) -> ProfileSubject:
        produced = factory_callable(resolution)
        if isinstance(produced, ProfileSubject):
            return produced
        update = getattr(produced, "update", None)
        render = getattr(produced, "render", None)
        if not callable(update) or not callable(render):
            raise ProfilingError(
                "Factory must return object with update and render methods.",
            )
        history_attr = getattr(produced, "get_event_history", None)
        teardown_attr = getattr(produced, "teardown", None)
        return ProfileSubject(
            name=type(produced).__name__,
            update=cast(Callable[[float], Any], update),
            render=cast(Callable[[Any], Any], render),
            history_getter=cast(
                Optional[Callable[[], List[Dict[str, Any]]]],
                history_attr if callable(history_attr) else None,
            ),
            teardown=cast(
                Optional[Callable[[], Any]],
                teardown_attr if callable(teardown_attr) else None,
            ),
        )

    return _factory


def _profile_resolutions(
    resolutions: Sequence[Tuple[int, int]],
    args: argparse.Namespace,
    subject_factory: Callable[[Tuple[int, int]], ProfileSubject],
    clear_color: Tuple[int, int, int],
    event_writer: EventWriter,
) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for width, height in resolutions:
        label = f"{width}x{height}"
        try:
            event_writer(
                "ui_profile_resolution_start",
                resolution=label,
                frames=args.frames,
            )
            metrics = _profile_once(
                subject_factory=subject_factory,
                resolution=(width, height),
                frames=args.frames,
                warmup_frames=args.warmup_frames,
                delta_time=args.delta_time,
                budget_ms=args.budget_ms,
                fps_cap=args.fps_cap,
                clear_color=clear_color,
            )
            results[label] = _json_safe(metrics)
            event_writer(
                "ui_profile_resolution_complete",
                resolution=label,
                avg_frame_ms=round(metrics["avg_frame_ms"], 4),
                max_frame_ms=round(metrics["max_frame_ms"], 4),
                over_budget_pct=round(metrics["over_budget_pct"], 2),
            )
        except ProfilingError as exc:
            results[label] = {"error": str(exc)}
            event_writer(
                "ui_profile_resolution_error",
                resolution=label,
                message=str(exc),
            )
    return results


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if not args.preset and not args.callable:
        print("Error: specify --preset or --callable", file=sys.stderr)
        return 2

    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    try:
        clear_color = _parse_clear_color(args.clear_color)
    except ProfilingError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    event_writer = _prepare_event_logger()
    event_writer(
        "ui_profile_session_start",
        preset=args.preset,
        factory_path=args.callable,
        frames=args.frames,
        warmup_frames=args.warmup_frames,
    )
    resolutions = _resolve_resolutions(args.resolutions)

    try:
        subject_factory = _build_subject_factory(
            args.preset,
            args.callable,
            event_writer,
        )
    except ProfilingError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    results = _profile_resolutions(
        resolutions,
        args,
        subject_factory,
        clear_color,
        event_writer,
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = _determine_output_path(args.output, args.preset, timestamp)
    payload = {
        "generated_at": timestamp,
        "preset": args.preset,
        "callable": args.callable,
        "frames": args.frames,
        "warmup_frames": args.warmup_frames,
        "delta_time": args.delta_time,
        "frame_budget_ms": args.budget_ms,
        "resolutions": results,
    }
    _write_output(output_path, payload)

    event_writer("ui_profile_session_complete", output=str(output_path))
    print(f"✓ Profiling output written to {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
