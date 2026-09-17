"""Four puzzle-gated cosmic phases and an accessible celestial finale."""

from collections import deque
from dataclasses import dataclass, field
from math import cos, hypot, sin

from kaiju_guardians.gameplay.world_sprites import draw_asset

NODES = ((230, 200), (720, 200), (230, 400), (720, 400))
CENTER = (480, 280)
GRAVITY_TARGET = (1, 2, 3, 0)
TIME_ORDER = (1, 3, 0, 2)
LIGHT_TARGET = (1, 2, 3, 0)
REAL_VOID_PLATFORMS = frozenset((0, 2, 3))
PHASES = (
    "Gravity Collapse",
    "Temporal Distortion",
    "Light Singularity",
    "Void Unleashed",
)
ATTACKS = (
    ("Graviton Surge", "Meteor Spiral", "Slam of Mass"),
    ("Chrono Reversal", "Time Fracture", "Accelerated Barrage"),
    ("Blinding Pulse", "Prism Shatter", "Solar Lance"),
    ("Rift Echoes", "Terrain Collapse", "Void Spiral"),
)
FORMS = ("Mass Slam", "Chrono Split", "Solar Pierce", "Echo Step")
REWARDS = (
    "Cosmic Armor",
    "Starborn Weapon",
    "Riftwalker’s Mantle",
    "Titan Crown",
    "Core Heart",
)
BONUS_REWARDS = (
    "Starborn",
    "Chrono Slayer",
    "Voidwalker",
    "Gravity Crown",
    "Timeblade",
    "Light Prism Cloak",
    "Void Echo Gauntlets",
)


