"""Unit tests for Debug Overlays.

This module contains comprehensive tests for the debug overlay system including:
- Exception classes
- Data classes
- Base overlay functionality
- FPSOverlay
- CollisionOverlay
- EventLogOverlay
- SessionInfoOverlay
- OverlayManager
- Factory functions

Test coverage includes initialization, state management, rendering,
configuration, and edge cases.
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from kaiju_guardians.accounts.developer.overlays import (  # Helper; Exceptions; Enums; Data Classes; Overlay Classes; Factory Functions
    CollisionBox,
    CollisionOverlay,
    DebugOverlay,
    EventLogOverlay,
    EventSeverity,
    FPSData,
    FPSOverlay,
    GameEvent,
    OverlayAlreadyExistsError,
    OverlayBounds,
    OverlayConfig,
    OverlayConfigError,
    OverlayError,
    OverlayLayer,
    OverlayManager,
    OverlayNotFoundError,
    OverlayPosition,
    OverlayRenderError,
    OverlayStatistics,
    SessionInfo,
    SessionInfoOverlay,
    _utcnow,
    create_default_overlays,
    create_overlay_manager,
    get_overlay_by_type,
)

# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcnowHelper:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self):
        """Test that _utcnow returns a datetime."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_has_timezone_info(self):
        """Test that returned datetime has timezone info."""
        result = _utcnow()
        assert result.tzinfo is not None
        assert result.tzinfo == timezone.utc

    def test_returns_utc_time(self):
        """Test that returned time is in UTC."""
        result = _utcnow()
        assert result.utcoffset().total_seconds() == 0


# =============================================================================
# Test Exceptions
# =============================================================================


class TestOverlayError:
    """Tests for OverlayError exception."""

    def test_basic_error(self):
        """Test basic exception creation."""
        error = OverlayError("test error")
        assert str(error) == "test error"
        assert isinstance(error, Exception)


class TestOverlayNotFoundError:
    """Tests for OverlayNotFoundError exception."""

    def test_error_message(self):
        """Test error message format."""
        error = OverlayNotFoundError("test_overlay")
        assert error.overlay_name == "test_overlay"
        assert "test_overlay" in str(error)

    def test_inheritance(self):
        """Test that it inherits from OverlayError."""
        error = OverlayNotFoundError("test")
        assert isinstance(error, OverlayError)


class TestOverlayAlreadyExistsError:
    """Tests for OverlayAlreadyExistsError exception."""

    def test_error_message(self):
        """Test error message format."""
        error = OverlayAlreadyExistsError("fps")
        assert error.overlay_name == "fps"
        assert "fps" in str(error)

    def test_inheritance(self):
        """Test that it inherits from OverlayError."""
        error = OverlayAlreadyExistsError("test")
        assert isinstance(error, OverlayError)


class TestOverlayRenderError:
    """Tests for OverlayRenderError exception."""

    def test_error_with_reason(self):
        """Test error with reason."""
        error = OverlayRenderError("fps", "font not found")
        assert error.overlay_name == "fps"
        assert error.reason == "font not found"
        assert "fps" in str(error)
        assert "font not found" in str(error)

    def test_error_with_original_exception(self):
        """Test error with original exception."""
        original = ValueError("original error")
        error = OverlayRenderError("fps", "failed", original)
        assert error.original_error is original


class TestOverlayConfigError:
    """Tests for OverlayConfigError exception."""

    def test_error_message(self):
        """Test error message format."""
        error = OverlayConfigError("invalid opacity")
        assert "invalid opacity" in str(error)


# =============================================================================
# Test Enums
# =============================================================================


class TestOverlayPosition:
    """Tests for OverlayPosition enum."""

    def test_all_positions_exist(self):
        """Test that all positions are defined."""
        positions = [
            OverlayPosition.TOP_LEFT,
            OverlayPosition.TOP_CENTER,
            OverlayPosition.TOP_RIGHT,
            OverlayPosition.CENTER_LEFT,
            OverlayPosition.CENTER,
            OverlayPosition.CENTER_RIGHT,
            OverlayPosition.BOTTOM_LEFT,
            OverlayPosition.BOTTOM_CENTER,
            OverlayPosition.BOTTOM_RIGHT,
        ]
        assert len(positions) == 9


class TestOverlayLayer:
    """Tests for OverlayLayer enum."""

    def test_layer_ordering(self):
        """Test that layers have correct order."""
        assert OverlayLayer.BACKGROUND.value < OverlayLayer.GAME_DEBUG.value
        assert OverlayLayer.GAME_DEBUG.value < OverlayLayer.UI_DEBUG.value
        assert OverlayLayer.UI_DEBUG.value < OverlayLayer.INFO.value
        assert OverlayLayer.INFO.value < OverlayLayer.ALERTS.value
        assert OverlayLayer.ALERTS.value < OverlayLayer.SYSTEM.value


