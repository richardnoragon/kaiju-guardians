"""Deterministic ability, upgrade, and timed fusion rules for the playable.

Timers advance only with encounter simulation. Character cooldowns are keyed by
role so switching characters cannot reset them or refill their energy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot
from typing import Any

from kaiju_guardians.gameplay.guardian_content import ABILITIES, COMBOS, HAZARDS
from kaiju_guardians.gameplay.upgrade_trees import Upgrades


@dataclass
class Fighter:
    facing: tuple[float, float] = (1.0, 0.0)
    cooldowns: dict[str, float] = field(default_factory=dict)
    energy: float = 100.0
    moving: float = 0.0
    invulnerable: float = 0.0
    boosted: float = 0.0


@dataclass
class Field:
    kind: str
    x: float
    y: float
    owner: str
    remaining: float = 8.0
    radius: float = 75.0
    tick: float = 0.0


@dataclass
class GuardianCombat:
    stage: int = 1
    upgrades: Upgrades = field(default_factory=Upgrades)
    rewards: set[str] = field(default_factory=set)
    clock: float = 0.0
    fighters: dict[str, Fighter] = field(
        default_factory=lambda: {role: Fighter() for role in ABILITIES}
    )
    fields: list[Field] = field(default_factory=list)
    casts: dict[str, tuple[float, int]] = field(default_factory=dict)
    consumed: dict[str, tuple[int, ...]] = field(default_factory=dict)
    buffs: dict[str, float] = field(default_factory=dict)
    serial: int = 0
    notice: str = "B: Guardian journal and ability controls"
    notice_time: float = 0.0
    path_revealed: bool = False
    lore_revealed: bool = False
    trial_unlocked: bool = False
    trial_until: float = 0.0
    slow_until: float = 0.0
    companion_tick: float = 0.0
    passive_tick: float = 0.0
    beams: list[tuple[float, float, float, float, float]] = field(default_factory=list)

    def unlocked(self, role: str, slot: int) -> bool:
        return 0 <= slot < 4 and self.stage >= ABILITIES[role][slot].unlock

    def active(self, name: str) -> bool:
        return self.buffs.get(name, 0.0) > self.clock

    def announce(self, message: str) -> None:
        self.notice, self.notice_time = message, 6.0

    def cast(self, game: Any, player: Any, slot: int) -> bool:
        if not player.alive or game.status != "playing":
            return False
        if not 0 <= slot < 4:
            return False
        ability = ABILITIES[player.role][slot]
        if not self.unlocked(player.role, slot):
            self.announce(f"{ability.name} unlocks in zone {ability.unlock}.")
            return False
        state = self.fighters[player.role]
        if state.cooldowns.get(ability.name, 0) > 0:
            self.announce(f"{ability.name}: recovering")
            return False
        if slot == 3 and state.energy < 100:
            self.announce("Ultimate needs 100 energy; keep fighting or exploring.")
            return False
        if slot == 3:
            state.energy = 0
        cooldown = ability.cooldown
        if player.role == "Suko" and slot == 0 and self.stage >= 2:
            cooldown *= 0.7
        reductions = {
            "Atomic Breath": "Atomic Overload",
            "Heat Dash": "Dash Efficiency",
            "Crystal Trap": "Ember Suit",
        }
        if ability.name in reductions and self.upgrades.has(
            player.role, reductions[ability.name]
        ):
            cooldown *= 0.7
        state.cooldowns[ability.name] = cooldown
        player.attack_flash = 0.22
        game.sound("attack", ability.name, player.x)
        self._execute(game, player, ability.name)
        self._upgrade_cast(game, player, ability.name)
        self.announce(f"{player.role}: {ability.name}")
        self.record(ability.name)
        if ability.name == "Heat Dash" and self.stage >= 4:
            self.record("Phantom Dash")
        if not game.training:
            self._check_combos(game, player)
        return True

    def record(self, name: str) -> None:
        self.serial += 1
        self.casts[name] = (self.clock, self.serial)

    def _execute(self, game: Any, player: Any, name: str) -> None:
        handlers = {
            "Atomic Breath": self._breath,
            "Tectonic Roar": self._roar,
            "Radiation Pulse": self._radiation,
            "Thunder Slam": self._slam,
            "Titan Grapple": self._grapple,
            "Trial Echo": self._echo,
            "Heat Dash": self._dash,
            "Crystal Trap": self._trap,
            "Tunnel Instinct": self._instinct,
            "Void Breaker": self._void,
            "Echo Surge": self._surge,
            "Volcanic Bloom": self._bloom,
        }
        handlers[name](game, player)

    def hit(
        self, game: Any, enemy: Any, damage: float, role: str, stun: float = 0
    ) -> None:
        if not enemy.alive:
            return
        state = self.fighters[role]
        if "Starborn Weapon" in self.rewards:
            damage *= 1.1
        if role == "Kong" and self.stage >= 2:
            damage *= 1.2
        if state.boosted > 0:
            damage *= 1.4
        if enemy.element == "rift" and self.active("Titan Resonance"):
            damage *= 1.15
        if self.upgrades.has(role, "Bonebreaker Fists"):
            damage *= 1.15
        enemy.stunned = max(enemy.stunned, stun)
        game.damage_enemy(enemy, damage)
        state.energy = min(
            100.0, state.energy + (8 if self.upgrades.has(role, "Static Charge") else 4)
        )
        if not enemy.alive and "Core Heart" in game.rewards and role == "Godzilla":
            self.buffs["Core Heart Growth"] = min(
                100, self.buffs.get("Core Heart Growth", 0) + 8
            )

    def area(
        self, game: Any, player: Any, radius: float, damage: float, stun: float = 0
    ) -> None:
        for enemy in game.enemies:
            if hypot(enemy.x - player.x, enemy.y - player.y) < radius:
                self.hit(game, enemy, damage, player.role, stun)

    def _breath(self, game, player):
        fx, fy = self.fighters[player.role].facing
        hits = 0
        self.beams.append(
            (player.x, player.y, player.x + fx * 400, player.y + fy * 400, 0.35)
        )
        for enemy in game.enemies:
            dx, dy = enemy.x - player.x, enemy.y - player.y
            if -24 <= dx * fx + dy * fy <= 400 and abs(dx * fy - dy * fx) < 40:
                if enemy.alive:
                    hits += 1
                self.hit(game, enemy, 1.8, player.role)
        if hits == 0 and "Timeblade" in self.rewards:
            self.fighters[player.role].cooldowns["Atomic Breath"] *= 0.5

    def _roar(self, game, player):
        self.area(game, player, 190, 0.3, 3)
        self.fields.append(Field("roar", player.x, player.y, player.role, 0.5, 190))

    def _radiation(self, game, player):
        self.fighters[player.role].boosted = 8
        self.area(game, player, 135, 1, 2)

    def _slam(self, game, player):
        nearby = [
            e
            for e in game.enemies
            if e.alive and hypot(e.x - player.x, e.y - player.y) < 110
        ]
        for enemy in nearby:
            self.hit(
                game,
                enemy,
                2.1 if "Gravity Crown" in self.rewards else 1.5,
                player.role,
                1,
            )
            for other in game.enemies:
                if (
                    other not in nearby
                    and hypot(other.x - enemy.x, other.y - enemy.y) < 130
                ):
                    self.hit(game, other, 0.8, player.role, 1)
        self.fields.append(Field("thunder", player.x, player.y, player.role, 0.5, 110))

    def _grapple(self, game, player):
        candidates = [
            e
            for e in game.enemies
            if e.alive and hypot(e.x - player.x, e.y - player.y) < 100
        ]
        fx, fy = self.fighters[player.role].facing
        reach = 250 if self.upgrades.has(player.role, "Leap Mastery") else 180
        x, y = player.x + fx * reach, player.y + fy * reach
        if candidates:
            thrown = min(
                candidates, key=lambda e: hypot(e.x - player.x, e.y - player.y)
            )
            thrown.x, thrown.y = min(910, max(50, x)), min(485, max(110, y))
            self.hit(
                game,
                thrown,
                1.5,
                player.role,
                4 if self.upgrades.has(player.role, "Titan Grip") else 2,
            )
        else:
            # A summoned ridge boulder provides an environmental projectile.
            self.fields.append(Field("boulder", x, y, player.role, 0.6, 35))
            player.x, player.y = min(910, max(50, x)), min(485, max(110, y))
            self.fighters[player.role].invulnerable = 0.6
        for enemy in game.enemies:
            if hypot(enemy.x - x, enemy.y - y) < 90:
                self.hit(game, enemy, 1, player.role, 1)

    def _echo(self, game, player):
        if hypot(player.x - game.beacon[0], player.y - game.beacon[1]) < 230:
            self.fighters[player.role].boosted = 10
        self.fields.append(Field("echo", *game.beacon, player.role, 1, 230))

    def _dash(self, game, player):
        state = self.fighters[player.role]
        fx, fy = state.facing
        old_x, old_y = player.x, player.y
        player.x = min(910, max(50, player.x + fx * 160))
        player.y = min(485, max(110, player.y + fy * 160))
        state.invulnerable = 2 if self.upgrades.has(player.role, "Phantom Dash") else 1
        for enemy in game.enemies:
            dx, dy = enemy.x - old_x, enemy.y - old_y
            if -20 <= dx * fx + dy * fy <= 185 and abs(dx * fy - dy * fx) < 55:
                self.hit(game, enemy, 1.4, player.role)
        if self.active("Trial Spark"):
            self.fields.append(Field("electric_trap", old_x, old_y, player.role))
        self.fields.append(Field("dash", old_x, old_y, player.role, 0.4, 40))

    def _trap(self, _game, player):
        self.fields.append(Field("trap", player.x, player.y, player.role, 12))

    def _instinct(self, _game, player):
        self.slow_until = self.clock + 4
        self.fighters[player.role].invulnerable = 0.8

    def _void(self, game, player):
        self.area(
            game,
            player,
            280 if self.upgrades.has(player.role, "Void Breaker") else 230,
            2.5,
            6 if self.upgrades.has(player.role, "Void Breaker") else 4,
        )
        self.path_revealed = True
        self.fields.append(Field("void", player.x, player.y, player.role, 1, 230))

    def _surge(self, game, player):
        restored = max(0, self.stage - 1)
        bonus = 1.5 if self.upgrades.has(player.role, "Echo Surge") else 0
        self.area(game, player, 210 + restored * 10, 1.5 + restored * 0.35 + bonus, 2)
        self.fields.append(Field("surge", player.x, player.y, player.role, 1, 240))

    def _bloom(self, game, player):
        movement = self.fighters[player.role].moving
        self.area(game, player, 170, 1.5 + min(movement, 2) * 0.5, 2)
        if self.upgrades.has(player.role, "Volcanic Bloom"):
            self.area(game, player, 240, 1, 3)
        self.fields.append(Field("bloom", player.x, player.y, player.role, 8, 170))

    def _upgrade_cast(self, game, player, name):
        has = lambda upgrade, role=player.role: self.upgrades.has(role, upgrade)
        state = self.fighters[player.role]
        if name == "Tectonic Roar" and has("Roar of Judgment"):
            for enemy in game.enemies:
                if hypot(enemy.x - player.x, enemy.y - player.y) < 190:
                    enemy.age = 0
                    enemy.stunned = max(enemy.stunned, 4)
        if name == "Radiation Pulse" and has("Beacon Bond") and game.level in (5, 6):
            from kaiju_guardians.gameplay.campaign_content import NODES

            design = game.objective.design
            index = design.sequence[
                min(game.objective.progress, len(design.sequence) - 1)
            ]
            if design.kind != "mirrors":
                event = game.objective.pulse(*NODES[index], 40)
                if event:
                    game.queue_story(event)
        if name == "Thunder Slam" and has("Earthshaker Combo"):
            self.area(game, player, 170, 2, 3)
            for enemy in game.enemies:
                if hypot(enemy.x - player.x, enemy.y - player.y) < 170:
                    enemy.x = min(910, max(50, enemy.x + (enemy.x - player.x) * 0.4))
        if name == "Trial Echo":
            if has("Titan’s Will"):
                state.boosted = 10
            if has("Combat Echo"):
                # Mimic the nearest enemy's lunge as a damaging counter-wave.
                self.area(game, player, 230, 1.5, 2)
        if name == "Heat Dash":
            if has("Time Slip"):
                self.slow_until = max(self.slow_until, self.clock + 1.5)
            if has("Crystal Bloom"):
                self.fields.append(
                    Field("bloom", player.x, player.y, player.role, 3, 100)
                )
        if name == "Tunnel Instinct" and has("Escape Artist") and game.sovereign:
            game.sovereign.frozen[player.role] = 0

    def _check_combos(self, game, player):
        for combo in COMBOS:
            events = [self.casts.get(name) for name in combo.ingredients]
            if any(
                event is None or self.clock - event[0] > combo.window
                for event in events
            ):
                continue
            serials = tuple(event[1] for event in events)
            prior = self.consumed.get(combo.name, ())
            # Each ingredient must be fresh for the next activation of this combo.
            if prior and any(new <= old for new, old in zip(serials, prior)):
                continue
            self.consumed[combo.name] = serials
            self.buffs[combo.name] = self.clock + combo.duration
            game.sound("attack", combo.name, player.x, 2)
            self._fusion(game, player, combo.name)
            if "Titan Crown" in game.rewards:
                self.area(game, player, 220, 0.8, 1)
            self.announce(f"{combo.name}! {combo.description}")

    def _fusion(self, game, player, name):
        if name in ("Titan Resonance", "Titan Trinity"):
            for enemy in game.enemies:
                if enemy.alive:
                    self.hit(game, enemy, 0.5, player.role, 4)
            self.path_revealed = True
        if name == "Titan Trinity":
            self.lore_revealed = True
            self.trial_unlocked = True
            self.trial_until = self.clock + 30
            # Shift the crystal field away from the revealed trial entrance.
            game.crystals = [(x, min(450, y + 30)) for x, y in game.crystals]
        elif name == "Core Overload":
            for enemy in game.enemies:
                if enemy.alive and (
                    enemy.element == "tech"
                    or any(
                        f.kind == "bloom"
                        and hypot(enemy.x - f.x, enemy.y - f.y) < f.radius + 80
                        for f in self.fields
                    )
                ):
                    self.hit(
                        game, enemy, 2, player.role, 5 if enemy.element == "tech" else 1
                    )
        elif name == "Trial Spark":
            self.fields.append(Field("electric_trap", player.x, player.y, "Suko", 20))
        elif name == "Stormfire Pulse":
            for trap in self.fields:
                if trap.kind == "trap":
                    trap.kind = "electric_trap"
                    trap.radius = 140
                    trap.remaining = min(trap.remaining, 8)
        elif name == "Core Tempest":
            self.fields.append(Field("tempest", *game.beacon, "Godzilla", 8, 220))
        elif name == "Molten Singularity":
            self.fields.append(Field("gravity", player.x, player.y, "Suko", 8, 280))

    def update(self, game: Any, dt: float) -> None:
        self.clock += dt
        self.notice_time = max(0, self.notice_time - dt)
        for state in self.fighters.values():
            state.energy = min(100, state.energy + dt * 6)
            state.invulnerable = max(0, state.invulnerable - dt)
            state.boosted = max(0, state.boosted - dt)
            for key in state.cooldowns:
                state.cooldowns[key] = max(0, state.cooldowns[key] - dt)
        for enemy in game.enemies:
            enemy.stunned = max(0, enemy.stunned - dt)
        self.beams = [
            (x, y, tx, ty, left - dt) for x, y, tx, ty, left in self.beams if left > dt
        ]
        self._update_fields(game, dt)
        self._passives(game, dt)
        self._upgrade_passives(game, dt)

    def _update_fields(self, game, dt):
        for effect in self.fields:
            effect.remaining -= dt
            if effect.remaining <= 0:
                continue
            effect.tick -= dt
            targets = [
                e
                for e in game.enemies
                if e.alive and hypot(e.x - effect.x, e.y - effect.y) < effect.radius
            ]
            if effect.kind == "gravity":
                for enemy in targets:
                    enemy.x += (effect.x - enemy.x) * min(1, dt * 2)
                    enemy.y += (effect.y - enemy.y) * min(1, dt * 2)
            if not targets or effect.tick > 0:
                continue
            if effect.kind in ("trap", "electric_trap"):
                damage = 1.4 if self.stage < 3 else 2
                if self.upgrades.has(effect.owner, "Trap Amplifier"):
                    damage *= 1.4
                stun = 4 if effect.kind == "electric_trap" else 0.5
                for enemy in targets:
                    self.hit(game, enemy, damage, effect.owner, stun)
                effect.remaining = 0
            elif effect.kind in ("tempest", "bloom", "gravity"):
                for enemy in targets:
                    self.hit(
                        game,
                        enemy,
                        0.5,
                        effect.owner,
                        0.5 if effect.kind == "bloom" else 0,
                    )
                effect.tick = 0.75
        self.fields = [effect for effect in self.fields if effect.remaining > 0]

    def _passives(self, game, dt):
        self.passive_tick -= dt
        if (
            self.stage < 3 and not self.upgrades.has("Godzilla", "Charged Pulse")
        ) or self.passive_tick > 0:
            return
        self.passive_tick = 1
        for player in game.players:
            if player.alive and player.role == "Godzilla":
                radius = (135 if self.fighters[player.role].boosted > 0 else 100) * (
                    1.25 if self.active("Core Overload") else 1
                )
                radius += self.buffs.get("Core Heart Growth", 0)
                self.area(game, player, radius, 0.35)
                for enemy in game.enemies:
                    if (
                        enemy.alive
                        and enemy.element == "tech"
                        and hypot(enemy.x - player.x, enemy.y - player.y) < radius
                    ):
                        enemy.stunned = max(enemy.stunned, 0.5)
                # Passive aura can combine without requiring an extra button.
                self.record("Radiation Pulse")
                self._check_combos(game, player)

    def _upgrade_passives(self, game, dt):
        self.companion_tick -= dt
        if self.active("Lyra Companion") and self.companion_tick <= 0:
            leader = next((p for p in game.players if p.alive), None)
            if leader:
                self.area(game, leader, 190, 0.6, 0.5)
                self.companion_tick = 1
        for player in game.players:
            if not player.alive:
                continue
            has = lambda upgrade, role=player.role: self.upgrades.has(role, upgrade)
            state = self.fighters[player.role]
            if has("Titanic Regeneration") and game.level in (2, 4):
                player.health = min(game.max_health(player), player.health + dt * 0.12)
            if has("Pressure Sync") and any(
                hypot(player.x - x, player.y - y) < 130
                for x, y, _, _ in HAZARDS[game.level]
            ):
                state.boosted = max(state.boosted, 1)
            if (
                has("Beacon Surge")
                and hypot(player.x - game.beacon[0], player.y - game.beacon[1]) < 150
            ):
                state.boosted = max(state.boosted, 1)
            if any(
                has(name)
                for name in (
                    "Trial Memory",
                    "Tunnel Vision",
                    "Hazard Prediction",
                    "Tunnel Mastery",
                )
            ):
                self.path_revealed = True
            if has("Core Disruption"):
                for enemy in game.enemies:
                    if (
                        enemy.alive
                        and hypot(player.x - enemy.x, player.y - enemy.y) < 130
                    ):
                        enemy.stunned = max(enemy.stunned, dt * 2)

    def incoming(self, player: Any, damage: float, element: str) -> float:
        state = self.fighters[player.role]
        if "Cosmic Armor" in self.rewards and element == "rift":
            damage *= 0.85
        if self.upgrades.has(player.role, "Hardened Scales") and element == "earth":
            damage *= 0.9
        if self.upgrades.has(player.role, "Ember Suit") and element == "heat":
            damage *= 0.5
        if self.upgrades.has(player.role, "Stormhide") and element == "thunder":
            player.health = min(5, player.health + damage * 0.3)
            state.energy = min(100, state.energy + 10)
            return 0
        if state.invulnerable > 0:
            return 0
        if player.role == "Suko" and element == "heat" and self.active("Core Overload"):
            return 0
        if self.stage >= 3:
            if player.role == "Godzilla" and element in ("heat", "pressure"):
                return 0
            if player.role == "Suko" and element == "pressure":
                return 0
            if player.role == "Kong" and element == "thunder":
                state.energy = min(100, state.energy + 10)
                return 0
        if self.stage >= 2:
            protected = {
                "Godzilla": ("rift", "energy"),
                "Kong": ("thunder", "heat", "energy"),
                "Suko": ("heat",),
            }
            if element in protected[player.role]:
                damage *= 0.7
        if self.active("Titan Trinity"):
            damage *= 0.75
        return damage
