# Dialogue System Specification

## Overview

This document defines the comprehensive specification for the Kaiju Guardians dialogue system. The system provides a complete solution for displaying narrative content, player choices, and subtitles with full accessibility support.

**Document Version**: 1.0  
**Last Updated**: December 22, 2025  
**Author**: Kaiju Guardians UX Team  
**Status**: Implementation Complete

---

## System Architecture

### Component Hierarchy

```
DialogueManager
├── DialogueBox
│   ├── Portrait Display
│   ├── Speaker Name
│   ├── Dialogue Text (Typewriter)
│   └── Continue Prompt
├── DialogueChoice
│   ├── Choice Options
│   ├── Timer Bar (optional)
│   └── Consequence Hints
└── SubtitleOverlay
    ├── Subtitle Tracks
    └── Language Manager
```

### File Structure

```
src/kaiju_guardians/ui/dialogue/
├── __init__.py           # Module exports
├── dialogue_box.py       # Main dialogue display
├── dialogue_choice.py    # Choice selection UI
├── subtitle_overlay.py   # Subtitle display
└── dialogue_manager.py   # Orchestrator
```

---

## DialogueBox Component

### Purpose

Displays dialogue text with character portraits, speaker names, and typewriter animation. Designed for ages 8-15 with clear, engaging presentation.

### Features

| Feature | Description | Status |
|---------|-------------|--------|
| Character Portraits | 120×120px with emotion states | ✅ |
| Typewriter Animation | Configurable speed (30-9999 cps) | ✅ |
| Speaker Names | Customizable colors per character | ✅ |
| Continue Prompt | Blinking hint with accessibility text | ✅ |
| Skip/Auto-advance | User-configurable options | ✅ |
| Screen Reader | Live region announcements | ✅ |

### Text Speed Options

```python
class TextSpeed(Enum):
    SLOW = 30       # 30 characters per second
    MEDIUM = 60     # 60 characters per second
    FAST = 120      # 120 characters per second
    INSTANT = 9999  # Effectively instant
```

### Character Emotions

```python
class CharacterEmotion(Enum):
    NEUTRAL = auto()
    HAPPY = auto()
    SAD = auto()
    ANGRY = auto()
    SURPRISED = auto()
    THINKING = auto()
    DETERMINED = auto()
```

### Portrait Positions

```python
class PortraitPosition(Enum):
    LEFT = auto()     # Portrait on left side
    RIGHT = auto()    # Portrait on right side
    CENTER = auto()   # Centered above text
    NONE = auto()     # No portrait
```

### Configuration

```python
@dataclass
class DialogueBoxConfig:
    # Dimensions
    width: int = 800
    height: int = 180
    portrait_size: int = 120
    padding: int = 20
    
    # Animation
    appear_duration: float = 0.3
    disappear_duration: float = 0.2
    text_speed: TextSpeed = TextSpeed.MEDIUM
    
    # Behavior
    auto_advance: bool = False
    auto_advance_delay: float = 3.0
    skip_enabled: bool = True
    click_to_advance: bool = True
    
    # Visual
    background_color: pygame.Color = rgba(20, 25, 35, 230)
    border_radius: int = 12
    
    # Accessibility
    show_continue_hint: bool = True
```

---

## DialogueChoice Component

### Purpose

Presents branching dialogue choices with visual feedback, keyboard navigation, and optional time limits for dramatic moments.

### Features

| Feature | Description | Status |
|---------|-------------|--------|
| Multiple Choices | Up to 6 visible options | ✅ |
| Type-Based Colors | Visual distinction by choice type | ✅ |
| Timed Choices | Optional countdown with default | ✅ |
| Consequence Hints | Preview text on hover/select | ✅ |
| Locked Options | Greyed with lock icon and reason | ✅ |
| Number Keys | Quick selection with 1-9 keys | ✅ |

### Choice Types

```python
class ChoiceType(Enum):
    NEUTRAL = auto()    # Standard choice (blue)
    POSITIVE = auto()   # Friendly/helpful (green)
    NEGATIVE = auto()   # Hostile/aggressive (red)
    QUESTION = auto()   # Ask for information (yellow)
    ACTION = auto()     # Physical action (orange)
    SPECIAL = auto()    # Story-critical (purple)
```

### Choice States

```python
class ChoiceState(Enum):
    NORMAL = auto()
    HOVERED = auto()
    SELECTED = auto()
    DISABLED = auto()
    LOCKED = auto()
```

### Configuration

```python
@dataclass
class ChoicePanelConfig:
    # Dimensions
    choice_width: int = 500
    choice_height: int = 50
    choice_spacing: int = 10
    
    # Timer
    timed: bool = False
    time_limit: float = 10.0
    default_choice_index: int = 0
    
    # Animation
    stagger_delay: float = 0.08
    hover_scale: float = 1.05
    
    # Accessibility
    show_number_hints: bool = True
```

---

## SubtitleOverlay Component

### Purpose

Displays subtitles for voice acting, cutscenes, and accessibility. Supports multiple tracks and languages.

### Features

