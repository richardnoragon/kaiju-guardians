"""A deterministic local cooperative encounter for one to three players."""

from __future__ import annotations

from collections.abc import Mapping
from collections import deque
from dataclasses import dataclass, field
from math import hypot
from os import environ
from typing import Any

from kaiju_guardians.gameplay.first_playable_content import (
    COLORS,
    HEIGHT,
    LEVELS,
    PULSE_RADII,
    ROLES,
    SPEEDS,
    STARTS,
    WIDTH,
)
from kaiju_guardians.gameplay.profile_screen import (
    ProfileScreen,
    draw_profile,
)
from kaiju_guardians.gameplay.profile_store import (
    DEV_ENV,
    DEV_USERNAME,
    ProfileStore,
    Progress,
)
from kaiju_guardians.gameplay.splash_screen import PRACTICE_RECT, Lobby, draw_splash
from kaiju_guardians.gameplay.training_nexus import (
    BEACON as TRAINING_BEACON,
)
from kaiju_guardians.gameplay.training_nexus import (
    TrainingNexus,
    draw_training,
)

try:
    from kaiju_guardians.utils.pygame_compat import pygame
except ImportError:  # Rules and tests also run without a display dependency.
    pygame = None

from kaiju_guardians.gameplay.campaign_content import SECRET, SHRINE, ZONES
from kaiju_guardians.gameplay.cutscenes import (
    CutsceneAudio,
    CutscenePlayer,
    draw_cutscene,
)
from kaiju_guardians.gameplay.enemy_behaviors import update_enemy
from kaiju_guardians.gameplay.guardian_combat import GuardianCombat
from kaiju_guardians.gameplay.guardian_content import ABILITIES, HAZARDS, RIDGE
from kaiju_guardians.gameplay.guardian_journal import GuardianJournal
from kaiju_guardians.gameplay.guardian_sprites import draw_guardian
from kaiju_guardians.gameplay.world_sprites import draw_asset, draw_beam
from kaiju_guardians.gameplay.combat_audio import CombatAudio, SoundEvent, cue_name
from kaiju_guardians.gameplay.health_feedback import draw_health, health_ratio
from kaiju_guardians.gameplay.player_markers import PLAYER_COLORS, draw_player_marker
from kaiju_guardians.gameplay.level_map import CampaignMap
from kaiju_guardians.gameplay.rift_sovereign import Sovereign
from kaiju_guardians.gameplay.upgrade_trees import TREES, UpgradeMenu, Upgrades
from kaiju_guardians.gameplay.zone_npcs import NpcVisit, ZoneNpcs
from kaiju_guardians.gameplay.zone_objectives import ZoneObjective, draw_zone_decor
from kaiju_guardians.gameplay.level_transitions import LevelTransition, TransitionAudio

SAVE_BUTTON_RECT = (330, 365, 300, 55)
NEXT_BUTTON_RECT = (660, 365, 230, 55)


@dataclass
class Enemy:
    x: float
    y: float
    alive: bool = True
    health: float = 1
    name: str = ""
    element: str = "earth"
    stunned: float = 0.0
    boss: bool = False
    age: float = 0.0
    max_health: float = field(init=False)
    damage_flash: float = 0.0
    last_damage: float = 0.0

    def __post_init__(self) -> None:
        self.max_health = max(1, self.health)


@dataclass
class Player:
    role: str
    x: float
    y: float
    health: float = 5
    active: bool = False
    attack_cooldown: float = 0.0
    attack_flash: float = 0.0
    damage_cooldown: float = 0.0
    animation_time: float = 0.0
    moving: bool = False
    facing_left: bool = False
    damage_flash: float = 0.0
    last_damage: float = 0.0

    @property
    def alive(self) -> bool:
        return self.active and self.health > 0