class TestEventSeverity:
    """Tests for EventSeverity enum."""

    def test_all_severities_exist(self):
        """Test that all severities are defined."""
        severities = [
            EventSeverity.DEBUG,
            EventSeverity.INFO,
            EventSeverity.WARNING,
            EventSeverity.ERROR,
            EventSeverity.CRITICAL,
        ]
        assert len(severities) == 5


# =============================================================================
# Test Data Classes
# =============================================================================


class TestOverlayConfig:
    """Tests for OverlayConfig dataclass."""

    def test_default_values(self):
        """Test default configuration values."""
        config = OverlayConfig()
        assert config.enabled is True
        assert config.position == OverlayPosition.TOP_LEFT
        assert config.offset_x == 10
        assert config.offset_y == 10
        assert config.layer == OverlayLayer.INFO
        assert config.opacity == 0.8
        assert config.font_size == 14
        assert config.padding == 5
        assert config.show_border is True

    def test_custom_values(self):
        """Test custom configuration values."""
        config = OverlayConfig(
            enabled=False,
            position=OverlayPosition.BOTTOM_RIGHT,
            font_size=20,
        )
        assert config.enabled is False
        assert config.position == OverlayPosition.BOTTOM_RIGHT
        assert config.font_size == 20


class TestOverlayBounds:
    """Tests for OverlayBounds dataclass."""

    def test_default_values(self):
        """Test default bounds values."""
        bounds = OverlayBounds()
        assert bounds.x == 0
        assert bounds.y == 0
        assert bounds.width == 100
        assert bounds.height == 50

    def test_custom_values(self):
        """Test custom bounds values."""
        bounds = OverlayBounds(x=100, y=200, width=300, height=150)
        assert bounds.x == 100
        assert bounds.y == 200
        assert bounds.width == 300
        assert bounds.height == 150


class TestFPSData:
    """Tests for FPSData dataclass."""

    def test_default_values(self):
        """Test default FPS data values."""
        data = FPSData()
        assert data.current_fps == 0.0
        assert data.average_fps == 0.0
        assert data.min_fps == float("inf")
        assert data.max_fps == 0.0
        assert data.frame_time_ms == 0.0
        assert data.target_fps == 60
        assert data.frame_count == 0


class TestCollisionBox:
    """Tests for CollisionBox dataclass."""

    def test_required_fields(self):
        """Test required fields."""
        box = CollisionBox(
            entity_id="entity_1",
            entity_type="player",
            rect=(10, 20, 30, 40),
        )
        assert box.entity_id == "entity_1"
        assert box.entity_type == "player"
        assert box.rect == (10, 20, 30, 40)

    def test_default_values(self):
        """Test default values."""
        box = CollisionBox(
            entity_id="e1",
            entity_type="enemy",
            rect=(0, 0, 10, 10),
        )
        assert box.color == (0, 255, 0, 128)
        assert box.is_active is True
        assert box.layer == "default"
        assert box.last_collision_time is None


class TestGameEvent:
    """Tests for GameEvent dataclass."""

    def test_required_fields(self):
        """Test required fields."""
        event = GameEvent(
            event_id="evt_1",
            event_type="collision",
            message="Player hit enemy",
        )
        assert event.event_id == "evt_1"
        assert event.event_type == "collision"
        assert event.message == "Player hit enemy"

    def test_default_values(self):
        """Test default values."""
        event = GameEvent(
            event_id="evt_1",
            event_type="spawn",
            message="Enemy spawned",
        )
        assert event.severity == EventSeverity.INFO
        assert event.data == {}
        assert event.source_entity is None
        assert event.target_entity is None

    def test_timestamp_auto_set(self):
        """Test timestamp is automatically set."""
        event = GameEvent(
            event_id="evt_1",
            event_type="test",
            message="test",
        )
        assert event.timestamp is not None
        assert event.timestamp.tzinfo == timezone.utc


class TestSessionInfo:
    """Tests for SessionInfo dataclass."""

    def test_default_values(self):
        """Test default session info values."""
        info = SessionInfo()
        assert info.session_id is None
        assert info.user_id is None
        assert info.username is None
        assert info.roles == []
        assert info.play_time_seconds == 0.0
        assert info.is_developer is False
        assert info.is_admin is False
        assert info.debug_flags == {}


class TestOverlayStatistics:
    """Tests for OverlayStatistics dataclass."""

    def test_default_values(self):
        """Test default statistics values."""
        stats = OverlayStatistics()
        assert stats.total_overlays == 0
        assert stats.enabled_overlays == 0
        assert stats.total_renders == 0
        assert stats.total_render_time_ms == 0.0