| Feature | Description | Status |
|---------|-------------|--------|
| Multiple Tracks | Dialogue, SFX, narration | ✅ |
| Time-Synced | Start/end time per entry | ✅ |
| Speaker Colors | Per-character color coding | ✅ |
| Font Scaling | 0.5x to 2.0x accessibility | ✅ |
| Multi-Language | Language manager for i18n | ✅ |
| Background Styles | Box, shadow, gradient, outline | ✅ |

### Position Options

```python
class SubtitlePosition(Enum):
    BOTTOM = auto()    # Bottom of screen
    TOP = auto()       # Top of screen
    CENTER = auto()    # Screen center
    CUSTOM = auto()    # Custom Y position
```

### Background Styles

```python
class BackgroundStyle(Enum):
    NONE = auto()      # Text only
    BOX = auto()       # Solid box behind text
    SHADOW = auto()    # Drop shadow
    GRADIENT = auto()  # Gradient fade
    OUTLINE = auto()   # Text outline only
```

### Configuration

```python
@dataclass
class SubtitleConfig:
    # Font
    font_size: int = 22
    line_spacing: float = 1.3
    
    # Colors
    text_color: pygame.Color = white
    speaker_color: pygame.Color = gold
    
    # Background
    background_style: BackgroundStyle = BackgroundStyle.BOX
    background_color: pygame.Color = rgba(0, 0, 0, 180)
    
    # Behavior
    fade_in_duration: float = 0.2
    fade_out_duration: float = 0.2
    show_speaker: bool = True
    
    # Accessibility
    scale_factor: float = 1.0
```

---

## DialogueManager Component

### Purpose

Central orchestrator that manages dialogue sequences, node traversal, branching logic, and component coordination.

### Features

| Feature | Description | Status |
|---------|-------------|--------|
| Sequence Loading | JSON format support | ✅ |
| Node Types | Text, Choice, Branch, Event, Wait, Jump, End | ✅ |
| Condition Evaluation | Callback-based conditions | ✅ |
| Event Triggering | Game event callbacks | ✅ |
| History Tracking | Configurable dialogue log | ✅ |
| State Persistence | Save/load support | ✅ |

### Node Types

```python
class DialogueNodeType(Enum):
    TEXT = auto()      # Standard dialogue line
    CHOICE = auto()    # Player choice
    BRANCH = auto()    # Conditional branch
    EVENT = auto()     # Trigger game event
    WAIT = auto()      # Wait for time/condition
    JUMP = auto()      # Jump to another node
    END = auto()       # End dialogue
```

### Manager States

```python
class DialogueManagerState(Enum):
    IDLE = auto()
    LOADING = auto()
    PLAYING = auto()
    WAITING_INPUT = auto()
    WAITING_CHOICE = auto()
    TRANSITIONING = auto()
    PAUSED = auto()
```

---

## JSON Dialogue Format

### Sequence Structure

```json
{
  "id": "intro_tutorial",
  "name": "Tutorial Introduction",
  "start_node": "welcome_1",
  "characters": ["Anguirus", "Mothra"],
  "required_flags": [],
  "sets_flags": ["tutorial_started"],
  "nodes": {
    "welcome_1": {
      "type": "TEXT",
      "entry": {
        "speaker": "Anguirus",
        "speaker_id": "anguirus",
        "text": "Welcome, young guardian! Ready to learn?",
        "emotion": "HAPPY",
        "portrait_position": "LEFT"
      },
      "next": "welcome_2"
    },
    "welcome_2": {
      "type": "CHOICE",
      "timed": false,
      "choices": [
        {
          "id": "ready",
          "text": "I'm ready!",
          "type": "POSITIVE",
          "hint": "Begin training"
        },
        {
          "id": "nervous",
          "text": "I'm a bit nervous...",
          "type": "NEUTRAL",
          "hint": "Get encouragement"
        }
      ],
      "results": {
        "ready": "training_start",
        "nervous": "encouragement"
      }
    }
  }
}
```

### Node Examples

#### Text Node
```json
{
  "type": "TEXT",
  "entry": {
    "speaker": "Character Name",
    "text": "Dialogue text here",
    "emotion": "NEUTRAL",
    "voice_clip": "audio/dialogue/line_001.ogg"
  },
  "next": "next_node_id"
}
```

#### Choice Node
```json
{
  "type": "CHOICE",
  "timed": true,
  "time_limit": 10.0,
  "choices": [...],
  "results": {
    "choice_id": "target_node_id"
  }
}
```

#### Branch Node
```json
{
  "type": "BRANCH",
  "condition": "player.level >= 5",
  "true": "advanced_path",
  "false": "basic_path"
}
```

#### Event Node
```json
{
  "type": "EVENT",
  "event": "unlock_ability",
  "event_data": {
    "ability_id": "fire_breath"
  },
  "next": "continue_dialogue"
}
```

---

## Accessibility Features

### Screen Reader Support

| Event | Announcement | Priority |
|-------|--------------|----------|
| New Dialogue | "[Speaker] says: [text]" | polite |
| Choices Shown | "Choose from N options: [list]" | assertive |
| Choice Focused | "Option N: [text]. [hint]" | polite |
| Subtitle | "[Speaker]: [text]" | polite |

