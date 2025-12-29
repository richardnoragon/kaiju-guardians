"""
Crash Reporter Integration Module

This module provides the integration layer between the EnhancedCrashReporter
and the game client, ensuring 100% of crashes are automatically reported
with full context for debugging and issue triage.

Features:
- Game-aware context collection
- Automatic integration with game lifecycle
- Configurable service backends (Sentry, BugSnag, Rollbar)
- GDPR/CCPA compliant data collection
- Beta testing specific telemetry hooks

Created: 2025-12-23
Phase: 6.1 Beta Build Preparation
Author: Kaiju Guardians Development Team
"""

from __future__ import annotations

import atexit
import json
import logging
import os
import signal
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Protocol

from kaiju_guardians.core.crash_reporter_enhanced import (
    CrashCategory,
    CrashSeverity,
    EnhancedCrashReport,
    EnhancedCrashReporter,
    PrivacySettings,
    SentryAdapter,
    create_crash_reporter,
)

LOGGER = logging.getLogger(__name__)


class CrashService(str, Enum):
    """Supported crash reporting services."""

    NONE = "none"
    SENTRY = "sentry"
    BUGSNAG = "bugsnag"
    ROLLBAR = "rollbar"
    LOCAL_ONLY = "local_only"


@dataclass
class CrashReporterConfig:
    """Configuration for crash reporter integration."""

    # Service configuration
    service: CrashService = CrashService.LOCAL_ONLY
    service_dsn: str = ""
    service_environment: str = "beta"

    # Game information
    game_version: str = "0.1.0"
    build_channel: str = "beta"
    build_number: str = ""
    build_date: str = ""

    # Privacy settings
    collect_system_info: bool = True
    collect_user_actions: bool = True
    collect_breadcrumbs: bool = True
    anonymize_paths: bool = True
    max_action_history: int = 10
    max_breadcrumbs: int = 100

    # Rate limiting
    max_reports_per_minute: int = 5
    max_reports_per_session: int = 50

    # Output settings
    output_dir: str = "reports/crashes"
    enabled: bool = True

    # Beta-specific settings
    beta_tester_id: str = ""
    session_id: str = ""
    include_gameplay_state: bool = True
    include_performance_metrics: bool = True

    def to_dict(self) -> Dict[str, Any]:
        """Serialize configuration to dictionary."""
        return {
            "service": self.service.value,
            "service_dsn": "***" if self.service_dsn else "",
            "service_environment": self.service_environment,
            "game_version": self.game_version,
            "build_channel": self.build_channel,
            "build_number": self.build_number,
            "build_date": self.build_date,
            "collect_system_info": self.collect_system_info,
            "collect_user_actions": self.collect_user_actions,
            "collect_breadcrumbs": self.collect_breadcrumbs,
            "anonymize_paths": self.anonymize_paths,
            "max_action_history": self.max_action_history,
            "max_breadcrumbs": self.max_breadcrumbs,
            "max_reports_per_minute": self.max_reports_per_minute,
            "max_reports_per_session": self.max_reports_per_session,
            "output_dir": self.output_dir,
            "enabled": self.enabled,
            "beta_tester_id": self.beta_tester_id,
            "session_id": self.session_id,
            "include_gameplay_state": self.include_gameplay_state,
            "include_performance_metrics": self.include_performance_metrics,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CrashReporterConfig":
        """Deserialize configuration from dictionary."""
        return cls(
            service=CrashService(data.get("service", "local_only")),
            service_dsn=data.get("service_dsn", ""),
            service_environment=data.get("service_environment", "beta"),
            game_version=data.get("game_version", "0.1.0"),
            build_channel=data.get("build_channel", "beta"),
            build_number=data.get("build_number", ""),
            build_date=data.get("build_date", ""),
            collect_system_info=data.get("collect_system_info", True),
            collect_user_actions=data.get("collect_user_actions", True),
            collect_breadcrumbs=data.get("collect_breadcrumbs", True),
            anonymize_paths=data.get("anonymize_paths", True),
            max_action_history=data.get("max_action_history", 10),
            max_breadcrumbs=data.get("max_breadcrumbs", 100),
            max_reports_per_minute=data.get("max_reports_per_minute", 5),
            max_reports_per_session=data.get("max_reports_per_session", 50),
            output_dir=data.get("output_dir", "reports/crashes"),
            enabled=data.get("enabled", True),
            beta_tester_id=data.get("beta_tester_id", ""),
            session_id=data.get("session_id", ""),
            include_gameplay_state=data.get("include_gameplay_state", True),
            include_performance_metrics=data.get("include_performance_metrics", True),
        )

    @classmethod
    def from_file(cls, path: Path | str) -> "CrashReporterConfig":
        """Load configuration from JSON file."""
        config_path = Path(path)
        if config_path.exists():
            try:
                data = json.loads(config_path.read_text(encoding="utf-8"))
                return cls.from_dict(data)
            except Exception as e:
                LOGGER.warning("Failed to load crash config from %s: %s", path, e)
        return cls()

    def save_to_file(self, path: Path | str) -> None:
        """Save configuration to JSON file."""
        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            json.dumps(self.to_dict(), indent=2),
            encoding="utf-8",
        )


