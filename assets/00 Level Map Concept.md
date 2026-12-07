## Current implementation reference — 2026-10-03

See [the current campaign map](maps/00-current-campaign.svg) and
[the asset index](README.md). Seven zones are playable; the Rift Sovereign is
inside zone 7. Training and Camp are separate activities. Gold means cleared,
green available, gray locked, and a white ring indicates selection in-game.
P1/P2/P3 badges mark the party's current zone independently of selection.
The static maps show an explicitly labeled example, not a saved profile.
The concept below describes original design intent.

---

Great question, Richard! A **level map** for *Kaiju Guardians – Earth’s Protectors* should reflect the **epic scale** of the world while keeping it **kid-friendly**, **visually engaging**, and **easy to navigate**. Think of it like a dynamic world map that unlocks new zones and missions as players progress through the story.

---

## 🗺️ Level Map Concept: *Kaiju Guardians – Earth’s Protectors*

### 🌍 Overview
The map is divided into **3 major regions**, each representing an act of the story. Within each region are **mission zones**, **training arenas**, and **bonus areas**. Players unlock zones by completing missions and leveling up.

---

### 🧭 Map Regions & Zones

| Region | Zone Name | Description | Mission |
|--------|-----------|-------------|---------|
| **Hollow Earth** | Temple of Titans | Ancient jungle ruins with glowing glyphs | *Echoes Beneath the Earth* |
|  | Crystal Caverns | Underground maze with Titan crystals | *Frozen Fury* |
|  | Suko’s Tunnel Run | Narrow paths and lava vents | *Suko’s Leap* |
| **Surface World** | Coastal City | Skyscrapers, bridges, and oceanfront | *Storm of Scales* |
|  | Volcanic Ridge | Lava flows and alien tech | *Frozen Fury (Part 2)* |
|  | Titan Arena | Floating platforms and elemental gates | *Titan Trials* |
| **Sky Rift** | Rift Core | Space-time vortex above Earth | *Guardians United* |
|  | Training Nexus | Floating islands for training | All training arenas |

---

### 🧩 Visual Style

- **Map Layout**: Circular or spiral progression, with Hollow Earth at the center and the Sky Rift at the top.
- **Unlock Animation**: When a mission is completed, the next zone glows and rises from the mist.
- **Icons**:
  - 🟢 Green = Available mission
  - 🔵 Blue = Training unlocked
  - 🟡 Yellow = Power upgrade available
  - 🔴 Red = Boss battle

---

### 🎮 Interactive Features

- **Hover & Click**: Players can hover over zones to see mission previews and character tips.
- **Zoom In**: Zoom into zones to explore sub-areas or replay missions.
- **Kaiju Tracker**: Shows which character is active in each zone and their current level.

---

### 🧠 Bonus: Mini-Hub for Kids

- **Kaiju Camp**: A cozy hub where players can:
  - Customize characters
  - View achievements
  - Play mini-games with Suko
  - Access training arenas

---

Would you like a **visual sketch** of this map layout next? Or maybe we design the **Temple of Titans** zone in detail with puzzles and enemy types?

---

## Playable integration

Implemented in the Pygame campaign as the Earth’s Protectors Map. It provides
the approved seven-zone spiral route, saved sequential unlocks, mission and
boss previews, a Training Nexus, Kaiju Tracker, zone replay, and Kaiju Camp.
Camp supports character assignment for the next map mission, achievements and
relics, plus Suko’s Pebble Dash mini-game. See
[`docs/gameplay-design-integration.md`](../docs/gameplay-design-integration.md)
for controls and gameplay behavior.
