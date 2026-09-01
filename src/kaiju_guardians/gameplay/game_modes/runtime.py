"""Runtime helpers for launching game modes from the main menu."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Callable, Coroutine, Dict, List, Optional, Tuple
from uuid import NAMESPACE_DNS, UUID, uuid4, uuid5

from kaiju_guardians.core.dependency_injection import MasterContainer
from kaiju_guardians.core.state import (
    GameState,
    GameStateManager,
    IGameStateManager,
)
from kaiju_guardians.gameplay.tutorial import (
    TutorialEvent,
    TutorialOutcome,
    TutorialSequence,
)
from kaiju_guardians.rendering.accessibility.colorblind_shaders import (
    ColorblindShader,
)
from kaiju_guardians.rendering.accessibility.models import (
    ColorblindMode,
    profile_to_snapshot,
)
from kaiju_guardians.rendering.accessibility.profile_service import (
    AccessibilityProfileService,
)
from kaiju_guardians.rendering.motion_controller import MotionController
from kaiju_guardians.save_system.settings_manager import (
    SettingsManager,
    SettingsProfile,
)
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.models import (
    TelemetryValidationError,
    TextScale,
)
from kaiju_guardians.ui.menus.settings_menu import SettingsMenu
from kaiju_guardians.ui.themes.text_scaling import TextScalingController
from kaiju_guardians.utils.pygame_compat import pygame

logger = logging.getLogger(__name__)


def _run_async(
    task_factory: Callable[[], Coroutine[object, object, bool]],
) -> bool:
    """Execute an awaitable and return its boolean result."""

    try:
        return asyncio.run(task_factory())
    except RuntimeError as exc:  # pragma: no cover - nested loop guard
        if "asyncio.run()" not in str(exc):
            raise
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(task_factory())
        finally:
            asyncio.set_event_loop(None)
            loop.close()


@dataclass
class GameModeRuntime:
    """Coordinate telemetry, settings, and state transitions for play modes."""

    telemetry: UXTelemetryCollector
    settings_manager: SettingsManager
    state_manager: IGameStateManager
    container: Optional[MasterContainer] = None
    _profile_cache: Optional[SettingsProfile] = field(default=None, init=False)
    _identity_cache: Optional[Tuple[UUID, UUID]] = field(
        default=None,
        init=False,
    )
    _settings_menu: Optional[SettingsMenu] = field(default=None, init=False)
    _tutorial_sequence: Optional[TutorialSequence] = field(
        default=None,
        init=False,
    )
    _tutorial_outcome: Optional[TutorialOutcome] = field(
        default=None,
        init=False,
    )
    _profile_service: Optional[AccessibilityProfileService] = field(
        default=None,
        init=False,
    )
    _colorblind_shader: Optional[ColorblindShader] = field(
        default=None,
        init=False,
    )
    _text_scaling_controller: Optional[TextScalingController] = field(
        default=None,
        init=False,
    )
    _motion_controller: Optional[MotionController] = field(
        default=None,
        init=False,
    )

    @classmethod
    def build_default(cls) -> "GameModeRuntime":
        """Create a runtime with a fresh dependency container."""

        container = MasterContainer("game_mode_runtime")
        if not container.is_registered(IGameStateManager):
            container.register_singleton(IGameStateManager, GameStateManager)
        telemetry = container.resolve(UXTelemetryCollector)
        settings_manager = container.resolve(SettingsManager)
        state_manager = container.resolve(IGameStateManager)
        return cls(
            telemetry=telemetry,
            settings_manager=settings_manager,
            state_manager=state_manager,
            container=container,
        )

    def launch_story_mode(self) -> bool:
        """Launch the campaign story flow."""

        return self._launch_mode(
            mode="story",
            context={"campaign_slot": 1},
        )

    def launch_arcade_mode(self) -> bool:
        """Launch the arcade mode flow."""

        return self._launch_mode(
            mode="arcade",
            context={"difficulty": self._get_profile().gameplay.difficulty},
        )

    def launch_tutorial(self) -> bool:
        """Launch the guided tutorial sequence."""

        profile = self._get_profile()
        sequence = self._get_tutorial_sequence()

        context = {
            "tutorials_enabled": profile.gameplay.tutorials_enabled,
            "hints_enabled": profile.gameplay.hints_enabled,
        }

        outcome = sequence.run(
            lambda: self._launch_mode(mode="tutorial", context=context)
        )
        self._tutorial_outcome = outcome

        if outcome.completed:
            try:
                self.telemetry.record_tutorial_completion(
                    max(1, outcome.duration_ms)
                )
            except TelemetryValidationError as exc:
                logger.warning("Tutorial telemetry update failed: %s", exc)
            logger.info("Tutorial completed in %.2f ms", outcome.duration_ms)
            return True

        logger.warning("Tutorial launch failed; inspect tutorial events for details")
        return False

    def open_settings_menu(
        self,
        *,
        resolution: Optional[Tuple[int, int]] = None,
        manager: Optional[Any] = None,
    ) -> bool:
        """Ensure a settings menu surface is available and visible."""

        profile = self._get_profile()
        tester_id, accessibility_id = self._resolve_identity(profile)
        self._ensure_session(tester_id, accessibility_id, profile)
        profile_service = self._get_profile_service()
        self.telemetry.bind_accessibility_service(profile_service)

        if resolution is None:
            surface = pygame.display.get_surface()
            if surface is not None:
                resolution = surface.get_size()
            else:
                resolution = (1280, 720)

        assert resolution is not None

        self._initialise_accessibility_helpers(profile)

        metric = self.telemetry.active_metric
        active_profile = profile_service.get_active_profile()
        if (
            metric is not None
            and active_profile is not None
            and not metric.accessibility_snapshots
        ):
            self.telemetry.record_accessibility_snapshot(
                profile_to_snapshot(active_profile)
            )

        if self._settings_menu is None:
            self._settings_menu = SettingsMenu(
                resolution=resolution,
                manager=manager,
                settings_manager=self.settings_manager,
                telemetry=self.telemetry,
                accessibility_service=profile_service,
                colorblind_shader=self._colorblind_shader,
                text_scaling_controller=self._text_scaling_controller,
                motion_controller=self._motion_controller,
            )
            self._settings_menu.show()
            logger.info(
                "Settings menu constructed via runtime with resolution %sx%s",
                resolution[0],
                resolution[1],
            )
        else:
            self._settings_menu.visible = True
            self._settings_menu.show()

        return True

    def get_settings_menu(self) -> Optional[SettingsMenu]:
        """Return the managed settings menu instance, if instantiated."""

        return self._settings_menu

    def get_tutorial_sequence(self) -> Optional[TutorialSequence]:
        """Expose the managed tutorial sequence for diagnostics."""

        return self._tutorial_sequence

    def get_tutorial_outcome(self) -> Optional[TutorialOutcome]:
        """Return the most recent tutorial outcome, if any."""

        return self._tutorial_outcome

    def get_tutorial_events(self) -> List[Dict[str, Any]]:
        """Return recorded tutorial events for troubleshooting."""

        sequence = self._tutorial_sequence
        if sequence is None:
            return []
        return sequence.get_event_history()

    def _launch_mode(self, *, mode: str, context: Dict[str, object]) -> bool:
        profile = self._get_profile()
        tester_id, accessibility_id = self._resolve_identity(profile)

        self._ensure_session(tester_id, accessibility_id, profile)

        started_at = perf_counter()
        success = _run_async(
            lambda: self._execute_state_transitions(mode, profile, context)
        )
        duration_ms = (perf_counter() - started_at) * 1000

        logger.info(
            "Game mode launch %s -> success=%s duration=%.2fms",
            mode,
            success,
            duration_ms,
        )
        self._record_runtime_transition(
            mode=mode,
            context=context,
            handled=success,
            duration_ms=int(duration_ms),
        )
        return success

    async def _execute_state_transitions(
        self,
        mode: str,
        profile: SettingsProfile,
        context: Dict[str, object],
    ) -> bool:
        if not self.state_manager.is_initialized:
            initialised = await self.state_manager.initialize()
            if not initialised:
                logger.error(
                    "GameStateManager failed to initialise for mode %s",
                    mode,
                )
                return False

        metadata = {
            "mode": mode,
            "profile_id": profile.profile_id,
            **context,
        }

        transitions = (
            (GameState.LOADING, {**metadata, "phase": "loading"}),
            (GameState.IN_GAME, {**metadata, "phase": "active"}),
        )

        for target_state, payload in transitions:
            transitioned = await self.state_manager.transition_to(
                target_state,
                payload,
                force=True,
            )
            if not transitioned:
                logger.error(
                    "Transition to %s failed for mode %s",
                    target_state,
                    mode,
                )
                return False
        return True

    def _get_profile(self) -> SettingsProfile:
        if self._profile_cache is None:
            self._profile_cache = self.settings_manager.load_settings()
        return self._profile_cache

    def _resolve_identity(self, profile: SettingsProfile) -> Tuple[UUID, UUID]:
        if self._identity_cache is None:
            try:
                profile_uuid = UUID(profile.profile_id)
            except (ValueError, TypeError):
                profile_uuid = uuid4()
            tester_id = profile_uuid
            accessibility_id = uuid5(
                NAMESPACE_DNS,
                f"accessibility:{tester_id}",
            )
            self._identity_cache = (tester_id, accessibility_id)
        return self._identity_cache

    def _ensure_session(
        self,
        tester_id: UUID,
        accessibility_id: UUID,
        profile: SettingsProfile,
    ) -> None:
        if self.telemetry.active_metric is not None:
            return
        profile_service = self._get_profile_service()
        self.telemetry.bind_accessibility_service(profile_service)
        snapshot = self._build_system_snapshot(profile)
        try:
            self.telemetry.start_session(
                tester_id,
                accessibility_id,
                system_snapshot=snapshot,
            )
        except TelemetryValidationError as exc:
            logger.warning("Telemetry session start failed: %s", exc)

    def _build_system_snapshot(
        self,
        profile: SettingsProfile,
    ) -> Dict[str, object]:
        return {
            "profile_id": profile.profile_id,
            "audio": profile.audio.to_dict(),
            "video": profile.video.to_dict(),
            "accessibility": profile.accessibility.to_dict(),
            "controls": profile.controls.to_dict(),
            "gameplay": profile.gameplay.to_dict(),
        }

    def _get_tutorial_sequence(self) -> TutorialSequence:
        if self._tutorial_sequence is None:
            self._tutorial_sequence = TutorialSequence(
                telemetry=self.telemetry,
                event_logger=self._log_tutorial_event,
            )
        return self._tutorial_sequence

    def _log_tutorial_event(self, event: TutorialEvent) -> None:
        logger.debug(
            "Tutorial sequence event %s: %s",
            event.name,
            event.details,
        )

    def _record_runtime_transition(
        self,
        *,
        mode: str,
        context: Dict[str, object],
        handled: bool,
        duration_ms: int,
    ) -> None:
        if self.telemetry.active_metric is None:
            return

        metadata = {
            "source": "game_mode_runtime",
            "mode_context": dict(context),
        }

        try:
            self.telemetry.record_menu_transition(
                target=mode,
                source_view="runtime",
                duration_ms=duration_ms,
                handled=handled,
                result_view="in_game" if handled else "runtime",
                metadata=metadata,
            )
        except TelemetryValidationError as exc:
            logger.warning("Runtime transition telemetry failed: %s", exc)

    def _get_profile_service(self) -> AccessibilityProfileService:
        if self._profile_service is None:
            if self.container is not None and self.container.is_registered(
                AccessibilityProfileService
            ):
                self._profile_service = self.container.resolve(
                    AccessibilityProfileService
                )
            else:
                self._profile_service = AccessibilityProfileService(
                    self.settings_manager
                )
        return self._profile_service

    def _initialise_accessibility_helpers(
        self,
        profile: SettingsProfile,
    ) -> None:
        if self._colorblind_shader is None:
            try:
                mode = ColorblindMode(profile.accessibility.colorblind_mode)
            except ValueError:
                mode = ColorblindMode.OFF
            self._colorblind_shader = ColorblindShader(mode)
        if self._text_scaling_controller is None:
            self._text_scaling_controller = TextScalingController()
        if self._motion_controller is None:
            self._motion_controller = MotionController()
        try:
            scale = TextScale(profile.accessibility.text_scale)
        except ValueError:
            scale = TextScale.SCALE_100
        # Prime helpers using current state so previews start aligned.
        if self._colorblind_shader is not None:
            self._colorblind_shader.set_mode(
                ColorblindMode(profile.accessibility.colorblind_mode)
            )
        if self._text_scaling_controller is not None:
            self._text_scaling_controller.get_scale_factor(scale)
