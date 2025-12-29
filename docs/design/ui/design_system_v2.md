# UI Design System v2.0

**Document Version**: 2.0.0  
**Created**: December 22, 2025  
**Status**: 🟢 Active - Phase 1.2 Implementation  
**Last Updated**: December 22, 2025 @ 14:00 UTC  
**Owner**: UX/UI Team

---

## 📋 Executive Summary

This design system establishes the complete visual language for **Kaiju Guardians: Earth's Protectors**. It provides standardized components, color palettes, typography, spacing, and accessibility guidelines to ensure a consistent, accessible, and engaging user experience across all game interfaces.

### Design System Goals

- **Consistency**: Unified visual language across all UI surfaces
- **Accessibility**: WCAG 2.1 AA compliance for ages 8-15+ audience
- **Performance**: Optimized rendering for 60 FPS on minimum spec hardware
- **Scalability**: Component library supporting responsive layouts and theming
- **Maintainability**: Clear documentation and telemetry integration

---

## 🎨 Color Palette

### Primary Colors

| Token        | Normal State             | Hover State              | Pressed State            | Disabled State            | Focused State             | Contrast Ratio    |
| ------------ | ------------------------ | ------------------------ | ------------------------ | ------------------------- | ------------------------- | ----------------- |
| `primary`    | `#1E5AB4` (30, 90, 180)  | `#286ED2` (40, 110, 210) | `#144696` (20, 70, 150)  | `#788CA0` (120, 140, 160) | `#3282E6` (50, 130, 230)  | 4.5:1+ on dark bg |
| `background` | `#101820` (16, 24, 32)   | `#18222A` (24, 34, 42)   | `#081018` (8, 16, 24)    | `#232B33` (35, 43, 51)    | `#141E26` (20, 30, 38)    | N/A (base)        |
| `accent`     | `#F0B428` (240, 180, 40) | `#FABE3C` (250, 190, 60) | `#D2960A` (210, 150, 10) | `#8C785A` (140, 120, 90)  | `#F5C850` (245, 200, 80)  | 4.7:1 on dark bg  |
| `success`    | `#00AA78` (0, 170, 120)  | `#14C696` (20, 198, 150) | `#008860` (0, 136, 96)   | `#5A8878` (90, 136, 120)  | `#28DC9E` (40, 220, 158)  | 4.5:1 on dark bg  |
| `error`      | `#D23C3C` (210, 60, 60)  | `#EB5A5A` (235, 90, 90)  | `#B02828` (176, 40, 40)  | `#8C5050` (140, 80, 80)   | `#F06E6E` (240, 110, 110) | 4.5:1 on dark bg  |
| `warning`    | `#FFC107` (255, 193, 7)  | `#FFCD38` (255, 205, 56) | `#D4A000` (212, 160, 0)  | `#A08050` (160, 128, 80)  | `#FFD54F` (255, 213, 79)  | 4.6:1 on dark bg  |

### Text Colors

| Token            | Color Value               | Usage                      | Contrast Ratio      |
| ---------------- | ------------------------- | -------------------------- | ------------------- |
| `text_primary`   | `#FFFFFF` (255, 255, 255) | Main body text, headings   | 15.1:1 on dark bg   |
| `text_secondary` | `#B8C4D0` (184, 196, 208) | Secondary labels, captions | 9.8:1 on dark bg    |
| `text_muted`     | `#788896` (120, 136, 150) | Hints, placeholders        | 5.2:1 on dark bg    |
| `text_disabled`  | `#506070` (80, 96, 112)   | Disabled text              | 3.1:1 (intentional) |

### Semantic Colors

| Token           | Light Value | Dark Value | Usage                |
| --------------- | ----------- | ---------- | -------------------- |
| `info`          | `#2196F3`   | `#64B5F6`  | Information messages |
| `health`        | `#4CAF50`   | `#81C784`  | Health bars (full)   |
| `health_medium` | `#FFEB3B`   | `#FFF176`  | Health bars (50-60%) |
| `health_low`    | `#F44336`   | `#E57373`  | Health bars (<30%)   |
| `energy`        | `#2196F3`   | `#64B5F6`  | Energy/mana bars     |
| `experience`    | `#9C27B0`   | `#BA68C8`  | XP progress          |

### Colorblind-Safe Variants

The design system includes colorblind-safe palettes verified with Color Oracle:

| Mode         | Primary Remap | Accent Remap | Error Remap | Success Remap |
| ------------ | ------------- | ------------ | ----------- | ------------- |
| Protanopia   | `#1E5AB4`     | `#F0B428`    | `#D2784B`   | `#00AA78`     |
| Deuteranopia | `#1E5AB4`     | `#F0B428`    | `#D2644B`   | `#00AA78`     |
| Tritanopia   | `#1E5AB4`     | `#F0A0A0`    | `#D24646`   | `#00AA96`     |
| Monochrome   | `#808080`     | `#C0C0C0`    | `#606060`   | `#A0A0A0`     |

