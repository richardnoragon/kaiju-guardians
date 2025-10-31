# Character System API Specification

## CharacterController API

### Class: `CharacterController`

**Purpose**: Handles character input processing and control.

#### Constructor

```python
CharacterController(
    character: ICharacter,
    event_dispatcher: Optional[EventDispatcher] = None,
    custom_bindings: Optional[Dict[InputAction, Any]] = None
)
```

#### Properties

| Property         | Type                     | Description                      |
| ---------------- | ------------------------ | -------------------------------- |
| `character`      | `ICharacter`             | Character being controlled       |
| `is_enabled`     | `bool`                   | Whether controller accepts input |
| `input_bindings` | `Dict[InputAction, Any]` | Current input bindings           |

#### Methods

| Method                                  | Returns    | Description                    |
| --------------------------------------- | ---------- | ------------------------------ |
| `enable()`                              | `None`     | Enable controller input        |
| `disable()`                             | `None`     | Disable controller input       |
| `handle_input(action, state, **kwargs)` | `bool`     | Process input action           |
| `update(delta_time)`                    | `None`     | Update controller state        |
| `get_movement_vector()`                 | `Position` | Get current movement direction |
| `buffer_input(action, buffer_time)`     | `None`     | Buffer input for later         |
| `is_action_pressed(action)`             | `bool`     | Check if action pressed        |
| `is_action_held(action)`                | `bool`     | Check if action held           |
| `process_pygame_event(event)`           | `bool`     | Process pygame event           |

---

## CharacterRenderer API

### Class: `CharacterRenderer`

**Purpose**: Renders character sprites and animations.

#### Constructor

```python
CharacterRenderer(
    character: ICharacter,
    render_layer: Optional[RenderLayer] = None,
    camera: Optional[Camera] = None
)
```

#### Methods

| Method                                              | Returns | Description             |
| --------------------------------------------------- | ------- | ----------------------- |
| `add_animation(name, frames, frame_duration, loop)` | `None`  | Add animation           |
| `play_animation(name, reset)`                       | `bool`  | Play animation          |
| `set_sprite(sprite)`                                | `None`  | Set current sprite      |
| `set_rotation(angle)`                               | `None`  | Set sprite rotation     |
| `set_scale(scale)`                                  | `None`  | Set sprite scale        |
| `set_alpha(alpha)`                                  | `None`  | Set sprite transparency |
| `flash_damage(duration)`                            | `None`  | Trigger damage effect   |
| `flash_heal(duration)`                              | `None`  | Trigger heal effect     |
| `update(delta_time)`                                | `None`  | Update animations       |
| `render()`                                          | `None`  | Render to layer         |

---

## CharacterHUD API

### Class: `CharacterHUD`

**Purpose**: Displays character information and status.

#### Constructor

```python
CharacterHUD(
    character: ICharacter,
    render_layer: Optional[RenderLayer] = None,
    position: Tuple[int, int] = (20, 20)
)
```

#### Methods

| Method                               | Returns | Description              |
| ------------------------------------ | ------- | ------------------------ |
| `set_visible(visible)`               | `None`  | Set HUD visibility       |
| `set_component_visibility(**kwargs)` | `None`  | Set component visibility |
| `update(delta_time)`                 | `None`  | Update HUD state         |
| `render()`                           | `None`  | Render HUD to layer      |

---

## CharacterGameLoopIntegration API

### Class: `CharacterGameLoopIntegration`

**Purpose**: Integrates characters with game loop.

#### Constructor

```python
CharacterGameLoopIntegration(
    game_loop: GameLoop,
    renderer: Renderer,
    event_dispatcher: Optional[EventDispatcher] = None
)
```

#### Methods

| Method                                      | Returns                         | Description           |
| ------------------------------------------- | ------------------------------- | --------------------- |
| `register_character(character, set_active)` | `bool`                          | Register character    |
| `unregister_character(character_id)`        | `bool`                          | Unregister character  |
| `set_active_character(character_id)`        | `bool`                          | Set active character  |
| `get_active_character()`                    | `Optional[ICharacter]`          | Get active character  |
| `get_active_controller()`                   | `Optional[CharacterController]` | Get active controller |
| `process_pygame_event(event)`               | `bool`                          | Process input event   |
| `update_characters(delta_time)`             | `None`                          | Update all characters |
| `render_characters()`                       | `None`                          | Render all characters |

---

## Event Types

### CharacterMovedEvent

```python
@dataclass
class CharacterMovedEvent:
    character_id: str
    old_position: Tuple[float, float]
    new_position: Tuple[float, float]
    movement_type: str
    movement_speed: float
```

### CharacterAbilityUsedEvent

```python
@dataclass
class CharacterAbilityUsedEvent:
    character_id: str
    ability_id: str
    ability_type: str
    target_position: Optional[Tuple[float, float]]
    ability_power: float
    energy_consumed: float
    cooldown_applied: float
    success: bool
```

---

## Usage Examples

See `character_system_integration.md` for complete usage examples.
