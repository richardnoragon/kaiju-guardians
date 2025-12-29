"""UI Menus Module

Migration Notice (2025-12-24):
- MainMenuV2 is now the primary menu implementation
- MainMenu is deprecated and will be removed in a future release
- See docs/migration/main_menu_v1_to_v2.md for migration guide
"""

import warnings
from typing import TYPE_CHECKING

from kaiju_guardians.ui.menus.feedback_menu import FeedbackMenu
from kaiju_guardians.ui.menus.main_menu_v2 import (
    CharacterPreview,
    GameMode,
    MainMenuV2,
    MainMenuV2Event,
    MainMenuV2Layout,
    MenuAction,
    MenuCallback,
    MenuCallbackError,
    MenuView,
)
from kaiju_guardians.ui.menus.pause_menu import PauseMenu, PauseMenuAction

# Re-export MainMenuV2 as the primary MainMenu for new code
# This allows gradual migration while maintaining backward compatibility
MainMenu = MainMenuV2

# Import original MainMenu with explicit deprecated name for backward compatibility
from kaiju_guardians.ui.menus.main_menu import MainMenu as MainMenuLegacy
from kaiju_guardians.ui.menus.main_menu import MainMenuEvent as MainMenuLegacyEvent
from kaiju_guardians.ui.menus.main_menu import MenuAction as MenuActionLegacy


def get_legacy_main_menu(*args, **kwargs):
    """
    Factory function to create the legacy MainMenu with deprecation warning.

    This function provides access to the original MainMenu implementation
    during the transition period. All new code should use MainMenuV2 directly.

    Deprecated:
        This function and MainMenuLegacy will be removed in version 2.0.
        Migrate to MainMenuV2 using the guide at docs/migration/main_menu_v1_to_v2.md

    Returns:
        MainMenuLegacy: Instance of the deprecated MainMenu class
    """
    warnings.warn(
        "MainMenuLegacy is deprecated and will be removed in version 2.0. "
        "Please migrate to MainMenuV2. See docs/migration/main_menu_v1_to_v2.md",
        DeprecationWarning,
        stacklevel=2,
    )
    return MainMenuLegacy(*args, **kwargs)


__all__ = [
    # Primary exports (MainMenuV2 as MainMenu)
    "MainMenu",  # Now aliases MainMenuV2
    "MainMenuV2",
    "MainMenuV2Event",
    "MainMenuV2Layout",
    "MenuAction",
    "MenuView",
    "GameMode",
    "CharacterPreview",
    "MenuCallback",
    "MenuCallbackError",
    # Legacy exports (deprecated)
    "MainMenuLegacy",
    "MainMenuLegacyEvent",
    "MenuActionLegacy",
    "get_legacy_main_menu",
    # Other menu components
    "FeedbackMenu",
    "PauseMenu",
    "PauseMenuAction",
]