@dataclass
class Encounter:
    """Fixed layout and rules, independent of rendering and input."""

    players: list[Player] = field(
        default_factory=lambda: [
            Player(role, position[0], position[1], active=index == 0)
            for index, (role, position) in enumerate(zip(ROLES, STARTS))
        ]
    )
    crystals: list[tuple[float, float]] = field(
        default_factory=lambda: list(LEVELS[0].crystals)
    )
    enemies: list[Enemy] = field(
        default_factory=lambda: [Enemy(x, y) for x, y in LEVELS[0].enemies]
    )
    status: str = "playing"
    level: int = 1
    training: bool = False
    objective: ZoneObjective = field(default_factory=ZoneObjective)
    story_events: list[str] = field(default_factory=list)
    story_seen: set[str] = field(default_factory=set)
    combat: GuardianCombat = field(default_factory=GuardianCombat)
    simulation: bool = False
    upgrades: Upgrades = field(default_factory=Upgrades)
    npcs: ZoneNpcs = field(default_factory=lambda: ZoneNpcs(ZONES[0].name))
    sovereign: Sovereign | None = None
    rewards: set[str] = field(default_factory=set)
    shrine_used: bool = False
    secret_found: bool = False
    unlocked_level: int = 1
    sound_events: deque[SoundEvent] = field(default_factory=lambda: deque(maxlen=64))

    def sound(self, kind: str, name: str, x: float = 480, priority: int = 1,
              ratio: float = 1.0) -> None:
        self.sound_events.append(SoundEvent(cue_name(kind, name), x, priority, ratio))

    def hurt_player(self, player: Player, damage: float, floor: float = 0) -> None:
        """Apply an already-mitigated hit and emit only actual health changes."""
        before = player.health
        player.health = max(floor, player.health - max(0, damage))
        if player.health < before:
            player.last_damage = round(before - player.health, 2)
            player.damage_flash = 0.5
            kind = "eliminated" if player.health <= 0 else "hurt"
            self.sound(kind, player.role, player.x, 4 if kind == "eliminated" else 2,
                       health_ratio(player.health, self.max_health(player)))

    def enemy_hurt_feedback(self, enemy: Enemy, before: float) -> None:
        if enemy.health < before:
            enemy.last_damage = round(before - enemy.health, 2)
            enemy.damage_flash = 0.5
            self.sound("hurt", enemy.name or "Training Target", enemy.x, 2,
                       health_ratio(enemy.health, enemy.max_health))

    def eliminate_enemy(self, enemy: Enemy) -> None:
        if enemy.alive:
            self.sound("eliminated", enemy.name or "Training Target", enemy.x, 3)
        enemy.alive = False
        enemy.health = 0

    def max_health(self, player):
        return 6 if self.upgrades.has(player.role, "Abyssal Endurance") else 5

    def apply_upgrades(self):
        self.combat.upgrades = self.upgrades
        self.combat.rewards = self.rewards
        for player in self.players:
            player.health = min(player.health, self.max_health(player))

    def interact(self):
        if self.status != "playing":
            return None
        if self.sovereign and self.sovereign.started:
            actor = next((player for player in self.players if player.alive), None)
            if actor and self.sovereign.interact(self, actor):
                return None
        if not self.shrine_used and any(
            p.alive and hypot(p.x - SHRINE[0], p.y - SHRINE[1]) < 65
            for p in self.players
        ):
            self.shrine_used = True
            for p in self.players:
                if p.health <= 0:
                    p.health = 2
                    p.x, p.y = SHRINE
                elif p.active:
                    p.health = min(self.max_health(p), p.health + 1)
            self.combat.announce(
                "Shrine ritual: fallen guardians revived, party healed."
            )
            return None
        if any(
            p.alive
            and self.upgrades.has(p.role, "Tunnel Mastery")
            and hypot(p.x - SECRET[0], p.y - SECRET[1]) < 65
            for p in self.players
        ):
            for p in self.players:
                if p.alive:
                    p.x, p.y = self.beacon
            self.combat.announce("Tunnel Mastery: shortcut to the exit beacon.")
            return None
        return self.npcs.meet(self)

    @property
    def beacon(self) -> tuple[float, float]:
        if self.training:
            return TRAINING_BEACON
        return LEVELS[self.level - 1].beacon

    @classmethod
    def with_party(
        cls, roles: list[str], player_count: int, level: int = 1
    ) -> Encounter:
        """Build a repeatable encounter with lobby-selected characters."""
        if sorted(roles) != sorted(ROLES):
            raise ValueError("Each character must be assigned once")
        if not 1 <= player_count <= 3:
            raise ValueError("Player count must be from one to three")
        if not 1 <= level <= len(LEVELS):
            raise ValueError("Unknown level")
        game = cls()
        layout = LEVELS[level - 1]
        game.level = level
        game.unlocked_level = level
        game.objective = ZoneObjective(level)
        game.combat = GuardianCombat(stage=level)
        zone = ZONES[level - 1]
        game.upgrades = Upgrades(cleared=set(range(1, level)))
        game.combat.upgrades = game.upgrades
        game.npcs = ZoneNpcs(zone.name)
        game.combat.announce(
            "U: spend upgrade points / F: talk or use shrine / B: guide"
        )
        game.crystals = list(layout.crystals)
        game.enemies = [
            Enemy(x, y, name=name, element=zone.element)
            for (x, y), name in zip(layout.enemies, zone.enemies)
        ]
        game.enemies.append(
            Enemy(
                775 if level < 7 else 480,
                270,
                health=4 if level < 7 else 5,
                name=zone.boss,
                element=zone.element,
                boss=True,
            )
        )
        if level == 7:
            game.sovereign = Sovereign()
        for index, player in enumerate(game.players):
            player.role = roles[index]
            player.active = index < player_count
        game.apply_upgrades()
        return game

    def advance(self) -> Encounter | None:
        """Open the next fixed level after activating this one's beacon."""
        if self.status != "won" or self.level == len(LEVELS):
            return None
        roles = [player.role for player in self.players]
        next_game = self.with_party(roles, 1, self.level + 1)
        next_game.unlocked_level = max(self.unlocked_level, self.level + 1)
        self.upgrades.cleared.add(self.level)
        next_game.upgrades = Upgrades.from_dict(self.upgrades.to_dict(), len(LEVELS))
        next_game.rewards = set(self.rewards)
        next_game.apply_upgrades()
        for old, new in zip(self.players, next_game.players):
            new.active = old.active
            new.health = next_game.max_health(new)
        return next_game

    def toggle_player(self, index: int) -> bool:
        """Allow drop-in/out while retaining at least one local guardian."""
        if self.status != "playing" or not 0 <= index < len(self.players):
            return False
        player = self.players[index]
        if player.active and sum(p.active for p in self.players) == 1:
            return False
        if not player.active and player.health == 0:
            return False
        player.active = not player.active
        return True

    def update(
        self, dt: float, inputs: Mapping[int, tuple[float, float, bool]]
    ) -> None:
        if self.status != "playing":
            return
        dt = min(max(dt, 0.0), 0.05)
        if not self.training:
            self.combat.update(self, dt)
            if not self.simulation:
                self.objective.update(self, dt)
                if self.sovereign:
                    self.sovereign.update(self, dt)
        for index, player in enumerate(self.players):
            if not player.alive:
                continue
            controls = inputs.get(index, (0, 0, False))
            self.update_player(player, dt, controls)
        living = [player for player in self.players if player.alive]
        for enemy in self.enemies:
            if enemy.alive and living:
                self._update_enemy(enemy, living, dt)
        if not any(player.alive for player in self.players):
            self.status = "lost"
            return
        cleared = all(not enemy.alive for enemy in self.enemies)
        if (
            not self.crystals
            and cleared
            and (not self.objective.required or self.objective.complete)
            and any(
                player.alive
                and hypot(
                    player.x - self.beacon[0],
                    player.y - self.beacon[1],
                )
                < 55
                for player in self.players
            )
        ):
            self.status = "won"
            if not self.training and not self.simulation:
                self.upgrades.cleared.add(self.level)
                self.combat.announce(
                    "Zone complete: each guardian earned 2 upgrade points. U: choose upgrades."
                )

    def update_player(
        self,
        player: Player,
        dt: float,
        controls: tuple[float, float, bool],
    ) -> None:
        player.attack_cooldown = max(0.0, player.attack_cooldown - dt)
        player.attack_flash = max(0.0, player.attack_flash - dt)
        player.damage_cooldown = max(0.0, player.damage_cooldown - dt)
        player.animation_time += dt
        player.damage_flash = max(0.0, player.damage_flash - dt)
        horizontal, vertical, attack = controls
        if self.sovereign and self.sovereign.frozen.get(player.role, 0) > 0:
            horizontal, vertical, attack = 0, 0, False
        length = hypot(horizontal, vertical)
        role_index = ROLES.index(player.role)
        old_x, old_y = player.x, player.y
        fighter = self.combat.fighters[player.role]
        if length:
            fighter.facing = (horizontal / length, vertical / length)
            fighter.moving = min(2.0, fighter.moving + dt)
            speed = SPEEDS[role_index] * dt / length
            if player.role == "Suko" and (player.x <= 65 or player.x >= 895):
                speed *= (
                    1.5 if self.upgrades.has(player.role, "Wall Run Boost") else 1.2
                )
            player.x = min(910, max(50, player.x + horizontal * speed))
            player.y = min(485, max(95, player.y + vertical * speed))
        else:
            fighter.moving = max(0.0, fighter.moving - dt)
        if (
            not self.training
            and self.level in (3, 5)
            and player.role != "Kong"
            and not self.upgrades.has(player.role, "Seismic Stride")
            and _rect_contains(RIDGE, (player.x, player.y))
        ):
            player.x, player.y = old_x, old_y
        if not self.training:
            self._hazard_damage(player)
        player.moving = (player.x, player.y) != (old_x, old_y)
        if horizontal:
            player.facing_left = horizontal < 0
        if attack and player.attack_cooldown == 0:
            player.attack_cooldown = 0.55
            player.attack_flash = 0.22
            self.sound("attack", player.role + " Pulse", player.x)
            if "Void Echo Gauntlets" in self.rewards and not self.training:
                targets = [
                    e
                    for e in self.enemies
                    if e.alive and hypot(e.x - player.x, e.y - player.y) < 180
                ]
                if targets:
                    closest = min(
                        targets, key=lambda e: hypot(e.x - player.x, e.y - player.y)
                    )
                    player.x, player.y = closest.x - 25, closest.y
            for enemy in self.enemies:
                distance = hypot(enemy.x - player.x, enemy.y - player.y)
                if enemy.alive and distance < PULSE_RADII[role_index]:
                    if self.training:
                        self.damage_enemy(enemy, 1)
                    else:
                        self.combat.hit(self, enemy, 1, player.role)
                        if player.role == "Kong" and self.combat.active("Trial Spark"):
                            for other in self.enemies:
                                if (
                                    other is not enemy
                                    and hypot(other.x - enemy.x, other.y - enemy.y)
                                    < 140
                                ):
                                    self.combat.hit(self, other, 0.5, player.role, 1)
            if not self.training and not self.simulation:
                if self.sovereign and self.sovereign.started:
                    self.sovereign.pulse(self, player, PULSE_RADII[role_index])
                event = self.objective.pulse(
                    player.x, player.y, PULSE_RADII[role_index], len(self.crystals)
                )
                if event:
                    self.queue_story(event)
                if self.objective.chamber >= 2:
                    self.combat.path_revealed = True
                if (
                    not self.secret_found
                    and self.combat.path_revealed
                    and hypot(player.x - SECRET[0], player.y - SECRET[1]) < 90
                ):
                    self.secret_found = True
                    self.rewards.add(ZONES[self.level - 1].relic)
                    self.combat.lore_revealed = True
                    self.combat.announce("Secret found: " + ZONES[self.level - 1].relic)
        self.crystals = [
            crystal
            for crystal in self.crystals
            if hypot(crystal[0] - player.x, crystal[1] - player.y) >= 32
        ]

    def _hazard_damage(self, player: Player) -> None:
        if player.damage_cooldown > 0 or (self.sovereign and self.sovereign.final):
            return
        if self.objective.complete and self.level in (3, 4, 5):
            return  # Valves, pumps and conduits shut down their terrain hazards.
        for x, y, radius, element in HAZARDS[self.level]:
            if hypot(player.x - x, player.y - y) < radius:
                damage = self.combat.incoming(player, 0.7, element)
                self.hurt_player(player, damage)
                player.damage_cooldown = 0.8
                return

    def damage_enemy(self, enemy: Enemy, damage: float) -> None:
        if not enemy.alive:
            return
        if enemy.boss and not self.training and not self.simulation:
            if self.sovereign:
                self.sovereign.damage(self, enemy, damage)
                return
            if not self.objective.complete or self.objective.exposure <= 0:
                return
        if enemy.name == "Rift Beast" and enemy.stunned <= 0:
            return
        before = enemy.health
        enemy.health = max(0, enemy.health - max(0, damage))
        if enemy.health <= 0:
            self.eliminate_enemy(enemy)
        elif enemy.health < before:
            self.enemy_hurt_feedback(enemy, before)
        if (
            enemy.name == "Flamebound Titan"
            and not enemy.alive
            and not self.training
            and not self.simulation
        ):
            self.queue_story("ashen")

    def switch_solo(self) -> bool:
        active = [i for i, p in enumerate(self.players) if p.active]
        if len(active) != 1 or self.status != "playing":
            return False
        slot = active[0]
        current = self.players[slot]
        role_index = ROLES.index(current.role)
        for offset in (1, 2):
            role = ROLES[(role_index + offset) % 3]
            other = next(p for p in self.players if p.role == role)
            if other.health <= 0:
                continue
            # Controls stay in the active slot; role-specific state travels with the role.
            for attribute in (
                "role",
                "health",
                "attack_cooldown",
                "attack_flash",
                "damage_cooldown",
                "animation_time",
                "moving",
                "facing_left",
                "damage_flash",
                "last_damage",
            ):
                old = getattr(current, attribute)
                setattr(current, attribute, getattr(other, attribute))
                setattr(other, attribute, old)
            return True
        return False

    def queue_story(self, key: str) -> None:
        if key not in self.story_seen:
            self.story_seen.add(key)
            self.story_events.append(key)

    def _update_enemy(self, enemy: Enemy, living: list[Player], dt: float) -> None:
        update_enemy(self, enemy, living, dt)


