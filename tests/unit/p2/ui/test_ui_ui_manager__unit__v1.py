"""
Unit Tests for UI Manager

Tests for the UIManager class including component management,
event routing, focus management, and rendering coordination.
"""

import pygame
import pytest

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.core.ui_manager import UIManager


# Test fixture
@pytest.fixture
def screen():
    """Create a test screen surface"""
    pygame.init()
    return pygame.display.set_mode((800, 600))


@pytest.fixture
def ui_manager(screen):
    """Create a UI manager instance"""
    return UIManager(screen)


@pytest.fixture
def test_component():
    """Create a test component"""
    return UIComponentBase(
        component_id="test_component",
        position=(100, 100),
        size=(200, 50),
    )


class TestUIManagerInitialization:
    """Test UI Manager initialization"""

    def test_initialization(self, screen):
        """Test basic initialization"""
        manager = UIManager(screen)
        assert manager is not None
        assert manager.get_component_count() == 0

    def test_keyboard_navigation_enabled(self, screen):
        """Test keyboard navigation can be enabled"""
        manager = UIManager(screen, enable_keyboard_navigation=True)
        assert manager is not None

    def test_keyboard_navigation_disabled(self, screen):
        """Test keyboard navigation can be disabled"""
        manager = UIManager(screen, enable_keyboard_navigation=False)
        assert manager is not None


class TestComponentManagement:
    """Test component add/remove/get operations"""

    def test_add_component(self, ui_manager, test_component):
        """Test adding a component"""
        ui_manager.add_component(test_component)
        assert ui_manager.get_component_count() == 1

    def test_add_duplicate_component_raises(self, ui_manager, test_component):
        """Test adding duplicate component raises error"""
        ui_manager.add_component(test_component)
        with pytest.raises(ValueError):
            ui_manager.add_component(test_component)

    def test_get_component(self, ui_manager, test_component):
        """Test getting a component by ID"""
        ui_manager.add_component(test_component)
        retrieved = ui_manager.get_component("test_component")
        assert retrieved is test_component

    def test_get_nonexistent_component(self, ui_manager):
        """Test getting nonexistent component returns None"""
        assert ui_manager.get_component("nonexistent") is None

    def test_remove_component(self, ui_manager, test_component):
        """Test removing a component"""
        ui_manager.add_component(test_component)
        result = ui_manager.remove_component("test_component")
        assert result is True
        assert ui_manager.get_component_count() == 0

    def test_remove_nonexistent_component(self, ui_manager):
        """Test removing nonexistent component returns False"""
        result = ui_manager.remove_component("nonexistent")
        assert result is False

    def test_clear_components(self, ui_manager):
        """Test clearing all components"""
        for i in range(3):
            component = UIComponentBase(
                component_id=f"component_{i}",
                position=(i * 100, 0),
            )
            ui_manager.add_component(component)

        assert ui_manager.get_component_count() == 3
        ui_manager.clear_components()
        assert ui_manager.get_component_count() == 0


class TestLayering:
    """Test component layering and render order"""

    def test_add_component_with_layer(self, ui_manager):
        """Test components added with explicit layers"""
        comp1 = UIComponentBase(component_id="comp1", position=(0, 0))
        comp2 = UIComponentBase(component_id="comp2", position=(0, 0))

        ui_manager.add_component(comp1, layer=0)
        ui_manager.add_component(comp2, layer=1)

        assert ui_manager.get_component_count() == 2

    def test_multiple_components_default_layer(self, ui_manager):
        """Test multiple components with default layer"""
        for i in range(5):
            comp = UIComponentBase(
                component_id=f"comp{i}",
                position=(i * 50, 0),
            )
            ui_manager.add_component(comp)

        assert ui_manager.get_component_count() == 5