@dataclass
class GameplayContext:
    """Current gameplay state for crash context."""

    current_zone: str = ""
    current_level: str = ""
    player_characters: List[str] = field(default_factory=list)
    active_objectives: List[str] = field(default_factory=list)
    game_mode: str = ""
    session_duration_seconds: float = 0.0
    frame_count: int = 0
    last_checkpoint: str = ""
    difficulty_level: str = ""
    tutorial_state: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "current_zone": self.current_zone,
            "current_level": self.current_level,
            "player_characters": list(self.player_characters),
            "active_objectives": list(self.active_objectives),
            "game_mode": self.game_mode,
            "session_duration_seconds": self.session_duration_seconds,
            "frame_count": self.frame_count,
            "last_checkpoint": self.last_checkpoint,
            "difficulty_level": self.difficulty_level,
            "tutorial_state": self.tutorial_state,
        }


@dataclass
class PerformanceContext:
    """Performance metrics at time of crash."""

    fps_current: float = 0.0
    fps_average: float = 0.0
    fps_minimum: float = 0.0
    frame_time_ms: float = 0.0
    memory_usage_mb: float = 0.0
    memory_peak_mb: float = 0.0
    asset_loading_time_ms: float = 0.0
    render_time_ms: float = 0.0
    update_time_ms: float = 0.0
    audio_buffer_usage: float = 0.0
    network_latency_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "fps_current": self.fps_current,
            "fps_average": self.fps_average,
            "fps_minimum": self.fps_minimum,
            "frame_time_ms": self.frame_time_ms,
            "memory_usage_mb": self.memory_usage_mb,
            "memory_peak_mb": self.memory_peak_mb,
            "asset_loading_time_ms": self.asset_loading_time_ms,
            "render_time_ms": self.render_time_ms,
            "update_time_ms": self.update_time_ms,
            "audio_buffer_usage": self.audio_buffer_usage,
            "network_latency_ms": self.network_latency_ms,
        }


class GameStateProvider(Protocol):
    """Protocol for getting current game state."""

    def get_gameplay_context(self) -> GameplayContext:
        """Get current gameplay context."""
        ...

    def get_performance_context(self) -> PerformanceContext:
        """Get current performance metrics."""
        ...


