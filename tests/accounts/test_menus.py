"""Tests for the Role-Based Menus module.

This module contains comprehensive tests for the menu system including:
- MenuItem data class
- MenuConfig configuration
- MenuEvent tracking
- BaseRoleMenu abstract class
- PlayerMenu implementation
- AdminMenu implementation
- DeveloperMenu implementation
- MenuManager central management
- Factory functions
- Exception handling
- Permission-based visibility
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from kaiju_guardians.accounts.models import Permission, Role
from kaiju_guardians.accounts.ui.menus import (
    AdminMenu,
    BaseRoleMenu,
    DeveloperMenu,
    MenuConfig,
    MenuError,
    MenuEvent,
    MenuItem,
    MenuItemNotFoundError,
    MenuItemType,
    MenuManager,
    MenuNotRegisteredError,
    MenuPermissionError,
    MenuSection,
    MenuSelectionResult,
    MenuState,
    MenuStateError,
    PlayerMenu,
    create_admin_menu,
    create_developer_menu,
    create_menu_manager,
    create_player_menu,
    get_menu_for_role,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_resolution():
    """Sample screen resolution."""
    return (1920, 1080)


@pytest.fixture
def mock_manager():
    """Mock pygame_gui UIManager."""
    manager = MagicMock()
    manager.update = MagicMock()
    manager.draw_ui = MagicMock()
    manager.process_events = MagicMock()
    return manager


@pytest.fixture
def sample_config():
    """Sample menu configuration."""
    return MenuConfig(
        show_icons=True,
        show_shortcuts=True,
        show_tooltips=True,
        animate_transitions=False,
        group_by_section=True,
        show_section_headers=True,
        max_visible_items=10,
        hide_disabled_items=False,
        button_height=50,
        button_spacing=8,
    )


@pytest.fixture
def player_permissions():
    """Permissions for a standard player."""
    return {
        Permission.PLAY_GAME,
        Permission.VIEW_ACHIEVEMENTS,
        Permission.VIEW_PROGRESS,
        Permission.CHANGE_SETTINGS,
    }


@pytest.fixture
def admin_permissions():
    """Permissions for an admin user."""
    return {
        Permission.PLAY_GAME,
        Permission.VIEW_ACHIEVEMENTS,
        Permission.VIEW_PROGRESS,
        Permission.CHANGE_SETTINGS,
        Permission.VIEW_ALL_USERS,
        Permission.MANAGE_ROLES,
        Permission.TOGGLE_FEATURES,
        Permission.VIEW_AUDIT_LOG,
        Permission.SIMULATE_ROLES,
    }


@pytest.fixture
def developer_permissions():
    """Permissions for a developer user."""
    return {
        Permission.PLAY_GAME,
        Permission.VIEW_ACHIEVEMENTS,
        Permission.VIEW_PROGRESS,
        Permission.CHANGE_SETTINGS,
        Permission.VIEW_ALL_USERS,
        Permission.MANAGE_ROLES,
        Permission.TOGGLE_FEATURES,
        Permission.VIEW_AUDIT_LOG,
        Permission.SIMULATE_ROLES,
        Permission.ACCESS_DEBUG_MENU,
        Permission.ACCESS_CONSOLE,
        Permission.OVERRIDE_RESTRICTIONS,
        Permission.EDIT_DATABASE,
        Permission.GOD_MODE,
        Permission.SKIP_LEVELS,
        Permission.UNLOCK_ALL,
        Permission.VIEW_DEBUG_OVERLAYS,
    }


@pytest.fixture
def mock_permission_service():
    """Mock permission service."""
    service = MagicMock()
    service.get_user_permissions = AsyncMock(return_value=set())
    service.get_user_roles = AsyncMock(return_value=[])
    return service


# =============================================================================
# MenuItem Tests
# =============================================================================


class TestMenuItem:
    """Tests for MenuItem data class."""

    def test_create_basic_item(self):
        """Test creating a basic menu item."""
        item = MenuItem(
            id="test_item",
            label="Test Item",
        )
        assert item.id == "test_item"
        assert item.label == "Test Item"
        assert item.item_type == MenuItemType.BUTTON
        assert item.section == MenuSection.MAIN
        assert item.enabled is True
        assert item.visible is True

    def test_create_item_with_all_fields(self):
        """Test creating a menu item with all fields."""
        item = MenuItem(
            id="full_item",
            label="Full Item",
            item_type=MenuItemType.SUBMENU,
            section=MenuSection.ADMIN,
            icon="🔧",
            tooltip="A full item",
            action="do_something",
            required_permissions=[Permission.ACCESS_CONSOLE],
            shortcut="F1",
            enabled=False,
            visible=True,
            priority=50,
            submenu_id="submenu_1",
            metadata={"key": "value"},
        )
        assert item.id == "full_item"
        assert item.item_type == MenuItemType.SUBMENU
        assert item.section == MenuSection.ADMIN
        assert item.icon == "🔧"
        assert item.tooltip == "A full item"
        assert item.action == "do_something"
        assert Permission.ACCESS_CONSOLE in item.required_permissions
        assert item.shortcut == "F1"
        assert item.enabled is False
        assert item.priority == 50
        assert item.submenu_id == "submenu_1"
        assert item.metadata["key"] == "value"

    def test_get_display_text_with_icon(self):
        """Test display text includes icon."""
        item = MenuItem(id="item", label="Item", icon="⚙️")
        assert item.get_display_text() == "⚙️ Item"

    def test_get_display_text_without_icon(self):
        """Test display text without icon."""
        item = MenuItem(id="item", label="Item")
        assert item.get_display_text() == "Item"

    def test_to_dict(self):
        """Test converting item to dictionary."""
        item = MenuItem(
            id="test",
            label="Test",
            icon="🎮",
            action="test_action",
        )
        d = item.to_dict()
        assert d["id"] == "test"
        assert d["label"] == "Test"
        assert d["icon"] == "🎮"
        assert d["action"] == "test_action"
        assert d["item_type"] == "BUTTON"
        assert d["section"] == "MAIN"


class TestMenuItemType:
    """Tests for MenuItemType enum."""

    def test_all_types_exist(self):
        """Test all expected menu item types exist."""
        assert MenuItemType.BUTTON
        assert MenuItemType.SEPARATOR
        assert MenuItemType.LABEL
        assert MenuItemType.SUBMENU


class TestMenuSection:
    """Tests for MenuSection enum."""

    def test_all_sections_exist(self):
        """Test all expected menu sections exist."""
        assert MenuSection.MAIN
        assert MenuSection.ACCOUNT
        assert MenuSection.SETTINGS
        assert MenuSection.ADMIN
        assert MenuSection.DEVELOPER
        assert MenuSection.SYSTEM


# =============================================================================
# MenuConfig Tests
# =============================================================================


class TestMenuConfig:
    """Tests for MenuConfig data class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = MenuConfig()
        assert config.show_icons is True
        assert config.show_shortcuts is True
        assert config.show_tooltips is True
        assert config.animate_transitions is True
        assert config.group_by_section is True
        assert config.show_section_headers is True
        assert config.max_visible_items == 10
        assert config.hide_disabled_items is False
        assert config.button_height == 50
        assert config.button_spacing == 8

    def test_custom_config(self):
        """Test custom configuration values."""
        config = MenuConfig(
            show_icons=False,
            show_shortcuts=False,
            hide_disabled_items=True,
            max_visible_items=5,
        )
        assert config.show_icons is False
        assert config.show_shortcuts is False
        assert config.hide_disabled_items is True
        assert config.max_visible_items == 5


