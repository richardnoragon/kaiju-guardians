"""Unit tests for zone elements."""

import pygame
import pytest

from kaiju_guardians.gameplay.zones.elements import (
    Collectible,
    InteractiveObject,
    NavigationNode,
    SpawnPoint,
    ZoneTrigger,
)


@pytest.fixture
def pygame_init():
    """Initialize pygame for tests."""
    pygame.init()
    yield
    pygame.quit()


class TestSpawnPoint:
    """Test spawn point element."""

    def test_spawn_creation(self):
        """Test creating a spawn point."""
        spawn = SpawnPoint(
            element_id="spawn1",
            position=(100, 200),
            spawn_type="player",
            facing_direction=90,
        )

        assert spawn.get_element_id() == "spawn1"
        assert spawn.get_position() == (100, 200)
        assert spawn.get_spawn_type() == "player"
        assert spawn.get_facing_direction() == 90

    def test_spawn_active_state(self):
        """Test spawn point active state."""
        spawn = SpawnPoint("spawn1", (100, 200))
        assert spawn.is_active()

        spawn.set_active(False)
        assert not spawn.is_active()

    def test_spawn_position_change(self):
        """Test changing spawn position."""
        spawn = SpawnPoint("spawn1", (100, 200))
        spawn.set_position(300, 400)
        assert spawn.get_position() == (300, 400)

    def test_spawn_serialization(self):
        """Test spawn point serialization."""
        spawn = SpawnPoint("spawn1", (100, 200), facing_direction=180)
        data = spawn.to_dict()

        assert data["element_id"] == "spawn1"
        assert data["position"] == [100, 200]
        assert data["facing_direction"] == 180


class TestCollectible:
    """Test collectible element."""

    def test_collectible_creation(self):
        """Test creating a collectible."""
        collectible = Collectible(
            element_id="coin1",
            position=(100, 200),
            collectible_type="coin",
            value=10,
        )

        assert collectible.get_element_id() == "coin1"
        assert collectible.get_collectible_type() == "coin"
        assert collectible.get_value() == 10

    def test_collectible_collect(self):
        """Test collecting an item."""
        collected = False

        def on_collect():
            nonlocal collected
            collected = True

        collectible = Collectible("coin1", (100, 200), "coin", on_collect=on_collect)

        success = collectible.collect()
        assert success
        assert collectible.is_collected()
        assert collected
        assert not collectible.is_active()

    def test_collectible_cannot_collect_twice(self):
        """Test cannot collect same item twice."""
        collectible = Collectible("coin1", (100, 200), "coin")
        collectible.collect()

        success = collectible.collect()
        assert not success

    def test_collectible_respawn(self):
        """Test collectible respawn."""
        collectible = Collectible("health1", (100, 200), "health", respawn_time=1.0)
        collectible.collect()

        # Simulate time passing
        collectible.update(1.5)

        assert not collectible.is_collected()
        assert collectible.is_active()


class TestInteractiveObject:
    """Test interactive object element."""

    def test_interactive_creation(self):
        """Test creating interactive object."""
        obj = InteractiveObject(
            element_id="puzzle1",
            position=(100, 200),
            interaction_type="puzzle",
        )

        assert obj.get_element_id() == "puzzle1"
        assert obj.get_interaction_type() == "puzzle"

    def test_interactive_interaction(self):
        """Test triggering interaction."""
        interacted = False

        def on_interact():
            nonlocal interacted
            interacted = True

        obj = InteractiveObject("npc1", (100, 200), "npc", on_interact=on_interact)

        success = obj.interact()
        assert success
        assert interacted

    def test_interactive_end_interaction(self):
        """Test ending interaction."""
        obj = InteractiveObject("door1", (100, 200), "door")
        obj.interact()
        obj.end_interaction()

        # Should be able to interact again
        success = obj.interact()
        assert success


class TestNavigationNode:
    """Test navigation node element."""

    def test_navigation_creation(self):
        """Test creating navigation node."""
        node = NavigationNode(
            element_id="nav1",
            position=(100, 200),
            connections=["nav2", "nav3"],
        )

        assert node.get_element_id() == "nav1"
        assert len(node.get_connections()) == 2

    def test_navigation_add_connection(self):
        """Test adding connections."""
        node = NavigationNode("nav1", (100, 200))
        node.add_connection("nav2")

        connections = node.get_connections()
        assert "nav2" in connections

    def test_navigation_remove_connection(self):
        """Test removing connections."""
        node = NavigationNode("nav1", (100, 200), connections=["nav2"])
        node.remove_connection("nav2")

        connections = node.get_connections()
        assert "nav2" not in connections


class TestZoneTrigger:
    """Test zone trigger element."""

    def test_trigger_creation(self):
        """Test creating zone trigger."""
        trigger = ZoneTrigger(
            element_id="trigger1",
            position=(100, 200),
            width=200,
            height=200,
            trigger_type="event",
        )

        assert trigger.get_element_id() == "trigger1"
        assert trigger.get_trigger_type() == "event"

    def test_trigger_activation(self):
        """Test trigger activation."""
        triggered = False

        def on_enter():
            nonlocal triggered
            triggered = True

        trigger = ZoneTrigger("trigger1", (100, 200), 200, 200, on_enter=on_enter)

        # Entity enters trigger area
        overlap = trigger.check_entity_overlap(150, 250, 32, 32)
        assert overlap
        assert triggered
        assert trigger.is_triggered()

    def test_trigger_one_time(self):
        """Test one-time trigger."""
        trigger_count = 0

        def on_enter():
            nonlocal trigger_count
            trigger_count += 1

        trigger = ZoneTrigger(
            "trigger1", (100, 200), 200, 200, on_enter=on_enter, one_time=True
        )

        # First activation
        trigger.check_entity_overlap(150, 250, 32, 32)
        assert trigger_count == 1

        # Second check should not trigger again
        trigger.check_entity_overlap(150, 250, 32, 32)
        assert trigger_count == 1  # Still 1

    def test_trigger_exit(self):
        """Test trigger exit event."""
        exited = False

        def on_exit():
            nonlocal exited
            exited = True

        trigger = ZoneTrigger("trigger1", (100, 200), 200, 200, on_exit=on_exit)

        # Enter then exit
        trigger.check_entity_overlap(150, 250, 32, 32)
        trigger.check_entity_overlap(500, 500, 32, 32)

        assert exited

    def test_trigger_reset(self):
        """Test resetting trigger."""
        trigger = ZoneTrigger("trigger1", (100, 200), 200, 200)
        trigger.check_entity_overlap(150, 250, 32, 32)

        trigger.reset()
        assert not trigger.is_triggered()
        assert trigger.is_active()
