"""Unit tests for motion reduction accessibility system."""

from __future__ import annotations

from typing import TYPE_CHECKING, List

import pytest

from kaiju_guardians.rendering.accessibility.motion_reduction import (
    AnimationBehavior,
    BackgroundAnimationConfig,
    CameraMotionConfig,
    FlashConfig,
    FlashIntensity,
    MotionCategory,
    MotionReductionEvent,
    MotionReductionSettings,
    MotionReductionSystem,
    ParallaxConfig,
    ParticleConfig,
    ScreenShakeConfig,
    UITransitionConfig,
    get_default_system,
    get_motion_level,
    get_shake_offset,
    is_motion_reduced,
    set_motion_level,
)
from kaiju_guardians.telemetry.ux.models import MotionReductionLevel

if TYPE_CHECKING:
    from typing import Callable


class TestMotionReductionLevels:
    """Test motion reduction level behavior."""

    def test_off_level_enables_all_motion(self):
        """OFF level should enable all motion categories."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)

        for category in MotionCategory:
            assert system.is_category_enabled(category), f"{category} should be enabled"

    def test_minimal_level_disables_most_motion(self):
        """MINIMAL level should disable most motion categories."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)

        # Most categories should be disabled
        disabled_count = sum(
            1 for cat in MotionCategory if not system.is_category_enabled(cat)
        )
        assert disabled_count >= len(MotionCategory) - 1  # Allow one exception

    def test_reduced_level_is_intermediate(self):
        """REDUCED level should be between OFF and MINIMAL."""
        off_system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)
        reduced_system = MotionReductionSystem(
            initial_level=MotionReductionLevel.REDUCED
        )
        minimal_system = MotionReductionSystem(
            initial_level=MotionReductionLevel.MINIMAL
        )

        off_enabled = sum(
            1 for cat in MotionCategory if off_system.is_category_enabled(cat)
        )
        reduced_enabled = sum(
            1 for cat in MotionCategory if reduced_system.is_category_enabled(cat)
        )
        minimal_enabled = sum(
            1 for cat in MotionCategory if minimal_system.is_category_enabled(cat)
        )

        assert minimal_enabled <= reduced_enabled <= off_enabled


class TestScaleFactors:
    """Test motion scale factors."""

    @pytest.mark.parametrize(
        "level,expected_factor",
        [
            (MotionReductionLevel.OFF, 1.0),
            (MotionReductionLevel.REDUCED, 0.4),
            (MotionReductionLevel.MINIMAL, 0.0),
        ],
    )
    def test_scale_factors_match_expected(
        self, level: MotionReductionLevel, expected_factor: float
    ):
        """Scale factors should match expected values."""
        system = MotionReductionSystem(initial_level=level)
        assert system.get_scale_factor() == pytest.approx(expected_factor)


class TestScreenShakeConfig:
    """Test screen shake configuration."""

    def test_shake_disabled_at_minimal(self):
        """Screen shake should be disabled at MINIMAL level."""
        config = ScreenShakeConfig()
        reduced_config = config.apply_reduction(MotionReductionLevel.MINIMAL)
        assert reduced_config.enabled is False
        assert reduced_config.intensity_multiplier == 0.0

    def test_shake_reduced_intensity_at_reduced(self):
        """Screen shake intensity should be reduced at REDUCED level."""
        config = ScreenShakeConfig(intensity_multiplier=1.0)
        reduced_config = config.apply_reduction(MotionReductionLevel.REDUCED)
        assert reduced_config.intensity_multiplier < 1.0
        assert reduced_config.enabled is True

    def test_shake_unchanged_when_off(self):
        """Screen shake should be unchanged when motion reduction is OFF."""
        config = ScreenShakeConfig(intensity_multiplier=1.0, max_offset_x=10)
        unchanged_config = config.apply_reduction(MotionReductionLevel.OFF)
        assert unchanged_config.intensity_multiplier == 1.0
        assert unchanged_config.max_offset_x == 10