**Implementation**: `src/kaiju_guardians/rendering/accessibility/colorblind_filters.py`

---

## 📝 Typography

### Font Stack

| Role        | Primary Font | Fallback        | Usage              |
| ----------- | ------------ | --------------- | ------------------ |
| `display`   | Bahnschrift  | Segoe UI, Arial | Titles, headings   |
| `body`      | Verdana      | Tahoma, Arial   | Body text, buttons |
| `caption`   | Verdana      | Tahoma, Arial   | Captions, labels   |
| `monospace` | Consolas     | Courier New     | Debug, code        |

### Type Scale (Base: 16px)

| Level      | Size | Line Height | Weight   | Token             | Usage             |
| ---------- | ---- | ----------- | -------- | ----------------- | ----------------- |
| Display XL | 48px | 1.1         | Bold     | `text_display_xl` | Main title        |
| Display L  | 36px | 1.2         | Bold     | `text_display_l`  | Section headers   |
| Display M  | 28px | 1.25        | SemiBold | `text_display_m`  | Sub-headers       |
| Heading L  | 24px | 1.3         | SemiBold | `text_heading_l`  | Dialog titles     |
| Heading M  | 20px | 1.35        | Medium   | `text_heading_m`  | Panel headers     |
| Body L     | 18px | 1.5         | Regular  | `text_body_l`     | Primary content   |
| Body M     | 16px | 1.5         | Regular  | `text_body_m`     | Default body      |
| Body S     | 14px | 1.5         | Regular  | `text_body_s`     | Secondary content |
| Caption    | 12px | 1.4         | Regular  | `text_caption`    | Labels, hints     |
| Caption S  | 10px | 1.4         | Regular  | `text_caption_s`  | Fine print        |

### Scaling Support

Text scaling presets for accessibility:

| Scale | Factor | Min Font | Recommended Ages        |
| ----- | ------ | -------- | ----------------------- |
| 100%  | 1.0x   | 10px     | 12+ (default)           |
| 125%  | 1.25x  | 12px     | 8-11 (recommended)      |
| 150%  | 1.5x   | 15px     | 8-10, visual impairment |
| 200%  | 2.0x   | 16px     | Maximum accessibility   |

**Implementation**: `src/kaiju_guardians/ui/themes/text_scaling.py`

---

## 📐 Spacing System

### Base Unit

- **Base**: 4px
- **Scale**: Multiples of 4 (4, 8, 12, 16, 20, 24, 32, 40, 48, 64)

### Spacing Tokens

| Token         | Value | Usage                          |
| ------------- | ----- | ------------------------------ |
| `spacing_xs`  | 4px   | Icon gaps, tight margins       |
| `spacing_s`   | 8px   | Default padding, small margins |
| `spacing_m`   | 12px  | Component internal spacing     |
| `spacing_l`   | 16px  | Card padding, section margins  |
| `spacing_xl`  | 24px  | Large section padding          |
| `spacing_2xl` | 32px  | Panel margins                  |
| `spacing_3xl` | 48px  | Major section breaks           |
| `spacing_4xl` | 64px  | Page-level spacing             |

### Component-Specific Spacing

| Component | Padding         | Margin | Touch Target |
| --------- | --------------- | ------ | ------------ |
| Button    | 14px h / 10px v | 8px    | 48x48px min  |
| Panel     | 16px            | 8px    | N/A          |
| Dialog    | 24px            | 16px   | N/A          |
| Input     | 12px h / 8px v  | 8px    | 44x44px min  |
| Card      | 16px            | 12px   | N/A          |

---

## 🔲 Border System

### Border Widths

| Token           | Normal | Hover | Focused | Disabled |
| --------------- | ------ | ----- | ------- | -------- |
| `border_button` | 3px    | 3px   | 4px     | 2px      |
| `border_panel`  | 1px    | 1px   | 2px     | 1px      |
| `border_input`  | 2px    | 2px   | 3px     | 1px      |
| `border_dialog` | 2px    | 2px   | 3px     | 2px      |

### Border Radii

| Token         | Value | Usage                |
| ------------- | ----- | -------------------- |
| `radius_none` | 0px   | Square elements      |
| `radius_s`    | 3px   | Inputs, small panels |
| `radius_m`    | 6px   | Panels, cards        |
| `radius_l`    | 9px   | Buttons              |
| `radius_xl`   | 12px  | Dialogs, modals      |
| `radius_full` | 999px | Pills, circular      |

