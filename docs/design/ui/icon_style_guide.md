# Icon Style Guide

**Document Version**: 1.0.0  
**Created**: December 23, 2025 @ 14:45 UTC  
**Status**: 🟡 In Development  
**Last Updated**: December 23, 2025  
**Owner**: UX/UI Team  
**Related**: [Design System v2.0](./design_system_v2.md)

---

## 📋 Executive Summary

This document defines the complete visual specifications, naming conventions, and usage guidelines for the **Kaiju Guardians** icon library. The icon system comprises **192 icons** across 7 categories, designed for consistency, accessibility, and performance.

### Icon Library Goals

- **Consistency**: Unified visual style matching Design System v2.0
- **Accessibility**: WCAG 2.1 AA compliance (4.5:1 contrast minimum)
- **Scalability**: Vector-based sources (SVG) with rasterized exports
- **Performance**: Optimized file sizes for 60 FPS rendering
- **Flexibility**: Multiple color variants for theming support

---

## 🎨 Visual Specifications

### Stroke Width

| Context       | Stroke Width | Usage                        |
| ------------- | ------------ | ---------------------------- |
| Standard      | 2px          | Most icons at 24px+          |
| Fine detail   | 1.5px        | Internal details, 16px icons |
| Bold/Emphasis | 3px          | Emphasis states, 48px+ icons |

**Rule**: Maintain consistent stroke width within each icon. Do not mix 2px and 3px strokes in the same icon.

### Corner Radius

| Element Type   | Radius | Notes                         |
| -------------- | ------ | ----------------------------- |
| External edges | 2px    | Outer bounding shapes         |
| Internal edges | 1px    | Inner details and cutouts     |
| Sharp corners  | 0px    | Arrows, pointers, directional |

### Optical Grid

All icons are designed on a consistent optical grid:

```
┌────────────────────────┐
│  ┌──────────────────┐  │
│  │                  │  │ ← 2px padding (safe zone)
│  │    Icon Area     │  │
│  │    (20x20px)     │  │ ← Active drawing area
│  │                  │  │
│  └──────────────────┘  │
└────────────────────────┘
        24x24px
```

- **Safe Zone**: 2px padding on all sides (8.3% of icon size)
- **Active Area**: 83.3% of total icon dimension
- **Alignment**: Icons should be optically centered, not mathematically centered

### Pixel Alignment

- All strokes must align to pixel boundaries at 24x24px
- Avoid half-pixel positioning (causes anti-aliasing blur)
- Use even stroke widths (2px, not 1.5px) for crisp rendering

---

## 📐 Icon Sizes

### Standard Size Scale

| Size Token | Dimensions | Usage                             | Min Stroke |
| ---------- | ---------- | --------------------------------- | ---------- |
| `icon_xs`  | 12x12px    | Inline indicators, badges         | 1.5px      |
| `icon_s`   | 16x16px    | Menu items, secondary actions     | 1.5px      |
| `icon_m`   | 24x24px    | **Standard size**, buttons, HUD   | 2px        |
| `icon_l`   | 32x32px    | Panel headers, feature highlights | 2px        |
| `icon_xl`  | 48x48px    | Primary actions, dialog icons     | 2.5px      |
| `icon_2xl` | 64x64px    | Empty states, hero icons          | 3px        |
| `icon_3xl` | 128x128px  | Loading screens, splash elements  | 4px        |

### Export Requirements

Each icon must be exported at the following densities:

| Density | Scale | Suffix | Usage               |
| ------- | ----- | ------ | ------------------- |
| 1x      | 1.0   | (none) | Standard displays   |
| 2x      | 2.0   | `@2x`  | High-DPI displays   |
| 4x      | 4.0   | `@4x`  | 4K displays, future |

**Example**: `arrow_left.png`, `arrow_left@2x.png`, `arrow_left@4x.png`

---

## 🎨 Color Specifications

### Primary Color Variants

All icons must be provided in the following color variants:

| Variant | Foreground Color   | Background Usage  | Token           |
| ------- | ------------------ | ----------------- | --------------- |
| Default | `#FFFFFF` (white)  | Dark backgrounds  | `icon_default`  |
| Light   | `#101820` (dark)   | Light backgrounds | `icon_light`    |
| Dark    | `#B8C4D0` (gray)   | Disabled states   | `icon_disabled` |
| Primary | `#1E5AB4` (blue)   | Accent/emphasis   | `icon_primary`  |
| Accent  | `#F0B428` (gold)   | Highlights        | `icon_accent`   |
| Success | `#00AA78` (green)  | Positive states   | `icon_success`  |
| Error   | `#D23C3C` (red)    | Error states      | `icon_error`    |
| Warning | `#FFC107` (yellow) | Warning states    | `icon_warning`  |

