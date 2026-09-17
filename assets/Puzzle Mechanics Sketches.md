Absolutely, Richard! Let’s sketch out each puzzle mechanic so you can visualize how they work, how players interact with them, and how they fit into gameplay. These mechanics are designed to be intuitive, challenging, and thematically aligned with their cosmic force. 🌌🧩

---

## 🧩 Puzzle Mechanics Sketches

---

### 🪨 Gravity Collapse  
**Theme**: Manipulating gravitational forces to stabilize the arena.

**Mechanic Overview**:
- Players must activate **Gravity Stabilizers** on floating platforms.
- Each stabilizer shifts gravity in a specific direction (up, down, left, right).
- Platforms move or rotate based on gravity flow.
- Players must reach the central stabilizer by aligning gravity fields.

**Player Actions**:
- Step on pressure plates to toggle gravity direction.
- Use weighted objects to hold stabilizers in place.
- Avoid gravitational hazards (black holes, falling debris).

**Victory Condition**:
- All stabilizers aligned → central platform locks into place → puzzle complete.

---

### ⏳ Temporal Distortion  
**Theme**: Time manipulation and synchronization.

**Mechanic Overview**:
- Puzzle consists of **Time Gates** that activate in a specific sequence.
- One player sees the past (ghost echoes), the other sees the future (projected outcomes).
- Players must recreate the correct sequence by syncing actions.

**Player Actions**:
- Interact with time gates in the correct order.
- Use time crystals to slow or speed up gate activation.
- Communicate across time perspectives to solve the sequence.

**Victory Condition**:
- All gates activated in correct sequence → time loop stabilizes → puzzle complete.

---

### 💡 Light Singularity  
**Theme**: Redirecting beams of light to expose hidden paths.

**Mechanic Overview**:
- Players must rotate **Prisms** and **Mirrors** to direct beams into a central crystal.
- Light beams split, reflect, and refract based on object orientation.
- Some mirrors are locked and must be unlocked via switches.

**Player Actions**:
- Rotate prisms to change beam direction.
- Use shadow blocks to block incorrect paths.
- Solve mini-puzzles to unlock mirror movement.

**Victory Condition**:
- Beam hits central crystal → crystal activates → puzzle complete.

---

### 🌑 Void Unleashed  
**Theme**: Distinguishing reality from illusion.

**Mechanic Overview**:
- Puzzle area contains **Illusion Platforms** and **Echo Enemies**.
- Only a few platforms and enemies are real.
- Players must use **Void Lenses** to reveal truth.

**Player Actions**:
- Equip Void Lens to scan environment.
- Mark real platforms with sigils.
- Destroy illusion enemies to prevent puzzle reset.

**Victory Condition**:
- All real platforms activated → illusion fades → puzzle complete.

---

### 🌌 Celestial Harmony  
**Theme**: Aligning cosmic forces in perfect balance.

**Mechanic Overview**:
- Central puzzle with rotating **Sigils** representing Gravity, Time, Light, and Void.
- Players must channel energy into each sigil in the correct order and rhythm.
- Puzzle reacts to timing, coordination, and elemental balance.

**Player Actions**:
- Stand on energy pads to channel force.
- Rotate sigils to match constellation patterns.
- Use co-op timing to synchronize energy flow.

**Victory Condition**:
- All sigils aligned and charged → celestial core unlocks → puzzle complete.

---

Would you like visual diagrams for these puzzles next? Or maybe code pseudocode to start prototyping them in Python or Godot?

## Playable integration

These sketches are implemented in the default seven-zone playable. Gravity
uses directional fields and weighted locks; Time uses past/future views and
rate crystals; Light uses locked, rotating optics and shadow blocks; Void uses
an eight-second lens, platform marking, and Echo interference; Celestial
Harmony uses four aligned sigils followed by a timed four-pad rhythm.

Solo players toggle temporal perspectives with F. Co-op players receive
separate past/future labels. A mistake resets the current puzzle step, produces
a small nonlethal hazard pulse, and preserves completed boss phases. See
[gameplay integration and controls](../docs/gameplay-design-integration.md).
