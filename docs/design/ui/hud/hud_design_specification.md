# HUD Design Specification v2.0

## Overview

This document defines the comprehensive design specification for the enhanced HUD system in Kaiju Guardians. The new HUD (`game_hud_v2.py`) implements the "glance and understand in <1 second" principle, ensuring critical information is immediately accessible to players ages 8-15.

**Document Version**: 2.0  
**Last Updated**: December 22, 2025  
**Author**: Kaiju Guardians UX Team  
**Status**: Implementation Complete

---

## Design Philosophy

### Core Principles

1. **Instant Recognition** - All HUD elements should be understood within 1 second
2. **Progressive Disclosure** - Show essential info always; details on demand
3. **Visual Hierarchy** - Critical → Important → Informational
4. **Accessibility First** - WCAG 2.1 AA compliance at minimum
5. **Age-Appropriate** - Clear, colorful, engaging for target audience

### Target Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Health Status Recognition | < 0.5s | Eye tracking |
| Ability Cooldown Understanding | < 0.8s | User testing |
| Objective Clarity | < 1.0s | User testing |
| Overall Cognitive Load | Low | NASA-TLX |

---

## HUD Layout System

### Layout Modes

The HUD supports multiple layout configurations to accommodate different screen sizes and play contexts:

```
┌─────────────────────────────────────────────────────────────┐
│  STANDARD (16:9)                                            │
│  ┌──────┐                                    ┌──────────┐   │
│  │Health│                                    │Objectives│   │
│  │Energy│                                    │          │   │
│  │      │                                    └──────────┘   │
│  │Co-op │                                    ┌──────────┐   │
│  └──────┘                                    │ Minimap  │   │
│                                              └──────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────┐                │
│  │         Ability Bar (Bottom)            │  ┌───────┐    │
│  └─────────────────────────────────────────┘  │ Combo │    │
│                                               └───────┘    │
└─────────────────────────────────────────────────────────────┘
```

#### Layout Types

| Layout | Screen Aspect | Description |
|--------|---------------|-------------|
| STANDARD | 16:9 | Default full HUD layout |
| COMPACT | 16:9 | Reduced size for cutscenes |
| ULTRAWIDE | 21:9+ | Extended horizontal layout |
| MINIMAL | Any | Essential info only |

### Screen Resolution Support

| Resolution | Category | Scale Factor |
|------------|----------|--------------|
| 1280×720 | HD | 1.0x |
| 1920×1080 | FHD | 1.0x |
| 2560×1440 | QHD | 1.0x |
| 3840×2160 | 4K | 1.5x |

---

## Component Specifications

### 1. Health & Energy Bars

**Location**: Top-left corner  
**Size**: 250×24 pixels (health), 200×16 pixels (energy)

#### Visual States