@dataclass
class ProfileLaunch:
    username: str
    developer: bool
    lobby: Lobby
    encounter: Encounter
    phase: str
    notice: str = ""


@dataclass
class FirstPlayableSession:
    """Own the profile, lobby, encounter, and their GUI transitions."""

    store: ProfileStore
    profile: ProfileScreen
    lobby: Lobby = field(default_factory=Lobby)
    encounter: Encounter = field(default_factory=Encounter)
    username: str = ""
    developer: bool = False
    notice: str = ""
    phase: str = "profile"
    running: bool = True
    training: TrainingNexus | None = None
    training_completed: bool = False
    resume_after_training: Encounter | None = None
    cutscene: CutscenePlayer | None = None
    cutscene_audio: CutsceneAudio = field(default_factory=CutsceneAudio)
    combat_audio: CombatAudio = field(default_factory=CombatAudio)
    reduced_motion: bool = False
    journal: GuardianJournal = field(default_factory=GuardianJournal)
    journal_return: str = "playing"
    trial_return: Encounter | None = None
    trial_time: float = 0.0
    upgrade_menu: UpgradeMenu = field(default_factory=UpgradeMenu)
    npc_visit: NpcVisit | None = None
    campaign_map: CampaignMap = field(default_factory=CampaignMap)

    transition: LevelTransition | None = None
    transition_audio: TransitionAudio = field(default_factory=TransitionAudio)
    next_encounter: Encounter | None = None

    def _begin_transition(self, kind: str, next_game: Encounter | None = None) -> None:
        self.next_encounter = next_game
        destination = LEVELS[next_game.level - 1].name if next_game else ""
        self.transition = LevelTransition(kind, destination)
        self.phase = "transition"
        self.cutscene_audio.stop()
        self.combat_audio.stop()
        self.encounter.sound_events.clear()
        self.transition_audio.play(pygame, kind, muted=self.combat_audio.muted)

    def _finish_transition(self) -> None:
        self.transition_audio.stop(pygame)
        if self.next_encounter is not None:
            self.encounter = self.next_encounter
            self.notice = ""
        self.next_encounter = None
        self.transition = None
        self.phase = "playing"

    def _advance_level(self) -> None:
        next_game = self.encounter.advance()
        if next_game is not None:
            self._begin_transition("advance", next_game)

    def handle_event(self, event: Any, screen: Any) -> None:
        if event.type == pygame.QUIT or (
            event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        ):
            self.running = False
            self.transition_audio.stop(pygame)
            self.cutscene_audio.stop()
            self.combat_audio.stop()
        elif (
            event.type == pygame.KEYDOWN
            and event.key == getattr(pygame, "K_v", None)
            and self.phase != "profile"
        ):
            self.transition_audio.stop(pygame)
            self.combat_audio.muted = not self.combat_audio.muted
            self.cutscene_audio.muted = self.combat_audio.muted
            self.combat_audio.stop()
            self.cutscene_audio.stop()
            if self.phase == "cutscene" and self.cutscene is not None:
                self.cutscene_audio.play(pygame, self.cutscene.scene, self.cutscene.line)
            self.notice = "Sound off" if self.combat_audio.muted else "Sound on"
            if self.phase == "playing":
                self.encounter.combat.announce(self.notice)
        elif self.phase == "transition":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F6:
                    self._finish_transition()
                elif event.key == pygame.K_h:
                    self.reduced_motion = not self.reduced_motion
        elif self.phase == "upgrades":
            self._upgrade_event(event)
        elif self.phase == "npc":
            self._npc_event(event)
        elif self.phase == "map":
            self._map_event(event, screen)
        elif self.phase == "journal":
            self._journal_event(event)
        elif (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_b
            and self.phase in ("splash", "playing", "training")
        ):
            self.journal_return = self.phase
            self.phase = "journal"
        elif self.phase == "profile":
            self._profile_event(event, screen)
        elif self.phase == "splash":
            self._splash_event(event, screen)
        elif self.phase == "cutscene":
            self._cutscene_event(event, screen)
        elif self.phase == "training":
            self._training_event(event)
        else:
            self._game_event(event, screen)

    def _profile_event(self, event: Any, screen: Any) -> None:
        action = _handle_profile_event(self.profile, event, screen)
        if action is None:
            return
        try:
            opened = _open_profile(self.store, self.profile, action)
        except (OSError, ValueError) as exc:
            self.profile.error = str(exc)
            return
        self.username = opened.username
        self.developer = opened.developer
        self.lobby = opened.lobby
        self.encounter = opened.encounter
        self.phase = opened.phase
        self.notice = opened.notice
        self.training_completed = self.developer or self.store.training_completed(
            self.username
        )
        self.resume_after_training = None
        self.training = None
        if self.phase == "playing" and not self.training_completed:
            self.start_training(resume=self.encounter)

    def _splash_event(self, event: Any, screen: Any) -> None:
        replay = event.type == pygame.KEYDOWN and event.key == pygame.K_t
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = _canvas_point(screen, event.pos)
            replay = bool(point and _rect_contains(PRACTICE_RECT, point))
        if replay:
            self.start_training()
        elif event.type == pygame.KEYDOWN and event.key == getattr(pygame, "K_c", None):
            self._open_map()
        elif _handle_splash_event(self.lobby, event, screen):
            if self.training_completed:
                self.encounter = Encounter.with_party(
                    self.lobby.roles, self.lobby.player_count
                )
                self.phase = "playing"
            else:
                self.start_training()

    def start_training(self, resume: Encounter | None = None) -> None:
        """Start or replay practice with the party selected in the lobby."""
        self.encounter = Encounter.with_party(self.lobby.roles, self.lobby.player_count)
        self.resume_after_training = resume
        if resume is not None:
            for old, new in zip(resume.players, self.encounter.players):
                new.active = old.active
        self.training = TrainingNexus(self.encounter)
        self.notice = ""
        self.phase = "training"

    def finish_training(self) -> None:
        """Persist completion, then open level one or resume a checkpoint."""
        if self.training is None:
            return
        if not self.training_completed and not self.training.complete:
            return
        if not self.training_completed:
            try:
                self.store.complete_training(self.username)
            except (OSError, ValueError) as exc:
                self.notice = f"Could not save training: {exc}. Press F to retry."
                return
            self.training_completed = True
        party = self.encounter.players
        self.encounter = Encounter.with_party([p.role for p in party], 1)
        for old, new in zip(party, self.encounter.players):
            new.active = old.active
        if self.resume_after_training is not None:
            self.encounter = self.resume_after_training
        self.resume_after_training = None
        self.training = None
        self.phase = "playing"
        self.notice = ""

    def _training_event(self, event: Any) -> None:
        if event.type != pygame.KEYDOWN or self.training is None:
            return
        if self._ability_key(event.key):
            return
        if event.key == getattr(pygame, "K_TAB", None):
            self.encounter.switch_solo()
        elif event.key == pygame.K_F6 and self.training_completed:
            self.finish_training()
        elif event.key == pygame.K_f:
            if self.training.advance():
                self.finish_training()
        elif event.key == pygame.K_r:
            self.start_training(resume=self.resume_after_training)
        elif event.key == pygame.K_m:
            self.phase = "splash"
        elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.encounter.toggle_player(event.key - pygame.K_1)
            # Recheck the beacon after party membership changes.
            if self.training.lesson == 2:
                self.training.ready = False

    def _game_event(self, event: Any, screen: Any) -> None:
        if event.type == pygame.KEYDOWN:
            self._game_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = _canvas_point(screen, event.pos)
            if point and self.encounter.status == "won":
                if _rect_contains(NEXT_BUTTON_RECT, point):
                    self._advance_level()
                    return
                self.encounter, self.notice = _handle_won_click(
                    self.store,
                    self.username,
                    self.encounter,
                    self.developer,
                    point,
                    notice=self.notice,
                )

    def _game_key(self, key: int) -> None:
        if key == pygame.K_u and not self.encounter.simulation:
            self.phase = "upgrades"
            self.upgrade_menu.message = ""
            return
        if (
            self.encounter.sovereign
            and self.encounter.sovereign.qte
            and key in (pygame.K_f, pygame.K_F6)
        ):
            self.encounter.sovereign.rhythm(self.encounter, skip=key == pygame.K_F6)
            return
        if self._ability_key(key):
            return
        if self.trial_return is not None and key in (
            pygame.K_r,
            pygame.K_s,
            pygame.K_n,
            pygame.K_RETURN,
        ):
            return
        if key == pygame.K_r:
            old = self.encounter
            self.encounter = Encounter.with_party(
                [p.role for p in old.players], 1, old.level
            )
            for previous, new in zip(old.players, self.encounter.players):
                new.active = previous.active
            self.encounter.upgrades = old.upgrades
            self.encounter.unlocked_level = old.unlocked_level
            self.encounter.rewards = old.rewards.copy()
            self.encounter.apply_upgrades()
            for player in self.encounter.players:
                player.health = self.encounter.max_health(player)
            self.notice = ""
        elif key == pygame.K_s and self.encounter.status == "won":
            self.notice = _save_checkpoint(
                self.store, self.username, self.encounter, self.developer
            )
        elif key in (pygame.K_n, pygame.K_RETURN):
            self._advance_level()
        elif key == pygame.K_TAB:
            self.encounter.switch_solo()
        elif key == pygame.K_f:
            self.npc_visit = self.encounter.interact()
            if self.npc_visit is not None:
                self.phase = "npc"
            else:
                self._enter_trial()
        elif key == pygame.K_F9 and self.trial_return is not None:
            self._leave_trial()
        elif key == pygame.K_m:
            if self.trial_return is not None:
                self._leave_trial()
            self._open_map()
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.encounter.toggle_player(key - pygame.K_1)

    def _ability_key(self, key: int) -> bool:
        names = (
            ("K_q", "K_e", "K_z", "K_x"),
            ("K_DELETE", "K_END", "K_PAGEDOWN", "K_HOME"),
            ("K_COMMA", "K_PERIOD", "K_SLASH", "K_RSHIFT"),
        )
        groups = tuple(
            tuple(getattr(pygame, name, None) for name in group) for group in names
        )
        for index, group in enumerate(groups):
            if key in group:
                sovereign = self.encounter.sovereign
                role = self.encounter.players[index].role
                if sovereign and (sovereign.frozen.get(role, 0) > 0 or sovereign.qte):
                    return True
                if self.encounter.sovereign and self.encounter.sovereign.form(
                    self.encounter, self.encounter.players[index], group.index(key)
                ):
                    return True
                self.encounter.combat.cast(
                    self.encounter, self.encounter.players[index], group.index(key)
                )
                return True
        return False

    def _upgrade_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        menu = self.upgrade_menu
        if event.key == pygame.K_u:
            self.phase = "playing"
        elif event.key == pygame.K_TAB:
            menu.role = (menu.role + 1) % 3
            menu.message = ""
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            menu.branch = (menu.branch + (1 if event.key == pygame.K_RIGHT else -1)) % 3
            menu.message = ""
        elif event.key == pygame.K_RETURN:
            role = tuple(TREES)[menu.role]
            if self.encounter.upgrades.buy(role, menu.branch):
                menu.message = "Upgrade purchased. Effects are active. Save at the completed-zone beacon."
                self.encounter.apply_upgrades()
            else:
                menu.message = "Need a point and another cleared zone for each new tier; maximum tier is 4."

    def _npc_event(self, event):
        if event.type != pygame.KEYDOWN or self.npc_visit is None:
            return
        if event.key == getattr(pygame, "K_u", None) and self.npc_visit.npc["name"] in (
            "Tharn the Gemsmith",
            "Dr. Vex",
        ):
            self.upgrade_menu.role = 2 if self.npc_visit.npc["name"] == "Dr. Vex" else 0
            self.upgrade_menu.branch = (
                1 if self.npc_visit.npc["name"] == "Dr. Vex" else 0
            )
            self.upgrade_menu.message = "Spend points earned by completing zones."
            self.phase = "upgrades"
            self.npc_visit = None
        elif self.npc_visit.npc["name"] == "Echo of You" and event.key in (
            getattr(pygame, "K_1", -1),
            getattr(pygame, "K_2", -2),
        ):
            accept = event.key == pygame.K_1
            prior_choice = any(
                r.startswith("Reflection:") for r in self.encounter.rewards
            )
            self.encounter.rewards.add(
                "Reflection: acceptance" if accept else "Reflection: courage"
            )
            if accept and not prior_choice:
                for player in self.encounter.players:
                    player.health = min(
                        self.encounter.max_health(player), player.health + 1
                    )
            elif not prior_choice:
                for fighter in self.encounter.combat.fighters.values():
                    fighter.energy = 100
            self.encounter.combat.announce(
                "You understand your reflection. Carry that choice into the Rift."
            )
            self.phase = "playing"
            self.npc_visit = None
        elif event.key == pygame.K_b:
            self.phase = "playing"
            self.npc_visit = None
        elif event.key == pygame.K_f:
            self.npc_visit.line += 1
            if self.npc_visit.line >= len(self.npc_visit.npc["lines"]):
                self.phase = "playing"
                self.npc_visit = None

    def _journal_event(self, event: Any) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_b:
            self.phase = self.journal_return
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.journal.change_tab(-1 if event.key == pygame.K_LEFT else 1)
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            self.journal.scroll += -3 if event.key == pygame.K_UP else 3

    def _open_map(self) -> None:
        self.campaign_map.camp = False
        self.campaign_map.message = ""
        self.lobby.roles = [player.role for player in self.encounter.players]
        self.lobby.selected_slot = 0
        self.campaign_map.clamp(self.encounter.unlocked_level)
        self.phase = "map"

    def _launch_map_zone(self, level: int) -> None:
        old = self.encounter
        game = Encounter.with_party(self.lobby.roles, 1, level)
        for previous, player in zip(old.players, game.players):
            player.active = previous.active
        game.upgrades = Upgrades.from_dict(old.upgrades.to_dict(), len(LEVELS))
        game.rewards = old.rewards.copy()
        game.unlocked_level = old.unlocked_level
        game.apply_upgrades()
        self.encounter = game
        self.notice = ""
        self.phase = "playing"

    def _map_event(self, event: Any, screen: Any) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = _canvas_point(screen, event.pos)
            action = self.campaign_map.click(point, self.encounter.unlocked_level) if point else None
            if isinstance(action, int):
                self._launch_map_zone(action)
            elif action == "training":
                self.campaign_map.camp = False
                self.start_training(resume=self.encounter)
            return
        if event.type != pygame.KEYDOWN:
            return
        if self.campaign_map.camp:
            if event.key in (pygame.K_c, pygame.K_b):
                self.campaign_map.camp = False
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.campaign_map.camp_tab = (self.campaign_map.camp_tab + (1 if event.key == pygame.K_RIGHT else -1)) % 3
            elif self.campaign_map.camp_tab == 0:
                role_keys = (
                    getattr(pygame, "K_1", None),
                    getattr(pygame, "K_2", None),
                    getattr(pygame, "K_3", None),
                )
                if event.key in role_keys:
                    self.lobby.choose_role(ROLES[role_keys.index(event.key)])
            elif event.key == pygame.K_f and self.campaign_map.camp_tab == 2:
                self.campaign_map.play_pebble_dash(self.encounter.rewards)
            return
        if event.key in (pygame.K_m, pygame.K_b):
            self.phase = "playing"
        elif event.key == pygame.K_c:
            self.campaign_map.camp = True
        elif event.key == pygame.K_t:
            self.start_training(resume=self.encounter)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.campaign_map.select(1 if event.key == pygame.K_RIGHT else -1, self.encounter.unlocked_level)
        elif event.key == pygame.K_RETURN:
            self._launch_map_zone(self.campaign_map.selected + 1)

    def _enter_trial(self) -> None:
        game = self.encounter
        if self.trial_return is not None or game.level < 4:
            return
        if (
            not game.combat.trial_unlocked
            or game.combat.clock > game.combat.trial_until
        ):
            return
        if not any(p.alive and hypot(p.x - 85, p.y - 305) < 65 for p in game.players):
            game.combat.announce(
                "Titan Arena gate revealed: reach the golden glyph at the lower left."
            )
            return
        self.trial_return = game
        trial = Encounter.with_party([p.role for p in game.players], 1, 6)
        trial.upgrades = Upgrades.from_dict(game.upgrades.to_dict(), len(LEVELS))
        trial.rewards = game.rewards.copy()
        trial.apply_upgrades()
        for old, new in zip(game.players, trial.players):
            new.active = old.active
        trial.simulation = True
        trial.crystals = []
        trial.enemies = [
            Enemy(450, 200, health=8, name="Echo of You", element="thunder"),
            Enemy(600, 320, health=8, element="energy"),
        ]
        self.encounter = trial
        self.trial_time = 30

    def _leave_trial(self) -> None:
        if self.trial_return is not None:
            self.encounter = self.trial_return
            self.trial_return = None
            self.encounter.combat.announce(
                "Echo of You complete. Your campaign party and progress are restored."
            )

    def _queue_zone_entry(self) -> None:
        if self.encounter.simulation:
            return
        key = {1: "verdant", 7: "rift"}.get(self.encounter.level)
        if key:
            self.encounter.queue_story(key)

    def _start_pending_cutscene(self) -> bool:
        if not self.encounter.story_events:
            return False
        self.cutscene = CutscenePlayer.open(self.encounter.story_events.pop(0))
        self.cutscene.reduced_motion = self.reduced_motion
        self.cutscene_audio.play(pygame, self.cutscene.scene)
        self.phase = "cutscene"
        return True

    def _cutscene_event(self, event: Any, screen: Any) -> None:
        if self.cutscene is None:
            return
        previous_line = self.cutscene.line
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if _canvas_point(screen, event.pos) is not None:
                self.cutscene.advance()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_f:
                self.cutscene.advance()
            elif event.key == pygame.K_F6:
                self.cutscene.skip()
            elif event.key == pygame.K_h:
                self.reduced_motion = not self.reduced_motion
                self.cutscene.reduced_motion = self.reduced_motion
        if self.cutscene.line != previous_line and not self.cutscene.finished:
            self.cutscene_audio.play_line(
                pygame, self.cutscene.scene, self.cutscene.line
            )
        if self.cutscene.finished:
            self.cutscene_audio.stop()
            self.cutscene = None
            self.phase = "playing"

    def draw(self, canvas: Any, pg: Any, title: Any, body: Any, dt: float) -> None:
        if self.phase not in ("playing", "training"):
            if self.phase == "cutscene":
                self.combat_audio.stop_attacks()
            else:
                self.combat_audio.stop()
            self.encounter.sound_events.clear()
        if self.phase == "transition" and self.transition is not None:
            _draw(canvas, self.encounter, pg, title, body, show_end=False)
            self.transition.draw(canvas, pg, title, body,
                                 reduced_motion=self.reduced_motion,
                                 muted=self.combat_audio.muted,
                                 players=self.encounter.players)
            if self.transition.update(dt):
                self._finish_transition()
        elif self.phase == "profile":
            draw_profile(canvas, self.profile, pg, title, body)
        elif self.phase == "upgrades":
            self.upgrade_menu.draw(canvas, pg, title, body, self.encounter.upgrades)
        elif self.phase == "npc" and self.npc_visit:
            self.npc_visit.draw(canvas, pg, title, body)
        elif self.phase == "journal":
            self.journal.draw(
                canvas,
                pg,
                title,
                body,
                self.encounter.combat.stage,
                self.encounter.rewards,
            )
        elif self.phase == "map":
            self.campaign_map.draw(
                canvas,
                pg,
                title,
                body,
                unlocked=self.encounter.unlocked_level,
                current_level=self.encounter.level,
                cleared=self.encounter.upgrades.cleared,
                rewards=self.encounter.rewards,
                roles=self.lobby.roles,
                active=[player.active for player in self.encounter.players],
            )
        elif self.phase == "splash":
            draw_splash(
                canvas,
                self.lobby,
                pg,
                title,
                body,
                training_completed=self.training_completed,
            )
        elif self.phase == "cutscene" and self.cutscene is not None:
            self.cutscene.update(dt)
            roles = [p.role for p in self.encounter.players if p.active]
            draw_cutscene(
                canvas,
                self.cutscene,
                pg,
                title,
                body,
                roles,
                muted=self.cutscene_audio.muted,
            )
        else:
            if self.phase == "playing" and self.encounter.status == "playing":
                self._queue_zone_entry()
                if self._start_pending_cutscene():
                    self.draw(canvas, pg, title, body, 0)
                    return
            keys = pg.key.get_pressed()
            player_two_active = self.encounter.players[1].active
            controls = _read_controls(keys, player_two_active)
            if self.phase == "training" and self.training is not None:
                self.training.update(dt, controls)
                self.combat_audio.play_pending(pg, self.training.game.sound_events)
                _draw_training_scene(
                    canvas,
                    self.training,
                    pg,
                    body,
                    can_skip=self.training_completed,
                    notice=self.notice,
                )
                return
            previous_status = self.encounter.status
            self.encounter.update(dt, controls)
            self.combat_audio.play_pending(pg, self.encounter.sound_events)
            if self.trial_return is not None:
                self.trial_time -= min(0.05, max(0, dt))
                if (
                    self.trial_time <= 0
                    or self.encounter.status == "lost"
                    or all(not e.alive for e in self.encounter.enemies)
                ):
                    self._leave_trial()
            if previous_status == "playing" and self.encounter.status == "lost":
                self._begin_transition("defeat")
                self.draw(canvas, pg, title, body, 0)
                return
            if self.encounter.status == "playing" and self._start_pending_cutscene():
                self.draw(canvas, pg, title, body, 0)
                return
            _draw(
                canvas,
                self.encounter,
                pg,
                title,
                body,
                notice=self.notice,
                can_save=not self.developer,
            )


