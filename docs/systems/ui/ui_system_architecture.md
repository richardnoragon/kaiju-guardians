# UI System Architecture

## Overview

The Kaiju Guardians UI System is a comprehensive, modular framework for creating game user interfaces. It provides a component-based architecture with support for theming, layout management, event handling, and accessibility features.

## Architecture Design

### Core Principles

1. **Component-Based Design**: All UI elements are components implementing the `IUIComponent` interface
2. **Separation of Concerns**: Clear separation between UI logic, rendering, and game logic
3. **Event-Driven Communication**: Components communicate via events using the Observer pattern
4. **Theme Support**: Consistent styling across all components via theme system
5. **Accessibility First**: Built-in keyboard navigation and focus management

### System Components

```
UI System
├── Core
│   ├── UIManager (Central coordinator)
│   ├── UIComponentBase (Base component implementation)
│   └── Interfaces (IUIComponent, IUIContainer, IUITheme, IUILayout)
├── Components
│   ├── Button (Interactive button)
│   ├── Label (Text display)
│   ├── Panel (Container)
│   ├── HealthBar (Visual health indicator)
│   └── ...
├── Themes
│   └── DefaultTheme (Default styling)
├── Factories
│   └── ComponentFactory (Component creation)
├── HUD
│   └── GameHUD (In-game heads-up display)
└── Menus
    ├── MainMenu (Game start menu)
    └── PauseMenu (In-game pause menu)
```

## Core Architecture

### UIManager

The `UIManager` is the central coordinator for all UI operations:

**Responsibilities:**

- Component registration and lifecycle management
- Event routing to components
- Update and render coordination
- Focus management
- Performance monitoring

**Key Features:**

- Layer-based rendering (z-ordering)
- Top-down event hit testing
- Tab-based keyboard navigation
- Performance statistics tracking

**Usage:**

```python
from kaiju_guardians.ui import UIManager

# Initialize manager
ui_manager = UIManager(screen)

# Add components
ui_manager.add_component(button, layer=1)
ui_manager.add_component(panel, layer=0)

# Game loop
while running:
    for event in pygame.event.get():
        ui_manager.handle_event(event)

    ui_manager.update(delta_time)
    ui_manager.render()
```

### UIComponentBase

Base implementation for all UI components:

**Features:**

- Position and size management
- Visibility and enabled state
- Component state tracking (normal, hover, pressed, disabled, focused)
- Event callback registration
- Bounds checking and hit testing
- Focus management

**State Machine:**

```
NORMAL <-> HOVER <-> PRESSED
  ↓
DISABLED
  ↓
FOCUSED (if focusable)
```

### Component Interface (IUIComponent)

All UI components must implement:

```python
class IUIComponent(ABC):
    # Properties
    component_id: str
    position: Tuple[int, int]
    size: Tuple[int, int]
    bounds: pygame.Rect
    visible: bool
    enabled: bool
    state: UIComponentState

    # Methods
    update(delta_time: float) -> None
    render(surface: pygame.Surface) -> None
    handle_event(event: pygame.event.Event) -> bool
    contains_point(point: Tuple[int, int]) -> bool
    on_event(ui_event: UIEvent) -> None
```

## Event System

### Event Flow

1. pygame event received
2. UIManager routes to components (reverse render order)
3. Component handles event and returns True if handled
4. Component fires UI events for callbacks
5. Registered callbacks are invoked

### Event Types

- `CLICK`: Mouse button click
- `HOVER_ENTER`: Mouse enters component bounds
- `HOVER_EXIT`: Mouse exits component bounds
- `MOUSE_DOWN`: Mouse button pressed
- `MOUSE_UP`: Mouse button released
- `KEY_DOWN`: Key pressed (when focused)
- `KEY_UP`: Key released (when focused)
- `FOCUS_GAINED`: Component gained focus
- `FOCUS_LOST`: Component lost focus
- `VALUE_CHANGED`: Component value changed
- `TEXT_INPUT`: Text input received

### Event Handling Example

```python
from kaiju_guardians.ui import ComponentFactory
from kaiju_guardians.ui.interfaces import UIEvent

def on_button_click(event: UIEvent):
    print(f"Button clicked at {event.mouse_pos}")

factory = ComponentFactory()
button = factory.create_button(
    text="Click Me",
    on_click=on_button_click
)
```