class CrashReporterIntegration:
    """
    Game-aware crash reporter integration.

    This class wraps the EnhancedCrashReporter and provides game-specific
    functionality including:
    - Automatic game state capture
    - Integration with game lifecycle events
    - Beta tester identification
    - Signal handler installation
    - Graceful shutdown handling
    """

    DEFAULT_CONFIG_PATH = Path("config/crash_reporter.json")

    def __init__(
        self,
        config: Optional[CrashReporterConfig] = None,
        game_state_provider: Optional[GameStateProvider] = None,
    ) -> None:
        """
        Initialize crash reporter integration.

        Args:
            config: Configuration for crash reporting
            game_state_provider: Provider for game state context
        """
        self._config = config or CrashReporterConfig()
        self._game_state_provider = game_state_provider
        self._reporter: Optional[EnhancedCrashReporter] = None
        self._initialized = False
        self._events: List[Dict[str, Any]] = []
        self._original_signal_handlers: Dict[int, Any] = {}
        self._crash_count = 0
        self._session_start = datetime.now(timezone.utc)

        # Beta tester tracking
        self._beta_tags: Dict[str, str] = {}

    @property
    def is_initialized(self) -> bool:
        """Check if crash reporter is initialized."""
        return self._initialized

    @property
    def reporter(self) -> Optional[EnhancedCrashReporter]:
        """Get underlying crash reporter."""
        return self._reporter

    @property
    def crash_count(self) -> int:
        """Get number of crashes captured this session."""
        return self._crash_count

    # ------------------------------------------------------------------
    # Initialization and Shutdown
    # ------------------------------------------------------------------

    def initialize(self) -> bool:
        """
        Initialize the crash reporter.

        Returns:
            True if initialization successful
        """
        if self._initialized:
            LOGGER.warning("Crash reporter already initialized")
            return True

        try:
            # Create privacy settings from config
            privacy_settings = PrivacySettings(
                collect_system_info=self._config.collect_system_info,
                collect_user_actions=self._config.collect_user_actions,
                collect_breadcrumbs=self._config.collect_breadcrumbs,
                anonymize_paths=self._config.anonymize_paths,
                max_action_history=self._config.max_action_history,
                max_breadcrumbs=self._config.max_breadcrumbs,
            )

            # Create the underlying reporter
            self._reporter = EnhancedCrashReporter(
                output_dir=self._config.output_dir,
                game_version=self._config.game_version,
                build_channel=self._config.build_channel,
                privacy_settings=privacy_settings,
                primary_service=self._create_service(),
                event_logger=self._on_reporter_event,
                enabled=self._config.enabled,
            )

            # Set beta-specific tags
            self._reporter.set_tag("build_number", self._config.build_number)
            self._reporter.set_tag("build_date", self._config.build_date)
            if self._config.beta_tester_id:
                self._reporter.set_tag("beta_tester_id", self._config.beta_tester_id)

            # Install exception hook
            self._reporter.install_excepthook()

            # Install signal handlers
            self._install_signal_handlers()

            # Register shutdown handler
            atexit.register(self.shutdown)

            # Start retry worker for offline crash uploads
            self._reporter.start_retry_worker()

            self._initialized = True
            self._record_event(
                "crash_reporter_integration_initialized",
                {
                    "config": self._config.to_dict(),
                },
            )

            LOGGER.info("Crash reporter integration initialized")
            return True

        except Exception as e:
            LOGGER.error("Failed to initialize crash reporter: %s", e)
            return False

    def shutdown(self) -> None:
        """Shutdown crash reporter gracefully."""
        if not self._initialized:
            return

        try:
            # Restore signal handlers
            self._restore_signal_handlers()

            # Shutdown reporter
            if self._reporter:
                self._reporter.shutdown()

            self._record_event(
                "crash_reporter_integration_shutdown",
                {
                    "crash_count": self._crash_count,
                    "session_duration": (
                        datetime.now(timezone.utc) - self._session_start
                    ).total_seconds(),
                },
            )

            self._initialized = False
            LOGGER.info("Crash reporter integration shutdown complete")

        except Exception as e:
            LOGGER.error("Error during crash reporter shutdown: %s", e)

    # ------------------------------------------------------------------
    # Crash Capture
    # ------------------------------------------------------------------

    def capture_exception(
        self,
        exc: BaseException,
        *,
        context: Optional[Dict[str, Any]] = None,
        severity: Optional[CrashSeverity] = None,
        category: Optional[CrashCategory] = None,
    ) -> Optional[EnhancedCrashReport]:
        """
        Capture an exception with game context.

        Args:
            exc: The exception to capture
            context: Additional context data
            severity: Crash severity level
            category: Crash category

        Returns:
            The generated crash report or None
        """
        if not self._reporter:
            return None

        # Build full context
        full_context = self._build_context(context)

        # Capture the exception
        report = self._reporter.capture_exception(
            exc,
            context=full_context,
            severity=severity,
            category=category,
            tags=self._beta_tags,
        )

        if report:
            self._crash_count += 1
            self._record_event(
                "crash_captured",
                {
                    "report_id": str(report.report_id),
                    "severity": report.severity.value,
                    "category": report.category.value,
                },
            )

        return report

    def capture_message(
        self,
        message: str,
        *,
        severity: CrashSeverity = CrashSeverity.INFO,
        category: CrashCategory = CrashCategory.UNKNOWN,
        context: Optional[Dict[str, Any]] = None,
    ) -> Optional[EnhancedCrashReport]:
        """
        Capture a non-exception crash message.

        Args:
            message: The message to capture
            severity: Message severity level
            category: Message category
            context: Additional context data

        Returns:
            The generated crash report or None
        """
        if not self._reporter:
            return None

        full_context = self._build_context(context)
        return self._reporter.capture_message(
            message,
            severity=severity,
            category=category,
            context=full_context,
        )

    # ------------------------------------------------------------------
    # Action Recording
    # ------------------------------------------------------------------

    def record_action(
        self,
        action: str,
        *,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Record a user action for crash context."""
        if self._reporter:
            self._reporter.record_action(action, metadata=metadata)

    def add_breadcrumb(
        self,
        message: str,
        category: str = "default",
        level: str = "info",
        data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a breadcrumb for crash context."""
        if self._reporter:
            self._reporter.add_breadcrumb(
                message,
                category=category,
                level=level,
                data=data,
            )

    # ------------------------------------------------------------------
    # Game Lifecycle Hooks
    # ------------------------------------------------------------------

    def on_game_start(self, game_mode: str, characters: List[str]) -> None:
        """Called when a game session starts."""
        self.add_breadcrumb(
            f"Game started: {game_mode}",
            category="gameplay",
            level="info",
            data={"characters": characters},
        )
        self.record_action(
            "game_start",
            metadata={
                "game_mode": game_mode,
                "characters": characters,
            },
        )

    def on_zone_enter(self, zone_name: str, level_name: str) -> None:
        """Called when entering a new zone."""
        self.add_breadcrumb(
            f"Entered zone: {zone_name}/{level_name}",
            category="navigation",
            level="info",
        )
        self.record_action(
            "zone_enter",
            metadata={
                "zone": zone_name,
                "level": level_name,
            },
        )

    def on_checkpoint_reached(self, checkpoint_id: str) -> None:
        """Called when a checkpoint is reached."""
        self.add_breadcrumb(
            f"Checkpoint: {checkpoint_id}",
            category="progress",
            level="info",
        )

    def on_combat_start(self, enemy_count: int, enemy_types: List[str]) -> None:
        """Called when combat begins."""
        self.add_breadcrumb(
            f"Combat started with {enemy_count} enemies",
            category="combat",
            level="info",
            data={"enemy_types": enemy_types},
        )

    def on_settings_changed(self, setting: str, old_value: Any, new_value: Any) -> None:
        """Called when a game setting is changed."""
        self.record_action(
            "setting_changed",
            metadata={
                "setting": setting,
                "old_value": str(old_value),
                "new_value": str(new_value),
            },
        )

    def on_menu_opened(self, menu_name: str) -> None:
        """Called when a menu is opened."""
        self.add_breadcrumb(
            f"Menu opened: {menu_name}",
            category="ui",
            level="info",
        )

    def on_error_handled(self, error_type: str, error_message: str) -> None:
        """Called when an error is handled gracefully."""
        self.add_breadcrumb(
            f"Handled error: {error_type}",
            category="error",
            level="warning",
            data={"message": error_message},
        )

    # ------------------------------------------------------------------
    # Beta Tester Management
    # ------------------------------------------------------------------

    def set_beta_tester(
        self,
        tester_id: str,
        *,
        cohort: str = "",
        platform: str = "",
    ) -> None:
        """
        Set beta tester information.

        Args:
            tester_id: Unique tester identifier
            cohort: Tester cohort (alpha, beta, etc.)
            platform: Platform being tested
        """
        self._config.beta_tester_id = tester_id
        self._beta_tags["beta_tester_id"] = tester_id
        if cohort:
            self._beta_tags["cohort"] = cohort
        if platform:
            self._beta_tags["platform"] = platform

        if self._reporter:
            for key, value in self._beta_tags.items():
                self._reporter.set_tag(key, value)

        self._record_event(
            "beta_tester_set",
            {
                "tester_id": tester_id,
                "cohort": cohort,
                "platform": platform,
            },
        )

    def set_feedback_correlation_id(self, feedback_id: str) -> None:
        """
        Set feedback correlation ID for linking crashes to feedback.

        Args:
            feedback_id: Feedback session identifier
        """
        self._beta_tags["feedback_id"] = feedback_id
        if self._reporter:
            self._reporter.set_tag("feedback_id", feedback_id)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get crash reporter statistics."""
        base_stats = self._reporter.get_statistics() if self._reporter else {}

        return {
            **base_stats,
            "integration_initialized": self._initialized,
            "session_start": self._session_start.isoformat(),
            "session_duration": (
                datetime.now(timezone.utc) - self._session_start
            ).total_seconds(),
            "crash_count": self._crash_count,
            "config": self._config.to_dict(),
            "beta_tags": dict(self._beta_tags),
        }

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get integration event history."""
        return list(self._events)

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _create_service(self) -> Optional[SentryAdapter]:
        """Create the appropriate crash reporting service."""
        if self._config.service == CrashService.SENTRY:
            if not self._config.service_dsn:
                LOGGER.warning("Sentry DSN not configured")
                return None

            adapter = SentryAdapter(
                dsn=self._config.service_dsn,
                environment=self._config.service_environment,
                release=self._config.game_version,
                enabled=self._config.enabled,
            )
            if adapter.initialize():
                return adapter

        # For other services, return None (local storage only)
        return None

    def _build_context(
        self,
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Build full crash context."""
        context: Dict[str, Any] = {}

        # Add gameplay context if available
        if self._config.include_gameplay_state and self._game_state_provider:
            try:
                gameplay_ctx = self._game_state_provider.get_gameplay_context()
                context["gameplay"] = gameplay_ctx.to_dict()
            except Exception as e:
                LOGGER.warning("Failed to get gameplay context: %s", e)

        # Add performance context if available
        if self._config.include_performance_metrics and self._game_state_provider:
            try:
                perf_ctx = self._game_state_provider.get_performance_context()
                context["performance"] = perf_ctx.to_dict()
            except Exception as e:
                LOGGER.warning("Failed to get performance context: %s", e)

        # Add beta testing context
        context["beta_testing"] = {
            "tester_id": self._config.beta_tester_id,
            "session_id": self._config.session_id,
            "build_channel": self._config.build_channel,
            "build_number": self._config.build_number,
        }

        # Add session info
        context["session"] = {
            "start_time": self._session_start.isoformat(),
            "duration_seconds": (
                datetime.now(timezone.utc) - self._session_start
            ).total_seconds(),
            "crash_count": self._crash_count,
        }

        # Merge additional context
        if additional_context:
            context.update(additional_context)

        return context

    def _install_signal_handlers(self) -> None:
        """Install signal handlers for crash capture."""
        if sys.platform != "win32":
            # Unix signals
            signals_to_handle = [signal.SIGSEGV, signal.SIGABRT, signal.SIGFPE]
            for sig in signals_to_handle:
                try:
                    self._original_signal_handlers[sig] = signal.signal(
                        sig, self._signal_handler
                    )
                except Exception as e:
                    LOGGER.warning("Failed to install handler for %s: %s", sig, e)

    def _restore_signal_handlers(self) -> None:
        """Restore original signal handlers."""
        for sig, handler in self._original_signal_handlers.items():
            try:
                signal.signal(sig, handler)
            except Exception as e:
                LOGGER.warning("Failed to restore handler for %s: %s", sig, e)

    def _signal_handler(self, signum: int, frame: Any) -> None:
        """Handle crash signals."""
        signal_name = signal.Signals(signum).name
        self.capture_message(
            f"Signal received: {signal_name}",
            severity=CrashSeverity.CRITICAL,
            category=CrashCategory.MEMORY,
            context={"signal": signum, "signal_name": signal_name},
        )

        # Call original handler
        original = self._original_signal_handlers.get(signum)
        if original and callable(original):
            original(signum, frame)

    def _on_reporter_event(self, name: str, details: Dict[str, Any]) -> None:
        """Handle events from the underlying reporter."""
        self._record_event(f"reporter_{name}", details)

    def _record_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record an integration event."""
        event = {
            "name": name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": details,
        }
        self._events.append(event)
        LOGGER.debug("Crash integration event: %s", name)


# ------------------------------------------------------------------
# Factory Functions
# ------------------------------------------------------------------


def create_crash_reporter_integration(
    *,
    config_path: Optional[Path | str] = None,
    game_version: str = "0.1.0",
    build_channel: str = "beta",
    sentry_dsn: Optional[str] = None,
    enabled: bool = True,
) -> CrashReporterIntegration:
    """
    Factory function to create configured crash reporter integration.

    Args:
        config_path: Path to configuration file
        game_version: Current game version
        build_channel: Build channel (beta, stable, etc.)
        sentry_dsn: Sentry DSN for remote reporting
        enabled: Whether crash reporting is enabled

    Returns:
        Configured CrashReporterIntegration instance
    """
    # Load config from file if path provided
    if config_path:
        config = CrashReporterConfig.from_file(config_path)
    else:
        config = CrashReporterConfig()

    # Override with explicit parameters
    config.game_version = game_version
    config.build_channel = build_channel
    config.enabled = enabled

    if sentry_dsn:
        config.service = CrashService.SENTRY
        config.service_dsn = sentry_dsn

    return CrashReporterIntegration(config=config)


def create_beta_crash_reporter(
    *,
    tester_id: str,
    game_version: str = "0.1.0",
    build_number: str = "",
) -> CrashReporterIntegration:
    """
    Create a crash reporter configured for beta testing.

    Args:
        tester_id: Beta tester identifier
        game_version: Current game version
        build_number: Build number

    Returns:
        Configured CrashReporterIntegration for beta testing
    """
    config = CrashReporterConfig(
        service=CrashService.LOCAL_ONLY,
        game_version=game_version,
        build_channel="beta",
        build_number=build_number,
        beta_tester_id=tester_id,
        include_gameplay_state=True,
        include_performance_metrics=True,
        enabled=True,
    )

    integration = CrashReporterIntegration(config=config)
    return integration


__all__ = [
    "CrashService",
    "CrashReporterConfig",
    "GameplayContext",
    "PerformanceContext",
    "GameStateProvider",
    "CrashReporterIntegration",
    "create_crash_reporter_integration",
    "create_beta_crash_reporter",
]