def run(resolution: tuple[int, int] = (960, 540)) -> int:
    """Open profiles, character selection, and the local encounter."""
    if pygame is None:
        raise RuntimeError("Pygame CE is required to launch the game")
    pygame.init()
    screen = pygame.display.set_mode(resolution, pygame.RESIZABLE)
    pygame.display.set_caption("Kaiju Guardians - First Playable")
    canvas = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    title = pygame.font.Font(None, 48)
    body = pygame.font.Font(None, 28)
    session = FirstPlayableSession(
        ProfileStore(),
        ProfileScreen(developer_enabled=environ.get(DEV_ENV) == "1"),
    )
    pygame.key.start_text_input()
    while session.running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            session.handle_event(event, screen)
        session.draw(canvas, pygame, title, body, dt)
        size = screen.get_size()
        scale = min(size[0] / WIDTH, size[1] / HEIGHT)
        image = pygame.transform.smoothscale(
            canvas, (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
        )
        screen.fill((8, 16, 28))
        screen.blit(image, image.get_rect(center=screen.get_rect().center))
        pygame.display.flip()
    pygame.quit()
    return 0


def _open_profile(
    store: ProfileStore, model: ProfileScreen, action: str
) -> ProfileLaunch:
    if action == "new":
        store.create(model.username)
        return ProfileLaunch(model.username, False, Lobby(), Encounter(), "splash")
    if action == "continue":
        progress = store.load(model.username)
        lobby, game = _restore_progress(progress)
        return ProfileLaunch(
            model.username, False, lobby, game, "playing", "Saved checkpoint loaded"
        )
    if action == "developer" and model.developer_enabled:
        game = Encounter.with_party(list(ROLES), 1, model.developer_level)
        return ProfileLaunch(
            DEV_USERNAME, True, Lobby(), game, "playing", "Developer level access"
        )
    raise ValueError("Unknown profile action")


def _handle_profile_event(model: ProfileScreen, event: Any, screen: Any) -> str | None:
    if event.type == pygame.TEXTINPUT:
        model.add_text(event.text)
        return None
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        point = _canvas_point(screen, event.pos)
        return model.click(*point) if point else None
    if event.type != pygame.KEYDOWN:
        return None
    if event.key == pygame.K_BACKSPACE:
        model.backspace()
    elif event.key == pygame.K_RETURN:
        return "new"
    elif event.key == pygame.K_F5:
        return "continue"
    elif event.key == pygame.K_F10 and model.developer_enabled:
        return "developer"
    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
        direction = 1 if event.key == pygame.K_RIGHT else -1
        model.developer_level += direction
        model.developer_level = max(1, min(len(LEVELS), model.developer_level))
    return None


def _restore_progress(progress: Progress) -> tuple[Lobby, Encounter]:
    progress.validate()
    lobby = Lobby()
    lobby.roles = list(progress.roles)
    last_slot = max(index + 1 for index, active in enumerate(progress.active) if active)
    lobby.set_player_count(last_slot)
    game = Encounter.with_party(lobby.roles, last_slot, progress.level)
    game.upgrades = (
        Upgrades.from_dict(progress.upgrades, len(LEVELS))
        if progress.upgrades
        else game.upgrades
    )
    if progress.completed and not progress.upgrades:
        # Older completed profiles predate the per-zone upgrade ledger.
        game.upgrades.cleared.add(len(LEVELS))
    game.rewards = set(progress.rewards)
    game.unlocked_level = progress.highest_unlocked
    game.apply_upgrades()
    for player, active in zip(game.players, progress.active):
        player.active = active
        player.health = game.max_health(player)
    return lobby, game


def _save_checkpoint(
    store: ProfileStore, username: str, game: Encounter, developer: bool
) -> str:
    if developer:
        return "Developer sessions do not save"
    players = game.players
    roles = (players[0].role, players[1].role, players[2].role)
    active = (players[0].active, players[1].active, players[2].active)
    next_level = max(game.unlocked_level, min(game.level + 1, len(LEVELS)))
    game.unlocked_level = max(game.unlocked_level, next_level)
    game.upgrades.cleared.add(game.level)
    progress = Progress(
        next_level,
        roles,
        active,
        completed=len(LEVELS) in game.upgrades.cleared,
        upgrades=game.upgrades.to_dict(),
        rewards=tuple(sorted(game.rewards)),
        unlocked_level=game.unlocked_level,
    )
    try:
        store.save(username, progress)
    except (OSError, ValueError) as exc:
        return f"Save failed: {exc}"
    if progress.completed:
        return f"Saved for {username}: campaign complete"
    return f"Saved for {username}: continue at level {next_level}"


def _handle_won_click(
    store: ProfileStore,
    username: str,
    game: Encounter,
    developer: bool,
    point: tuple[int, int],
    *,
    notice: str,
) -> tuple[Encounter, str]:
    if not developer and _rect_contains(SAVE_BUTTON_RECT, point):
        return game, _save_checkpoint(store, username, game, developer)
    if _rect_contains(NEXT_BUTTON_RECT, point):
        next_game = game.advance()
        if next_game is not None:
            return next_game, ""
    return game, notice


def _rect_contains(rect: tuple[int, int, int, int], point: tuple[int, int]) -> bool:
    x, y, width, height = rect
    return x <= point[0] < x + width and y <= point[1] < y + height


def _handle_splash_event(lobby: Lobby, event: Any, screen: Any) -> bool:
    """Apply splash input and return True when Start is chosen."""
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        point = _canvas_point(screen, event.pos)
        return bool(point and lobby.click(*point))
    if event.type != pygame.KEYDOWN:
        return False
    if event.key == pygame.K_RETURN:
        return True
    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
        lobby.set_player_count(event.key - pygame.K_1 + 1)
    elif event.key == pygame.K_LEFT:
        lobby.cycle_role(-1)
    elif event.key == pygame.K_RIGHT:
        lobby.cycle_role(1)
    elif event.key == pygame.K_TAB:
        next_slot = (lobby.selected_slot + 1) % lobby.player_count
        lobby.select_slot(next_slot)
    return False


def _read_controls(
    keys: Any, player_two_active: bool
) -> dict[int, tuple[int, int, bool]]:
    arrows_x = int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])
    arrows_y = int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])
    first_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    first_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
    if not player_two_active:
        first_x += arrows_x
        first_y += arrows_y
    return {
        0: (
            first_x,
            first_y,
            bool(keys[pygame.K_SPACE]),
        ),
        1: (
            arrows_x if player_two_active else 0,
            arrows_y if player_two_active else 0,
            bool(keys[pygame.K_RCTRL]),
        ),
        2: (
            int(keys[pygame.K_l]) - int(keys[pygame.K_j]),
            int(keys[pygame.K_k]) - int(keys[pygame.K_i]),
            bool(keys[pygame.K_RETURN]),
        ),
    }


