"""Performance tests for zone system."""

import asyncio
import time

import pygame
import pytest

from kaiju_guardians.core.camera import Camera
from kaiju_guardians.gameplay.zones import TempleOfTitans, ZoneManager
from kaiju_guardians.gameplay.zones.elements import (
    Collectible,
    InteractiveObject,
    SpawnPoint,
)


@pytest.fixture
def pygame_screen():
    """Create pygame screen for tests."""
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    yield screen
    pygame.quit()


class TestZonePerformance:
    """Performance benchmarks for zone system."""

    @pytest.mark.asyncio
    async def test_zone_load_time(self, pygame_screen):
        """Test zone loading performance (target: < 2s)."""
        temple = TempleOfTitans()

        start_time = time.time()
        success = await temple.load()
        load_time = time.time() - start_time

        assert success
        assert load_time < 2.0, f"Load time {load_time:.3f}s exceeds 2s target"
        print(f"\n  Zone load time: {load_time:.3f}s")

    def test_zone_update_performance(self, pygame_screen):
        """Test zone update performance with many elements."""
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        # Measure update time over 100 frames
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.update(0.016)  # 60 FPS delta
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Should be well under frame budget
        assert avg_time < 0.002, f"Avg update {avg_time*1000:.2f}ms too slow"
        assert max_time < 0.005, f"Max update {max_time*1000:.2f}ms too slow"

        print(f"\n  Avg update: {avg_time*1000:.2f}ms")
        print(f"  Max update: {max_time*1000:.2f}ms")

    def test_zone_render_performance(self, pygame_screen):
        """Test zone rendering performance."""
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera_offset = (0, 0)

        # Measure render time over 100 frames
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.render(pygame_screen, camera_offset)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Target: < 5ms for rendering
        assert avg_time < 0.005, f"Avg render {avg_time*1000:.2f}ms too slow"
        assert max_time < 0.010, f"Max render {max_time*1000:.2f}ms too slow"

        print(f"\n  Avg render: {avg_time*1000:.2f}ms")
        print(f"  Max render: {max_time*1000:.2f}ms")

    def test_element_creation_performance(self):
        """Test performance of creating many elements."""
        start_time = time.time()

        elements = []
        for i in range(1000):
            spawn = SpawnPoint(f"spawn_{i}", (i * 10, i * 10))
            elements.append(spawn)

        creation_time = time.time() - start_time

        assert creation_time < 0.1, f"Creating 1000 elements took {creation_time:.3f}s"
        print(f"\n  1000 elements created in {creation_time:.3f}s")

    def test_collision_detection_performance(self, pygame_screen):
        """Test collision detection performance."""
        temple = TempleOfTitans()
        asyncio.run(temple.load())

        # Add many collectibles for collision testing
        for i in range(100):
            collectible = Collectible(
                f"test_col_{i}",
                (i * 30, i * 20),
                "coin",
            )
            temple.add_element(collectible)

        # Measure collision checks
        start_time = time.perf_counter()

        for _ in range(1000):
            # Check collision at various points
            temple.check_collision(500, 500, 32, 32)

        elapsed = time.perf_counter() - start_time
        per_check = elapsed / 1000

        assert per_check < 0.001, f"Collision check {per_check*1000:.2f}ms too slow"
        print(f"\n  Collision check: {per_check*1000:.3f}ms")

    @pytest.mark.asyncio
    async def test_zone_transition_performance(self, pygame_screen):
        """Test zone transition performance."""
        from kaiju_guardians.gameplay.zones.interfaces import ZoneTransitionType

        manager = ZoneManager(pygame_screen)
        temple = TempleOfTitans()
        manager.register_zone(temple)

        start_time = time.time()

        success = await manager.transition_to_zone(
            "temple_of_titans", transition_type=ZoneTransitionType.INSTANT
        )

        transition_time = time.time() - start_time

        assert success
        assert transition_time < 1.5, f"Transition took {transition_time:.2f}s"
        print(f"\n  Transition time: {transition_time:.3f}s")

    def test_camera_update_performance(self):
        """Test camera update performance."""
        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        frame_times = []
        for _ in range(1000):
            start = time.perf_counter()
            camera.update(0.016)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)

        assert avg_time < 0.0001, f"Camera update {avg_time*1000:.2f}ms too slow"
        print(f"\n  Camera update: {avg_time*1000:.3f}ms")

    def test_camera_coordinate_conversion(self):
        """Test camera coordinate conversion performance."""
        camera = Camera(800, 600)

        start_time = time.perf_counter()

        for i in range(10000):
            camera.world_to_screen(i, i)
            camera.screen_to_world(i, i)

        elapsed = time.perf_counter() - start_time
        per_conversion = elapsed / 20000

        assert per_conversion < 0.00001, "Coordinate conversion too slow"
        print(f"\n  Coordinate conversion: {per_conversion*1000000:.3f}μs")

    @pytest.mark.asyncio
    async def test_memory_usage(self, pygame_screen):
        """Test memory footprint of zones."""
        import sys

        temple = TempleOfTitans()

        # Measure before load
        before_size = sys.getsizeof(temple)

        await temple.load()
        temple.activate()

        # Measure after load
        after_size = sys.getsizeof(temple)

        size_increase = after_size - before_size

        print(f"\n  Zone size increase: {size_increase / 1024:.2f} KB")

        # Note: This is a rough estimate, actual memory usage
        # includes pygame surfaces and element data

    def test_full_frame_performance(self, pygame_screen):
        """Test full frame update + render performance."""
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        frame_times = []
        for _ in range(60):  # 1 second at 60 FPS
            start = time.perf_counter()

            # Full frame simulation
            camera.update(0.016)
            temple.update(0.016)
            offset = camera.get_offset()
            temple.render(pygame_screen, offset)

            frame_times.append(time.perf_counter() - start)

        avg_frame_time = sum(frame_times) / len(frame_times)
        fps = 1.0 / avg_frame_time

        # Should maintain 60 FPS (16.67ms per frame)
        assert avg_frame_time < 0.016, f"Frame time {avg_frame_time*1000:.2f}ms"
        print(f"\n  Avg frame time: {avg_frame_time*1000:.2f}ms")
        print(f"  Estimated FPS: {fps:.1f}")