## Theme System

### IUITheme Interface

```python
class IUITheme(ABC):
    get_color(color_name: str, state: UIComponentState) -> pygame.Color
    get_font(font_name: str, size: int) -> pygame.Font
    get_spacing(spacing_name: str) -> int
    get_border_width(component_type: str, state: UIComponentState) -> int
    get_border_radius(component_type: str) -> int
```

### DefaultTheme

The default theme provides:

- Color palette with state-specific variations
- Font management with caching
- Spacing values (padding, margins)
- Border styling (width, radius)
- Component-specific styling

**Color Palette:**

- Primary: Blue tones (70, 130, 180)
- Background: Dark gray (45, 45, 48)
- Text: White (255, 255, 255)
- Health: Green gradient based on percentage
- Energy: Blue (33, 150, 243)
- Warning: Yellow (255, 193, 7)
- Error: Red (244, 67, 54)

### Custom Themes

Create custom themes by implementing `IUITheme`:

```python
class CustomTheme(IUITheme):
    def get_color(self, color_name, state):
        # Custom color logic
        pass

    # Implement other methods...

factory = ComponentFactory(theme=CustomTheme())
```

## Component Library

### Button

Interactive button with click handling.

**Features:**

- Text rendering
- Hover/press visual feedback
- Click callbacks
- Keyboard activation (Enter/Space when focused)
- Theme-based styling

**Usage:**

```python
button = factory.create_button(
    text="Start Game",
    position=(400, 300),
    size=(200, 60),
    on_click=start_game_callback
)
```

### Label

Text display component.

**Features:**

- Static/dynamic text rendering
- Automatic size calculation
- Custom color support
- Theme-based styling

**Usage:**

```python
label = factory.create_label(
    text="Score: 1000",
    position=(50, 50),
    font_size=20
)
```

### Panel

Container for grouping components.

**Features:**

- Background and border rendering
- Child component management
- Event routing to children
- Custom background color

**Usage:**

```python
panel = factory.create_panel(
    position=(100, 100),
    size=(400, 300)
)
panel.add_child(button)
panel.add_child(label)
```

### HealthBar

Visual health indicator.

**Features:**

- Current/max health tracking
- Smooth transitions
- Color gradient based on health percentage
- Optional text overlay

**Usage:**

```python
health_bar = factory.create_health_bar(
    position=(20, 20),
    size=(200, 25),
    current_health=75,
    max_health=100,
    show_text=True
)

# Update health
health_bar.current_health = 50
```

## HUD System

### GameHUD

Comprehensive in-game HUD displaying:

- Character health bar
- Character energy bar
- Character name/portrait
- Score display
- Level indicator

**Usage:**

```python
from kaiju_guardians.ui.hud import GameHUD

hud = GameHUD(screen_size=(1280, 720))

# Update HUD
hud.update_health(85, 100)
hud.update_energy(60, 100)
hud.update_character_name("Godzilla")
hud.update_score(1500)
hud.update_level(3)

# Game loop
hud.update(delta_time)
hud.render(screen)
```

## Menu System

### MainMenu

Game start menu with:

- Title display
- Start Game button
- Settings button
- Quit button

**Usage:**

```python
from kaiju_guardians.ui.menus import MainMenu, MenuAction

def on_menu_action(action: MenuAction):
    if action == MenuAction.START_GAME:
        start_game()
    elif action == MenuAction.QUIT:
        quit_game()

menu = MainMenu(
    screen_size=(1280, 720),
    on_action=on_menu_action
)

# Game loop
menu.update(delta_time)
menu.render(screen)
menu.handle_event(event)
```

### PauseMenu

In-game pause menu with:

- Resume button
- Settings button
- Main Menu button
- ESC key handling

**Usage:**

```python
from kaiju_guardians.ui.menus import PauseMenu, PauseMenuAction

def on_pause_action(action: PauseMenuAction):
    if action == PauseMenuAction.RESUME:
        resume_game()
    elif action == PauseMenuAction.MAIN_MENU:
        return_to_main_menu()

pause_menu = PauseMenu(
    screen_size=(1280, 720),
    on_action=on_pause_action
)

# Toggle with ESC
pause_menu.handle_event(event)  # Auto-shows on ESC

# Game loop (when paused)
pause_menu.update(delta_time)
pause_menu.render(screen)
```