def _canvas_point(screen: Any, position: tuple[int, int]) -> tuple[int, int] | None:
    width, height = screen.get_size()
    if width <= 0 or height <= 0:
        return None
    scale = min(width / WIDTH, height / HEIGHT)
    image_width = max(1, int(WIDTH * scale))
    image_height = max(1, int(HEIGHT * scale))
    # Match the integer Rect.center used to place the rendered image.
    left = width // 2 - image_width // 2
    top = height // 2 - image_height // 2
    x, y = position[0] - left, position[1] - top
    if not (0 <= x < image_width and 0 <= y < image_height):
        return None
    return int(x * WIDTH / image_width), int(y * HEIGHT / image_height)


def _draw(
    surface: Any,
    game: Encounter,
    pg: Any,
    title: Any,
    body: Any,
    *,
    notice: str = "",
    can_save: bool = True,
    show_end: bool = True,
) -> None:
    """Draw original graphics using small, independent scene layers."""
    _draw_background(surface, game, pg)
    _draw_beacon(surface, game, pg, body)
    _draw_crystals(surface, game, pg)
    _draw_enemies(surface, game, pg, body)
    _draw_zone_objective(surface, game, pg, body)
    _draw_guardian_effects(surface, game, pg, body)
    _draw_players(surface, game, pg, body)
    _draw_hud(surface, game, body)
    if show_end and game.status != "playing":
        _draw_end_screen(
            surface, game, pg, title, body, notice=notice, can_save=can_save
        )