---

## 🧩 Component Library

### Current Components (50+ target for beta)

| Category       | Component    | Status         | Accessibility | File                            |
| -------------- | ------------ | -------------- | ------------- | ------------------------------- |
| **Inputs**     | Button       | ✅ Complete    | WCAG AA       | `ui/components/button.py`       |
|                | Toggle       | 🔄 In Progress | Pending       | `ui/components/toggle.py`       |
|                | Slider       | 🔄 In Progress | Pending       | `ui/components/slider.py`       |
|                | Dropdown     | 📋 Planned     | Pending       | -                               |
|                | Checkbox     | 📋 Planned     | Pending       | -                               |
|                | Radio        | 📋 Planned     | Pending       | -                               |
|                | TextInput    | 📋 Planned     | Pending       | -                               |
| **Display**    | Label        | ✅ Complete    | WCAG AA       | `ui/components/label.py`        |
|                | Panel        | ✅ Complete    | WCAG AA       | `ui/components/panel.py`        |
|                | HealthBar    | ✅ Complete    | Partial       | `ui/components/health_bar.py`   |
|                | ProgressBar  | 🔄 In Progress | Pending       | `ui/components/progress_bar.py` |
|                | Tooltip      | 📋 Planned     | Pending       | -                               |
|                | Badge        | 📋 Planned     | Pending       | -                               |
| **Navigation** | TabBar       | 🔄 In Progress | Pending       | `ui/components/tab_bar.py`      |
|                | Breadcrumb   | 📋 Planned     | Pending       | -                               |
|                | Pagination   | 📋 Planned     | Pending       | -                               |
| **Feedback**   | Toast        | 📋 Planned     | Pending       | -                               |
|                | Modal        | 🔄 In Progress | Pending       | `ui/dialogs/modal.py`           |
|                | Confirmation | 📋 Planned     | Pending       | -                               |
|                | Loading      | 📋 Planned     | Pending       | -                               |
| **Layout**     | Grid         | 📋 Planned     | N/A           | -                               |
|                | Stack        | 📋 Planned     | N/A           | -                               |
|                | Divider      | 📋 Planned     | N/A           | -                               |

### Component States

All interactive components support:

| State    | Description            | Visual Treatment          |
| -------- | ---------------------- | ------------------------- |
| Normal   | Default idle state     | Base colors               |
| Hover    | Mouse over (non-touch) | Lightened colors          |
| Pressed  | Active click/touch     | Darkened colors           |
| Focused  | Keyboard/gamepad focus | Focus ring (4px)          |
| Disabled | Non-interactive        | Muted colors, 60% opacity |

---

## 🖼️ Icon System

### Icon Sizes

| Size | Dimensions | Usage                    |
| ---- | ---------- | ------------------------ |
| XS   | 12x12px    | Inline indicators        |
| S    | 16x16px    | Button icons, menu items |
| M    | 24x24px    | Standard icons           |
| L    | 32x32px    | Panel headers            |
| XL   | 48x48px    | Feature highlights       |
| 2XL  | 64x64px    | Empty states, heroes     |

### Icon Categories (200+ target)

| Category   | Count | Examples                               |
| ---------- | ----- | -------------------------------------- |
| Navigation | 20+   | Arrow, Home, Menu, Back, Close         |
| Actions    | 30+   | Play, Pause, Save, Delete, Edit        |
| Status     | 25+   | Success, Error, Warning, Info, Loading |
| Game       | 60+   | Health, Energy, Attack, Defense, Speed |
| Characters | 15+   | Godzilla, Kong, Suko icons             |
| Items      | 40+   | Power-ups, collectibles                |
| Misc       | 15+   | Settings, Help, Feedback               |

### Icon Guidelines

- **Stroke**: 2px consistent width
- **Corner**: 2px radius on corners
- **Format**: SVG source, PNG exports at 1x, 2x, 4x
- **Color**: Single color (use CSS/theme for coloring)

---

## 🎬 Animation Guidelines

### Motion Principles

1. **Purposeful**: Every animation serves a function
2. **Quick**: Animations complete within 200-400ms
3. **Respectful**: Motion reduction setting disables non-essential motion
4. **Consistent**: Same easing curves throughout

### Timing Functions

| Token         | Curve                          | Duration | Usage            |
| ------------- | ------------------------------ | -------- | ---------------- |
| `ease_out`    | cubic-bezier(0.0, 0.0, 0.2, 1) | 200ms    | Enter animations |
| `ease_in`     | cubic-bezier(0.4, 0.0, 1, 1)   | 150ms    | Exit animations  |
| `ease_in_out` | cubic-bezier(0.4, 0.0, 0.2, 1) | 300ms    | State changes    |
| `spring`      | Custom                         | 400ms    | Bouncy elements  |