# =============================================================================
# MenuEvent Tests
# =============================================================================


class TestMenuEvent:
    """Tests for MenuEvent data class."""

    def test_create_event(self):
        """Test creating a menu event."""
        event = MenuEvent(
            name="item_selected",
            timestamp=12345.0,
            menu_type="player",
            item_id="test_item",
            details={"action": "test"},
        )
        assert event.name == "item_selected"
        assert event.timestamp == 12345.0
        assert event.menu_type == "player"
        assert event.item_id == "test_item"
        assert event.details["action"] == "test"

    def test_event_to_dict(self):
        """Test converting event to dictionary."""
        event = MenuEvent(
            name="test_event",
            timestamp=1000.0,
            menu_type="admin",
            item_id="item_1",
            details={"extra": "data"},
        )
        d = event.to_dict()
        assert d["name"] == "test_event"
        assert d["timestamp"] == 1000.0
        assert d["menu_type"] == "admin"
        assert d["item_id"] == "item_1"
        assert d["extra"] == "data"

    def test_event_is_frozen(self):
        """Test that event is immutable."""
        event = MenuEvent(
            name="test",
            timestamp=1.0,
            menu_type="test",
            item_id=None,
            details={},
        )
        with pytest.raises(AttributeError):
            event.name = "changed"