### Keyboard Navigation

| Key | Action |
|-----|--------|
| Space/Enter | Advance/Select |
| Escape | Skip (if enabled) |
| Up/Down | Navigate choices |
| 1-9 | Direct choice selection |

### Visual Accessibility

- **Focus Rings**: 4px accent color border
- **High Contrast**: Optional box background
- **Font Scaling**: 50% to 200%
- **Reduced Motion**: Instant transitions

---

## Integration Guide

### Basic Usage

```python
from kaiju_guardians.ui.dialogue import (
    DialogueManager,
    DialogueManagerConfig,
)

# Create manager
manager = DialogueManager(
    screen_size=(1920, 1080),
    config=DialogueManagerConfig(
        auto_advance=False,
        enable_voice=True,
    ),
)

# Load sequence
manager.load_sequence_from_json("dialogues/intro.json")

# Start dialogue
manager.start_sequence("intro_tutorial")

# Game loop integration
def update(delta_time):
    manager.update(delta_time)
    
def render(surface):
    manager.render(surface)
    
def handle_event(event):
    if manager.handle_event(event):
        return  # Event consumed
```

### Event Handling

```python
def on_dialogue_event(event):
    if event.name == "choice_made":
        print(f"Player chose: {event.details['choice_text']}")
    elif event.name == "sequence_completed":
        print(f"Finished: {event.sequence_id}")

manager = DialogueManager(
    screen_size=(1920, 1080),
    on_event=on_dialogue_event,
)
```

### Condition Evaluation

```python
def evaluate_condition(condition: str) -> bool:
    # Parse and evaluate condition
    if condition == "player.level >= 5":
        return player.level >= 5
    return False

manager = DialogueManager(
    screen_size=(1920, 1080),
    condition_evaluator=evaluate_condition,
)
```

### Game Event Handling

```python
def handle_game_event(event_name: str, data: dict):
    if event_name == "unlock_ability":
        player.unlock_ability(data["ability_id"])
    elif event_name == "give_item":
        player.inventory.add(data["item_id"])

manager = DialogueManager(
    screen_size=(1920, 1080),
    event_handler=handle_game_event,
)
```

---

## Testing Requirements

### Unit Tests

- [ ] DialogueEntry serialization/deserialization
- [ ] Text speed calculations
- [ ] Choice selection logic
- [ ] Condition evaluation
- [ ] State machine transitions

### Integration Tests

- [ ] Full sequence playback
- [ ] Branching paths
- [ ] Timed choice timeout
- [ ] Event triggering
- [ ] History tracking

### Visual Tests

- [ ] Portrait rendering at all emotions
- [ ] Typewriter animation timing
- [ ] Choice hover effects
- [ ] Subtitle positioning
- [ ] Colorblind mode

### Accessibility Tests

- [ ] Screen reader announcements
- [ ] Keyboard-only navigation
- [ ] Font scaling
- [ ] Reduced motion mode

---

## Performance Considerations

### Optimization Targets

| Metric | Target |
|--------|--------|
| Render time per frame | < 1ms |
| Memory per sequence | < 1MB |
| JSON parse time | < 50ms |
| Font render cache | Enabled |

### Best Practices

1. Pre-load sequences during loading screens
2. Use font caching for repeated text
3. Limit active subtitle tracks to 2
4. Clear history periodically if not needed

---

## Appendix A: API Reference

### DialogueManager Methods

```python
# Sequence Management
load_sequence(sequence: DialogueSequence) -> None
load_sequence_from_json(path: str) -> Optional[DialogueSequence]
unload_sequence(sequence_id: str) -> None
get_sequence(sequence_id: str) -> Optional[DialogueSequence]

# Playback Control
start_sequence(sequence_id: str, start_node: str = None) -> bool
stop() -> None
pause() -> None
resume() -> None
advance() -> bool
skip() -> None

# Settings
set_text_speed(speed: TextSpeed) -> None
set_auto_advance(enabled: bool, delay: float = 3.0) -> None
set_voice_enabled(enabled: bool) -> None
set_subtitle_scale(scale: float) -> None

# Flags
set_flag(name: str, value: Any) -> None
get_flag(name: str, default: Any = None) -> Any

# State
save_state() -> Dict[str, Any]
load_state(state: Dict[str, Any]) -> None

# Properties
state: DialogueManagerState
is_active: bool
current_sequence_id: Optional[str]
current_node_id: Optional[str]
```

---

## Appendix B: Event Reference

### Dialogue Events

| Event Name | When Fired | Data |
|------------|------------|------|
| sequence_started | Sequence begins | sequence_id |
| sequence_completed | Sequence ends | sequence_id |
| node_started | Node begins | node_type |
| dialogue_shown | Text displayed | speaker, text_length |
| dialogue_text_completed | Typewriter done | skipped |
| choice_made | Player selects | choice_id, choice_text |
| branch_evaluated | Branch checked | condition, result |
| game_event_triggered | Event fired | event_name |

---

*Document maintained by Kaiju Guardians UX Team*
