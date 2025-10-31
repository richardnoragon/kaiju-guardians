"""
UI System Interfaces

Defines the core interfaces for the UI system, including:
- IUIComponent: Base interface for all UI components
- IUIContainer: Interface for components that can contain other components
- IUITheme: Interface for theming and styling
- IUILayout: Interface for layout management
- UIComponentState: Enum for component states
- UIEvent: Data class for UI events
- UIEventType: Enum for event types
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame


class UIComponentState(Enum):
    """States that a UI component can be in"""

    NORMAL = auto()
    HOVER = auto()
    PRESSED = auto()
    DISABLED = auto()
    FOCUSED = auto()


class UIEventType(Enum):
    """Types of UI events"""

    CLICK = auto()
    HOVER_ENTER = auto()
    HOVER_EXIT = auto()
    MOUSE_DOWN = auto()
    MOUSE_UP = auto()
    KEY_DOWN = auto()
    KEY_UP = auto()
    FOCUS_GAINED = auto()
    FOCUS_LOST = auto()
    VALUE_CHANGED = auto()
    TEXT_INPUT = auto()


@dataclass
class UIEvent:
    """Data class representing a UI event"""

    event_type: UIEventType
    component_id: str
    data: Dict[str, Any]
    timestamp: float
    mouse_pos: Optional[Tuple[int, int]] = None
    key: Optional[int] = None
    button: Optional[int] = None

    def get_data(self, key: str, default: Any = None) -> Any:
        """Get event data by key with optional default"""
        return self.data.get(key, default)


class IUIComponent(ABC):
    """
    Base interface for all UI components.

    All UI components must implement this interface to participate in the
    UI system's rendering, update, and event handling pipelines.
    """

    @property
    @abstractmethod
    def component_id(self) -> str:
        """Unique identifier for the component"""
        pass

    @property
    @abstractmethod
    def position(self) -> Tuple[int, int]:
        """Screen position (x, y) of the component"""
        pass

    @position.setter
    @abstractmethod
    def position(self, value: Tuple[int, int]) -> None:
        """Set screen position"""
        pass

    @property
    @abstractmethod
    def size(self) -> Tuple[int, int]:
        """Size (width, height) of the component"""
        pass

    @property
    @abstractmethod
    def bounds(self) -> pygame.Rect:
        """Bounding rectangle of the component"""
        pass

    @property
    @abstractmethod
    def visible(self) -> bool:
        """Whether the component is visible"""
        pass

    @visible.setter
    @abstractmethod
    def visible(self, value: bool) -> None:
        """Set visibility"""
        pass

    @property
    @abstractmethod
    def enabled(self) -> bool:
        """Whether the component is enabled for interaction"""
        pass

    @enabled.setter
    @abstractmethod
    def enabled(self, value: bool) -> None:
        """Set enabled state"""
        pass

    @property
    @abstractmethod
    def state(self) -> UIComponentState:
        """Current state of the component"""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update component logic.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    @abstractmethod
    def render(self, surface: pygame.Surface) -> None:
        """
        Render the component to a surface.

        Args:
            surface: pygame Surface to render to
        """
        pass

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle a pygame event.

        Args:
            event: pygame event to handle

        Returns:
            True if event was handled and should not propagate further
        """
        pass

    @abstractmethod
    def contains_point(self, point: Tuple[int, int]) -> bool:
        """
        Check if a point is within the component's bounds.

        Args:
            point: (x, y) coordinates to check

        Returns:
            True if point is within bounds
        """
        pass

    @abstractmethod
    def on_event(self, ui_event: UIEvent) -> None:
        """
        Handle a UI event.

        Args:
            ui_event: UI event to handle
        """
        pass


class IUIContainer(IUIComponent):
    """
    Interface for UI components that can contain other components.

    Containers manage child components and coordinate their updates,
    rendering, and event handling.
    """

    @property
    @abstractmethod
    def children(self) -> List[IUIComponent]:
        """List of child components"""
        pass

    @abstractmethod
    def add_child(self, component: IUIComponent) -> None:
        """
        Add a child component.

        Args:
            component: Component to add
        """
        pass

    @abstractmethod
    def remove_child(self, component_id: str) -> bool:
        """
        Remove a child component by ID.

        Args:
            component_id: ID of component to remove

        Returns:
            True if component was found and removed
        """
        pass

    @abstractmethod
    def get_child(self, component_id: str) -> Optional[IUIComponent]:
        """
        Get a child component by ID.

        Args:
            component_id: ID of component to retrieve

        Returns:
            Component if found, None otherwise
        """
        pass

    @abstractmethod
    def clear_children(self) -> None:
        """Remove all child components"""
        pass


class IUITheme(ABC):
    """
    Interface for UI theming and styling.

    Themes provide consistent visual styling across all UI components.
    """

    @abstractmethod
    def get_color(
        self, color_name: str, state: UIComponentState = UIComponentState.NORMAL
    ) -> pygame.Color:
        """
        Get a color from the theme.

        Args:
            color_name: Name of the color (e.g., 'primary', 'background')
            state: Component state to get color for

        Returns:
            pygame Color object
        """
        pass

    @abstractmethod
    def get_font(self, font_name: str = "default", size: int = 16) -> pygame.font.Font:
        """
        Get a font from the theme.

        Args:
            font_name: Name of the font
            size: Font size in points

        Returns:
            pygame Font object
        """
        pass

    @abstractmethod
    def get_spacing(self, spacing_name: str) -> int:
        """
        Get a spacing value from the theme.

        Args:
            spacing_name: Name of the spacing (e.g., 'padding', 'margin')

        Returns:
            Spacing value in pixels
        """
        pass

    @abstractmethod
    def get_border_width(
        self, component_type: str, state: UIComponentState = UIComponentState.NORMAL
    ) -> int:
        """
        Get border width for a component type.

        Args:
            component_type: Type of component (e.g., 'button', 'panel')
            state: Component state

        Returns:
            Border width in pixels
        """
        pass

    @abstractmethod
    def get_border_radius(self, component_type: str) -> int:
        """
        Get border radius for a component type.

        Args:
            component_type: Type of component

        Returns:
            Border radius in pixels
        """
        pass


class IUILayout(ABC):
    """
    Interface for layout management.

    Layouts control the positioning and sizing of components within a container.
    """

    @abstractmethod
    def layout(self, container: IUIContainer) -> None:
        """
        Apply layout to container's children.

        Args:
            container: Container to layout
        """
        pass

    @abstractmethod
    def calculate_size(self, container: IUIContainer) -> Tuple[int, int]:
        """
        Calculate the size needed for the container.

        Args:
            container: Container to calculate size for

        Returns:
            (width, height) tuple
        """
        pass


# Type aliases for callbacks
UICallback = Callable[[UIEvent], None]
UIEventCallback = Callable[[UIEvent], None]