@dataclass
class Sovereign:
    phase: int = 0
    progress: list[int] = field(default_factory=list)
    rotations: list[int] = field(default_factory=lambda: [0, 0, 0, 0])
    exposed: float = 0
    started: bool = False
    attack_clock: float = 2
    attack_index: int = 0
    tactics: dict[str, int] = field(default_factory=dict)
    observed: dict[str, int] = field(default_factory=dict)
    telegraph: float = 0
    targets: list[tuple[float, float]] = field(default_factory=list)
    attack: str = ""
    history: deque = field(default_factory=lambda: deque(maxlen=500))
    frozen: dict[str, float] = field(default_factory=dict)
    veil: float = 0
    final: bool = False
    forms_ready: dict[str, float] = field(default_factory=dict)
    converged: bool = False
    strike: int = 0
    strike_left: float = 0
    clone_left: float = 0
    clone_position: tuple[float, float] | None = None
    clone_echo: float = 0
    qte: bool = False
    qte_clock: float = 0
    qte_hits: int = 0
    victorious: bool = False
    alternate: bool = False
    fusions_used: set[tuple[int, str, float]] = field(default_factory=set)
    gravity_directions: list[int] = field(default_factory=lambda: [0, 0, 0, 0])
    gravity_locked: set[int] = field(default_factory=set)
    gravity_aligned: bool = False
    time_rate: float = 1
    time_left: float = 0
    perspectives: dict[str, str] = field(default_factory=dict)
    mirror_locks: set[int] = field(default_factory=lambda: {1, 3})
    shadow_blocks: set[int] = field(default_factory=set)
    lens_until: dict[str, float] = field(default_factory=dict)
    void_marked: set[int] = field(default_factory=set)
    echo_reset_left: float = 5
    mistake_flash: float = 0

    @property
    def hint(self):
        if self.victorious:
            return (
                "Sky Rift restored!" if self.alternate else "The Sovereign is defeated!"
            )
        if self.qte:
            return f"Optional rhythm: F at 1, 2, 3, 4 seconds ({self.qte_clock:.1f}) / F6: standard victory"
        if self.final and not self.converged:
            return "Celestial Forms: each living player uses their FIRST ability within five seconds."
        if self.final:
            return f"Celestial Convergence: use ability {self.strike + 1} ({FORMS[self.strike]}). Five seconds per step."
        if not self.started:
            return "Complete Celestial Harmony to enter the Sovereign arena."
        if self.exposed > 0:
            return f"{PHASES[self.phase]} / CORE EXPOSED {self.exposed:.1f}s: attack!"
        clues = (
            "Rotate stabilizers to > v < ^; press F to lock each, then pulse the core.",
            self._time_hint(),
            "Unlock mirrors with F; rotate to 1, 2, 3, 0 and block false rays at the core.",
            "Press F to equip the Void Lens, then pulse every solid platform.",
        )
        return PHASES[self.phase] + ": " + clues[self.phase]

    def _time_hint(self):
        if not self.progress:
            return "Past shows 2, 4; future shows 1, 3. F toggles solo view or time crystals."
        return f"Time gates {len(self.progress)}/4 / rate {self.time_rate:g}x / {self.time_left:.1f}s"

    def pulse(self, game, player, radius):
        if not self.started or self.final or self.victorious:
            return
        for ally in game.players:
            if (
                ally is not player
                and hypot(ally.x - player.x, ally.y - player.y) < radius
            ):
                self.frozen[ally.role] = 0
        if self.exposed > 0:
            return
        i = min(
            range(4),
            key=lambda n: hypot(player.x - NODES[n][0], player.y - NODES[n][1]),
        )
        if hypot(player.x - NODES[i][0], player.y - NODES[i][1]) >= radius:
            return
        solved = False
        if self.phase == 0:
            if i in self.gravity_locked:
                game.combat.announce("That stabilizer is weighted and locked. Press F to release it.")
                return
            self.gravity_directions[i] = (self.gravity_directions[i] + 1) % 4
            self.gravity_aligned = tuple(self.gravity_directions) == GRAVITY_TARGET
            game.combat.announce(
                f"Gravity directions: {self.gravity_directions}. Lock > v < ^ with F."
            )
        elif self.phase == 1:
            if i == TIME_ORDER[len(self.progress)]:
                self.progress.append(i)
                self.time_left = 3 / self.time_rate
                game.combat.announce(f"Time gate synchronized: {len(self.progress)}/4")
            else:
                self._mistake(game, "The time loop slipped. Recreate this gate pair.")
            solved = len(self.progress) == 4
        elif self.phase == 2:
            if i in self.mirror_locks:
                game.combat.announce("Mirror locked. Stand beside it and press F first.")
                return
            self.rotations[i] = (self.rotations[i] + 1) % 4
            game.combat.announce(f"Prism orientations: {self.rotations}")
            if self.rotations == list(LIGHT_TARGET):
                game.combat.announce("Beam aligned. Press F at the core to place shadow blocks.")
            solved = self.rotations == list(LIGHT_TARGET) and self.shadow_blocks == {0, 3}
        else:
            if self.lens_until.get(player.role, 0) <= game.combat.clock:
                game.combat.announce("Equip the Void Lens with F before marking a platform.")
                return
            if i in REAL_VOID_PLATFORMS:
                self.void_marked.add(i)
                game.combat.announce(f"Real platforms marked: {len(self.void_marked)}/3")
            else:
                self._mistake(game, "The lens found an illusion. Current marks were erased.")
            echoes_alive = any(
                enemy.alive and enemy.name in ("Void Echo", "Rift Beast")
                for enemy in game.enemies
            )
            solved = self.void_marked == REAL_VOID_PLATFORMS and not echoes_alive
            if self.void_marked == REAL_VOID_PLATFORMS and echoes_alive:
                game.combat.announce("Truth marked. Destroy the Echo enemies before they reset it.")
        if solved:
            self.exposed = 14
            game.combat.announce("Cosmic puzzle solved! Strike the exposed core.")

    def interact(self, game, player):
        """Use weighted locks, time controls, optic switches, and the Void Lens."""
        if not self.started or self.final or self.victorious or self.exposed > 0:
            return False
        nearest = min(
            range(4),
            key=lambda n: hypot(player.x - NODES[n][0], player.y - NODES[n][1]),
        )
        near_node = hypot(player.x - NODES[nearest][0], player.y - NODES[nearest][1]) < 70
        near_core = hypot(player.x - CENTER[0], player.y - CENTER[1]) < 90
        if self.phase == 0:
            if near_node:
                if nearest in self.gravity_locked:
                    self.gravity_locked.remove(nearest)
                elif self.gravity_directions[nearest] == GRAVITY_TARGET[nearest]:
                    self.gravity_locked.add(nearest)
                else:
                    self._mistake(game, "That weight cannot hold a misaligned stabilizer.")
                game.combat.announce(f"Weighted stabilizers: {len(self.gravity_locked)}/4")
                return True
            if near_core:
                if self.gravity_aligned and len(self.gravity_locked) == 4:
                    self.exposed = 14
                    game.combat.announce("Central platform locked! The core is exposed.")
                else:
                    self._mistake(game, "Align and weight all four gravity stabilizers first.")
                return True
        elif self.phase == 1:
            if near_core:
                self.time_rate = {0.5: 1, 1: 1.5, 1.5: 0.5}[self.time_rate]
                game.combat.announce(f"Time crystal set to {self.time_rate:g}x.")
            else:
                current = self.perspectives.get(player.role, "past")
                self.perspectives[player.role] = "future" if current == "past" else "past"
                game.combat.announce(
                    f"{player.role} sees the {self.perspectives[player.role]} clue."
                )
            return True
        elif self.phase == 2:
            if near_node and nearest in self.mirror_locks:
                self.mirror_locks.remove(nearest)
                game.combat.announce(f"Mirror {nearest + 1} unlocked.")
                return True
            if near_core:
                if self.rotations == list(LIGHT_TARGET):
                    self.shadow_blocks = {0, 3}
                    self.exposed = 14
                    game.combat.announce("False rays blocked. The central crystal exposes the core!")
                else:
                    self._mistake(game, "The beam misses the crystal. Align every optic first.")
                return True
        else:
            self.lens_until[player.role] = game.combat.clock + 8
            game.combat.announce("Void Lens equipped for 8 seconds. Solid forms glow gold.")
            return True
        return False

    def _mistake(self, game, message):
        """Reset the current step and apply a small, nonlethal hazard pulse."""
        self.mistake_flash = 0.7
        if self.phase == 1:
            pair_start = 0 if len(self.progress) < 2 else 2
            self.progress = self.progress[:pair_start]
            self.time_left = 0
        elif self.phase == 3:
            self.void_marked.clear()
        for player in game.players:
            if player.alive:
                damage = game.combat.incoming(player, 0.25, "rift")
                game.hurt_player(player, damage, floor=0.5)
        game.combat.announce(message)

    def damage(self, game, enemy, damage):
        """Intercept core damage so ordinary attacks cannot skip cosmic puzzles."""
        if not self.started or self.final or self.exposed <= 0:
            return
        before = enemy.health
        enemy.health = max(0, enemy.health - max(0, damage))
        game.enemy_hurt_feedback(enemy, before)
        if enemy.health > 0:
            return
        if self.phase < 3:
            self.phase += 1
            enemy.health = 5
            self.progress.clear()
            self.rotations = [0, 0, 0, 0]
            self.gravity_directions = [0, 0, 0, 0]
            self.gravity_locked.clear()
            self.gravity_aligned = False
            self.time_rate = 1
            self.time_left = 0
            self.perspectives.clear()
            self.mirror_locks = {1, 3}
            self.shadow_blocks.clear()
            self.lens_until.clear()
            self.void_marked.clear()
            self.exposed = 0
            self.attack_clock = 3
            self.telegraph = 0
            self.history.clear()
            self.frozen.clear()
            if self.phase == 2:
                game.combat.announce("Sovereign: Your light flickers. Mine consumes.")
            self._summon(game)
            game.combat.announce(PHASES[self.phase] + "! Solve the next cosmic puzzle.")
        else:
            enemy.health = 1
            self.final = True
            self.frozen.clear()
            for foe in game.enemies:
                if foe is not enemy:
                    game.eliminate_enemy(foe)
            for p in game.players:
                if p.alive:
                    game.combat.fighters[p.role].invulnerable = 30
            game.combat.announce(
                "Celestial Forms granted! Use ability keys 1, 2, 3, 4 in order."
            )

    def form(self, game, player, slot):
        if not self.final or self.qte or self.victorious or not player.alive:
            return False
        if not self.converged:
            if slot != 0:
                game.combat.announce(
                    "Use the first ability to enter your Celestial Form."
                )
                return True
            self.forms_ready = {
                role: when
                for role, when in self.forms_ready.items()
                if game.combat.clock - when <= 5
            }
            self.forms_ready[player.role] = game.combat.clock
            needed = {p.role for p in game.players if p.alive}
            if not needed.issubset(self.forms_ready):
                game.combat.announce(
                    "Celestial Form ready: teammates have five seconds to use their first ability."
                )
                return True
            self.converged = True
        if slot != self.strike:
            self.strike = 0
            self.converged = False
            self.forms_ready.clear()
            self.strike_left = 0
            game.combat.announce(
                "Convergence reset. Begin with Mass Slam (first ability)."
            )
            return True
        self.strike += 1
        game.sound("attack", FORMS[slot], player.x, 2)
        self.strike_left = 5
        state = game.combat.fighters[player.role]
        state.invulnerable = 10
        if slot == 0:
            game.combat.area(game, player, 900, 0, 5)
        elif slot == 1:
            self.clone_left = 2
            self.clone_position = (player.x, player.y)
        elif slot == 2:
            game.combat.beams.append((player.x, player.y, 480, 270, 1))
        else:
            player.x, player.y = 480, 300
            self.qte = True
            self.qte_clock = 0
        game.combat.announce(
            FORMS[slot] + ("! F: optional rhythm / F6: finish" if slot == 3 else "")
        )
        return True

    def rhythm(self, game, skip=False):
        if not self.qte or self.victorious:
            return
        expected = self.qte_hits + 1
        if skip or abs(self.qte_clock - expected) > 0.35:
            self.finish(game, False)
        else:
            self.qte_hits += 1
            if self.qte_hits == 4:
                self.finish(game, True)

    def finish(self, game, alternate):
        self.victorious = True
        self.alternate = alternate
        self.qte = False
        for enemy in game.enemies:
            game.eliminate_enemy(enemy)
        game.rewards.update(REWARDS)
        if alternate:
            game.rewards.update(BONUS_REWARDS)
        game.queue_story("sovereign_restored" if alternate else "sovereign")
        game.combat.announce(
            "Victory rewards earned! Reach the beacon, then S to save."
        )

    def _summon(self, game):
        names = (
            ("Graviton Leech", "Orbital Mine"),
            ("Chrono Shade", "Time Wraith"),
            ("Photon Serpent", "Mirror Sentinel"),
            ("Void Echo", "Rift Beast"),
        )[self.phase]
        cls = type(game.enemies[0])
        for name, (x, y) in zip(names, ((370, 180), (600, 380))):
            game.enemies.append(cls(x, y, health=2, name=name, element="rift"))

    def update(self, game, dt):
        if self.victorious:
            return
        if not self.started:
            if game.objective.complete:
                self.started = True
                views = ("past", "future", "past")
                self.perspectives = {
                    player.role: views[index]
                    for index, player in enumerate(game.players)
                    if player.active
                }
                self._summon(game)
                game.combat.announce(
                    "Sovereign: You bend time, yet remain bound to it."
                )
            return
        if self.final:
            before = self.clone_left
            self.clone_left = max(0, self.clone_left - dt)
            self.clone_echo = max(0, self.clone_echo - dt)
            if before > 0 and self.clone_left == 0:
                self.clone_echo = 0.8
                if self.clone_position:
                    game.combat.beams.append((*self.clone_position, 480, 270, 0.8))
        if self.qte:
            self.qte_clock += dt
            if self.qte_clock > self.qte_hits + 1.35:
                self.finish(game, False)
            return
        if self.final:
            self.strike_left -= dt
            if self.strike_left <= 0:
                self.strike = 0
            return
        old_exposure = self.exposed
        self.exposed = max(0, self.exposed - dt)
        if old_exposure > 0 and self.exposed == 0:
            self.progress.clear()
            self.rotations = [0, 0, 0, 0]
        self.veil = max(0, self.veil - dt)
        self.mistake_flash = max(0, self.mistake_flash - dt)
        if self.phase == 0 and self.exposed <= 0:
            vectors = ((0, -1), (1, 0), (0, 1), (-1, 0))
            for player in game.players:
                if not player.alive:
                    continue
                index = min(
                    range(4),
                    key=lambda n: hypot(
                        player.x - NODES[n][0], player.y - NODES[n][1]
                    ),
                )
                if index in self.gravity_locked:
                    continue
                if hypot(player.x - NODES[index][0], player.y - NODES[index][1]) < 150:
                    dx, dy = vectors[self.gravity_directions[index]]
                    player.x = min(910, max(50, player.x + dx * 45 * dt))
                    player.y = min(485, max(95, player.y + dy * 45 * dt))
        if self.phase == 1 and self.progress:
            self.time_left = max(0, self.time_left - dt)
            if self.time_left == 0:
                self._mistake(game, "The time gates desynchronized. Repeat the current pair.")
        if self.phase == 3 and self.void_marked:
            echoes_alive = any(
                enemy.alive and enemy.name in ("Void Echo", "Rift Beast")
                for enemy in game.enemies
            )
            if echoes_alive:
                self.echo_reset_left -= dt
                if self.echo_reset_left <= 0:
                    self.void_marked.discard(max(self.void_marked))
                    self.echo_reset_left = 5
                    game.combat.announce("An Echo erased one Void sigil. Destroy the illusions!")
            elif self.void_marked == REAL_VOID_PLATFORMS:
                self.exposed = 14
                game.combat.announce("All true forms remain. The core is exposed!")
        for role in self.frozen:
            self.frozen[role] = max(0, self.frozen[role] - dt)
        self.history.append(
            (game.combat.clock, {p.role: (p.x, p.y) for p in game.players})
        )
        self._fusion_counters(game)
        for name in ("Atomic Breath", "Thunder Slam", "Heat Dash"):
            serial = game.combat.casts.get(name, (0, 0))[1]
            if serial > self.observed.get(name, 0):
                self.observed[name] = serial
                self.tactics[name] = self.tactics.get(name, 0) + 1
        self.attack_clock -= dt
        if self.telegraph > 0:
            self.telegraph -= dt
            if self.telegraph <= 0:
                self._resolve(game)
        elif self.attack_clock <= 0:
            index = self.attack_index % 3
            frequent = max(self.tactics, key=self.tactics.get, default="")
            if index == 2 and self.tactics.get(frequent, 0) >= 3:
                index = {"Atomic Breath": 0, "Heat Dash": 1, "Thunder Slam": 2}[
                    frequent
                ]
            self.attack = ATTACKS[self.phase][index]
            game.sound("attack", self.attack, 480, 2)
            self.attack_index += 1
            self.targets = [(p.x, p.y) for p in game.players if p.alive]
            self.telegraph = 1.25
            self.attack_clock = 4.5

    def _fusion_counters(self, game):
        for name in (
            "Stormfire Pulse",
            "Molten Singularity",
            "Core Tempest",
            "Titan Resonance",
            "Trial Spark",
            "Titan Trinity",
        ):
            expiry = game.combat.buffs.get(name, 0)
            key = (self.phase, name, expiry)
            if expiry <= game.combat.clock or key in self.fusions_used:
                continue
            self.fusions_used.add(key)
            for enemy in game.enemies:
                if not enemy.boss:
                    enemy.stunned = max(enemy.stunned, 4)
                    game.damage_enemy(enemy, 2)
            self.attack_clock = max(4, self.attack_clock)
            if name == "Titan Trinity" and self.exposed > 0:
                self.exposed = max(20, self.exposed)
            elif name in ("Titan Resonance", "Trial Spark"):
                self.frozen.clear()
                for player in game.players:
                    game.combat.fighters[player.role].invulnerable = 3

    def _hurt(self, game, player, amount=0.7):
        if player.damage_cooldown <= 0:
            game.hurt_player(player, game.combat.incoming(player, amount, "rift"))
            player.damage_cooldown = 1

    def _resolve(self, game):
        if self.attack == "Rift Echoes":
            living_adds = sum(e.alive and not e.boss for e in game.enemies)
            if living_adds < 4:
                self._summon(game)
        for player in game.players:
            if not player.alive:
                continue
            state = game.combat.fighters[player.role]
            anchor = (
                game.upgrades.has(player.role, "Cosmic Anchor") and state.boosted > 0
            )
            if (
                self.attack == "Graviton Surge"
                and not anchor
                and len(self.progress) < 2
            ):
                player.x += (480 - player.x) * 0.35
                player.y += (280 - player.y) * 0.35
            elif self.attack == "Chrono Reversal":
                if player.role == "Suko" and "Riftwalker’s Mantle" in game.rewards:
                    continue
                past = [
                    positions
                    for clock, positions in self.history
                    if clock <= game.combat.clock - 3
                ]
                if past:
                    player.x, player.y = past[-1][player.role]
            elif self.attack == "Time Fracture":
                immune = game.upgrades.has(player.role, "Escape Artist") or (
                    game.upgrades.has(player.role, "Titan’s Will") and state.boosted > 0
                )
                if not immune and any(
                    hypot(player.x - x, player.y - y) < 60 for x, y in self.targets
                ):
                    self.frozen[player.role] = 2.5  # Also expires in solo play.
            elif self.attack == "Blinding Pulse":
                self.veil = 1.5  # Dim outline; never a flashing white screen.
            elif self.attack == "Rift Echoes":
                pass
            elif self.attack == "Solar Lance":
                if abs(player.y - 270) < 35 and 290 < player.x < 660:
                    self._hurt(game, player)
            elif self.attack in ("Slam of Mass", "Prism Shatter"):
                if hypot(player.x - 480, player.y - 280) < 145:
                    self._hurt(game, player)
            elif self.attack in (
                "Meteor Spiral",
                "Accelerated Barrage",
                "Terrain Collapse",
                "Void Spiral",
            ):
                if any(hypot(player.x - x, player.y - y) < 60 for x, y in self.targets):
                    self._hurt(game, player)

    def draw(self, surface, pg, body, clock):
        if not self.started or self.victorious:
            return
        color = ((179, 179, 244), (114, 225, 217), (248, 219, 149), (195, 148, 238))[
            self.phase
        ]
        for radius in (75, 125, 190):
            pg.draw.circle(surface, color, (480, 280), radius, 1)
        for i in range(6):
            angle = i * 1.047 + sin(clock) * 0.12
            tip = (480 + cos(angle) * 75, 280 + sin(angle) * 60)
            pg.draw.line(surface, color, (480, 270), tip, 6)
        pg.draw.circle(
            surface, (243, 235, 196) if self.exposed else color, (480, 270), 28, 4
        )
        draw_asset(surface, pg, ("gravity", "echo", "tempest", "void")[self.phase],
                   (480, 270), size=100, clock=clock, opacity=160)
        if not self.final:
            for i, (x, y) in enumerate(NODES):
                lens_active = any(
                    until > clock for until in self.lens_until.values()
                )
                real = self.phase == 3 and i in REAL_VOID_PLATFORMS
                marked = self.phase == 3 and i in self.void_marked
                tint = (248, 219, 149) if lens_active and real else color
                filled = marked or (self.phase == 0 and i in self.gravity_locked)
                draw_asset(surface, pg, "Puzzle Mirror" if self.phase == 2 else "Puzzle Sigil",
                           (x, y), size=60, opacity=255 if filled else 170)
                pg.draw.circle(surface, tint, (x, y), 28, 0 if filled else 3)
                if self.phase == 0:
                    arrows = ("^", ">", "v", "<")
                    label = f"{i + 1}{arrows[self.gravity_directions[i]]}"
                    dx, dy = ((0, -42), (42, 0), (0, 42), (-42, 0))[
                        self.gravity_directions[i]
                    ]
                    pg.draw.line(surface, tint, (x, y), (x + dx, y + dy), 4)
                elif self.phase == 2:
                    label = f"{i + 1}:{self.rotations[i]}"
                    if i in self.mirror_locks:
                        label += "L"
                else:
                    label = str(i + 1)
                surface.blit(
                    body.render(
                        label, True, (25, 28, 48) if filled else (240, 241, 228)
                    ),
                    (x - 10, y - 12),
                )
            if self.phase == 0:
                pg.draw.circle(surface, (220, 224, 244), CENTER, 44, 3)
                surface.blit(body.render("F CORE", True, (220, 224, 244)), (445, 270))
            elif self.phase == 1:
                views = "  ".join(
                    f"{role[0]}:{view.upper()}" for role, view in self.perspectives.items()
                )
                surface.blit(body.render(views, True, color), (345, 420))
                pg.draw.circle(surface, (220, 224, 244), CENTER, 38, 3)
                surface.blit(
                    body.render(f"F {self.time_rate:g}x", True, (220, 224, 244)),
                    (448, 270),
                )
            elif self.phase == 2:
                pg.draw.line(surface, (248, 219, 149), (110, 280), NODES[0], 3)
                directions = ((0, -90), (90, 0), (0, 90), (-90, 0))
                for index, (x, y) in enumerate(NODES):
                    dx, dy = directions[self.rotations[index]]
                    pg.draw.line(
                        surface, (248, 219, 149), (x, y), (x + dx, y + dy), 3
                    )
                if self.rotations == list(LIGHT_TARGET):
                    pg.draw.line(surface, (255, 242, 188), NODES[2], CENTER, 7)
                for index in self.shadow_blocks:
                    x, y = NODES[index]
                    pg.draw.rect(surface, (35, 38, 58), (x - 9, y - 35, 18, 70))
            elif self.phase == 3 and not any(
                until > clock for until in self.lens_until.values()
            ):
                draw_asset(surface, pg, "Void Lens", (390, 425), size=42)
                surface.blit(
                    body.render("F: VOID LENS", True, (226, 205, 244)), (410, 420)
                )
        if self.clone_position and (self.clone_left > 0 or self.clone_echo > 0):
            draw_asset(surface, pg, "Void Echo", self.clone_position, size=68,
                       clock=clock, opacity=150)
            pg.draw.circle(
                surface, (136, 230, 218), tuple(map(int, self.clone_position)), 30, 3
            )
        if self.telegraph > 0:
            if self.attack in ("Slam of Mass", "Prism Shatter"):
                pg.draw.circle(surface, (241, 127, 115), (480, 280), 145, 4)
            elif self.attack == "Solar Lance":
                pg.draw.rect(surface, (241, 127, 115), (290, 235, 370, 70), 3)
            for x, y in self.targets:
                draw_asset(surface, pg, "Star Fragment", (x, y), size=44,
                           opacity=130)
                pg.draw.circle(surface, (241, 127, 115), (int(x), int(y)), 60, 3)
            surface.blit(
                body.render(
                    self.attack + " / move out of marked danger", True, (247, 190, 159)
                ),
                (240, 445),
            )
        if self.veil:
            pg.draw.rect(surface, (114, 124, 143), (25, 172, 910, 290), 14)
        if self.mistake_flash:
            pg.draw.rect(surface, (207, 91, 116), (25, 100, 910, 375), 8)