### High Contrast Variants

| Variant       | Foreground | Background | Contrast Ratio |
| ------------- | ---------- | ---------- | -------------- |
| High Contrast | `#FFFFFF`  | `#000000`  | 21:1           |
| High Contrast | `#000000`  | `#FFFFFF`  | 21:1           |

### Colorblind-Safe Variants

Icons that convey meaning through color must include pattern or shape differentiation:

| Condition    | Accommodation                                  |
| ------------ | ---------------------------------------------- |
| Protanopia   | Use blue (#1E5AB4) instead of red              |
| Deuteranopia | Use blue (#1E5AB4) instead of green            |
| Tritanopia   | Use magenta (#BA68C8) instead of yellow        |
| Monochrome   | Include shape/pattern to differentiate meaning |

---

## 📁 File Organization

### Directory Structure

```
assets/art/ui/icons/
├── navigation/          # 20 icons - Navigation and wayfinding
│   ├── svg/            # Source SVG files
│   ├── png/            # Rasterized exports
│   │   ├── 1x/
│   │   ├── 2x/
│   │   └── 4x/
│   └── variants/       # Color variants
│       ├── default/
│       ├── light/
│       ├── high_contrast/
│       └── colorblind/
├── actions/             # 30 icons - User actions
├── status/              # 25 icons - Status indicators
├── game/                # 60 icons - Gameplay elements
├── characters/          # 15 icons - Character-related
├── items/               # 27 icons - Items and collectibles
└── misc/                # 15 icons - Miscellaneous
```

### Naming Conventions

#### Base Naming Pattern

```
{category}_{name}[_{variant}][_{state}].{ext}
```

| Component | Format     | Example                   |
| --------- | ---------- | ------------------------- |
| Category  | lowercase  | `nav`, `action`, `status` |
| Name      | snake_case | `arrow_left`, `play`      |
| Variant   | lowercase  | `_light`, `_disabled`     |
| State     | lowercase  | `_hover`, `_pressed`      |
| Extension | lowercase  | `.svg`, `.png`            |

#### Examples

```
nav_arrow_left.svg
nav_arrow_left.png
nav_arrow_left@2x.png
nav_arrow_left_light.png
nav_arrow_left_disabled.png
action_play.svg
status_health_full.svg
game_attack_melee.svg
char_godzilla_portrait.svg
item_powerup_shield.svg
```

### Metadata Files

Each category directory should contain an `_index.json` file:

```json
{
  "category": "navigation",
  "icon_count": 20,
  "version": "1.0.0",
  "last_updated": "2025-12-23T14:45:00Z",
  "icons": [
    {
      "id": "nav_arrow_left",
      "name": "Arrow Left",
      "description": "Left navigation arrow",
      "keywords": ["back", "previous", "left", "arrow"],
      "sizes": [12, 16, 24, 32, 48, 64, 128],
      "variants": ["default", "light", "disabled", "high_contrast"],
      "accessibility": {
        "screen_reader_label": "Navigate left",
        "colorblind_safe": true
      }
    }
  ]
}
```

---

## 📋 Icon Inventory

### Category: Navigation (20 icons) - HIGH Priority

| ID  | Name          | Description               | Keywords                     |
| --- | ------------- | ------------------------- | ---------------------------- |
| N01 | arrow_up      | Upward navigation arrow   | up, north, ascend            |
| N02 | arrow_down    | Downward navigation arrow | down, south, descend         |
| N03 | arrow_left    | Left navigation arrow     | left, west, back, previous   |
| N04 | arrow_right   | Right navigation arrow    | right, east, forward, next   |
| N05 | chevron_up    | Upward chevron            | expand, up, collapse         |
| N06 | chevron_down  | Downward chevron          | collapse, down, expand       |
| N07 | chevron_left  | Left chevron              | back, previous               |
| N08 | chevron_right | Right chevron             | forward, next                |
| N09 | home          | Home/main menu            | home, main, start            |
| N10 | menu          | Hamburger menu            | menu, navigation, options    |
| N11 | close         | Close/dismiss             | close, x, dismiss, cancel    |
| N12 | back          | Back navigation           | back, return, previous       |
| N13 | forward       | Forward navigation        | forward, next, advance       |
| N14 | refresh       | Refresh/reload            | refresh, reload, sync        |
| N15 | expand        | Expand/fullscreen         | expand, fullscreen, maximize |
| N16 | collapse      | Collapse/minimize         | collapse, minimize, shrink   |
| N17 | external_link | External link indicator   | external, link, new window   |
| N18 | scroll_top    | Scroll to top             | top, scroll, beginning       |
| N19 | scroll_bottom | Scroll to bottom          | bottom, scroll, end          |
| N20 | breadcrumb    | Breadcrumb navigation     | breadcrumb, path, trail      |

### Category: Actions (30 icons) - HIGH Priority

| ID  | Name      | Description          | Keywords                    |
| --- | --------- | -------------------- | --------------------------- |
| A01 | play      | Play/start           | play, start, begin          |
| A02 | pause     | Pause                | pause, hold, wait           |
| A03 | stop      | Stop                 | stop, end, halt             |
| A04 | restart   | Restart/retry        | restart, retry, again       |
| A05 | save      | Save                 | save, store, disk           |
| A06 | load      | Load                 | load, open, restore         |
| A07 | delete    | Delete/remove        | delete, remove, trash       |
| A08 | edit      | Edit/modify          | edit, modify, pencil        |
| A09 | copy      | Copy                 | copy, duplicate             |
| A10 | paste     | Paste                | paste, clipboard            |
| A11 | cut       | Cut                  | cut, scissors               |
| A12 | undo      | Undo                 | undo, revert, back          |
| A13 | redo      | Redo                 | redo, forward               |
| A14 | search    | Search               | search, find, magnify       |
| A15 | filter    | Filter               | filter, sort, funnel        |
| A16 | sort_asc  | Sort ascending       | sort, ascending, a-z        |
| A17 | sort_desc | Sort descending      | sort, descending, z-a       |
| A18 | zoom_in   | Zoom in              | zoom, magnify, enlarge      |
| A19 | zoom_out  | Zoom out             | zoom, shrink, reduce        |
| A20 | download  | Download             | download, save, export      |
| A21 | upload    | Upload               | upload, import, send        |
| A22 | share     | Share                | share, send, social         |
| A23 | print     | Print                | print, output               |
| A24 | settings  | Settings/preferences | settings, config, gear, cog |
| A25 | help      | Help/support         | help, support, question     |
| A26 | info      | Information          | info, about, details        |
| A27 | lock      | Lock/secure          | lock, secure, password      |
| A28 | unlock    | Unlock               | unlock, open, unsecure      |
| A29 | mute      | Mute audio           | mute, silent, volume off    |
| A30 | unmute    | Unmute audio         | unmute, sound, volume on    |

### Category: Status (25 icons) - HIGH Priority

| ID  | Name               | Description             | Keywords                    |
| --- | ------------------ | ----------------------- | --------------------------- |
| S01 | success            | Success/complete        | success, check, complete    |
| S02 | error              | Error/failed            | error, fail, x              |
| S03 | warning            | Warning/caution         | warning, caution, alert     |
| S04 | info_status        | Information notice      | info, notice, information   |
| S05 | loading            | Loading spinner         | loading, spinner, wait      |
| S06 | progress           | Progress indicator      | progress, loading, percent  |
| S07 | pending            | Pending/waiting         | pending, wait, queue        |
| S08 | syncing            | Syncing/updating        | sync, update, refresh       |
| S09 | offline            | Offline status          | offline, disconnected       |
| S10 | online             | Online status           | online, connected           |
| S11 | new                | New/unread              | new, unread, fresh          |
| S12 | updated            | Updated/modified        | updated, changed, modified  |
| S13 | favorite           | Favorite/starred        | favorite, star, like        |
| S14 | favorite_outline   | Favorite outline        | favorite, star, unstarred   |
| S15 | notification       | Notification            | notification, bell, alert   |
| S16 | notification_badge | Notification with badge | notification, unread, badge |
| S17 | achievement        | Achievement unlocked    | achievement, trophy, unlock |
| S18 | locked             | Locked/unavailable      | locked, unavailable, closed |
| S19 | unlocked           | Unlocked/available      | unlocked, available, open   |
| S20 | verified           | Verified/trusted        | verified, trusted, check    |
| S21 | unverified         | Unverified              | unverified, untrusted       |
| S22 | hidden             | Hidden/invisible        | hidden, invisible, eye off  |
| S23 | visible            | Visible/shown           | visible, shown, eye         |
| S24 | battery_full       | Battery full            | battery, power, full        |
| S25 | battery_low        | Battery low             | battery, power, low         |

### Category: Game (60 icons) - MEDIUM Priority

| ID  | Name           | Description        | Keywords                   |
| --- | -------------- | ------------------ | -------------------------- |
| G01 | health_full    | Full health        | health, heart, full, hp    |
| G02 | health_half    | Half health        | health, heart, half        |
| G03 | health_empty   | Empty health       | health, heart, empty, dead |
| G04 | health_plus    | Health pickup      | health, heal, restore      |
| G05 | energy_full    | Full energy        | energy, mana, full         |
| G06 | energy_half    | Half energy        | energy, mana, half         |
| G07 | energy_empty   | Empty energy       | energy, mana, empty        |
| G08 | energy_plus    | Energy pickup      | energy, restore            |
| G09 | shield_full    | Full shield        | shield, defense, full      |
| G10 | shield_half    | Half shield        | shield, defense, half      |
| G11 | shield_empty   | Empty shield       | shield, defense, empty     |
| G12 | attack_melee   | Melee attack       | attack, melee, punch, hit  |
| G13 | attack_ranged  | Ranged attack      | attack, ranged, projectile |
| G14 | attack_special | Special attack     | attack, special, ultimate  |
| G15 | defense        | Defense stat       | defense, armor, protect    |
| G16 | speed          | Speed stat         | speed, fast, agility       |
| G17 | strength       | Strength stat      | strength, power, might     |
| G18 | experience     | Experience points  | xp, experience, level      |
| G19 | level_up       | Level up indicator | level, up, upgrade         |
| G20 | skill_point    | Skill point        | skill, point, ability      |
| G21 | combo          | Combo counter      | combo, chain, multiplier   |
| G22 | critical_hit   | Critical hit       | critical, crit, damage     |
| G23 | miss           | Miss/dodge         | miss, dodge, evade         |
| G24 | block          | Block/parry        | block, parry, guard        |
| G25 | stun           | Stunned status     | stun, daze, dizzy          |
| G26 | poison         | Poisoned status    | poison, toxic, dot         |
| G27 | burn           | Burning status     | burn, fire, dot            |
| G28 | freeze         | Frozen status      | freeze, ice, cold          |
| G29 | buff           | Buff/enhancement   | buff, enhance, boost       |
| G30 | debuff         | Debuff/weakness    | debuff, weaken, reduce     |
| G31 | timer          | Timer/countdown    | timer, time, countdown     |
| G32 | waypoint       | Waypoint marker    | waypoint, marker, target   |
| G33 | objective      | Objective marker   | objective, goal, mission   |
| G34 | quest          | Quest indicator    | quest, mission, task       |
| G35 | minimap        | Minimap            | minimap, map, radar        |
| G36 | compass        | Compass            | compass, direction, north  |
| G37 | inventory      | Inventory          | inventory, bag, items      |
| G38 | equipment      | Equipment          | equipment, gear, loadout   |
| G39 | ability_slot   | Ability slot       | ability, slot, skill       |
| G40 | cooldown       | Cooldown indicator | cooldown, wait, timer      |
| G41 | damage_number  | Damage number pop  | damage, number, hit        |
| G42 | heal_number    | Heal number pop    | heal, number, restore      |
| G43 | coin           | Currency/coin      | coin, gold, currency       |
| G44 | gem            | Premium currency   | gem, premium, currency     |
| G45 | star           | Star rating        | star, rating, score        |
| G46 | trophy         | Trophy/achievement | trophy, achievement, award |
| G47 | medal          | Medal              | medal, award, rank         |
| G48 | rank           | Rank indicator     | rank, tier, level          |
| G49 | pvp            | PvP indicator      | pvp, versus, battle        |
| G50 | coop           | Co-op indicator    | coop, team, multiplayer    |
| G51 | boss           | Boss indicator     | boss, enemy, strong        |
| G52 | enemy          | Enemy indicator    | enemy, hostile, danger     |
| G53 | ally           | Ally indicator     | ally, friend, team         |
| G54 | npc            | NPC indicator      | npc, character, talk       |
| G55 | interaction    | Interaction prompt | interact, action, prompt   |
| G56 | loot           | Loot/drop          | loot, drop, reward         |
| G57 | chest          | Treasure chest     | chest, treasure, reward    |
| G58 | portal         | Portal/teleport    | portal, teleport, warp     |
| G59 | save_point     | Save point         | save, checkpoint           |
| G60 | respawn        | Respawn point      | respawn, revive, restart   |

### Category: Characters (15 icons) - MEDIUM Priority

| ID  | Name              | Description       | Keywords               |
| --- | ----------------- | ----------------- | ---------------------- |
| C01 | godzilla_portrait | Godzilla portrait | godzilla, kaiju, main  |
| C02 | kong_portrait     | Kong portrait     | kong, ape, character   |
| C03 | suko_portrait     | Suko portrait     | suko, kaiju, character |
| C04 | player_generic    | Generic player    | player, avatar, user   |
| C05 | enemy_generic     | Generic enemy     | enemy, hostile, foe    |
| C06 | boss_generic      | Generic boss      | boss, powerful, enemy  |
| C07 | npc_friendly      | Friendly NPC      | npc, friendly, ally    |
| C08 | npc_merchant      | Merchant NPC      | merchant, shop, trade  |
| C09 | npc_quest         | Quest giver NPC   | quest, mission, giver  |
| C10 | team_icon         | Team/party icon   | team, party, group     |
| C11 | class_warrior     | Warrior class     | warrior, melee, tank   |
| C12 | class_ranger      | Ranger class      | ranger, ranged, archer |
| C13 | class_mage        | Mage class        | mage, magic, caster    |
| C14 | class_support     | Support class     | support, healer, buff  |
| C15 | profile           | Profile/account   | profile, account, user |

### Category: Items (27 icons) - MEDIUM Priority

| ID  | Name                | Description            | Keywords                   |
| --- | ------------------- | ---------------------- | -------------------------- |
| I01 | powerup_health      | Health power-up        | powerup, health, heal      |
| I02 | powerup_energy      | Energy power-up        | powerup, energy, mana      |
| I03 | powerup_shield      | Shield power-up        | powerup, shield, defense   |
| I04 | powerup_speed       | Speed power-up         | powerup, speed, fast       |
| I05 | powerup_strength    | Strength power-up      | powerup, strength, power   |
| I06 | powerup_invincible  | Invincibility power-up | powerup, invincible, god   |
| I07 | consumable_potion   | Health potion          | potion, consumable, heal   |
| I08 | consumable_elixir   | Energy elixir          | elixir, consumable, energy |
| I09 | consumable_antidote | Antidote               | antidote, cure, poison     |
| I10 | weapon_sword        | Sword weapon           | weapon, sword, melee       |
| I11 | weapon_hammer       | Hammer weapon          | weapon, hammer, crush      |
| I12 | weapon_bow          | Bow weapon             | weapon, bow, ranged        |
| I13 | weapon_staff        | Staff weapon           | weapon, staff, magic       |
| I14 | armor_helmet        | Helmet armor           | armor, helmet, head        |
| I15 | armor_chest         | Chest armor            | armor, chest, body         |
| I16 | armor_gloves        | Glove armor            | armor, gloves, hands       |
| I17 | armor_boots         | Boot armor             | armor, boots, feet         |
| I18 | accessory_ring      | Ring accessory         | accessory, ring, finger    |
| I19 | accessory_amulet    | Amulet accessory       | accessory, amulet, neck    |
| I20 | collectible_crystal | Crystal collectible    | collectible, crystal, gem  |
| I21 | collectible_orb     | Orb collectible        | collectible, orb, sphere   |
| I22 | collectible_shard   | Shard collectible      | collectible, shard, piece  |
| I23 | key_normal          | Normal key             | key, unlock, access        |
| I24 | key_master          | Master key             | key, master, unlock        |
| I25 | scroll              | Scroll item            | scroll, document, read     |
| I26 | map_item            | Map item               | map, navigation, location  |
| I27 | gift                | Gift/reward box        | gift, reward, present      |

### Category: Miscellaneous (15 icons) - LOW Priority

| ID  | Name          | Description        | Keywords                    |
| --- | ------------- | ------------------ | --------------------------- |
| M01 | feedback      | Feedback           | feedback, comment, rate     |
| M02 | bug_report    | Bug report         | bug, report, issue          |
| M03 | screenshot    | Screenshot         | screenshot, capture, image  |
| M04 | record        | Record/replay      | record, replay, video       |
| M05 | controller    | Controller         | controller, gamepad, input  |
| M06 | keyboard      | Keyboard           | keyboard, input, keys       |
| M07 | mouse         | Mouse              | mouse, cursor, input        |
| M08 | touch         | Touch input        | touch, tap, gesture         |
| M09 | language      | Language selection | language, locale, translate |
| M10 | accessibility | Accessibility      | accessibility, a11y, wcag   |
| M11 | theme         | Theme selection    | theme, dark, light          |
| M12 | volume        | Volume control     | volume, sound, audio        |
| M13 | brightness    | Brightness         | brightness, display, light  |
| M14 | fullscreen    | Fullscreen toggle  | fullscreen, screen, expand  |
| M15 | credits       | Credits            | credits, about, team        |

---

## ✅ Quality Checklist

### Per-Icon Checklist

Before finalizing any icon, verify:

- [ ] **Stroke width**: Consistent 2px (or appropriate for size)
- [ ] **Corner radius**: 2px external, 1px internal
- [ ] **Pixel alignment**: All strokes on pixel boundaries
- [ ] **Safe zone**: 2px padding maintained
- [ ] **Optical centering**: Visually balanced
- [ ] **Contrast**: 4.5:1 minimum against intended background
- [ ] **All sizes**: Exported at 12, 16, 24, 32, 48, 64, 128px
- [ ] **All densities**: 1x, @2x, @4x exports
- [ ] **All variants**: Default, light, disabled, high-contrast
- [ ] **Colorblind-safe**: Shape/pattern differentiation if color-coded
- [ ] **Metadata**: Entry in category `_index.json`
- [ ] **Keywords**: Searchable terms documented

### Batch Validation

Use the validation script to check compliance:

```bash
python scripts/art/validate_icons.py --category all
```

---

## 🔧 Creation Workflow

### 1. Design Phase

1. Review icon requirements from this guide
2. Create 24x24px artboard in vector editor
3. Apply 2px grid and enable snap-to-pixel
4. Design within 20x20px active area (2px padding)
5. Use 2px stroke width, 2px corner radius
6. Optically center the icon

### 2. Review Phase

1. Check against design system colors
2. Verify contrast ratios (use WebAIM checker)
3. Test at all target sizes (12-128px)
4. Validate pixel alignment
5. Get peer review approval

### 3. Export Phase

1. Export source SVG (clean, optimized)
2. Export PNG at all densities (1x, 2x, 4x)
3. Generate color variants
4. Run validation script
5. Update `_index.json` metadata

### 4. Integration Phase

1. Place files in correct directory structure
2. Register in icon manifest
3. Update component usage (if applicable)
4. Document in changelog

---

## 🚀 Implementation Status

### Phase 1 - Week 22 (HIGH Priority)

| Category   | Icons  | Status      | Completion |
| ---------- | ------ | ----------- | ---------- |
| Navigation | 20     | Not Started | 0%         |
| Actions    | 30     | Not Started | 0%         |
| Status     | 25     | Not Started | 0%         |
| **Total**  | **75** | **-**       | **0%**     |

### Phase 2 - Week 23 (MEDIUM Priority)

| Category   | Icons   | Status      | Completion |
| ---------- | ------- | ----------- | ---------- |
| Game       | 60      | Not Started | 0%         |
| Characters | 15      | Not Started | 0%         |
| Items      | 27      | Not Started | 0%         |
| **Total**  | **102** | **-**       | **0%**     |

### Phase 3 - Week 24 (LOW Priority + Variants)

| Category      | Icons             | Status      | Completion |
| ------------- | ----------------- | ----------- | ---------- |
| Miscellaneous | 15                | Not Started | 0%         |
| All Variants  | 192×5             | Not Started | 0%         |
| **Total**     | **15 + variants** | **-**       | **0%**     |

---

## 📎 Related Documentation

- [Design System v2.0](./design_system_v2.md)
- [Color Palette Reference](./design_system_v2.md#-color-palette)
- [Accessibility Guidelines](../../technical/accessibility/)
- [Icon Validation Script](../../../scripts/art/validate_icons.py)
- [Icon Manifest](../../../assets/art/ui/icons/icon_manifest.json)

---

## ✅ Changelog

| Version | Date       | Changes                           |
| ------- | ---------- | --------------------------------- |
| 1.0.0   | 2025-12-23 | Initial icon style guide creation |

---

_This style guide is a living document. Updates require UX Lead approval._
