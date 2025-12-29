# ♿ Accessibility Testing Guide for Beta Testers

**Version**: 1.0  
**Last Updated**: 2025-12-23  
**Document ID**: BETA-A11Y-001

---

## 🎯 Purpose

This guide helps beta testers understand, use, and report feedback on Kaiju Guardians' accessibility features. Whether you personally use these features or are testing them on behalf of players with disabilities, your feedback is crucial for making the game accessible to everyone.

---

## 📋 Table of Contents

1. [Why Accessibility Matters](#why-accessibility-matters)
2. [Available Accessibility Features](#available-accessibility-features)
3. [Testing Visual Accessibility](#testing-visual-accessibility)
4. [Testing Audio Accessibility](#testing-audio-accessibility)
5. [Testing Motor/Input Accessibility](#testing-motorinput-accessibility)
6. [Testing Cognitive Accessibility](#testing-cognitive-accessibility)
7. [Screen Reader Compatibility](#screen-reader-compatibility)
8. [Testing Checklist](#testing-checklist)
9. [Reporting Accessibility Issues](#reporting-accessibility-issues)
10. [Accessibility Contacts](#accessibility-contacts)

---

## 🌟 Why Accessibility Matters

Kaiju Guardians is designed for players aged 8-15, but we want everyone to enjoy the game:

- **~300 million** people worldwide have color vision deficiency
- **~430 million** people have disabling hearing loss
- **~2.2 billion** people have visual impairments
- Many players prefer accessibility options regardless of disability

**Our Goal**: Achieve WCAG 2.1 Level AA compliance for all UI elements.

---

## 🎛️ Available Accessibility Features

### Quick Feature Matrix

| Category      | Feature              | Options                                               | Location                           |
| ------------- | -------------------- | ----------------------------------------------------- | ---------------------------------- |
| **Vision**    | Colorblind Modes     | Off, Protanopia, Deuteranopia, Tritanopia, Monochrome | Settings → Accessibility → Vision  |
| **Vision**    | High Contrast        | Off, Dark, Light, Yellow/Black, Green/Black           | Settings → Accessibility → Vision  |
| **Vision**    | Text Scaling         | 100%, 125%, 150%, 200%                                | Settings → Accessibility → Display |
| **Motion**    | Motion Reduction     | Off, Reduced, Minimal                                 | Settings → Accessibility → Motion  |
| **Motion**    | Flash Prevention     | Auto-blocks rapid flashes per WCAG 2.3                | Automatic                          |
| **Audio**     | Subtitles            | On/Off, Size, Background                              | Settings → Accessibility → Audio   |
| **Audio**     | Audio Descriptions   | Off, Key Events, Full                                 | Settings → Accessibility → Audio   |
| **Input**     | Key Remapping        | All actions rebindable                                | Settings → Controls                |
| **Input**     | Hold vs Toggle       | Convert hold inputs to toggles                        | Settings → Controls → Advanced     |
| **Input**     | Auto-Aim             | Off, Light, Medium, Strong                            | Settings → Gameplay                |
| **Cognitive** | Difficulty Modifiers | Multiple independent sliders                          | Settings → Gameplay → Difficulty   |
| **Cognitive** | Hint System          | Off, Subtle, Frequent                                 | Settings → Gameplay → Assistance   |
| **Cognitive** | Pause Anywhere       | Pause during any gameplay                             | ESC key / Start button             |

### Accessing Accessibility Settings

1. **From Main Menu**: Settings → Accessibility
2. **During Gameplay**: Pause (ESC) → Settings → Accessibility
3. **Quick Toggle**: Press **F9** to open accessibility quick-panel
4. **First-Run**: Accessibility prompt appears on first launch

---

## 👁️ Testing Visual Accessibility

### Colorblind Modes

Our colorblind filters use scientifically-accurate algorithms:

| Mode             | Affects                    | Population               |
| ---------------- | -------------------------- | ------------------------ |
| **Protanopia**   | Red-green (red weakness)   | ~1% of males             |
| **Deuteranopia** | Red-green (green weakness) | ~5% of males             |
| **Tritanopia**   | Blue-yellow                | ~0.01% of population     |
| **Monochrome**   | Complete color blindness   | Rare, useful for testing |

#### Filter Modes

- **Simulate**: See as colorblind users see (for testing)
- **Daltonize**: Adjust colors to improve distinction
- **Hybrid**: Combination of both approaches

#### What to Test

- [ ] Enable each colorblind mode one at a time
- [ ] Verify UI elements remain distinguishable
- [ ] Check enemy health bars (colors should have patterns too)
- [ ] Test puzzle elements that use color coding
- [ ] Verify text remains readable against backgrounds
- [ ] Check that icons have shape differences, not just color

#### Known Colorblind-Sensitive Areas

| Element         | Location         | Colors Used           | Alternative Indicator     |
| --------------- | ---------------- | --------------------- | ------------------------- |
| Health Bar      | HUD              | Red → Green gradient  | Also uses fill percentage |
| Element Types   | Combat           | Red/Blue/Green/Yellow | Icon shapes differ        |
| Puzzle Crystals | Temple of Titans | Color coded           | Pattern overlays added    |
| Team Indicators | Co-op            | Player colors         | Numbered markers          |

---

### High Contrast Modes

Four high contrast themes are available:

| Theme            | Background      | Text             | Best For              |
| ---------------- | --------------- | ---------------- | --------------------- |
| **Dark**         | Black (#000000) | White (#FFFFFF)  | Low vision, night use |
| **Light**        | White (#FFFFFF) | Black (#000000)  | Bright environments   |
| **Yellow/Black** | Black (#000000) | Yellow (#FFFF00) | Cataracts, low vision |
| **Green/Black**  | Black (#000000) | Green (#00FF00)  | Yellow sensitivity    |

#### What to Test

- [ ] Enable each contrast theme
- [ ] Verify all text is readable (7:1 contrast minimum)
- [ ] Check that buttons and interactive elements are obvious
- [ ] Test focus indicators (should be clearly visible)
- [ ] Verify menus are navigable
- [ ] Check gameplay remains playable
- [ ] Test combinations with colorblind modes

#### Potential Issues to Report

- Text that becomes unreadable
- Elements that disappear against backgrounds
- Focus indicators that are hard to see
- Buttons without clear borders
- Images/icons that lose meaning

---

### Text Scaling

Text can be scaled from 100% to 200%:

| Scale | Body Text | Headings | Use Case                     |
| ----- | --------- | -------- | ---------------------------- |
| 100%  | 16px min  | 18px min | Standard                     |
| 125%  | 20px      | 23px     | Slight magnification         |
| 150%  | 24px      | 27px     | Moderate magnification       |
| 200%  | 32px      | 36px     | Maximum magnification (WCAG) |

#### What to Test

- [ ] Set text to 200% scale
- [ ] Verify no text is truncated (cut off with "...")
- [ ] Check that UI layouts adjust properly
- [ ] Verify buttons don't overlap
- [ ] Test menu scrolling if needed
- [ ] Ensure tooltips remain readable
- [ ] Check HUD elements at all scales

#### Areas Prone to Layout Issues

- Settings menu labels
- Dialogue boxes with long text
- Button labels
- Tooltip content
- Tutorial prompts
- Combat HUD

---

## 🔊 Testing Audio Accessibility

### Subtitles & Captions

| Setting            | Options            | Description              |
| ------------------ | ------------------ | ------------------------ |
| Subtitles          | On/Off             | Show spoken dialogue     |
| Caption Size       | Small/Medium/Large | Text size                |
| Caption Background | Off/Dim/Solid      | Background opacity       |
| Speaker Labels     | On/Off             | Show who is speaking     |
| Sound Indicators   | On/Off             | [EXPLOSION], [FOOTSTEPS] |

#### What to Test

- [ ] Enable subtitles at all sizes
- [ ] Verify timing syncs with dialogue
- [ ] Check background doesn't obscure gameplay
- [ ] Test speaker labels accuracy
- [ ] Verify sound indicators for:
  - [ ] Combat sounds (attacks, impacts)
  - [ ] Environmental sounds (doors, traps)
  - [ ] Alert sounds (low health, incoming attack)
  - [ ] Music cues (danger, victory)

---

### Audio Descriptions

For players who are blind or have low vision:

- **Key Events Only**: Major story moments, boss introductions
- **Full Descriptions**: Detailed environmental and action narration

#### What to Test (if enabled)

- [ ] Audio descriptions don't overlap dialogue
- [ ] Timing allows comprehension
- [ ] Content is accurate and helpful
- [ ] Volume balances with other audio

---

### Audio Balance

Test these settings at extremes:

- [ ] Master volume at 0% (should still be playable via subtitles/visual cues)
- [ ] Music off, SFX only
- [ ] SFX off, Music only
- [ ] Dialogue volume higher than other audio

---

## 🎮 Testing Motor/Input Accessibility

### Input Remapping

All actions can be rebound:

| Action Category | Default Key | Default Controller |
| --------------- | ----------- | ------------------ |
| Movement        | WASD        | Left Stick         |
| Camera          | Mouse       | Right Stick        |
| Primary Attack  | Left Click  | X / Square         |
| Special Attack  | Right Click | Y / Triangle       |
| Jump            | Space       | A / Cross          |
| Dodge           | Shift       | B / Circle         |
| Interact        | E           | RB / R1            |
| Pause           | ESC         | Start / Options    |

#### What to Test

- [ ] Remap each action to different keys
- [ ] Test non-standard layouts (one-handed, foot pedals)
- [ ] Verify remapped actions appear correctly in tutorials
- [ ] Check for conflicts when rebinding
- [ ] Test controller + keyboard simultaneously

---

### Hold vs Toggle

Convert hold-to-action inputs to toggle:

| Action        | Default     | Toggle Mode                      |
| ------------- | ----------- | -------------------------------- |
| Sprint        | Hold Shift  | Press once to start/stop         |
| Aim           | Hold RMB    | Press once to enter/exit         |
| Charge Attack | Hold button | Press to start, press to release |

#### What to Test

- [ ] Enable toggle mode for each available action
- [ ] Verify actions work correctly
- [ ] Test cancellation (can you stop a toggle action?)
- [ ] Check visual indicators show toggle state

---

### Auto-Aim Assist

| Level  | Behavior                                       |
| ------ | ---------------------------------------------- |
| Off    | No assistance                                  |
| Light  | Subtle cursor magnetism to targets             |
| Medium | Automatic target acquisition, manual switching |
| Strong | Lock-on with generous aim tolerance            |

#### What to Test

- [ ] Test each level in combat
- [ ] Verify target switching works
- [ ] Check that wrong targets aren't selected
- [ ] Test with controller and mouse separately

---

### Additional Motor Features

- [ ] **One-button mode**: Test if complex combos have simple alternatives
- [ ] **Time extension**: Test if QTEs have extended time options
- [ ] **Auto-run**: Verify if available
- [ ] **Controller deadzone**: Test with worn controllers

---

## 🧠 Testing Cognitive Accessibility

### Difficulty Modifiers

Independent adjustable sliders:

| Modifier       | Range               | Default | Effect                   |
| -------------- | ------------------- | ------- | ------------------------ |
| Enemy Damage   | 0-200%              | 100%    | How much damage you take |
| Player Damage  | 50-200%             | 100%    | How much damage you deal |
| Timing Windows | 0.5x-2x             | 1x      | Time for dodges, parries |
| Puzzle Hints   | Off/Subtle/Frequent | Subtle  | How often hints appear   |
| Resource Drops | 50-200%             | 100%    | Health, energy drops     |

#### What to Test

- [ ] Set easiest settings, complete a zone
- [ ] Set hardest settings, verify challenge
- [ ] Test each modifier independently
- [ ] Verify hints don't spoil solutions
- [ ] Check that changes persist between sessions

---

### Hint System

Three levels of hint assistance:

- **Off**: No automatic hints
- **Subtle**: Hints after 2+ minutes of no progress
- **Frequent**: Hints after 30 seconds, more detailed

#### What to Test

- [ ] Test each hint level in puzzles
- [ ] Verify hints are helpful but not spoilers
- [ ] Check hint timing is appropriate
- [ ] Test skipping hints

---

### Clear Objectives

Features that help track goals:

- [ ] **Objective markers**: Visible on screen and minimap
- [ ] **Objective list**: Press TAB to see current goals
- [ ] **Waypoint system**: Set custom markers
- [ ] **Recent actions**: "What did I do last?" reminder

#### What to Test

- [ ] Verify markers are visible
- [ ] Test objective list accuracy
- [ ] Check waypoints work correctly
- [ ] Verify "last action" summary is accurate

---

### Tutorial System

Tutorial features include:

- **Interactive prompts** that highlight UI elements
- **Repeatable tutorials** via Help menu
- **Practice mode** for combat mechanics

#### What to Test

- [ ] Complete tutorial as a new player would
- [ ] Verify instructions are clear
- [ ] Test re-accessing tutorials later
- [ ] Check that prompts dismiss properly

---

## 🖥️ Screen Reader Compatibility

**Note**: Screen reader support is in development. Testing feedback is especially valuable.

### Supported Screen Readers

| Screen Reader | Platform | Status     |
| ------------- | -------- | ---------- |
| NVDA          | Windows  | 🔄 Testing |
| JAWS          | Windows  | 🔄 Testing |
| VoiceOver     | macOS    | 🔄 Testing |
| Orca          | Linux    | 🔄 Testing |

### What to Test (if you use a screen reader)

- [ ] Menu navigation announces correctly
- [ ] Button labels are read accurately
- [ ] Focus order makes sense
- [ ] Dialog content is accessible
- [ ] Game state changes are announced

### Reporting Screen Reader Issues

Include in your report:

- Screen reader name and version
- What was expected to be read
- What was actually read (or silence)
- Steps to reproduce

---

## ✅ Testing Checklist

### Quick Test (15 minutes)

Minimum testing for each session:

- [ ] **Colorblind**: Enable Deuteranopia, play for 5 minutes
- [ ] **Text Scaling**: Set to 150%, navigate all menus
- [ ] **High Contrast**: Enable Dark mode, check readability
- [ ] **Motion Reduction**: Enable Reduced, verify animations

### Standard Test (45 minutes)

More comprehensive single-feature tests:

- [ ] Test ALL colorblind modes (5 min each)
- [ ] Test ALL high contrast themes (3 min each)
- [ ] Test ALL text scales (3 min each)
- [ ] Test ALL motion reduction levels (3 min each)
- [ ] Test input remapping (5 min)
- [ ] Test difficulty modifiers (5 min)

### Combination Tests (30 minutes)

Test features together:

- [ ] Colorblind + High Contrast (most common combination)
- [ ] Text Scaling 200% + High Contrast
- [ ] Motion Reduction + Colorblind
- [ ] All accessibility features at once

### Edge Cases

- [ ] Toggle features on/off rapidly
- [ ] Change settings mid-gameplay
- [ ] Change settings in different menus
- [ ] Exit game with unsaved accessibility changes

---

## 📝 Reporting Accessibility Issues

### Issue Severity for Accessibility

| Severity        | Impact                          | Example                              |
| --------------- | ------------------------------- | ------------------------------------ |
| 🔴 **Critical** | Feature unusable, no workaround | Screen reader reads nothing          |
| 🟠 **High**     | Feature severely impaired       | Text unreadable at 200% scale        |
| 🟡 **Medium**   | Feature partially works         | Some colors indistinguishable        |
| 🟢 **Low**      | Minor issue, polish needed      | Slight contrast improvement possible |

### Required Information for A11Y Reports

Please include:

1. **Feature tested**: e.g., "Colorblind Mode - Deuteranopia"
2. **Setting value**: e.g., "Text Scale: 150%"
3. **Location in game**: e.g., "Settings menu, Crystal Caverns zone"
4. **Expected behavior**: What should happen
5. **Actual behavior**: What actually happened
6. **Impact**: How does this affect usability?
7. **Screenshot**: If visual issue

### Example Accessibility Report

```
Category: Accessibility Issue
Feature: Text Scaling
Setting: 200% scale

Location: Settings → Audio menu

Expected: All text labels should be fully visible without truncation

Actual: "Background Music Volume" label is cut off, showing as "Background Musi..."

Impact: MEDIUM - Users can still identify the slider by position,
        but the label is incomplete

Screenshot: [attached]
```

### Accessibility-Specific Contact

For urgent accessibility issues or to discuss accessibility needs:

**Email**: `accessibility@kaijuguardians.com`  
**Response Time**: 24-48 hours  
**Discord**: `#beta-accessibility` channel

---

## 🔧 Troubleshooting Accessibility Features

### Settings Won't Save

1. Check write permissions for `%APPDATA%\KaijuGuardians\`
2. Exit game via main menu (not Alt+F4)
3. Try resetting to defaults, then re-enable

### Colorblind Filters Look Wrong

1. Verify monitor calibration
2. Check if HDR is interfering
3. Try "Simulate" mode first to verify the filter applies
4. Check if graphics driver color adjustments conflict

### Text Still Too Small

1. Verify text scale is applied (check settings menu itself)
2. Check Windows/macOS display scaling isn't conflicting
3. Try 200% scale as test
4. Report specific elements that don't scale

### High Contrast Missing Elements

1. Try different contrast themes
2. Disable conflicting accessibility features temporarily
3. Report which elements are affected

### Screen Reader Not Working

1. Launch screen reader before the game
2. Try running game windowed (not fullscreen)
3. Check that other applications work with your screen reader
4. Report specific menus/elements

---

## 📚 Additional Resources

### External Accessibility References

- [Web Content Accessibility Guidelines (WCAG) 2.1](https://www.w3.org/WAI/WCAG21/quickref/)
- [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/)
- [Xbox Accessibility Guidelines](https://docs.microsoft.com/gaming/accessibility/)
- [Color Oracle (Colorblind Simulator)](https://colororacle.org/)

### In-Game Help

- **F1**: Open in-game help
- **F9**: Quick accessibility panel
- **Help Menu**: Main Menu → Help → Accessibility

---

## 📞 Accessibility Contacts

| Type                 | Contact                                                       | Response Time   |
| -------------------- | ------------------------------------------------------------- | --------------- |
| General A11Y Issues  | `accessibility@kaijuguardians.com`                            | 24-48 hours     |
| Screen Reader Issues | `accessibility@kaijuguardians.com` (subject: Screen Reader)   | 24-48 hours     |
| Discord Discussion   | `#beta-accessibility`                                         | Community-based |
| Emergency (blocking) | `beta-support@kaijuguardians.com` + `[A11Y-CRITICAL]` subject | Same day        |

---

## 📄 Document Information

| Field            | Value                                          |
| ---------------- | ---------------------------------------------- |
| **Document ID**  | BETA-A11Y-001                                  |
| **Version**      | 1.0                                            |
| **Created**      | 2025-12-23                                     |
| **Last Updated** | 2025-12-23                                     |
| **Author**       | Accessibility Specialist / QA Team             |
| **Status**       | Active                                         |
| **Format**       | Plain text compatible (screen-reader friendly) |

---

_Your accessibility feedback makes gaming better for everyone. Thank you for helping us build an inclusive experience!_

**Test Accessibly, Guardian! ♿🦖**