def _draw_training_scene(
    surface: Any,
    training: TrainingNexus,
    pg: Any,
    body: Any,
    *,
    can_skip: bool = False,
    notice: str = "",
) -> None:
    game = training.game
    _draw_background(surface, game, pg)
    if training.lesson == 2:
        _draw_beacon(surface, game, pg, body)
    _draw_crystals(surface, game, pg)
    _draw_enemies(surface, game, pg)
    _draw_players(surface, game, pg, body)
    draw_training(surface, training, pg, body, can_skip=can_skip, notice=notice)


def _draw_background(surface: Any, game: Encounter, pg: Any) -> None:
    layout = LEVELS[game.level - 1]
    surface.fill(layout.background)
    for column in range(0, WIDTH, 48):
        pg.draw.line(surface, (24, 59, 68), (column, 75), (column + 90, HEIGHT), 2)
    for row in range(85, HEIGHT, 48):
        pg.draw.line(surface, (27, 65, 70), (0, row), (WIDTH, row), 2)
    pg.draw.rect(surface, (18, 36, 49), (0, 0, WIDTH, 75))
    pg.draw.rect(surface, (47, 112, 107), (24, 92, 912, 424), 3, 20)
    for x, y, radius in ((170, 145, 30), (575, 105, 24), (610, 450, 38)):
        pg.draw.circle(surface, (39, 92, 88), (x, y), radius)
        pg.draw.circle(surface, (62, 142, 125), (x, y), radius, 3)
    if not game.training:
        draw_zone_decor(surface, game.level, pg, layout.accent)