| Health Level | Color | Animation | Audio Cue |
|--------------|-------|-----------|-----------|
| 100-75% | Green (#4CAF50) | None | None |
| 75-50% | Yellow (#FFC107) | Subtle pulse | None |
| 50-25% | Orange (#FF9800) | Medium pulse | Warning beep |
| 25-0% | Red (#F44336) | Urgent pulse + shake | Alarm |

#### Accessibility Features

- **Colorblind Mode**: Pattern overlays (stripes for low, dots for critical)
- **Screen Reader**: Announces percentage on significant change
- **Reduced Motion**: Static indicators replace animations

### 2. Ability Bar

**Location**: Bottom center  
**Layout**: Horizontal row of 4-6 abilities

#### Ability Icon States

```
┌─────────────────────────────────────────┐
│  State Visualization                     │
│                                         │
│  [READY]    Full color, slight glow     │
│  [COOLDOWN] Grayscale + clock sweep     │
│  [CHARGING] Color pulse + charge bar    │
│  [LOCKED]   Gray + lock icon overlay    │
│  [ENHANCED] Golden border + particles   │
└─────────────────────────────────────────┘
```

#### Size Specifications

| Element | Size | Spacing |
|---------|------|---------|
| Icon | 48×48 px | 8px |
| Key Hint | 14px font | Below icon |
| Cooldown Text | 16px bold | Center |

### 3. Objective Tracker

**Location**: Top-right corner  
**Max Visible**: 3 objectives

#### Priority Indicators

| Priority | Indicator | Color |
|----------|-----------|-------|
| PRIMARY | ◆ Diamond | Gold (#FFD700) |
| SECONDARY | ● Circle | Silver (#C0C0C0) |
| OPTIONAL | ○ Empty Circle | Gray (#808080) |
| TIMED | ⏱ Clock Icon | Red (#FF6B6B) |

### 4. Minimap

**Location**: Bottom-right corner  
**Size**: 150×150 pixels (expandable)

#### Display Modes

- **Navigation**: Shows area layout and objective markers
- **Combat**: Highlights enemies and allies
- **Exploration**: Reveals discovered areas and collectibles

### 5. Combo Meter

**Location**: Right side, above ability bar  
**Visibility**: Appears during combat only

#### Combo Tier Visualization

| Tier | Multiplier | Color | Effect |
|------|------------|-------|--------|
| 1 | 1.0x | White | None |
| 2 | 1.5x | Blue | Subtle glow |
| 3 | 2.0x | Purple | Particle trail |
| 4 | 3.0x | Gold | Screen edge glow |
| MAX | 5.0x | Rainbow | Full celebration |

---

## Color System

### Primary Colors

```css
/* Design System v2.0 Tokens */
--hud-health-high: #4CAF50;
--hud-health-medium: #FFC107;
--hud-health-low: #FF9800;
--hud-health-critical: #F44336;

--hud-energy: #2196F3;
--hud-ability-ready: #FFFFFF;
--hud-ability-cooldown: #666666;

--hud-background: rgba(20, 25, 35, 0.85);
--hud-border: rgba(80, 100, 140, 1.0);
```

### Colorblind Accessibility

| Mode | Adjustment |
|------|------------|
| Protanopia | Green → Blue tones |
| Deuteranopia | Red → Orange/Yellow |
| Tritanopia | Blue → Cyan |

---

## Animation Specifications

### Timing Curves

| Animation Type | Duration | Easing |
|----------------|----------|--------|
| State Change | 200ms | ease-out |
| Appear/Disappear | 300ms | ease-in-out |
| Pulse | 1000ms | sine wave |
| Urgent Alert | 500ms | linear |

### Reduced Motion Mode

When `reduce_motion` is enabled:
- All pulsing animations → static indicators
- Screen shake → border flash
- Particles → solid icons
- Fade transitions → instant

---

## Event System

### HUD Events

```python
class HUDEventType(Enum):
    HEALTH_CHANGED = "health_changed"
    ENERGY_CHANGED = "energy_changed"
    ABILITY_USED = "ability_used"
    ABILITY_READY = "ability_ready"
    OBJECTIVE_UPDATED = "objective_updated"
    COMBO_CHANGED = "combo_changed"
    LAYOUT_CHANGED = "layout_changed"
```

### Event Data Structure

```python
@dataclass
class HUDEvent:
    event_type: str
    timestamp: float
    old_value: Any
    new_value: Any
    component: str
    metadata: Dict[str, Any]
```

---

## Integration Points

### Game State

```python
# HUD reads from GameState
game_state.player.health
game_state.player.energy
game_state.player.abilities
game_state.objectives.active
game_state.combat.combo_count
```

### Audio System

```python
# Audio cues triggered by HUD events
AudioManager.play_sfx("health_low_warning")
AudioManager.play_sfx("ability_ready_chime")
AudioManager.play_sfx("combo_tier_up")
```

---

## Testing Requirements

### Visual Regression Tests

- [ ] All health states render correctly
- [ ] Ability cooldowns display accurately
- [ ] Objective tracker updates properly
- [ ] Minimap renders at all resolutions
- [ ] Colorblind modes apply correctly

### Accessibility Tests

- [ ] Screen reader announces state changes
- [ ] Keyboard focus visible on all elements
- [ ] Reduced motion mode functions correctly
- [ ] Contrast ratios meet WCAG AA

### Performance Tests

- [ ] HUD renders < 2ms per frame
- [ ] No memory leaks on state updates
- [ ] Smooth animations at 60 FPS

---

## Implementation Status

| Component | Status | File |
|-----------|--------|------|
| GameHUDV2 | ✅ Complete | `game_hud_v2.py` |
| AbilityBar | ✅ Complete | `game_hud_v2.py` |
| ObjectiveTracker | ✅ Complete | `game_hud_v2.py` |
| MiniMap | ✅ Complete | `game_hud_v2.py` |
| ComboMeter | ✅ Complete | `game_hud_v2.py` |

---

## Appendix A: Component API Reference

### GameHUDV2

```python
class GameHUDV2:
    def __init__(
        self,
        screen_size: Tuple[int, int],
        layout: HUDLayout = HUDLayout.STANDARD,
        theme: Optional[IUITheme] = None,
        config: Optional[HUDConfig] = None,
    ) -> None

    def set_player_health(self, current: float, max: float) -> None
    def set_player_energy(self, current: float, max: float) -> None
    def set_abilities(self, abilities: List[AbilityInfo]) -> None
    def add_objective(self, objective: ObjectiveInfo) -> None
    def set_combo(self, count: int, multiplier: float) -> None
    def update(self, delta_time: float) -> None
    def render(self, surface: pygame.Surface) -> None
```

---

## Appendix B: Design Tokens

Full design token reference from `design_system_v2.md`:

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px

borders:
  radius-sm: 4px
  radius-md: 8px
  radius-lg: 12px
  width-thin: 1px
  width-medium: 2px
  width-thick: 4px

shadows:
  sm: 0 2px 4px rgba(0,0,0,0.1)
  md: 0 4px 8px rgba(0,0,0,0.15)
  lg: 0 8px 16px rgba(0,0,0,0.2)
```

---

*Document maintained by Kaiju Guardians UX Team*