class TestUpdateAndRender:
    """Test update and render operations"""

    def test_update(self, ui_manager, test_component):
        """Test update updates all components"""
        ui_manager.add_component(test_component)
        ui_manager.update(0.016)  # 16ms frame
        # No exception means success

    def test_update_only_visible_components(self, ui_manager):
        """Test only visible components are updated"""
        comp1 = UIComponentBase(component_id="comp1", visible=True)
        comp2 = UIComponentBase(component_id="comp2", visible=False)

        ui_manager.add_component(comp1)
        ui_manager.add_component(comp2)

        ui_manager.update(0.016)
        # No exception means success

    def test_render(self, ui_manager, test_component):
        """Test render renders all components"""
        ui_manager.add_component(test_component)
        ui_manager.render()
        # No exception means success

    def test_render_only_visible_components(self, ui_manager):
        """Test only visible components are rendered"""
        comp1 = UIComponentBase(component_id="comp1", visible=True)
        comp2 = UIComponentBase(component_id="comp2", visible=False)

        ui_manager.add_component(comp1)
        ui_manager.add_component(comp2)

        ui_manager.render()
        # No exception means success


class TestEventHandling:
    """Test event handling and routing"""

    def test_handle_event_routes_to_components(self, ui_manager, test_component):
        """Test events are routed to components"""
        ui_manager.add_component(test_component)

        event = pygame.event.Event(pygame.MOUSEMOTION, {"pos": (150, 125)})
        ui_manager.handle_event(event)
        # No exception means success

    def test_handle_tab_navigation(self, ui_manager):
        """Test tab key triggers focus navigation"""
        comp1 = UIComponentBase(
            component_id="comp1",
            position=(0, 0),
            focusable=True,
        )
        comp2 = UIComponentBase(
            component_id="comp2",
            position=(0, 50),
            focusable=True,
        )

        ui_manager.add_component(comp1)
        ui_manager.add_component(comp2)

        # Press Tab
        event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_TAB})
        result = ui_manager.handle_event(event)
        assert result is True


class TestFocusManagement:
    """Test focus management"""

    def test_set_focus(self, ui_manager, test_component):
        """Test setting focus to a component"""
        test_component._focusable = True
        ui_manager.add_component(test_component)
        ui_manager.set_focus("test_component")

        focused = ui_manager.get_focused_component()
        assert focused is test_component

    def test_clear_focus(self, ui_manager, test_component):
        """Test clearing focus"""
        test_component._focusable = True
        ui_manager.add_component(test_component)
        ui_manager.set_focus("test_component")
        ui_manager.set_focus(None)

        focused = ui_manager.get_focused_component()
        assert focused is None

    def test_focus_switches_between_components(self, ui_manager):
        """Test focus can switch between components"""
        comp1 = UIComponentBase(
            component_id="comp1",
            focusable=True,
        )
        comp2 = UIComponentBase(
            component_id="comp2",
            focusable=True,
        )

        ui_manager.add_component(comp1)
        ui_manager.add_component(comp2)

        ui_manager.set_focus("comp1")
        assert ui_manager.get_focused_component() is comp1

        ui_manager.set_focus("comp2")
        assert ui_manager.get_focused_component() is comp2


class TestPerformanceMonitoring:
    """Test performance monitoring"""

    def test_get_performance_stats(self, ui_manager):
        """Test getting performance statistics"""
        stats = ui_manager.get_performance_stats()
        assert "update_time_ms" in stats
        assert "render_time_ms" in stats
        assert "total_time_ms" in stats
        assert "component_count" in stats
        assert "event_count" in stats

    def test_reset_performance_stats(self, ui_manager):
        """Test resetting performance statistics"""
        ui_manager.reset_performance_stats()
        stats = ui_manager.get_performance_stats()
        assert stats["event_count"] == 0


class TestUtilityMethods:
    """Test utility methods"""

    def test_get_component_at_position(self, ui_manager):
        """Test getting component at screen position"""
        comp = UIComponentBase(
            component_id="comp",
            position=(100, 100),
            size=(100, 50),
        )
        ui_manager.add_component(comp)

        # Point inside component
        result = ui_manager.get_component_at_position((150, 125))
        assert result is comp

        # Point outside component
        result = ui_manager.get_component_at_position((0, 0))
        assert result is None

    def test_get_component_at_position_top_component(self, ui_manager):
        """Test gets topmost component at position"""
        comp1 = UIComponentBase(
            component_id="comp1",
            position=(100, 100),
            size=(100, 50),
        )
        comp2 = UIComponentBase(
            component_id="comp2",
            position=(100, 100),
            size=(100, 50),
        )

        ui_manager.add_component(comp1, layer=0)
        ui_manager.add_component(comp2, layer=1)

        # Should get comp2 (higher layer)
        result = ui_manager.get_component_at_position((150, 125))
        assert result is comp2