def _draw_beacon(surface: Any, game: Encounter, pg: Any, body: Any) -> None:
    ready = (
        not game.crystals
        and all(not enemy.alive for enemy in game.enemies)
        and (not game.objective.required or game.objective.complete)
    )
    x, y = (int(value) for value in game.beacon)
    accent = LEVELS[game.level - 1].accent
    ring = accent if ready else (126, 150, 163)
    gem = (230, 255, 239) if ready else (148, 178, 193)
    pg.draw.circle(surface, (20, 42, 56), (x, y), 62)
    pg.draw.circle(surface, ring, (x, y), 58, 6)
    pg.draw.circle(surface, ring, (x, y), 44, 3)
    if not draw_asset(surface, pg, "Beacon Ready" if ready else "Beacon Locked",
                      (x, y), size=112):
        pg.draw.polygon(surface, gem, ((x, y - 38), (x + 26, y), (x, y + 38), (x - 26, y)))
    label = "BEACON READY" if ready else "BEACON LOCKED"
    _put_text(surface, body, label, (229, 247, 235), (x - 86, y - 91))
    hint = "STEP INSIDE" if ready else "CLEAR OBJECTIVES"
    _put_text(surface, body, hint, (208, 233, 222), (x - 86, y + 69))


def _draw_crystals(surface: Any, game: Encounter, pg: Any) -> None:
    for x, y in game.crystals:
        if draw_asset(surface, pg, "Crystal", (x, y), size=50):
            continue
        pg.draw.circle(surface, (43, 121, 130), (int(x), int(y)), 27)
        points = ((x, y - 23), (x + 17, y), (x, y + 23), (x - 17, y))
        pg.draw.polygon(surface, (108, 236, 225), points)
        pg.draw.line(surface, (225, 255, 247), (x, y - 15), (x + 7, y), 3)


def _draw_enemies(surface: Any, game: Encounter, pg: Any, body=None) -> None:
    for enemy in game.enemies:
        if not enemy.alive:
            continue
        x, y = int(enemy.x), int(enemy.y)
        pg.draw.circle(surface, (36, 35, 58), (x, y), 27)
        color = {
            "earth": (166, 149, 112),
            "heat": (220, 119, 86),
            "pressure": (118, 159, 217),
            "tech": (113, 202, 188),
            "thunder": (215, 178, 117),
            "rift": (175, 113, 211),
        }.get(enemy.element, (169, 93, 152))
        phased = (
            enemy.name in ("Ash Wraith", "Signal Wraith", "Void Wisp", "Rift Beast")
            and enemy.age % 4 < 1.5
        )
        illustrated = draw_asset(
            surface, pg, enemy.name or "Training Target", (x, y - 5),
            size=90 if enemy.boss else 64,
            clock=0 if enemy.stunned > 0 else enemy.age,
            opacity=105 if phased else 255,
        )
        if not illustrated:
            pg.draw.circle(surface, color, (x, y), 22, 3 if phased else 0)
        if enemy.name in ("Shardling", "Orbital Mine") and enemy.age % 2 > 1.2:
            pg.draw.circle(surface, (247, 188, 129), (x, y), 36, 3)
        if enemy.name == "Urban Drone":
            pg.draw.line(surface, (237, 136, 124), (x - 100, y), (x + 100, y), 2)
        if enemy.boss and body:
            label = body.render(enemy.name, True, (238, 221, 173))
            surface.blit(label, label.get_rect(center=(x, y - 67)))
            closed = not game.objective.complete or game.objective.exposure <= 0
            if game.sovereign:
                closed = game.sovereign.exposed <= 0 and not game.sovereign.final
            if closed:
                pg.draw.circle(surface, (170, 209, 232), (x, y), 39, 2)
        if not illustrated:
            pg.draw.circle(surface, (242, 173, 183), (x - 8, y - 5), 4)
            pg.draw.circle(surface, (242, 173, 183), (x + 8, y - 5), 4)
        if enemy.name:
            if not illustrated:
                pg.draw.circle(surface, LEVELS[game.level - 1].accent, (x, y), 33, 4)
            if any(
                p.alive and game.upgrades.has(p.role, "Arena Awareness")
                for p in game.players
            ):
                pg.draw.circle(surface, (246, 238, 134), (x, y + 18), 9, 3)
        if body:
            draw_health(surface, pg, body, enemy, enemy.max_health,
                        width=62 if enemy.boss else 46, offset=-46)


def _draw_zone_objective(surface: Any, game: Encounter, pg: Any, body: Any) -> None:
    if game.simulation:
        return
    if game.sovereign and game.sovereign.started:
        game.sovereign.draw(surface, pg, body, game.combat.clock)
        hint = game.sovereign.hint
    else:
        game.objective.draw(surface, pg, body)
        hint = game.objective.hint
    if game.objective.complete and not any(e.alive and e.boss for e in game.enemies):
        remaining = sum(e.alive for e in game.enemies)
        if remaining:
            hint = f"Chambers cleared. Defeat the remaining foes: {remaining}."
        elif game.crystals:
            hint = f"Foes cleared. Collect the remaining crystals: {len(game.crystals)}."
        else:
            hint = "All objectives cleared. Move any living guardian into the exit beacon."
    from kaiju_guardians.gameplay.cutscenes import wrapped_lines

    for i, line in enumerate(wrapped_lines(hint, body, 900)[:2]):
        _put_text(surface, body, line, (241, 231, 191), (32, 80 + i * 24))
    game.npcs.draw(surface, game, pg, body)
    if not draw_asset(surface, pg, ZONES[game.level - 1].shrine, SHRINE,
                      size=66, opacity=110 if game.shrine_used else 255):
        pg.draw.circle(surface, (155, 225, 201), SHRINE, 25, 3)
    if any(
        p.alive and hypot(p.x - SHRINE[0], p.y - SHRINE[1]) < 65 for p in game.players
    ):
        _put_text(
            surface,
            body,
            "Shrine spent" if game.shrine_used else "F: revive / heal",
            (199, 237, 206),
            (30, 230),
        )
    if game.combat.path_revealed and not game.secret_found:
        if not draw_asset(surface, pg, ZONES[game.level - 1].relic, SECRET, size=42):
            pg.draw.circle(surface, (240, 210, 119), SECRET, 16, 3)
        _put_text(surface, body, "PULSE: RELIC", (240, 210, 119), (775, 470))


def _draw_players(surface: Any, game: Encounter, pg: Any, body: Any) -> None:
    for index, player in enumerate(game.players):
        if player.active:
            role_index = ROLES.index(player.role)
            _draw_player(surface, player, role_index, COLORS[role_index], pg)
            draw_health(surface, pg, body, player, game.max_health(player), offset=34)
            if game.rewards:
                pg.draw.circle(
                    surface, (233, 212, 143), (int(player.x), int(player.y)), 35, 2
                )
    # Draw badges after every guardian so another sprite cannot cover a label.
    for index, player in enumerate(game.players):
        if player.active:
            draw_player_marker(surface, pg, body, index, (player.x, player.y),
                               fallen=not player.alive)