# =============================================================================
# Test FPSOverlay
# =============================================================================


class TestFPSOverlay:
    """Tests for FPSOverlay class."""

    def test_init_default_config(self):
        """Test initialization with default config."""
        overlay = FPSOverlay()
        assert overlay.name == "fps"
        assert overlay.description == "Displays FPS and frame timing information"
        assert overlay.is_enabled is True

    def test_init_custom_config(self):
        """Test initialization with custom config."""
        config = OverlayConfig(enabled=False, font_size=20)
        overlay = FPSOverlay(config=config, target_fps=120)
        assert overlay.is_enabled is False
        assert overlay._target_fps == 120

    def test_update_calculates_fps(self):
        """Test that update calculates FPS correctly."""
        overlay = FPSOverlay()

        # Simulate 60 FPS (16.67ms per frame)
        overlay.update(1.0 / 60.0)

        assert overlay.data.current_fps == pytest.approx(60.0, rel=0.1)
        assert overlay.data.frame_count == 1

    def test_update_handles_zero_delta(self):
        """Test that update handles zero delta time."""
        overlay = FPSOverlay()
        overlay.update(0.0)
        assert overlay.data.frame_count == 0

    def test_update_calculates_average(self):
        """Test that update calculates average FPS."""
        overlay = FPSOverlay(sample_window=10)

        # Update multiple times
        for _ in range(10):
            overlay.update(1.0 / 60.0)

        assert overlay.data.average_fps == pytest.approx(60.0, rel=0.1)
        assert overlay.data.sample_count == 10

    def test_update_calculates_min_max(self):
        """Test that update calculates min/max FPS."""
        overlay = FPSOverlay()

        # Varying frame times
        overlay.update(1.0 / 60.0)  # 60 FPS
        overlay.update(1.0 / 30.0)  # 30 FPS
        overlay.update(1.0 / 120.0)  # 120 FPS

        assert overlay.data.min_fps == pytest.approx(30.0, rel=0.1)
        assert overlay.data.max_fps == pytest.approx(120.0, rel=0.1)

    def test_reset_clears_data(self):
        """Test that reset clears all FPS data."""
        overlay = FPSOverlay()
        overlay.update(1.0 / 60.0)
        overlay.reset()

        assert overlay.data.frame_count == 0
        assert overlay.data.sample_count == 0

    def test_toggle_visibility(self):
        """Test toggling overlay visibility."""
        overlay = FPSOverlay()
        assert overlay.is_enabled is True

        result = overlay.toggle()
        assert result is False
        assert overlay.is_enabled is False

        result = overlay.toggle()
        assert result is True
        assert overlay.is_enabled is True

    def test_show_detailed_property(self):
        """Test show_detailed property."""
        overlay = FPSOverlay()
        assert overlay.show_detailed is True

        overlay.show_detailed = False
        assert overlay.show_detailed is False

    def test_get_content_size_detailed(self):
        """Test content size in detailed mode."""
        overlay = FPSOverlay()
        overlay.show_detailed = True
        width, height = overlay.get_content_size()
        assert width == 150
        assert height == 80

    def test_get_content_size_compact(self):
        """Test content size in compact mode."""
        overlay = FPSOverlay()
        overlay.show_detailed = False
        width, height = overlay.get_content_size()
        assert width == 80
        assert height == 20


# =============================================================================
# Test CollisionOverlay
# =============================================================================


