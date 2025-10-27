"""Game mode loader stubs invoked by the pygame_gui main menu."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from kaiju_guardians.utils.pygame_compat import pygame

if TYPE_CHECKING:
    from kaiju_guardians.gameplay.game_modes.runtime import GameModeRuntime
    from kaiju_guardians.ui.menus.settings_menu import SettingsMenu

logger = logging.getLogger(__name__)

LoaderFunc = Callable[[], bool | None]
RuntimeFactory = Callable[[], "GameModeRuntime"]


@dataclass(frozen=True)
class GameModeLoaderEvent:
    """Structured record of loader lifecycle activity."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
        }
        payload.update(self.details)
        return payload


_EVENT_HISTORY: List[GameModeLoaderEvent] = []
_EVENT_LISTENERS: List[Callable[[GameModeLoaderEvent], None]] = []
_REGISTERED_LOADERS: Dict[str, LoaderFunc] = {}
_RUNTIME_FACTORY: Optional[RuntimeFactory] = None
_RUNTIME_INSTANCE: Optional["GameModeRuntime"] = None


def configure_runtime_factory(factory: RuntimeFactory) -> None:
    """Override the factory used to create game mode runtimes."""

    global _RUNTIME_FACTORY, _RUNTIME_INSTANCE
    _RUNTIME_FACTORY = factory
    _RUNTIME_INSTANCE = None


def reset_runtime_factory() -> None:
    """Revert to the default runtime factory and clear cached instances."""

    global _RUNTIME_FACTORY, _RUNTIME_INSTANCE
    _RUNTIME_INSTANCE = None
    try:
        from kaiju_guardians.gameplay.game_modes.runtime import GameModeRuntime
    except ImportError:
        _RUNTIME_FACTORY = None
    else:
        _RUNTIME_FACTORY = GameModeRuntime.build_default


def _get_runtime() -> "GameModeRuntime":
    global _RUNTIME_FACTORY, _RUNTIME_INSTANCE
    if _RUNTIME_INSTANCE is None:
        if _RUNTIME_FACTORY is None:
            reset_runtime_factory()
        if _RUNTIME_FACTORY is None:
            raise RuntimeError("Game mode runtime factory not configured")
        _RUNTIME_INSTANCE = _RUNTIME_FACTORY()
    return _RUNTIME_INSTANCE


def register_event_listener(
    listener: Callable[[GameModeLoaderEvent], None],
) -> None:
    """Attach a listener that receives loader events.

    Listeners should avoid raising exceptions; failures are logged but do not
    stop other listeners.
    """

    _EVENT_LISTENERS.append(listener)
    _record_event("listener_registered", listener=repr(listener))


def remove_event_listener(
    listener: Callable[[GameModeLoaderEvent], None],
) -> None:
    """Remove a previously registered event listener."""

    if listener in _EVENT_LISTENERS:
        _EVENT_LISTENERS.remove(listener)
        _record_event("listener_removed", listener=repr(listener))


def get_event_history() -> List[Dict[str, Any]]:
    """Return a copy of the loader event history for diagnostics."""

    return [event.to_dict() for event in _EVENT_HISTORY]


def clear_event_history() -> None:
    """Reset the in-memory history; primarily used by tests."""

    _EVENT_HISTORY.clear()
    logger.debug("GameModeLoader event history cleared")


def register_loader(name: str, loader: LoaderFunc) -> None:
    """Register an override for a named loader sequence."""

    _REGISTERED_LOADERS[name] = loader
    _record_event("loader_registered", loader=name)


def unregister_loader(name: str) -> None:
    """Remove a previously registered loader override."""

    if name in _REGISTERED_LOADERS:
        del _REGISTERED_LOADERS[name]
        _record_event("loader_unregistered", loader=name)


def story_mode_loader() -> bool:
    """Launch the story campaign."""

    return _invoke_loader("story", _default_story_loader)


def arcade_mode_loader() -> bool:
    """Launch the arcade mode."""

    return _invoke_loader("arcade", _default_arcade_loader)


def open_settings_panel() -> bool:
    """Open the settings interface."""

    return _invoke_loader("settings", _default_settings_loader)


def tutorial_sequence_loader() -> bool:
    """Launch the tutorial sequence."""

    return _invoke_loader("tutorial", _default_tutorial_loader)


def quit_to_desktop() -> bool:
    """Request termination of the application."""

    return _invoke_loader("quit", _default_quit_loader)


def _invoke_loader(name: str, default: LoaderFunc) -> bool:
    loader = _REGISTERED_LOADERS.get(name, default)
    registered = loader is not default
    _record_event("loader_invoked", loader=name, registered=registered)

    try:
        handled = loader()
    except Exception as exc:  # noqa: BLE001
        logger.exception("Game mode loader '%s' failed", name)
        _record_event("loader_failed", loader=name, error=str(exc))
        return False

    handled_bool = bool(handled) if handled is not None else False
    _record_event("loader_completed", loader=name, handled=handled_bool)
    return handled_bool


def _default_story_loader() -> bool:
    logger.info("Story mode runtime launch initiated.")
    return bool(_get_runtime().launch_story_mode())


def _default_arcade_loader() -> bool:
    logger.info("Arcade mode runtime launch initiated.")
    return bool(_get_runtime().launch_arcade_mode())


def _default_settings_loader() -> bool:
    logger.info("Settings menu launch initiated.")
    runtime = _get_runtime()
    return bool(runtime.open_settings_menu())


def _default_tutorial_loader() -> bool:
    logger.info("Tutorial runtime launch initiated.")
    return bool(_get_runtime().launch_tutorial())


def _default_quit_loader() -> bool:
    logger.info("Quit requested via main menu stub; posting QUIT event.")
    if hasattr(pygame, "event"):
        quit_event = getattr(pygame.event, "Event")
        post = getattr(pygame.event, "post", None)
        if quit_event and post:
            try:
                post(quit_event(getattr(pygame, "QUIT", 12)))
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to post QUIT event: %s", exc)
    return True


def _record_event(name: str, **details: Any) -> None:
    event = GameModeLoaderEvent(
        name=name,
        timestamp=time.time(),
        details=details,
    )
    _EVENT_HISTORY.append(event)
    for listener in tuple(_EVENT_LISTENERS):
        try:
            listener(event)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Loader listener error: %s", exc)
    logger.debug("GameModeLoader event %s: %s", name, details)


def get_settings_menu() -> Optional["SettingsMenu"]:
    """Expose the runtime-backed settings menu instance for UI surfaces."""

    try:
        runtime = _get_runtime()
    except RuntimeError:
        return None
    getter = getattr(runtime, "get_settings_menu", None)
    if getter is None:
        return None
    try:
        return getter()
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Failed to retrieve settings menu from runtime: %s", exc)
        return None