def _draw_player(
    surface: Any, player: Player, index: int, color: tuple[int, int, int], pg: Any
) -> None:
    x, y = int(player.x), int(player.y)
    if not player.alive:
        color = (90, 107, 111)
    if player.attack_flash:
        pg.draw.circle(surface, color, (x, y), PULSE_RADII[index], 5)
    pg.draw.ellipse(surface, (10, 33, 42), (x - 26, y + 18, 52, 14))
    state = "walk" if player.moving else "idle"
    elapsed = player.animation_time
    if player.damage_cooldown > 0.5:
        state = "hurt"
    if player.attack_flash:
        state, elapsed = "attack", max(0.0, 0.22 - player.attack_flash)
    if draw_guardian(
        surface, pg, player.role, (x, y - 7), state=state, elapsed=elapsed,
        left=player.facing_left, size=68 if player.role == "Suko" else 80,
        fallen=not player.alive,
    ):
        return
    points = (
        (x - 21, y + 14),
        (x - 34, y + 27),
        (x - 26, y - 14),
        (x, y - 31),
        (x + 25, y - 9),
        (x + 22, y + 21),
    )
    pg.draw.polygon(surface, color, points)
    pg.draw.circle(surface, color, (x, y - 6), 22)
    pg.draw.circle(surface, (11, 48, 54), (x + 9, y - 12), 4)


def _draw_guardian_effects(surface: Any, game: Encounter, pg: Any, body: Any) -> None:
    colors = {"Godzilla": COLORS[0], "Kong": COLORS[1], "Suko": COLORS[2]}
    if game.level in (3, 5):
        draw_asset(surface, pg, "Tunnel Ridge", (446, 255), size=(65, 98))
        pg.draw.rect(surface, (85, 95, 83), RIDGE, 3)
        _put_text(surface, body, "RIDGE", (180, 204, 168), (406, 195))
    for x, y, radius, element in HAZARDS[game.level]:
        hazard = {"heat": "Lava Pool", "pressure": "Puzzle Pump",
                  "thunder": "thunder", "rift": "gravity"}[element]
        draw_asset(surface, pg, hazard, (x, y), size=radius * 2, clock=game.combat.clock)
        pg.draw.circle(surface, (181, 101, 112), (x, y), radius, 3)
        _put_text(surface, body, element.upper(), (241, 186, 148), (x - 30, y - 8))
    previous_clip = surface.get_clip() if hasattr(surface, "get_clip") else None
    if previous_clip is not None:
        surface.set_clip((24, 100, 912, 375))
    for effect in game.combat.fields:
        name = "Boulder" if effect.kind == "boulder" else effect.kind
        draw_asset(surface, pg, name, (effect.x, effect.y),
                   size=int(effect.radius * 2), clock=game.combat.clock, opacity=180)
        pg.draw.circle(
            surface,
            colors[effect.owner],
            (int(effect.x), int(effect.y)),
            int(effect.radius),
            3,
        )
    for x, y, tx, ty, _left in game.combat.beams:
        if not draw_beam(surface, pg, (x, y), (tx, ty), game.combat.clock):
            pg.draw.line(surface, COLORS[0], (int(x), int(y)), (int(tx), int(ty)), 9)
    if previous_clip is not None:
        surface.set_clip(previous_clip)
    if game.combat.path_revealed:
        for x in range(160, 840, 80):
            if not draw_asset(surface, pg, "Star Fragment", (x, 425), size=18):
                pg.draw.circle(surface, (235, 218, 126), (x, 425), 5)
    if game.combat.lore_revealed:
        _put_text(
            surface,
            body,
            "LORE: The guardians' unity restores the elemental balance.",
            (244, 220, 154),
            (32, 425),
        )
    if (
        game.level >= 4
        and game.combat.trial_unlocked
        and game.combat.clock <= game.combat.trial_until
    ):
        pg.draw.circle(surface, (244, 220, 154), (85, 305), 34, 5)
        draw_asset(surface, pg, "Trial Portal", (85, 305), size=68)
        _put_text(surface, body, "F: TRIAL", (244, 220, 154), (40, 345))
    if game.combat.active("Lyra Companion"):
        leader = next((p for p in game.players if p.alive), None)
        if leader:
            if not draw_asset(surface, pg, "Lyra of the Echo Flame",
                              (leader.x - 35, leader.y + 25), size=44,
                              clock=game.combat.clock):
                pg.draw.circle(
                    surface,
                    (247, 195, 119),
                    (int(leader.x - 35), int(leader.y + 25)),
                    12,
                    3,
                )
    if game.combat.notice_time > 0:
        # Keep feedback short enough to fit, with full details in the journal.
        from kaiju_guardians.gameplay.cutscenes import wrapped_lines

        for row, line in enumerate(wrapped_lines(game.combat.notice, body, 900)[:2]):
            _put_text(surface, body, line, (241, 224, 168), (32, 130 + row * 24))
    if game.simulation:
        _put_text(
            surface,
            body,
            "ECHO OF YOU: 30-second safe campaign simulation / F9 return",
            (241, 224, 168),
            (32, 112),
        )
    for index, player in enumerate(game.players):
        if player.active:
            state = game.combat.fighters[player.role]
            slots = []
            for ability in ABILITIES[player.role]:
                remaining = state.cooldowns.get(ability.name, 0)
                slots.append(
                    "--"
                    if game.combat.stage < ability.unlock
                    else (f"{remaining:.0f}s" if remaining > 0 else "OK")
                )
            _put_text(
                surface,
                body,
                f"P{index + 1} {'/'.join(slots)}  E:{state.energy:.0f}",
                PLAYER_COLORS[index],
                (26 + index * 310, 485),
            )


def _draw_hud(surface: Any, game: Encounter, body: Any) -> None:
    zone = (
        "TITAN ARENA / ECHO OF YOU" if game.simulation else LEVELS[game.level - 1].name
    )
    heading = f"KAIJU GUARDIANS  /  LEVEL {game.level}: {zone}"
    _put_text(surface, body, heading, (203, 248, 224), (24, 18))
    cleared = sum(not enemy.alive for enemy in game.enemies)
    progress = (
        f"CRYSTALS {3 - len(game.crystals)}/3    FOES {cleared}/{len(game.enemies)}"
    )
    _put_text(surface, body, progress, (226, 243, 236), (24, 48))
    status = "   ".join(
        f"{index + 1}:{player.role} "
        f"{f'{player.health:.1f}/{game.max_health(player):g}' if player.active else 'OUT'}"
        for index, player in enumerate(game.players)
    )
    _put_text(surface, body, status, (218, 235, 224), (390, 48))
    controls = "SPACE pulse  Q/E/Z/X powers  F interact  U upgrades  M map  B guide  V sound"
    _put_text(surface, body, controls, (207, 231, 221), (35, 510))


def _put_text(
    surface: Any,
    font: Any,
    text: str,
    color: tuple[int, int, int],
    position: tuple[int, int],
) -> None:
    surface.blit(font.render(text, True, color), position)


def _draw_end_screen(
    surface: Any,
    game: Encounter,
    pg: Any,
    title: Any,
    body: Any,
    *,
    notice: str = "",
    can_save: bool = True,
) -> None:
    overlay = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
    overlay.fill((7, 23, 34, 205))
    surface.blit(overlay, (0, 0))
    if game.status == "won" and game.level < len(LEVELS):
        message = f"{LEVELS[game.level - 1].name} CLEARED!"
        subtitle = f"Beacon restored. {LEVELS[game.level].name.title()} awaits."
        action = "N / ENTER: next   U: upgrades   R: replay   M: map"
    elif game.status == "won":
        message = "EARTH'S GUARDIANS UNITED!"
        subtitle = "The Sovereign has fallen. All seven beacons are restored."
        action = "R replay   M map   ESC quit"
    else:
        message = "GUARDIANS DOWN"
        subtitle = "The shadows overwhelmed you."
        action = "R replay   M map   ESC quit"
    lines = ((title, message, 220), (body, subtitle, 275), (body, action, 315))
    for font, line, y in lines:
        image = font.render(line, True, (162, 244, 205))
        surface.blit(image, image.get_rect(center=(WIDTH // 2, y)))
    if game.status == "won":
        if can_save:
            pg.draw.rect(surface, (101, 215, 167), SAVE_BUTTON_RECT, border_radius=10)
            _put_text(
                surface, body, "S / CLICK: SAVE PROGRESS", (9, 40, 47), (356, 382)
            )
        if game.level < len(LEVELS):
            pg.draw.rect(surface, (116, 184, 235), NEXT_BUTTON_RECT, border_radius=10)
            _put_text(surface, body, "NEXT LEVEL  >", (9, 40, 47), (682, 382))
    if notice:
        image = body.render(notice, True, (228, 246, 220))
        surface.blit(image, image.get_rect(center=(WIDTH // 2, 455)))