class TestCollisionOverlay:
    """Tests for CollisionOverlay class."""

    def test_init_default_config(self):
        """Test initialization with default config."""
        overlay = CollisionOverlay()
        assert overlay.name == "collision"
        assert overlay.description == "Displays collision boxes and hit detection"

    def test_add_collision_box(self):
        """Test adding a collision box."""
        overlay = CollisionOverlay()
        box = CollisionBox(
            entity_id="player_1",
            entity_type="player",
            rect=(100, 100, 50, 50),
        )
        overlay.add_collision_box(box)

        assert overlay.collision_count == 1

    def test_remove_collision_box(self):
        """Test removing a collision box."""
        overlay = CollisionOverlay()
        box = CollisionBox(
            entity_id="enemy_1",
            entity_type="enemy",
            rect=(200, 200, 30, 30),
        )
        overlay.add_collision_box(box)

        result = overlay.remove_collision_box("enemy_1")
        assert result is True
        assert overlay.collision_count == 0

    def test_remove_nonexistent_box(self):
        """Test removing a nonexistent box."""
        overlay = CollisionOverlay()
        result = overlay.remove_collision_box("nonexistent")
        assert result is False

    def test_clear_collision_boxes(self):
        """Test clearing all collision boxes."""
        overlay = CollisionOverlay()
        for i in range(5):
            box = CollisionBox(
                entity_id=f"entity_{i}",
                entity_type="enemy",
                rect=(i * 50, i * 50, 30, 30),
            )
            overlay.add_collision_box(box)

        overlay.clear_collision_boxes()
        assert overlay.collision_count == 0

    def test_set_layer_color(self):
        """Test setting layer color."""
        overlay = CollisionOverlay()
        overlay.set_layer_color("custom", (255, 0, 255, 128))

        assert overlay._layer_colors["custom"] == (255, 0, 255, 128)

    def test_mark_collision(self):
        """Test marking a collision."""
        overlay = CollisionOverlay()
        box = CollisionBox(
            entity_id="player_1",
            entity_type="player",
            rect=(100, 100, 50, 50),
        )
        overlay.add_collision_box(box)

        overlay.mark_collision("player_1")
        assert overlay._collision_boxes["player_1"].last_collision_time is not None

    def test_show_labels_property(self):
        """Test show_labels property."""
        overlay = CollisionOverlay()
        assert overlay.show_labels is True

        overlay.show_labels = False
        assert overlay.show_labels is False

    def test_show_inactive_property(self):
        """Test show_inactive property."""
        overlay = CollisionOverlay()
        assert overlay.show_inactive is False

        overlay.show_inactive = True
        assert overlay.show_inactive is True

    def test_get_content_size(self):
        """Test content size for info panel."""
        overlay = CollisionOverlay()
        width, height = overlay.get_content_size()
        assert width == 180
        assert height == 60


# =============================================================================
# Test EventLogOverlay
# =============================================================================


class TestEventLogOverlay:
    """Tests for EventLogOverlay class."""

    def test_init_default_config(self):
        """Test initialization with default config."""
        overlay = EventLogOverlay()
        assert overlay.name == "eventlog"
        assert overlay.description == "Displays recent game events in real-time"

    def test_log_event(self):
        """Test logging an event."""
        overlay = EventLogOverlay()
        event = GameEvent(
            event_id="evt_1",
            event_type="test",
            message="Test event",
        )
        overlay.log_event(event)

        assert overlay.event_count == 1

    def test_log_convenience_method(self):
        """Test log convenience method."""
        overlay = EventLogOverlay()
        event = overlay.log("spawn", "Enemy spawned", severity=EventSeverity.WARNING)

        assert overlay.event_count == 1
        assert event.event_type == "spawn"
        assert event.severity == EventSeverity.WARNING

    def test_log_paused(self):
        """Test that logging is ignored when paused."""
        overlay = EventLogOverlay()
        overlay.is_paused = True

        event = GameEvent(
            event_id="evt_1",
            event_type="test",
            message="Test event",
        )
        overlay.log_event(event)

        assert overlay.event_count == 0

    def test_clear_events(self):
        """Test clearing all events."""
        overlay = EventLogOverlay()
        overlay.log("test", "Event 1")
        overlay.log("test", "Event 2")

        overlay.clear()
        # event_count tracks total events ever logged (not reset by clear)
        assert overlay.event_count == 2
        # But the events deque should be empty
        assert len(overlay._events) == 0

    def test_set_filter_severity(self):
        """Test setting severity filter."""
        overlay = EventLogOverlay()
        overlay.log("info", "Info event", severity=EventSeverity.INFO)
        overlay.log("warn", "Warning event", severity=EventSeverity.WARNING)
        overlay.log("error", "Error event", severity=EventSeverity.ERROR)

        overlay.set_filter_severity(EventSeverity.WARNING)
        filtered = overlay._get_filtered_events()

        assert len(filtered) == 2  # Warning and Error

    def test_add_type_filter(self):
        """Test adding type filter."""
        overlay = EventLogOverlay()
        overlay.log("spawn", "Spawn event")
        overlay.log("damage", "Damage event")
        overlay.log("spawn", "Another spawn")

        overlay.add_type_filter("spawn")
        filtered = overlay._get_filtered_events()

        assert len(filtered) == 2

    def test_remove_type_filter(self):
        """Test removing type filter."""
        overlay = EventLogOverlay()
        overlay.add_type_filter("spawn")
        overlay.add_type_filter("damage")

        overlay.remove_type_filter("spawn")
        assert "spawn" not in overlay._filter_types
        assert "damage" in overlay._filter_types

    def test_clear_filters(self):
        """Test clearing all filters."""
        overlay = EventLogOverlay()
        overlay.set_filter_severity(EventSeverity.ERROR)
        overlay.add_type_filter("spawn")

        overlay.clear_filters()
        assert overlay._filter_severity is None
        assert len(overlay._filter_types) == 0

    def test_scroll_up(self):
        """Test scrolling up."""
        overlay = EventLogOverlay(max_events=20, visible_lines=5)
        for i in range(15):
            overlay.log("test", f"Event {i}")

        overlay.scroll_up(3)
        assert overlay._scroll_offset == 7  # From 10 to 7

    def test_scroll_down(self):
        """Test scrolling down."""
        overlay = EventLogOverlay(max_events=20, visible_lines=5)
        for i in range(15):
            overlay.log("test", f"Event {i}")

        overlay._scroll_offset = 5
        overlay.scroll_down(3)
        assert overlay._scroll_offset == 8

    def test_scroll_bounds(self):
        """Test scroll bounds are respected."""
        overlay = EventLogOverlay(max_events=20, visible_lines=5)
        for i in range(15):
            overlay.log("test", f"Event {i}")

        overlay.scroll_up(100)  # Try to scroll past start
        assert overlay._scroll_offset == 0

        overlay.scroll_down(100)  # Try to scroll past end
        assert overlay._scroll_offset == 10  # 15 - 5 = 10

    def test_is_paused_property(self):
        """Test is_paused property."""
        overlay = EventLogOverlay()
        assert overlay.is_paused is False

        overlay.is_paused = True
        assert overlay.is_paused is True

    def test_visible_events(self):
        """Test visible_events property."""
        overlay = EventLogOverlay(max_events=20, visible_lines=3)
        for i in range(10):
            overlay.log("test", f"Event {i}")

        visible = overlay.visible_events
        assert len(visible) == 3