class TestShakeOffset:
    """Test shake offset calculations."""

    def test_shake_offset_reduced_at_reduced_level(self):
        """Shake offsets should be reduced at REDUCED level."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.REDUCED)
        offset_x, offset_y = system.get_shake_offset(10, 10)
        # Offsets should be reduced but not zero
        assert 0 < offset_x < 10
        assert 0 < offset_y < 10

    def test_shake_offset_zero_at_minimal(self):
        """Shake offsets should be zero at MINIMAL level."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)
        offset_x, offset_y = system.get_shake_offset(10, 10)
        assert offset_x == 0
        assert offset_y == 0

    def test_shake_offset_full_when_off(self):
        """Shake offsets should be unchanged when motion reduction is OFF."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)
        offset_x, offset_y = system.get_shake_offset(10, 10)
        # Should be clamped to max but not reduced
        assert offset_x <= 10
        assert offset_y <= 10


class TestParallaxConfig:
    """Test parallax scrolling configuration."""

    def test_parallax_disabled_at_minimal(self):
        """Parallax should be disabled at MINIMAL level."""
        config = ParallaxConfig()
        reduced_config = config.apply_reduction(MotionReductionLevel.MINIMAL)
        assert reduced_config.enabled is False
        assert reduced_config.layer_count == 1

    def test_parallax_fewer_layers_at_reduced(self):
        """Parallax should have fewer layers at REDUCED level."""
        config = ParallaxConfig(layer_count=5)
        reduced_config = config.apply_reduction(MotionReductionLevel.REDUCED)
        assert reduced_config.layer_count < 5


class TestParticleConfig:
    """Test particle effects configuration."""

    def test_particles_disabled_at_minimal(self):
        """Particles should be disabled at MINIMAL level."""
        config = ParticleConfig()
        reduced_config = config.apply_reduction(MotionReductionLevel.MINIMAL)
        assert reduced_config.enabled is False
        assert reduced_config.max_particles == 0

    def test_particle_count_reduced_at_reduced(self):
        """Particle count should be reduced at REDUCED level."""
        config = ParticleConfig(max_particles=100)
        reduced_config = config.apply_reduction(MotionReductionLevel.REDUCED)
        assert reduced_config.max_particles < 100
        assert reduced_config.max_particles > 0


class TestFlashConfig:
    """Test flash/strobe effect configuration."""

    def test_flash_disabled_at_minimal(self):
        """Flashes should be disabled at MINIMAL level."""
        config = FlashConfig()
        reduced_config = config.apply_reduction(MotionReductionLevel.MINIMAL)
        assert reduced_config.enabled is False
        assert reduced_config.intensity == FlashIntensity.NONE

    def test_flash_limited_to_wcag_at_off(self):
        """Flashes should be limited to WCAG threshold even at OFF."""
        config = FlashConfig(max_flashes_per_second=10.0)
        reduced_config = config.apply_reduction(MotionReductionLevel.OFF)
        # WCAG 2.3.1 limits to 3 flashes per second
        assert reduced_config.max_flashes_per_second <= 3.0

    def test_flash_allowed_checks_intensity(self):
        """Flash allowed check should respect intensity settings."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.REDUCED)
        # Subtle flashes should be allowed at reduced
        assert system.is_flash_allowed(FlashIntensity.SUBTLE) is True
        # But at minimal, nothing is allowed
        system.set_level(MotionReductionLevel.MINIMAL)
        assert system.is_flash_allowed(FlashIntensity.SUBTLE) is False


class TestAnimationBehavior:
    """Test animation behavior recommendations."""

    def test_full_animation_when_off(self):
        """Should recommend FULL animation when motion reduction is OFF."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)
        assert system.get_animation_behavior() == AnimationBehavior.FULL

    def test_reduced_animation_when_reduced(self):
        """Should recommend REDUCED animation when motion reduction is REDUCED."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.REDUCED)
        assert system.get_animation_behavior() == AnimationBehavior.REDUCED

    def test_minimal_animation_when_minimal(self):
        """Should recommend MINIMAL animation when motion reduction is MINIMAL."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)
        assert system.get_animation_behavior() == AnimationBehavior.MINIMAL


class TestCategoryOverrides:
    """Test category-specific overrides."""

    def test_override_enables_category(self):
        """Overrides should be able to enable categories."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)
        # Normally disabled at minimal
        assert system.is_category_enabled(MotionCategory.SCREEN_SHAKE) is False

        # Override to enable
        system.set_category_override(MotionCategory.SCREEN_SHAKE, True)
        assert system.is_category_enabled(MotionCategory.SCREEN_SHAKE) is True

    def test_override_disables_category(self):
        """Overrides should be able to disable categories."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)
        # Normally enabled at OFF
        assert system.is_category_enabled(MotionCategory.PARTICLES) is True

        # Override to disable
        system.set_category_override(MotionCategory.PARTICLES, False)
        assert system.is_category_enabled(MotionCategory.PARTICLES) is False

    def test_clear_overrides_restores_defaults(self):
        """Clearing overrides should restore level defaults."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)
        system.set_category_override(MotionCategory.SCREEN_SHAKE, True)
        assert system.is_category_enabled(MotionCategory.SCREEN_SHAKE) is True

        system.clear_category_overrides()
        assert system.is_category_enabled(MotionCategory.SCREEN_SHAKE) is False