class TestPerformanceTargets:
    """Verify all performance targets are met."""

    def test_all_targets_summary(self, pygame_screen):
        """Summary of all performance targets."""
        print("\n" + "=" * 60)
        print("ZONE SYSTEM PERFORMANCE SUMMARY")
        print("=" * 60)

        temple = TempleOfTitans()

        # Zone load time
        start = time.time()
        asyncio.run(temple.load())
        load_time = time.time() - start
        print(f"Zone Load Time:     {load_time:.3f}s (target: < 2.0s)")

        # Activate for other tests
        temple.activate()

        # Update performance
        start = time.perf_counter()
        for _ in range(60):
            temple.update(0.016)
        update_time = (time.perf_counter() - start) / 60
        print(f"Update Time:        {update_time*1000:.2f}ms (target: < 2.0ms)")

        # Render performance
        start = time.perf_counter()
        for _ in range(60):
            temple.render(pygame_screen, (0, 0))
        render_time = (time.perf_counter() - start) / 60
        print(f"Render Time:        {render_time*1000:.2f}ms (target: < 5.0ms)")

        # Total frame time
        total_time = update_time + render_time
        fps = 1.0 / total_time
        print(f"Total Frame Time:   {total_time*1000:.2f}ms")
        print(f"Estimated FPS:      {fps:.1f} (target: 60)")

        print("=" * 60)

        # Assert all targets met
        assert load_time < 2.0
        assert update_time < 0.002
        assert render_time < 0.005
        assert fps >= 60