# =============================================================================
# Test SessionInfoOverlay
# =============================================================================


class TestSessionInfoOverlay:
    """Tests for SessionInfoOverlay class."""

    def test_init_default_config(self):
        """Test initialization with default config."""
        overlay = SessionInfoOverlay()
        assert overlay.name == "sessioninfo"
        assert overlay.description == "Displays current session information"

    def test_update_session(self):
        """Test updating session information."""
        overlay = SessionInfoOverlay()
        overlay.update_session(
            session_id="sess_123",
            user_id="user_456",
            username="TestUser",
            roles=["player", "tester"],
            is_developer=True,
        )

        info = overlay.session_info
        assert info.session_id == "sess_123"
        assert info.user_id == "user_456"
        assert info.username == "TestUser"
        assert info.roles == ["player", "tester"]
        assert info.is_developer is True

    def test_update_session_partial(self):
        """Test partial session update."""
        overlay = SessionInfoOverlay()
        overlay.update_session(username="User1")
        overlay.update_session(current_zone="temple")

        info = overlay.session_info
        assert info.username == "User1"
        assert info.current_zone == "temple"

    def test_set_debug_flag(self):
        """Test setting a debug flag."""
        overlay = SessionInfoOverlay()
        overlay.set_debug_flag("god_mode", True)

        assert overlay.session_info.debug_flags["god_mode"] is True

    def test_clear_debug_flag(self):
        """Test clearing a debug flag."""
        overlay = SessionInfoOverlay()
        overlay.set_debug_flag("test_flag", "value")

        result = overlay.clear_debug_flag("test_flag")
        assert result is True
        assert "test_flag" not in overlay.session_info.debug_flags

    def test_clear_nonexistent_debug_flag(self):
        """Test clearing nonexistent flag."""
        overlay = SessionInfoOverlay()
        result = overlay.clear_debug_flag("nonexistent")
        assert result is False

    def test_update_increments_play_time(self):
        """Test that update increments play time."""
        overlay = SessionInfoOverlay()
        initial_time = overlay.session_info.play_time_seconds

        overlay.update(1.5)

        assert overlay.session_info.play_time_seconds == initial_time + 1.5

    def test_show_debug_flags_property(self):
        """Test show_debug_flags property."""
        overlay = SessionInfoOverlay()
        assert overlay.show_debug_flags is True

        overlay.show_debug_flags = False
        assert overlay.show_debug_flags is False

    def test_session_info_setter(self):
        """Test session_info setter."""
        overlay = SessionInfoOverlay()
        new_info = SessionInfo(
            username="NewUser",
            is_admin=True,
        )
        overlay.session_info = new_info

        assert overlay.session_info.username == "NewUser"
        assert overlay.session_info.is_admin is True


# =============================================================================
# Test OverlayManager
# =============================================================================