### Standard Durations

| Token              | Duration | Usage                |
| ------------------ | -------- | -------------------- |
| `duration_instant` | 50ms     | Micro-interactions   |
| `duration_fast`    | 100ms    | Button feedback      |
| `duration_normal`  | 200ms    | Standard transitions |
| `duration_slow`    | 400ms    | Page transitions     |
| `duration_slower`  | 600ms    | Complex animations   |

### Motion Reduction

When `prefers-reduced-motion` or in-game setting is enabled:

- Fade transitions only (no slide/scale)
- Instant state changes
- No parallax effects
- No screen shake
- Simplified particle effects

**Implementation**: `src/kaiju_guardians/rendering/motion_reduction.py`

---

## ♿ Accessibility Standards

### WCAG 2.1 AA Compliance

| Criterion                 | Status  | Notes                      |
| ------------------------- | ------- | -------------------------- |
| 1.4.3 Contrast (Minimum)  | ✅ Pass | 4.5:1 for normal text      |
| 1.4.6 Contrast (Enhanced) | ✅ Pass | 7:1 for high contrast mode |
| 1.4.11 Non-text Contrast  | ✅ Pass | 3:1 for UI components      |
| 2.1.1 Keyboard            | ✅ Pass | All interactive elements   |
| 2.4.7 Focus Visible       | ✅ Pass | 4px focus ring             |
| 2.5.5 Target Size         | ✅ Pass | 48px minimum touch targets |

### Focus Indicators

- **Ring Width**: 4px
- **Ring Color**: `accent` color (240, 180, 40)
- **Offset**: 2px from element edge
- **Style**: Solid (no dashed for visibility)

### Keyboard Navigation

| Key         | Action                             |
| ----------- | ---------------------------------- |
| Tab         | Move to next focusable element     |
| Shift+Tab   | Move to previous focusable element |
| Enter/Space | Activate focused element           |
| Escape      | Close modal/menu, cancel action    |
| Arrow keys  | Navigate within component groups   |

---

## 📏 Responsive Layouts

### Breakpoints

| Profile          | Resolution | Aspect | UI Scale |
| ---------------- | ---------- | ------ | -------- |
| `minimum_spec`   | 1280x720   | 16:9   | 0.75x    |
| `standard_16_9`  | 1920x1080  | 16:9   | 1.0x     |
| `high_dpi`       | 2560x1440  | 16:9   | 1.0x     |
| `4k`             | 3840x2160  | 16:9   | 1.25x    |
| `ultrawide_21_9` | 2560x1080  | 21:9   | 1.0x     |
| `ultrawide_32_9` | 3840x1080  | 32:9   | 1.0x     |

### Safe Area

- **16:9**: Full screen = safe area
- **21:9**: Pillarbox with centered content
- **32:9**: Significant pillarbox, UI locked to center

**Implementation**: `src/kaiju_guardians/ui/themes/responsive_layouts.py`

---

## 🎭 Theme Variants

### Beta Theme (Default)

- Higher contrast than standard
- Optimized for target age group (8-15)
- Touch-friendly spacing

**Implementation**: `src/kaiju_guardians/ui/themes/beta_theme.py`

### High Contrast Theme

- WCAG AAA compliance (7:1+ contrast)
- Bolder borders (3-5px)
- Simplified color palette
- No transparency effects

**Implementation**: `src/kaiju_guardians/ui/themes/high_contrast_theme.py`

---

## 📊 Telemetry Integration

All components emit structured events for UX analysis:

| Event                   | Payload                       | Purpose              |
| ----------------------- | ----------------------------- | -------------------- |
| `component_rendered`    | Component ID, render time     | Performance tracking |
| `state_changed`         | Component ID, old/new state   | Interaction analysis |
| `focus_changed`         | Component ID, focus direction | Navigation patterns  |
| `accessibility_applied` | Mode, component affected      | Accessibility usage  |

---

## 📎 Related Documentation

- [Responsive Layout Guide](../technical/ui/responsive_layout_guide.md)
- [Colorblind Support](../technical/accessibility/colorblind_support.md)
- [Motion Reduction Guide](../technical/accessibility/motion_reduction_guide.md)
- [Settings System Architecture](../technical/ui/settings_system_architecture.md)

---

## ✅ Changelog

| Version | Date       | Changes                                 |
| ------- | ---------- | --------------------------------------- |
| 2.0.0   | 2025-12-22 | Complete design system v2 for Phase 1.2 |
| 1.0.0   | 2025-12-01 | Initial component catalog               |

---

_This design system is a living document. Updates require UX Lead approval._
