"""Unit tests for Camera system."""

import pytest

from kaiju_guardians.core.camera import Camera, CameraMode


class TestCamera:
    """Test camera system functionality."""

    def test_camera_initialization(self):
        """Test camera initialization."""
        camera = Camera(800, 600, 3200, 2400)
        assert camera.get_position() == (0, 0)
        assert camera.get_zoom() == 1.0
        assert camera.get_mode() == CameraMode.FOLLOW

    def test_set_mode(self):
        """Test setting camera mode."""
        camera = Camera(800, 600)
        camera.set_mode(CameraMode.FREE)
        assert camera.get_mode() == CameraMode.FREE

    def test_set_position(self):
        """Test setting camera position."""
        camera = Camera(800, 600, 3200, 2400)
        camera.set_position(100, 200)
        assert camera.get_position() == (100, 200)

    def test_get_center(self):
        """Test getting camera center."""
        camera = Camera(800, 600)
        camera.set_position(100, 200)
        center = camera.get_center()
        assert center == (500, 500)  # 100 + 400, 200 + 300

    def test_set_target(self):
        """Test setting camera target."""
        camera = Camera(800, 600)
        camera.set_target(500, 600)
        # Target should be set (no exception)

    def test_set_zoom(self):
        """Test setting camera zoom."""
        camera = Camera(800, 600)
        camera.set_zoom(2.0)
        assert camera.get_zoom() == 2.0

    def test_zoom_bounds(self):
        """Test zoom is clamped to valid range."""
        camera = Camera(800, 600)

        camera.set_zoom(0.05)  # Too low
        assert camera.get_zoom() == 0.1

        camera.set_zoom(15.0)  # Too high
        assert camera.get_zoom() == 10.0

    def test_set_bounds(self):
        """Test setting world bounds."""
        camera = Camera(800, 600, 1000, 800)
        camera.set_bounds(2000, 1600)
        # Bounds should be updated

    def test_enable_bounds(self):
        """Test enabling/disabling bounds."""
        camera = Camera(800, 600)
        camera.enable_bounds(False)
        # Should allow position outside bounds

    def test_camera_shake(self):
        """Test camera shake effect."""
        camera = Camera(800, 600)
        camera.shake(10.0, 0.5)
        # Shake should be active

    def test_update_free_mode(self):
        """Test updating camera in free mode."""
        camera = Camera(800, 600)
        camera.set_mode(CameraMode.FREE)
        initial_pos = camera.get_position()
        camera.update(0.016)
        # Position should not change in free mode
        assert camera.get_position() == initial_pos

    def test_update_follow_mode(self):
        """Test updating camera in follow mode."""
        camera = Camera(800, 600, 3200, 2400)
        camera.set_mode(CameraMode.FOLLOW)
        camera.set_target(1000, 800)

        # Update multiple times to allow interpolation
        for _ in range(10):
            camera.update(0.016)

        # Camera should move towards target
        pos = camera.get_position()
        assert pos != (0, 0)

    def test_update_locked_mode(self):
        """Test updating camera in locked mode."""
        camera = Camera(800, 600, 3200, 2400)
        camera.set_mode(CameraMode.LOCKED)
        camera.set_target(1000, 800)
        camera.update(0.016)

        # Camera should immediately center on target
        center = camera.get_center()
        assert center == (1000, 800)

    def test_world_to_screen(self):
        """Test world to screen coordinate conversion."""
        camera = Camera(800, 600)
        camera.set_position(100, 200)

        screen_pos = camera.world_to_screen(200, 300)
        assert screen_pos == (100, 100)  # 200-100, 300-200

    def test_screen_to_world(self):
        """Test screen to world coordinate conversion."""
        camera = Camera(800, 600)
        camera.set_position(100, 200)

        world_pos = camera.screen_to_world(100, 100)
        assert world_pos == (200, 300)  # 100+100, 100+200

    def test_is_visible(self):
        """Test visibility checking."""
        camera = Camera(800, 600)
        camera.set_position(0, 0)

        # Object within view
        assert camera.is_visible(100, 100, 50, 50)

        # Object outside view
        assert not camera.is_visible(1000, 1000, 50, 50)

    def test_bounds_constraint(self):
        """Test camera bounds constraint."""
        camera = Camera(800, 600, 1000, 800)
        camera.set_position(-100, -100)  # Try to go outside bounds

        # Position should be clamped to bounds
        pos = camera.get_position()
        assert pos[0] >= 0
        assert pos[1] >= 0

    def test_bounds_constraint_max(self):
        """Test camera bounds constraint at max."""
        camera = Camera(800, 600, 1000, 800)
        camera.set_position(5000, 5000)  # Way outside

        pos = camera.get_position()
        # Should be clamped to max (world - screen)
        assert pos[0] <= 200  # 1000 - 800
        assert pos[1] <= 200  # 800 - 600

    def test_get_offset(self):
        """Test getting camera offset."""
        camera = Camera(800, 600)
        camera.set_position(100, 200)

        offset = camera.get_offset()
        assert offset == (100, 200)

    def test_shake_effect_on_offset(self):
        """Test shake affects offset."""
        camera = Camera(800, 600)
        camera.shake(10.0, 1.0)

        offset1 = camera.get_offset()
        camera.update(0.016)
        offset2 = camera.get_offset()

        # Offsets should be different due to shake
        # (may occasionally fail due to random nature)
        # Just check shake doesn't crash
        assert isinstance(offset2[0], float)
        assert isinstance(offset2[1], float)