class TestOverlayManager:
    """Tests for OverlayManager class."""

    def test_init_default(self):
        """Test default initialization."""
        manager = OverlayManager()
        assert manager.screen_width == 1280
        assert manager.screen_height == 720
        assert manager.global_enabled is True

    def test_init_custom_screen_size(self):
        """Test initialization with custom screen size."""
        manager = OverlayManager(screen_width=1920, screen_height=1080)
        assert manager.screen_width == 1920
        assert manager.screen_height == 1080

    def test_register_overlay(self):
        """Test registering an overlay."""
        manager = OverlayManager()
        overlay = FPSOverlay()

        manager.register(overlay)

        assert manager.has_overlay("fps")
        assert manager.get("fps") is overlay

    def test_register_duplicate_raises(self):
        """Test that registering duplicate raises error."""
        manager = OverlayManager()
        manager.register(FPSOverlay())

        with pytest.raises(OverlayAlreadyExistsError):
            manager.register(FPSOverlay())

    def test_unregister_overlay(self):
        """Test unregistering an overlay."""
        manager = OverlayManager()
        manager.register(FPSOverlay())

        result = manager.unregister("fps")

        assert result is True
        assert not manager.has_overlay("fps")

    def test_unregister_nonexistent(self):
        """Test unregistering nonexistent overlay."""
        manager = OverlayManager()
        result = manager.unregister("nonexistent")
        assert result is False

    def test_get_overlay(self):
        """Test getting an overlay."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        manager.register(overlay)

        result = manager.get("fps")
        assert result is overlay

    def test_get_nonexistent_returns_none(self):
        """Test getting nonexistent overlay returns None."""
        manager = OverlayManager()
        result = manager.get("nonexistent")
        assert result is None

    def test_get_overlay_raises_if_not_found(self):
        """Test get_overlay raises if not found."""
        manager = OverlayManager()

        with pytest.raises(OverlayNotFoundError):
            manager.get_overlay("nonexistent")

    def test_has_overlay(self):
        """Test checking if overlay exists."""
        manager = OverlayManager()
        manager.register(FPSOverlay())

        assert manager.has_overlay("fps") is True
        assert manager.has_overlay("collision") is False

    def test_get_all_overlays(self):
        """Test getting all overlays."""
        manager = OverlayManager()
        manager.register(FPSOverlay())
        manager.register(CollisionOverlay())

        overlays = manager.get_all_overlays()
        assert len(overlays) == 2

    def test_get_overlay_names(self):
        """Test getting overlay names."""
        manager = OverlayManager()
        manager.register(FPSOverlay())
        manager.register(CollisionOverlay())

        names = manager.get_overlay_names()
        assert "fps" in names
        assert "collision" in names

    def test_enable_overlay(self):
        """Test enabling an overlay."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        overlay.is_enabled = False
        manager.register(overlay)

        result = manager.enable("fps")

        assert result is True
        assert overlay.is_enabled is True

    def test_disable_overlay(self):
        """Test disabling an overlay."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        manager.register(overlay)

        result = manager.disable("fps")

        assert result is True
        assert overlay.is_enabled is False

    def test_toggle_overlay(self):
        """Test toggling an overlay."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        manager.register(overlay)

        result = manager.toggle("fps")
        assert result is False

        result = manager.toggle("fps")
        assert result is True

    def test_toggle_nonexistent(self):
        """Test toggling nonexistent overlay."""
        manager = OverlayManager()
        result = manager.toggle("nonexistent")
        assert result is None

    def test_enable_all(self):
        """Test enabling all overlays."""
        manager = OverlayManager()
        fps = FPSOverlay()
        fps.is_enabled = False
        collision = CollisionOverlay()
        collision.is_enabled = False

        manager.register(fps)
        manager.register(collision)
        manager.enable_all()

        assert fps.is_enabled is True
        assert collision.is_enabled is True

    def test_disable_all(self):
        """Test disabling all overlays."""
        manager = OverlayManager()
        manager.register(FPSOverlay())
        manager.register(CollisionOverlay())

        manager.disable_all()

        for overlay in manager.get_all_overlays():
            assert overlay.is_enabled is False

    def test_toggle_global(self):
        """Test toggling global visibility."""
        manager = OverlayManager()
        assert manager.global_enabled is True

        result = manager.toggle_global()
        assert result is False
        assert manager.global_enabled is False

    def test_set_screen_size(self):
        """Test setting screen size."""
        manager = OverlayManager()
        manager.set_screen_size(1920, 1080)

        assert manager.screen_width == 1920
        assert manager.screen_height == 1080

    def test_statistics(self):
        """Test statistics reporting."""
        manager = OverlayManager()
        manager.register(FPSOverlay())
        manager.register(CollisionOverlay())

        stats = manager.statistics
        assert stats.total_overlays == 2
        assert stats.enabled_overlays == 2

    def test_update_calls_overlay_update(self):
        """Test that update calls overlay update methods."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        manager.register(overlay)

        manager.update(1.0 / 60.0)

        assert overlay.data.frame_count == 1

    def test_update_skips_disabled_overlays(self):
        """Test that update skips disabled overlays."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        overlay.is_enabled = False
        manager.register(overlay)

        manager.update(1.0 / 60.0)

        assert overlay.data.frame_count == 0

    def test_update_respects_global_disabled(self):
        """Test that update respects global disabled state."""
        manager = OverlayManager()
        overlay = FPSOverlay()
        manager.register(overlay)
        manager.global_enabled = False

        manager.update(1.0 / 60.0)

        assert overlay.data.frame_count == 0

    def test_render_order_by_layer(self):
        """Test that overlays render in layer order."""
        manager = OverlayManager()

        # Register in wrong order
        overlay1 = FPSOverlay(config=OverlayConfig(layer=OverlayLayer.INFO))
        overlay2 = CollisionOverlay(config=OverlayConfig(layer=OverlayLayer.GAME_DEBUG))

        manager.register(overlay1)
        manager.register(overlay2)

        # GAME_DEBUG should come before INFO
        assert manager._render_order[0] == "collision"
        assert manager._render_order[1] == "fps"