# =============================================================================
# MenuSelectionResult Tests
# =============================================================================


class TestMenuSelectionResult:
    """Tests for MenuSelectionResult data class."""

    def test_create_result(self):
        """Test creating a selection result."""
        item = MenuItem(id="test", label="Test", action="do_test")
        result = MenuSelectionResult(
            item=item,
            action=item.action,
            user_id="user_1",
            menu_type="player",
        )
        assert result.item == item
        assert result.action == "do_test"
        assert result.user_id == "user_1"
        assert result.menu_type == "player"
        assert result.timestamp > 0


# =============================================================================
# Exception Tests
# =============================================================================


class TestMenuExceptions:
    """Tests for menu exceptions."""

    def test_menu_error(self):
        """Test base MenuError."""
        error = MenuError("Test error")
        assert str(error) == "Test error"

    def test_menu_item_not_found_error(self):
        """Test MenuItemNotFoundError."""
        error = MenuItemNotFoundError("missing_item")
        assert error.item_id == "missing_item"
        assert "missing_item" in str(error)

    def test_menu_permission_error(self):
        """Test MenuPermissionError."""
        error = MenuPermissionError("protected_item", ["perm_1", "perm_2"])
        assert error.item_id == "protected_item"
        assert error.missing_permissions == ["perm_1", "perm_2"]
        assert "protected_item" in str(error)

    def test_menu_state_error(self):
        """Test MenuStateError."""
        error = MenuStateError("Invalid state")
        assert str(error) == "Invalid state"

    def test_menu_not_registered_error(self):
        """Test MenuNotRegisteredError."""
        error = MenuNotRegisteredError("unknown_menu")
        assert error.menu_type == "unknown_menu"
        assert "unknown_menu" in str(error)


# =============================================================================
# PlayerMenu Tests
# =============================================================================