class TestEventLogging:
    """Test diagnostic event logging."""

    def test_level_change_emits_event(self):
        """Level changes should emit diagnostic events."""
        events: List[MotionReductionEvent] = []
        system = MotionReductionSystem(event_logger=events.append)
        system.set_level(MotionReductionLevel.REDUCED)

        history = system.get_event_history()
        names = [e["name"] for e in history]
        assert "level_changed" in names

    def test_event_history_capped(self):
        """Event history should have a maximum size."""
        system = MotionReductionSystem(history_size=10)

        # Generate more than 10 events
        for _ in range(15):
            system.set_level(MotionReductionLevel.REDUCED)
            system.set_level(MotionReductionLevel.OFF)

        history = system.get_event_history()
        assert len(history) <= 10


class TestListeners:
    """Test listener notification."""

    def test_listener_notified_on_level_change(self):
        """Listeners should be notified when level changes."""
        notified_levels: List[MotionReductionLevel] = []
        system = MotionReductionSystem()
        system.add_listener(notified_levels.append)

        system.set_level(MotionReductionLevel.REDUCED)

        assert len(notified_levels) == 1
        assert notified_levels[0] == MotionReductionLevel.REDUCED

    def test_listener_can_be_removed(self):
        """Removed listeners should not be notified."""
        notified_levels: List[MotionReductionLevel] = []
        system = MotionReductionSystem()
        listener_id = system.add_listener(notified_levels.append)

        system.remove_listener(listener_id)
        system.set_level(MotionReductionLevel.MINIMAL)

        assert len(notified_levels) == 0


class TestModuleFunctions:
    """Test module-level convenience functions."""

    def test_get_default_system_singleton(self):
        """Default system should be a singleton."""
        system1 = get_default_system()
        system2 = get_default_system()
        assert system1 is system2

    def test_set_and_get_motion_level(self):
        """Module functions should set/get level correctly."""
        set_motion_level(MotionReductionLevel.REDUCED)
        assert get_motion_level() == MotionReductionLevel.REDUCED

        set_motion_level(MotionReductionLevel.OFF)
        assert get_motion_level() == MotionReductionLevel.OFF

    def test_is_motion_reduced_helper(self):
        """is_motion_reduced should return correct state."""
        set_motion_level(MotionReductionLevel.OFF)
        assert is_motion_reduced() is False

        set_motion_level(MotionReductionLevel.REDUCED)
        assert is_motion_reduced() is True

    def test_get_shake_offset_helper(self):
        """Module get_shake_offset should use default system."""
        set_motion_level(MotionReductionLevel.MINIMAL)
        x, y = get_shake_offset(10, 10)
        assert x == 0
        assert y == 0


class TestTransitionDuration:
    """Test UI transition duration calculations."""

    def test_transition_duration_reduced(self):
        """Transition duration should be reduced at REDUCED level."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.REDUCED)
        duration = system.get_transition_duration(300)
        assert duration < 300
        assert duration > 0

    def test_transition_duration_zero_at_minimal(self):
        """Transition duration should be zero at MINIMAL level."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.MINIMAL)
        duration = system.get_transition_duration(300)
        assert duration == 0

    def test_transition_duration_unchanged_when_off(self):
        """Transition duration should be unchanged when motion reduction is OFF."""
        system = MotionReductionSystem(initial_level=MotionReductionLevel.OFF)
        duration = system.get_transition_duration(300)
        assert duration == 300