# =============================================================================
# Test Factory Functions
# =============================================================================


class TestFactoryFunctions:
    """Tests for factory functions."""

    def test_create_default_overlays(self):
        """Test creating default overlays."""
        overlays = create_default_overlays()

        assert len(overlays) == 4
        names = [o.name for o in overlays]
        assert "fps" in names
        assert "collision" in names
        assert "eventlog" in names
        assert "sessioninfo" in names

    def test_create_overlay_manager_default(self):
        """Test creating overlay manager with defaults."""
        manager = create_overlay_manager()

        assert manager.screen_width == 1280
        assert manager.screen_height == 720
        assert manager.has_overlay("fps")
        assert manager.has_overlay("collision")

    def test_create_overlay_manager_custom_size(self):
        """Test creating overlay manager with custom size."""
        manager = create_overlay_manager(
            screen_width=1920,
            screen_height=1080,
        )

        assert manager.screen_width == 1920
        assert manager.screen_height == 1080

    def test_create_overlay_manager_no_defaults(self):
        """Test creating overlay manager without defaults."""
        manager = create_overlay_manager(register_defaults=False)

        assert len(manager.get_all_overlays()) == 0

    def test_get_overlay_by_type(self):
        """Test getting overlay by type."""
        manager = create_overlay_manager()

        fps = get_overlay_by_type(manager, FPSOverlay)
        assert fps is not None
        assert isinstance(fps, FPSOverlay)

    def test_get_overlay_by_type_not_found(self):
        """Test getting nonexistent overlay type."""
        manager = create_overlay_manager(register_defaults=False)

        result = get_overlay_by_type(manager, FPSOverlay)
        assert result is None


# =============================================================================
# Test Bounds Calculation
# =============================================================================


class TestBoundsCalculation:
    """Tests for overlay bounds calculation."""

    def test_top_left_position(self):
        """Test bounds for top-left position."""
        overlay = FPSOverlay(
            config=OverlayConfig(
                position=OverlayPosition.TOP_LEFT,
                offset_x=10,
                offset_y=10,
                padding=5,
            )
        )
        content_w, content_h = overlay.get_content_size()
        bounds = overlay._calculate_bounds(1280, 720, content_w, content_h)

        assert bounds.x == 10
        assert bounds.y == 10

    def test_top_right_position(self):
        """Test bounds for top-right position."""
        overlay = FPSOverlay(
            config=OverlayConfig(
                position=OverlayPosition.TOP_RIGHT,
                offset_x=10,
                offset_y=10,
                padding=5,
            )
        )
        content_w, content_h = overlay.get_content_size()
        bounds = overlay._calculate_bounds(1280, 720, content_w, content_h)

        expected_x = 1280 - bounds.width - 10
        assert bounds.x == expected_x
        assert bounds.y == 10

    def test_bottom_left_position(self):
        """Test bounds for bottom-left position."""
        overlay = FPSOverlay(
            config=OverlayConfig(
                position=OverlayPosition.BOTTOM_LEFT,
                offset_x=10,
                offset_y=10,
                padding=5,
            )
        )
        content_w, content_h = overlay.get_content_size()
        bounds = overlay._calculate_bounds(1280, 720, content_w, content_h)

        expected_y = 720 - bounds.height - 10
        assert bounds.x == 10
        assert bounds.y == expected_y

    def test_center_position(self):
        """Test bounds for center position."""
        overlay = FPSOverlay(
            config=OverlayConfig(
                position=OverlayPosition.CENTER,
                offset_x=0,
                offset_y=0,
                padding=5,
            )
        )
        content_w, content_h = overlay.get_content_size()
        bounds = overlay._calculate_bounds(1280, 720, content_w, content_h)

        expected_x = (1280 - bounds.width) // 2
        expected_y = (720 - bounds.height) // 2
        assert bounds.x == expected_x
        assert bounds.y == expected_y