class TestPlayerMenu:
    """Tests for PlayerMenu class."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_player_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test creating a player menu."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.menu_type == "player"
        assert len(menu.items) > 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_player_menu_title(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test player menu title."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu._get_title() == "MAIN MENU"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_player_menu_has_expected_items(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test player menu has expected items."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        item_ids = [item.id for item in menu.items]
        assert "continue_game" in item_ids
        assert "new_game" in item_ids
        assert "load_game" in item_ids
        assert "achievements" in item_ids
        assert "settings" in item_ids
        assert "quit_game" in item_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_player_menu_visibility(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test player menu visibility toggle."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.visible is False
        menu.visible = True
        assert menu.visible is True
        menu.visible = False
        assert menu.visible is False

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_player_menu_state(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test player menu state tracking."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.state == MenuState.HIDDEN
        menu.visible = True
        assert menu.state == MenuState.IDLE


# =============================================================================
# AdminMenu Tests
# =============================================================================


class TestAdminMenu:
    """Tests for AdminMenu class."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_admin_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test creating an admin menu."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.menu_type == "admin"
        assert len(menu.items) > 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_admin_menu_title(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test admin menu title."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu._get_title() == "ADMIN MENU"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_admin_menu_has_admin_items(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test admin menu has admin-specific items."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        item_ids = [item.id for item in menu.items]
        assert "admin_panel" in item_ids
        assert "user_management" in item_ids
        assert "role_management" in item_ids
        assert "feature_flags" in item_ids
        assert "audit_log" in item_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_admin_items_require_permissions(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test admin items require appropriate permissions."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        admin_panel = menu.get_item("admin_panel")
        assert admin_panel is not None
        assert Permission.VIEW_ALL_USERS in admin_panel.required_permissions


# =============================================================================
# DeveloperMenu Tests
# =============================================================================


class TestDeveloperMenu:
    """Tests for DeveloperMenu class."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_developer_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test creating a developer menu."""
        menu = DeveloperMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.menu_type == "developer"
        assert len(menu.items) > 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_developer_menu_title(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test developer menu title."""
        menu = DeveloperMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu._get_title() == "DEVELOPER MENU"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_developer_menu_has_developer_items(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test developer menu has developer-specific items."""
        menu = DeveloperMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        item_ids = [item.id for item in menu.items]
        assert "dev_console" in item_ids
        assert "debug_overlays" in item_ids
        assert "debug_menu" in item_ids
        assert "god_mode" in item_ids
        assert "skip_level" in item_ids
        assert "unlock_all" in item_ids
        assert "edit_database" in item_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_developer_items_require_permissions(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test developer items require appropriate permissions."""
        menu = DeveloperMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        console = menu.get_item("dev_console")
        assert console is not None
        assert Permission.ACCESS_CONSOLE in console.required_permissions


# =============================================================================
# BaseRoleMenu Tests
# =============================================================================


class TestBaseRoleMenu:
    """Tests for BaseRoleMenu functionality through concrete implementations."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_item_by_id(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test getting an item by ID."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        item = menu.get_item("new_game")
        assert item is not None
        assert item.id == "new_game"
        assert item.label == "New Game"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_item_not_found(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test getting a non-existent item."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        item = menu.get_item("nonexistent")
        assert item is None

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_set_item_enabled(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test enabling/disabling an item."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu.set_item_enabled("new_game", False)
        item = menu.get_item("new_game")
        assert item.enabled is False

        menu.set_item_enabled("new_game", True)
        item = menu.get_item("new_game")
        assert item.enabled is True

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_set_item_visible(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test showing/hiding an item."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu.set_item_visible("new_game", False)
        item = menu.get_item("new_game")
        assert item.visible is False

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_set_permissions(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        player_permissions,
    ):
        """Test setting user permissions."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu.set_permissions(player_permissions)
        assert menu._user_permissions == player_permissions

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_visible_items_filtered_by_permissions(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test visible items are filtered by permissions."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            user_permissions=set(),  # No permissions
        )
        # Admin items should not be in visible items
        visible_ids = [item.id for item in menu.visible_items]
        assert "admin_panel" not in visible_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_visible_items_with_permissions(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        admin_permissions,
    ):
        """Test visible items include items when permissions are present."""
        menu = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            user_permissions=admin_permissions,
        )
        visible_ids = [item.id for item in menu.visible_items]
        assert "admin_panel" in visible_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_event_history(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test event history recording."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Trigger some events via internal state changes
        menu._visible = True
        menu._record_event("menu_shown")
        menu._visible = False
        menu._record_event("menu_hidden")

        history = menu.get_event_history()
        assert len(history) >= 2
        event_names = [e["name"] for e in history]
        assert "menu_shown" in event_names
        assert "menu_hidden" in event_names

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_show_menu_sets_user_id(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test showing the menu sets user ID."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock the _build_ui method to avoid pygame_gui initialization issues
        menu._build_ui = MagicMock()
        menu.show(user_id="user_123")
        assert menu._current_user_id == "user_123"
        assert menu.visible is True

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_hide_menu_clears_ui(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test hiding the menu."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock the _build_ui and _clear_ui methods
        menu._build_ui = MagicMock()
        menu._clear_ui = MagicMock()
        menu.show()
        menu.hide()
        assert menu.visible is False

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_cleanup(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test menu cleanup."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock the _build_ui and _clear_ui methods
        menu._build_ui = MagicMock()
        menu._clear_ui = MagicMock()
        menu.show()
        menu.cleanup()
        # Should not raise

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_focused_index(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test focused index property."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert menu.focused_index == 0


# =============================================================================
# MenuManager Tests
# =============================================================================


class TestMenuManager:
    """Tests for MenuManager class."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_menu_manager(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test creating a menu manager."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert manager is not None
        assert "player" in manager.registered_menus
        assert "admin" in manager.registered_menus
        assert "developer" in manager.registered_menus

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_active_menu_initially_none(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test active menu is initially None."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        assert manager.active_menu is None
        assert manager.active_menu_type is None

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_show_menu_by_type(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test showing a menu by type."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        assert manager.active_menu is not None
        assert manager.active_menu_type == "player"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_show_unregistered_menu_raises(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test showing an unregistered menu raises error."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        with pytest.raises(MenuNotRegisteredError):
            manager.show_menu("nonexistent")

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_hide_active_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test hiding the active menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        manager.hide_active_menu()
        assert manager.active_menu is None

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_user_sync(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        player_permissions,
    ):
        """Test synchronous get_menu_for_user."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu = manager.get_menu_for_user_sync(
            user_id="user_1",
            permissions=player_permissions,
            role_id="player",
        )
        assert menu is not None
        assert menu.menu_type == "player"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_user_sync_admin(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        admin_permissions,
    ):
        """Test get_menu_for_user_sync returns admin menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu = manager.get_menu_for_user_sync(
            user_id="admin_1",
            permissions=admin_permissions,
            role_id="admin",
        )
        assert menu.menu_type == "admin"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_user_sync_developer(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        developer_permissions,
    ):
        """Test get_menu_for_user_sync returns developer menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        menu = manager.get_menu_for_user_sync(
            user_id="dev_1",
            permissions=developer_permissions,
            role_id="developer",
        )
        assert menu.menu_type == "developer"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_register_custom_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test registering a custom menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        custom_menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Change menu type for testing
        custom_menu._menu_type = "custom"
        manager.register_menu(custom_menu)
        assert "custom" in manager.registered_menus

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_unregister_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test unregistering a menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        manager.unregister_menu("player")
        assert "player" not in manager.registered_menus

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_update_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test updating the menu manager."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        # Should not raise
        manager.update(0.016)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_render_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test rendering through the menu manager."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        mock_surface = MagicMock()
        # Should not raise
        manager.render(mock_surface)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_handle_event_no_active_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test handling events with no active menu."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        mock_event = MagicMock()
        result = manager.handle_event(mock_event)
        assert result is False

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_cleanup_manager(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test cleaning up the menu manager."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        manager.cleanup()
        assert len(manager.registered_menus) == 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_on_menu_changed_callback(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test on_menu_changed callback is called."""
        callback = MagicMock()
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
            on_menu_changed=callback,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        callback.assert_called_once_with("player")

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_switching_menus(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test switching between menus."""
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        manager.show_menu("player")
        assert manager.active_menu_type == "player"

        manager.show_menu("admin")
        assert manager.active_menu_type == "admin"


# =============================================================================
# Factory Function Tests
# =============================================================================


class TestFactoryFunctions:
    """Tests for factory functions."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_player_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, player_permissions
    ):
        """Test create_player_menu factory function."""
        menu = create_player_menu(
            resolution=sample_resolution,
            permissions=player_permissions,
        )
        assert isinstance(menu, PlayerMenu)
        assert menu._user_permissions == player_permissions

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_admin_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, admin_permissions
    ):
        """Test create_admin_menu factory function."""
        menu = create_admin_menu(
            resolution=sample_resolution,
            permissions=admin_permissions,
        )
        assert isinstance(menu, AdminMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_developer_menu(
        self, mock_pygame_gui, mock_pygame, sample_resolution, developer_permissions
    ):
        """Test create_developer_menu factory function."""
        menu = create_developer_menu(
            resolution=sample_resolution,
            permissions=developer_permissions,
        )
        assert isinstance(menu, DeveloperMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_create_menu_manager(self, mock_pygame_gui, mock_pygame, sample_resolution):
        """Test create_menu_manager factory function."""
        manager = create_menu_manager(
            resolution=sample_resolution,
        )
        assert isinstance(manager, MenuManager)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_role_player(
        self, mock_pygame_gui, mock_pygame, sample_resolution
    ):
        """Test get_menu_for_role returns PlayerMenu for player."""
        menu = get_menu_for_role(
            role_id="player",
            resolution=sample_resolution,
        )
        assert isinstance(menu, PlayerMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_role_admin(
        self, mock_pygame_gui, mock_pygame, sample_resolution
    ):
        """Test get_menu_for_role returns AdminMenu for admin."""
        menu = get_menu_for_role(
            role_id="admin",
            resolution=sample_resolution,
        )
        assert isinstance(menu, AdminMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_role_developer(
        self, mock_pygame_gui, mock_pygame, sample_resolution
    ):
        """Test get_menu_for_role returns DeveloperMenu for developer."""
        menu = get_menu_for_role(
            role_id="developer",
            resolution=sample_resolution,
        )
        assert isinstance(menu, DeveloperMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_get_menu_for_role_unknown(
        self, mock_pygame_gui, mock_pygame, sample_resolution
    ):
        """Test get_menu_for_role defaults to PlayerMenu for unknown role."""
        menu = get_menu_for_role(
            role_id="unknown_role",
            resolution=sample_resolution,
        )
        assert isinstance(menu, PlayerMenu)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_factory_with_config(
        self, mock_pygame_gui, mock_pygame, sample_resolution, sample_config
    ):
        """Test factory functions accept custom config."""
        menu = create_player_menu(
            resolution=sample_resolution,
            config=sample_config,
        )
        assert menu._config == sample_config


# =============================================================================
# Integration Tests
# =============================================================================


class TestMenuIntegration:
    """Integration tests for the menu system."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_full_menu_workflow(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        player_permissions,
    ):
        """Test a full menu workflow."""
        # Create manager
        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui for all registered menus
        for menu in manager._menus.values():
            menu._build_ui = MagicMock()
            menu._clear_ui = MagicMock()

        # Get menu for player
        menu = manager.get_menu_for_user_sync(
            user_id="player_1",
            permissions=player_permissions,
            role_id="player",
        )

        # Show menu
        manager.show_menu("player", user_id="player_1")
        assert manager.active_menu.visible

        # Update and render
        manager.update(0.016)
        mock_surface = MagicMock()
        manager.render(mock_surface)

        # Hide menu
        manager.hide_active_menu()
        assert manager.active_menu is None

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_permission_based_visibility(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test permission-based item visibility."""
        # No permissions - should hide admin items
        admin_menu_no_perms = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            user_permissions=set(),
        )
        visible_ids_no_perms = [item.id for item in admin_menu_no_perms.visible_items]

        # With permissions - should show admin items
        admin_perms = {
            Permission.VIEW_ALL_USERS,
            Permission.MANAGE_ROLES,
            Permission.TOGGLE_FEATURES,
            Permission.VIEW_AUDIT_LOG,
            Permission.SIMULATE_ROLES,
            Permission.CHANGE_SETTINGS,
        }
        admin_menu_with_perms = AdminMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            user_permissions=admin_perms,
        )
        visible_ids_with_perms = [
            item.id for item in admin_menu_with_perms.visible_items
        ]

        # Admin panel should only be visible with permissions
        assert "admin_panel" not in visible_ids_no_perms
        assert "admin_panel" in visible_ids_with_perms

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_item_selection_callback(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test item selection triggers callback."""
        selections = []

        def on_select(result: MenuSelectionResult):
            selections.append(result)

        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            on_item_selected=on_select,
        )

        # Simulate item selection
        item = menu.get_item("new_game")
        menu._select_item(item)

        assert len(selections) == 1
        assert selections[0].item.id == "new_game"
        assert selections[0].action == "new_game"

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_back_callback(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test back navigation triggers callback."""
        back_called = []

        def on_back():
            back_called.append(True)

        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            on_back=on_back,
        )
        # Mock _build_ui and _clear_ui methods
        menu._build_ui = MagicMock()
        menu._clear_ui = MagicMock()
        menu.show()
        menu._handle_back()

        assert len(back_called) == 1


# =============================================================================
# Edge Case Tests
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error conditions."""

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_empty_permissions_set(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test menu with empty permissions set."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            user_permissions=set(),
        )
        # Should still have some visible items (those without permission requirements)
        assert len(menu.visible_items) > 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_disabled_item_not_selectable(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test disabled items cannot be selected."""
        selections = []

        def on_select(result):
            selections.append(result)

        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            on_item_selected=on_select,
        )

        # Disable an item
        menu.set_item_enabled("new_game", False)
        item = menu.get_item("new_game")

        # Try to select it
        result = menu._select_item(item)

        assert result is False
        assert len(selections) == 0

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_hide_disabled_items_config(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test hiding disabled items through config."""
        config = MenuConfig(hide_disabled_items=True)
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
            config=config,
        )

        # Disable an item
        menu.set_item_enabled("new_game", False)
        menu._update_visible_items()

        visible_ids = [item.id for item in menu.visible_items]
        assert "new_game" not in visible_ids

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_multiple_show_hide_cycles(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test multiple show/hide cycles."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Mock _build_ui and _clear_ui methods
        menu._build_ui = MagicMock()
        menu._clear_ui = MagicMock()

        for _ in range(5):
            menu.show()
            assert menu.visible is True
            menu.hide()
            assert menu.visible is False

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_update_without_show(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test updating without showing (should not crash)."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        # Should not raise
        menu.update(0.016)

    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    def test_render_without_show(
        self, mock_pygame_gui, mock_pygame, sample_resolution, mock_manager
    ):
        """Test rendering without showing (should not crash)."""
        menu = PlayerMenu(
            resolution=sample_resolution,
            manager=mock_manager,
        )
        mock_surface = MagicMock()
        # Should not raise
        menu.render(mock_surface)


# =============================================================================
# Async Tests
# =============================================================================


class TestAsyncMenuManager:
    """Tests for async MenuManager methods."""

    @pytest.mark.asyncio
    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    async def test_get_menu_for_user_async(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        mock_permission_service,
        player_permissions,
    ):
        """Test async get_menu_for_user."""
        mock_permission_service.get_user_permissions.return_value = player_permissions
        mock_permission_service.get_user_roles.return_value = [
            Role(id="player", name="Player", priority=10)
        ]

        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
            permission_service=mock_permission_service,
        )

        menu = await manager.get_menu_for_user("user_1")
        assert menu is not None
        assert menu.menu_type == "player"

    @pytest.mark.asyncio
    @patch("kaiju_guardians.accounts.ui.menus.pygame")
    @patch("kaiju_guardians.accounts.ui.menus.pygame_gui")
    async def test_get_menu_for_developer_user(
        self,
        mock_pygame_gui,
        mock_pygame,
        sample_resolution,
        mock_manager,
        mock_permission_service,
        developer_permissions,
    ):
        """Test async get_menu_for_user returns developer menu."""
        mock_permission_service.get_user_permissions.return_value = (
            developer_permissions
        )
        mock_permission_service.get_user_roles.return_value = [
            Role(id="developer", name="Developer", priority=100)
        ]

        manager = MenuManager(
            resolution=sample_resolution,
            manager=mock_manager,
            permission_service=mock_permission_service,
        )

        menu = await manager.get_menu_for_user("dev_1")
        assert menu.menu_type == "developer"
