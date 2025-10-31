"""
Kaiju Guardians UI System

A comprehensive, modular UI framework providing:
- Reusable UI components (buttons, labels, panels, health bars, etc.)
- Menu systems (main menu, pause menu, settings)
- HUD system for in-game information display
- Theme and styling support
- Layout managers for responsive design
- Animation system for smooth transitions
- Event handling and callbacks
- Accessibility features (keyboard navigation, focus management)

Architecture:
- Component-based design with IUIComponent interface
- Factory pattern for component creation
- Observer pattern for event handling
- Theme system for consistent styling
- Layout managers for responsive positioning

Usage Example:
    from kaiju_guardians.ui import UIManager, ComponentFactory

    ui_manager = UIManager(screen)
    factory = ComponentFactory()

    button = factory.create_button(
        text="Start Game",
        position=(400, 300),
        on_click=start_game_callback
    )

    ui_manager.add_component(button)
    ui_manager.update(delta_time)
    ui_manager.render()
"""

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.core.ui_manager import UIManager
from kaiju_guardians.ui.factories.component_factory import ComponentFactory
from kaiju_guardians.ui.interfaces import (
    IUIComponent,
    IUIContainer,
    IUILayout,
    IUITheme,
    UIComponentState,
    UIEvent,
    UIEventType,
)

__all__ = [
    # Interfaces
    "IUIComponent",
    "IUIContainer",
    "IUITheme",
    "IUILayout",
    "UIComponentState",
    "UIEvent",
    "UIEventType",
    # Core
    "UIManager",
    "UIComponentBase",
    # Factories
    "ComponentFactory",
]

__version__ = "1.0.0"