# =============================================================================
# Test Integration Scenarios
# =============================================================================


class TestIntegrationScenarios:
    """Integration tests for overlay system."""

    def test_full_overlay_lifecycle(self):
        """Test complete overlay lifecycle."""
        manager = create_overlay_manager(register_defaults=False)

        # Register
        fps = FPSOverlay()
        manager.register(fps)
        assert manager.has_overlay("fps")

        # Update
        for _ in range(10):
            manager.update(1.0 / 60.0)

        assert fps.data.frame_count == 10

        # Toggle
        manager.toggle("fps")
        assert fps.is_enabled is False

        # Unregister
        manager.unregister("fps")
        assert not manager.has_overlay("fps")

    def test_multiple_overlays_interaction(self):
        """Test multiple overlays working together."""
        manager = create_overlay_manager()

        # Get overlays
        fps = get_overlay_by_type(manager, FPSOverlay)
        event_log = get_overlay_by_type(manager, EventLogOverlay)
        session = get_overlay_by_type(manager, SessionInfoOverlay)

        # Update session
        session.update_session(
            username="TestPlayer",
            current_zone="temple",
        )

        # Log events
        event_log.log("enter_zone", "Entered Temple of Titans")
        event_log.log("spawn", "Enemy spawned", severity=EventSeverity.WARNING)

        # Update all
        for _ in range(60):
            manager.update(1.0 / 60.0)

        # Verify
        assert fps.data.frame_count == 60
        assert event_log.event_count == 2
        assert session.session_info.play_time_seconds == pytest.approx(1.0, rel=0.1)

    def test_overlay_configuration_update(self):
        """Test updating overlay configuration."""
        overlay = FPSOverlay()

        # Change configuration
        new_config = OverlayConfig(
            position=OverlayPosition.BOTTOM_RIGHT,
            font_size=20,
            opacity=0.5,
        )
        overlay.config = new_config

        assert overlay.config.position == OverlayPosition.BOTTOM_RIGHT
        assert overlay.config.font_size == 20
        assert overlay.config.opacity == 0.5


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_fps_update_negative_delta(self):
        """Test FPS update with negative delta time."""
        overlay = FPSOverlay()
        overlay.update(-1.0)  # Should handle gracefully
        assert overlay.data.frame_count == 0

    def test_event_log_max_capacity(self):
        """Test event log at max capacity."""
        overlay = EventLogOverlay(max_events=5)

        for i in range(10):
            overlay.log("test", f"Event {i}")

        assert len(overlay._events) == 5
        assert overlay.event_count == 10

    def test_collision_box_update_existing(self):
        """Test updating an existing collision box."""
        overlay = CollisionOverlay()

        box1 = CollisionBox(
            entity_id="player_1",
            entity_type="player",
            rect=(100, 100, 50, 50),
        )
        overlay.add_collision_box(box1)

        box2 = CollisionBox(
            entity_id="player_1",  # Same ID
            entity_type="player",
            rect=(200, 200, 60, 60),  # Different position
        )
        overlay.add_collision_box(box2)

        assert overlay.collision_count == 1
        assert overlay._collision_boxes["player_1"].rect == (200, 200, 60, 60)

    def test_manager_update_handles_exception(self):
        """Test that manager update handles overlay exceptions."""
        manager = OverlayManager()

        # Create a mock overlay that raises
        class BrokenOverlay(FPSOverlay):
            def update(self, delta_time):
                raise ValueError("Intentional error")

        broken = BrokenOverlay()
        manager.register(broken)

        # Should not raise
        manager.update(1.0 / 60.0)

    def test_session_info_play_time_accumulation(self):
        """Test play time accumulates correctly."""
        overlay = SessionInfoOverlay()

        overlay.update(1.0)
        overlay.update(2.0)
        overlay.update(0.5)

        assert overlay.session_info.play_time_seconds == pytest.approx(3.5, rel=0.01)

    def test_empty_manager_operations(self):
        """Test operations on empty manager."""
        manager = OverlayManager()

        assert manager.get_all_overlays() == []
        assert manager.get_overlay_names() == []
        assert manager.statistics.total_overlays == 0

        # These should not raise
        manager.enable_all()
        manager.disable_all()
        manager.update(1.0)