## Focus Management

### Tab Navigation

The UIManager supports keyboard navigation via Tab key:

- Tab: Focus next component
- Shift+Tab: Focus previous component
- Only focusable components receive focus

### Focus Order

Components receive focus in the order they were added to the UIManager. For custom focus order, add components in desired order or manage focus manually.

### Manual Focus Control

```python
# Set focus to specific component
ui_manager.set_focus("button_id")

# Get focused component
focused = ui_manager.get_focused_component()

# Clear focus
ui_manager.set_focus(None)
```

## Performance Considerations

### Optimization Strategies

1. **Component Visibility**: Only visible components are updated/rendered
2. **Layer Management**: Organize components by layer for efficient rendering
3. **Text Caching**: Text surfaces are cached and only re-rendered when text changes
4. **Font Caching**: Fonts are cached per size to avoid recreation
5. **Event Early Exit**: Event handling stops at first handler that consumes event

### Performance Targets

| Metric           | Target | Typical   |
| ---------------- | ------ | --------- |
| UI Update Time   | < 2ms  | 0.5-1.5ms |
| UI Render Time   | < 5ms  | 2-4ms     |
| Event Processing | < 1ms  | 0.1-0.5ms |
| Component Count  | 100+   | 20-50     |

### Performance Monitoring

```python
stats = ui_manager.get_performance_stats()
print(f"Update: {stats['update_time_ms']:.2f}ms")
print(f"Render: {stats['render_time_ms']:.2f}ms")
print(f"Components: {stats['component_count']}")
```

## Integration with Game Loop

### Basic Integration

```python
import pygame
from kaiju_guardians.ui import UIManager, ComponentFactory
from kaiju_guardians.ui.menus import MainMenu

# Initialize
pygame.init()
screen = pygame.display.set_mode((1280, 720))
clock = pygame.time.Clock()

ui_manager = UIManager(screen)
main_menu = MainMenu(screen_size=(1280, 720))
ui_manager.add_component(main_menu._container)

# Game loop
running = True
while running:
    delta_time = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        ui_manager.handle_event(event)

    ui_manager.update(delta_time)

    screen.fill((20, 20, 25))
    ui_manager.render()
    pygame.display.flip()

pygame.quit()
```

## Extension Points

### Custom Components

Create custom components by extending `UIComponentBase`:

```python
from kaiju_guardians.ui.core.ui_component_base import UIComponentBase

class CustomComponent(UIComponentBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Custom initialization

    def update(self, delta_time):
        super().update(delta_time)
        # Custom update logic

    def render(self, surface):
        # Custom rendering
        pass
```

### Custom Layouts

Implement `IUILayout` for custom layout algorithms:

```python
from kaiju_guardians.ui.interfaces import IUILayout, IUIContainer

class CustomLayout(IUILayout):
    def layout(self, container: IUIContainer):
        # Position children according to layout rules
        pass

    def calculate_size(self, container: IUIContainer):
        # Calculate required container size
        pass
```

## Best Practices

1. **Use ComponentFactory**: Ensures consistent theming and configuration
2. **Layer Organization**: Group related components on same layer
3. **Event Callbacks**: Keep callbacks lightweight, defer heavy work
4. **Component Reuse**: Cache and reuse components when possible
5. **Theme Consistency**: Use theme colors instead of hardcoding
6. **Focus Management**: Ensure logical tab order for accessibility
7. **Performance Monitoring**: Track performance stats in development
8. **Component IDs**: Use descriptive, unique IDs for debugging

## Accessibility Features

### Keyboard Navigation

- Full keyboard navigation via Tab/Shift+Tab
- Enter/Space activate focused buttons
- ESC closes menus/dialogs
- Arrow keys for menu navigation (future)

### Focus Indicators

- Focused components display distinct visual state
- Theme provides focus border color (blue by default)
- Border width increases when focused

### Future Accessibility

Planned features:

- Screen reader support hooks
- High contrast theme
- Configurable font sizes
- Customizable key bindings
- Voice command integration points

## Conclusion

The UI System provides a robust, extensible foundation for building game interfaces. Its component-based architecture, event-driven communication, and theme support enable rapid development while maintaining consistency and accessibility.

For examples and usage patterns, see:

- `docs/examples/ui_system_examples.py`
- `docs/development/standards/ui_standards.md`
