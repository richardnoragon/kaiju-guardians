"""
Combat Feedback System

Enhanced visual feedback for combat interactions.
Implements clear, immediate feedback for all combat outcomes.

Features:
- Damage numbers with size/color based on severity
- Hit confirmation effects (screen shake, flash)
- Critical hit special effects
- Status effect visual indicators
- Combo system visual multiplier
- Motion reduction support
- WCAG 2.1 AA accessibility compliance

Author: Kaiju Guardians Combat Team
Version: 1.0.0
Date: December 22, 2025
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from math import cos, pi, sin
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    EasingType,
    apply_easing,
)

# -----------------------------------------------------------------------------
# Enums and Constants
# -----------------------------------------------------------------------------


class DamageType(Enum):
    """Types of damage for visual differentiation."""

    NORMAL = auto()
    CRITICAL = auto()
    ELEMENTAL_FIRE = auto()
    ELEMENTAL_ICE = auto()
    ELEMENTAL_ELECTRIC = auto()
    HEALING = auto()
    SHIELDED = auto()
    RESISTED = auto()
    SUPER_EFFECTIVE = auto()


class HitConfirmationType(Enum):
    """Types of hit confirmation effects."""

    LIGHT = auto()  # Small hit
    MEDIUM = auto()  # Normal hit
    HEAVY = auto()  # Strong hit
    CRITICAL = auto()  # Critical hit
    BLOCKED = auto()  # Hit was blocked
    MISSED = auto()  # Attack missed


class StatusEffectType(Enum):
    """Visual types for status effects."""

    BUFF = auto()
    DEBUFF = auto()
    DOT = auto()  # Damage over time
    HOT = auto()  # Heal over time
    STUN = auto()
    SLOW = auto()
    HASTE = auto()
    SHIELD = auto()
    INVULNERABLE = auto()


class ScreenEffectType(Enum):
    """Types of full-screen effects."""

    SHAKE = auto()
    FLASH = auto()
    VIGNETTE = auto()
    CHROMATIC_ABERRATION = auto()
    RADIAL_BLUR = auto()


# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------


@dataclass
class DamageNumber:
    """Floating damage number with animation state."""

    value: int
    damage_type: DamageType
    position: Tuple[float, float]
    velocity: Tuple[float, float]
    lifetime: float
    max_lifetime: float
    scale: float = 1.0
    opacity: float = 1.0
    is_combo_finisher: bool = False
    combo_multiplier: float = 1.0
    # VIS-007 A10: Anticipation animation state
    anticipation_elapsed: float = 0.0
    anticipation_complete: bool = False
    anticipation_scale: float = 0.8  # Start compressed

    @property
    def is_expired(self) -> bool:
        """Check if number should be removed."""
        return self.lifetime <= 0

    @property
    def progress(self) -> float:
        """Animation progress (0.0 = start, 1.0 = end)."""
        return 1.0 - (self.lifetime / self.max_lifetime)


@dataclass
class StatusEffectIndicator:
    """Visual indicator for an active status effect."""

    effect_id: str
    effect_type: StatusEffectType
    icon_key: str
    name: str
    duration_remaining: float
    duration_max: float
    stacks: int = 1
    is_permanent: bool = False
    position: Tuple[int, int] = (0, 0)

    @property
    def duration_percent(self) -> float:
        """Get remaining duration as percentage."""
        if self.is_permanent or self.duration_max <= 0:
            return 1.0
        return max(0, min(1, self.duration_remaining / self.duration_max))


@dataclass
class HitConfirmation:
    """Hit confirmation effect state."""

    confirmation_type: HitConfirmationType
    position: Tuple[float, float]
    lifetime: float
    max_lifetime: float
    intensity: float = 1.0

    @property
    def is_expired(self) -> bool:
        return self.lifetime <= 0

    @property
    def progress(self) -> float:
        return 1.0 - (self.lifetime / self.max_lifetime)


@dataclass
class ScreenEffect:
    """Full-screen visual effect state."""

    effect_type: ScreenEffectType
    intensity: float
    duration: float
    max_duration: float
    direction: Tuple[float, float] = (0, 0)  # For shake direction

    @property
    def is_expired(self) -> bool:
        return self.duration <= 0

    @property
    def progress(self) -> float:
        return 1.0 - (self.duration / self.max_duration)

    @property
    def current_intensity(self) -> float:
        """Get intensity with falloff."""
        # Ease out - intensity decreases over time
        return self.intensity * (1.0 - self.progress)


@dataclass
class ComboState:
    """Current combo system state."""

    hit_count: int = 0
    multiplier: float = 1.0
    decay_timer: float = 0.0
    decay_max: float = 3.0  # Seconds before combo resets
    last_hit_time: float = 0.0
    highest_combo: int = 0
    total_damage: float = 0.0

    @property
    def decay_progress(self) -> float:
        """Get decay progress (0 = fresh, 1 = expired)."""
        if self.decay_max <= 0:
            return 0.0
        return max(0, min(1, 1.0 - (self.decay_timer / self.decay_max)))

    def add_hit(self, damage: float, is_critical: bool = False) -> float:
        """Add a hit to the combo and return multiplied damage."""
        self.hit_count += 1
        self.decay_timer = self.decay_max
        self.last_hit_time = time.time()
        self.total_damage += damage

        # Update highest combo
        if self.hit_count > self.highest_combo:
            self.highest_combo = self.hit_count

        # Calculate multiplier based on combo count
        # Every 5 hits increases multiplier by 0.1
        self.multiplier = 1.0 + (self.hit_count // 5) * 0.1
        if is_critical:
            self.multiplier += 0.1

        return damage * self.multiplier

    def reset(self) -> None:
        """Reset combo state."""
        self.hit_count = 0
        self.multiplier = 1.0
        self.decay_timer = 0
        self.total_damage = 0


@dataclass
class FeedbackEvent:
    """Diagnostic event for feedback system."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        result = {"name": self.name, "timestamp": self.timestamp}
        result.update(self.details)
        return result


FeedbackLogger = Callable[[FeedbackEvent], None]


# -----------------------------------------------------------------------------
# Main Feedback System
# -----------------------------------------------------------------------------


class CombatFeedbackSystem:
    """
    Centralized combat feedback management.

    Handles all visual feedback for combat:
    - Damage number spawning and animation
    - Hit confirmation effects
    - Screen effects (shake, flash)
    - Status effect indicators
    - Combo system visualization

    Accessibility Features:
    - Motion reduction mode (disables shake, reduces animations)
    - Alternative indicators for colorblind users
    - Screen reader announcements for significant events
    """

    # Damage number configuration
    DAMAGE_NUMBER_LIFETIME = 1.5
    DAMAGE_NUMBER_VELOCITY = (-20, -120)  # Drift up and slightly left
    DAMAGE_NUMBER_GRAVITY = 80
    MAX_DAMAGE_NUMBERS = 50
    # VIS-007 A10: Anticipation animation for damage pop
    DAMAGE_ANTICIPATION_MS = AnimationDuration.ANTICIPATION_QUICK  # 25ms
    DAMAGE_ANTICIPATION_EASING = EasingType.EASE_OUT_BACK

    # Screen shake configuration
    SHAKE_DECAY_RATE = 8.0
    MAX_SHAKE_INTENSITY = 15.0

    # Combo configuration
    COMBO_DECAY_TIME = 3.0

    def __init__(
        self,
        screen_size: Tuple[int, int],
        motion_reduced: bool = False,
        colorblind_mode: Optional[str] = None,
        event_logger: Optional[FeedbackLogger] = None,
    ):
        """
        Initialize combat feedback system.

        Args:
            screen_size: Screen dimensions for effect calculations
            motion_reduced: Enable reduced motion mode
            colorblind_mode: Colorblind filter mode if active
            event_logger: Optional callback for diagnostic events
        """
        self._screen_size = screen_size
        self._motion_reduced = motion_reduced
        self._colorblind_mode = colorblind_mode
        self._event_logger = event_logger

        # Active effects
        self._damage_numbers: List[DamageNumber] = []
        self._hit_confirmations: List[HitConfirmation] = []
        self._screen_effects: List[ScreenEffect] = []
        self._status_indicators: Dict[str, StatusEffectIndicator] = {}

        # Combo state
        self._combo = ComboState(decay_max=self.COMBO_DECAY_TIME)

        # Cached surfaces
        self._font_cache: Dict[int, pygame.font.Font] = {}

        # Screen shake offset (applied by renderer)
        self._shake_offset: Tuple[float, float] = (0, 0)

        # Flash overlay state
        self._flash_color: Optional[pygame.Color] = None
        self._flash_alpha: float = 0

        # Event history
        self._events: List[FeedbackEvent] = []
        self._max_events = 100

        # Controller rumble state (for gamepad feedback)
        self._rumble_intensity: float = 0
        self._rumble_duration: float = 0

        self._record_event(
            "feedback_system_initialized",
            screen_size=screen_size,
            motion_reduced=motion_reduced,
            colorblind_mode=colorblind_mode,
        )

    # -------------------------------------------------------------------------
    # Damage Numbers
    # -------------------------------------------------------------------------

    def spawn_damage_number(
        self,
        value: int,
        position: Tuple[float, float],
        damage_type: DamageType = DamageType.NORMAL,
        is_combo_finisher: bool = False,
    ) -> None:
        """
        Spawn a floating damage number.

        Args:
            value: Damage value to display
            position: World position to spawn at
            damage_type: Type of damage for styling
            is_combo_finisher: Whether this ends a combo (special effect)
        """
        # Limit number count
        if len(self._damage_numbers) >= self.MAX_DAMAGE_NUMBERS:
            self._damage_numbers.pop(0)

        # Add randomness to position to avoid stacking
        offset_x = random.uniform(-20, 20)
        offset_y = random.uniform(-10, 10)
        spawn_pos = (position[0] + offset_x, position[1] + offset_y)

        # Randomize velocity slightly
        vel_x = self.DAMAGE_NUMBER_VELOCITY[0] + random.uniform(-10, 10)
        vel_y = self.DAMAGE_NUMBER_VELOCITY[1] + random.uniform(-20, 0)

        # Scale based on damage type
        scale = self._get_damage_scale(value, damage_type)

        damage_num = DamageNumber(
            value=value,
            damage_type=damage_type,
            position=spawn_pos,
            velocity=(vel_x, vel_y),
            lifetime=self.DAMAGE_NUMBER_LIFETIME,
            max_lifetime=self.DAMAGE_NUMBER_LIFETIME,
            scale=scale,
            is_combo_finisher=is_combo_finisher,
            combo_multiplier=self._combo.multiplier if is_combo_finisher else 1.0,
        )

        self._damage_numbers.append(damage_num)

        self._record_event(
            "damage_number_spawned",
            value=value,
            damage_type=damage_type.name,
            position=spawn_pos,
        )

    def _get_damage_scale(self, value: int, damage_type: DamageType) -> float:
        """Calculate scale for damage number based on value."""
        base_scale = 1.0

        # Scale up for larger values
        if value >= 1000:
            base_scale = 1.8
        elif value >= 500:
            base_scale = 1.5
        elif value >= 100:
            base_scale = 1.2
        elif value < 10:
            base_scale = 0.8

        # Critical hits are larger
        if damage_type == DamageType.CRITICAL:
            base_scale *= 1.4
        elif damage_type == DamageType.SUPER_EFFECTIVE:
            base_scale *= 1.3

        return base_scale

    def _get_damage_color(self, damage_type: DamageType) -> pygame.Color:
        """Get color for damage number based on type."""
        colors = {
            DamageType.NORMAL: pygame.Color(255, 255, 255),
            DamageType.CRITICAL: pygame.Color(255, 200, 50),
            DamageType.ELEMENTAL_FIRE: pygame.Color(255, 100, 50),
            DamageType.ELEMENTAL_ICE: pygame.Color(100, 200, 255),
            DamageType.ELEMENTAL_ELECTRIC: pygame.Color(255, 255, 100),
            DamageType.HEALING: pygame.Color(100, 255, 100),
            DamageType.SHIELDED: pygame.Color(100, 150, 255),
            DamageType.RESISTED: pygame.Color(150, 150, 150),
            DamageType.SUPER_EFFECTIVE: pygame.Color(255, 150, 255),
        }

        color = colors.get(damage_type, pygame.Color(255, 255, 255))

        # Apply colorblind adjustments if needed
        if self._colorblind_mode:
            color = self._adjust_for_colorblind(color, damage_type)

        return color

    def _adjust_for_colorblind(
        self,
        color: pygame.Color,
        damage_type: DamageType,
    ) -> pygame.Color:
        """Adjust color for colorblind mode."""
        # Simple adjustments - full implementation would use proper palettes
        if self._colorblind_mode in ("protanopia", "deuteranopia"):
            # Red-green colorblind - use blue/orange differentiation
            if damage_type == DamageType.HEALING:
                return pygame.Color(100, 180, 255)  # Blue instead of green
            elif damage_type == DamageType.ELEMENTAL_FIRE:
                return pygame.Color(255, 150, 50)  # More orange
        return color

    # -------------------------------------------------------------------------
    # Hit Confirmation
    # -------------------------------------------------------------------------

    def trigger_hit_confirmation(
        self,
        confirmation_type: HitConfirmationType,
        position: Tuple[float, float],
        intensity: float = 1.0,
    ) -> None:
        """
        Trigger hit confirmation effect.

        Args:
            confirmation_type: Type of hit for effect selection
            position: Position of the hit
            intensity: Effect intensity multiplier
        """
        # Determine effect parameters based on type
        lifetime_map = {
            HitConfirmationType.LIGHT: 0.15,
            HitConfirmationType.MEDIUM: 0.25,
            HitConfirmationType.HEAVY: 0.35,
            HitConfirmationType.CRITICAL: 0.5,
            HitConfirmationType.BLOCKED: 0.2,
            HitConfirmationType.MISSED: 0.3,
        }

        lifetime = lifetime_map.get(confirmation_type, 0.25)

        hit_conf = HitConfirmation(
            confirmation_type=confirmation_type,
            position=position,
            lifetime=lifetime,
            max_lifetime=lifetime,
            intensity=intensity,
        )

        self._hit_confirmations.append(hit_conf)

        # Trigger screen effects based on hit type
        if not self._motion_reduced:
            self._trigger_hit_screen_effects(confirmation_type, intensity)

        # Trigger controller rumble
        self._trigger_rumble(confirmation_type, intensity)

        self._record_event(
            "hit_confirmation_triggered",
            type=confirmation_type.name,
            position=position,
            intensity=intensity,
        )

    def _trigger_hit_screen_effects(
        self,
        confirmation_type: HitConfirmationType,
        intensity: float,
    ) -> None:
        """Trigger screen effects for hit confirmation."""
        if confirmation_type == HitConfirmationType.CRITICAL:
            # Strong shake + flash for critical hits
            self.trigger_screen_shake(intensity * 8, random.uniform(0, 360))
            self.trigger_screen_flash(
                pygame.Color(255, 200, 50, 80),
                duration=0.1,
            )
        elif confirmation_type == HitConfirmationType.HEAVY:
            self.trigger_screen_shake(intensity * 5, random.uniform(0, 360))
        elif confirmation_type == HitConfirmationType.MEDIUM:
            self.trigger_screen_shake(intensity * 3, random.uniform(0, 360))
        elif confirmation_type == HitConfirmationType.BLOCKED:
            self.trigger_screen_flash(
                pygame.Color(100, 150, 255, 60),
                duration=0.08,
            )

    def _trigger_rumble(
        self,
        confirmation_type: HitConfirmationType,
        intensity: float,
    ) -> None:
        """Set controller rumble for hit confirmation."""
        rumble_map = {
            HitConfirmationType.LIGHT: (0.2, 0.1),
            HitConfirmationType.MEDIUM: (0.4, 0.15),
            HitConfirmationType.HEAVY: (0.7, 0.25),
            HitConfirmationType.CRITICAL: (1.0, 0.4),
            HitConfirmationType.BLOCKED: (0.3, 0.1),
            HitConfirmationType.MISSED: (0.1, 0.05),
        }

        rumble_intensity, duration = rumble_map.get(confirmation_type, (0.3, 0.15))

        self._rumble_intensity = max(
            self._rumble_intensity,
            rumble_intensity * intensity,
        )
        self._rumble_duration = max(self._rumble_duration, duration)

    # -------------------------------------------------------------------------
    # Screen Effects
    # -------------------------------------------------------------------------

    def trigger_screen_shake(
        self,
        intensity: float,
        direction_degrees: float = 0,
    ) -> None:
        """
        Trigger screen shake effect.

        Args:
            intensity: Shake intensity in pixels
            direction_degrees: Initial shake direction
        """
        if self._motion_reduced:
            return  # Skip screen shake in reduced motion mode

        intensity = min(intensity, self.MAX_SHAKE_INTENSITY)
        direction_rad = direction_degrees * pi / 180

        shake = ScreenEffect(
            effect_type=ScreenEffectType.SHAKE,
            intensity=intensity,
            duration=0.4,
            max_duration=0.4,
            direction=(cos(direction_rad), sin(direction_rad)),
        )

        self._screen_effects.append(shake)

    def trigger_screen_flash(
        self,
        color: pygame.Color,
        duration: float = 0.1,
    ) -> None:
        """
        Trigger screen flash overlay.

        Args:
            color: Flash color with alpha
            duration: Flash duration
        """
        if self._motion_reduced:
            duration *= 0.5  # Shorter flash in reduced motion mode

        flash = ScreenEffect(
            effect_type=ScreenEffectType.FLASH,
            intensity=color.a / 255.0,
            duration=duration,
            max_duration=duration,
        )

        self._flash_color = pygame.Color(color.r, color.g, color.b)
        self._screen_effects.append(flash)

    def get_shake_offset(self) -> Tuple[int, int]:
        """Get current screen shake offset to apply to rendering."""
        return (int(self._shake_offset[0]), int(self._shake_offset[1]))

    def get_flash_overlay(self) -> Optional[Tuple[pygame.Color, float]]:
        """Get current flash overlay color and alpha."""
        if self._flash_color and self._flash_alpha > 0:
            return (self._flash_color, self._flash_alpha)
        return None

    # -------------------------------------------------------------------------
    # Status Effects
    # -------------------------------------------------------------------------

    def add_status_effect(self, indicator: StatusEffectIndicator) -> None:
        """Add or update a status effect indicator."""
        self._status_indicators[indicator.effect_id] = indicator

        self._record_event(
            "status_effect_added",
            effect_id=indicator.effect_id,
            effect_type=indicator.effect_type.name,
            duration=indicator.duration_max,
            stacks=indicator.stacks,
        )

    def remove_status_effect(self, effect_id: str) -> None:
        """Remove a status effect indicator."""
        if effect_id in self._status_indicators:
            del self._status_indicators[effect_id]
            self._record_event("status_effect_removed", effect_id=effect_id)

    def update_status_effect(
        self,
        effect_id: str,
        duration_remaining: Optional[float] = None,
        stacks: Optional[int] = None,
    ) -> None:
        """Update a status effect's state."""
        if effect_id not in self._status_indicators:
            return

        indicator = self._status_indicators[effect_id]
        if duration_remaining is not None:
            indicator.duration_remaining = duration_remaining
        if stacks is not None:
            indicator.stacks = stacks

    def get_status_indicators(self) -> List[StatusEffectIndicator]:
        """Get all active status effect indicators."""
        return list(self._status_indicators.values())

    # -------------------------------------------------------------------------
    # Combo System
    # -------------------------------------------------------------------------

    def register_combo_hit(
        self,
        damage: float,
        is_critical: bool = False,
    ) -> Tuple[int, float]:
        """
        Register a hit for the combo system.

        Args:
            damage: Base damage of the hit
            is_critical: Whether hit was critical

        Returns:
            Tuple of (combo count, multiplied damage)
        """
        multiplied = self._combo.add_hit(damage, is_critical)

        self._record_event(
            "combo_hit_registered",
            combo_count=self._combo.hit_count,
            multiplier=self._combo.multiplier,
            damage=damage,
            multiplied_damage=multiplied,
        )

        return (self._combo.hit_count, multiplied)

    def get_combo_state(self) -> ComboState:
        """Get current combo state."""
        return self._combo

    def reset_combo(self) -> int:
        """Reset combo and return final count."""
        final_count = self._combo.hit_count
        if final_count > 0:
            self._record_event(
                "combo_ended",
                final_count=final_count,
                highest_combo=self._combo.highest_combo,
                total_damage=self._combo.total_damage,
            )
        self._combo.reset()
        return final_count

    # -------------------------------------------------------------------------
    # Update Loop
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update all feedback effects."""
        self._update_damage_numbers(delta_time)
        self._update_hit_confirmations(delta_time)
        self._update_screen_effects(delta_time)
        self._update_combo(delta_time)
        self._update_rumble(delta_time)
        self._update_status_effects(delta_time)

    def _update_damage_numbers(self, delta_time: float) -> None:
        """Update damage number animations."""
        for num in self._damage_numbers[:]:
            # VIS-007 A10: Handle anticipation animation phase first
            if not num.anticipation_complete:
                num.anticipation_elapsed += delta_time * 1000
                progress = min(
                    1.0, num.anticipation_elapsed / self.DAMAGE_ANTICIPATION_MS
                )
                eased = apply_easing(progress, self.DAMAGE_ANTICIPATION_EASING)
                # Animate scale from 0.8 to 1.0 with overshoot (back easing)
                num.anticipation_scale = 0.8 + (0.2 * eased)
                if progress >= 1.0:
                    num.anticipation_complete = True
                    num.anticipation_scale = 1.0
                continue  # Don't move during anticipation

            # Update position with velocity and gravity
            num.position = (
                num.position[0] + num.velocity[0] * delta_time,
                num.position[1] + num.velocity[1] * delta_time,
            )
            num.velocity = (
                num.velocity[0],
                num.velocity[1] + self.DAMAGE_NUMBER_GRAVITY * delta_time,
            )

            # Update lifetime and opacity
            num.lifetime -= delta_time
            num.opacity = min(1.0, num.lifetime / 0.3)  # Fade in last 0.3s

            # Remove expired numbers
            if num.is_expired:
                self._damage_numbers.remove(num)

    def _update_hit_confirmations(self, delta_time: float) -> None:
        """Update hit confirmation effects."""
        for conf in self._hit_confirmations[:]:
            conf.lifetime -= delta_time
            if conf.is_expired:
                self._hit_confirmations.remove(conf)

    def _update_screen_effects(self, delta_time: float) -> None:
        """Update screen effects and calculate offsets."""
        # Reset shake offset
        shake_x, shake_y = 0.0, 0.0
        self._flash_alpha = 0

        for effect in self._screen_effects[:]:
            effect.duration -= delta_time

            if effect.effect_type == ScreenEffectType.SHAKE:
                # Calculate shake offset with decay
                intensity = effect.current_intensity
                # Add some randomness to shake
                shake_x += intensity * (random.random() * 2 - 1)
                shake_y += intensity * (random.random() * 2 - 1)

            elif effect.effect_type == ScreenEffectType.FLASH:
                # Update flash alpha
                self._flash_alpha = max(
                    self._flash_alpha,
                    effect.current_intensity,
                )

            if effect.is_expired:
                self._screen_effects.remove(effect)

        self._shake_offset = (shake_x, shake_y)

    def _update_combo(self, delta_time: float) -> None:
        """Update combo decay timer."""
        if self._combo.hit_count > 0:
            self._combo.decay_timer -= delta_time
            if self._combo.decay_timer <= 0:
                self.reset_combo()

    def _update_rumble(self, delta_time: float) -> None:
        """Update controller rumble state."""
        if self._rumble_duration > 0:
            self._rumble_duration -= delta_time
            if self._rumble_duration <= 0:
                self._rumble_intensity = 0

    def _update_status_effects(self, delta_time: float) -> None:
        """Update status effect durations."""
        expired = []
        for effect_id, indicator in self._status_indicators.items():
            if not indicator.is_permanent:
                indicator.duration_remaining -= delta_time
                if indicator.duration_remaining <= 0:
                    expired.append(effect_id)

        for effect_id in expired:
            self.remove_status_effect(effect_id)

    # -------------------------------------------------------------------------
    # Rendering
    # -------------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        """Render all feedback effects to surface."""
        # Render damage numbers
        for num in self._damage_numbers:
            self._render_damage_number(surface, num)

        # Render hit confirmations
        for conf in self._hit_confirmations:
            self._render_hit_confirmation(surface, conf)

        # Render flash overlay
        flash = self.get_flash_overlay()
        if flash:
            color, alpha = flash
            overlay = pygame.Surface(self._screen_size, pygame.SRCALPHA)
            overlay.fill((*color[:3], int(alpha * 255)))
            surface.blit(overlay, (0, 0))

    def _render_damage_number(
        self,
        surface: pygame.Surface,
        num: DamageNumber,
    ) -> None:
        """Render a single damage number."""
        # Get font for size
        font_size = int(24 * num.scale)
        font = self._get_font(font_size)

        # Get color
        color = self._get_damage_color(num.damage_type)

        # Apply opacity
        if num.opacity < 1.0:
            color = pygame.Color(
                color.r,
                color.g,
                color.b,
                int(color.a * num.opacity),
            )

        # Format text
        if num.damage_type == DamageType.HEALING:
            text = f"+{num.value}"
        else:
            text = str(num.value)

        # Add critical indicator
        if num.damage_type == DamageType.CRITICAL:
            text = f"CRIT! {text}"

        # Add combo multiplier for finishers
        if num.is_combo_finisher and num.combo_multiplier > 1.0:
            text = f"{text} ×{num.combo_multiplier:.1f}"

        # Render text with outline for visibility
        self._render_outlined_text(
            surface,
            text,
            font,
            (int(num.position[0]), int(num.position[1])),
            color,
            pygame.Color(0, 0, 0),
        )

    def _render_hit_confirmation(
        self,
        surface: pygame.Surface,
        conf: HitConfirmation,
    ) -> None:
        """Render hit confirmation effect."""
        # Simple radial burst effect
        center = (int(conf.position[0]), int(conf.position[1]))

        # Color based on type
        color_map = {
            HitConfirmationType.LIGHT: pygame.Color(255, 255, 255, 100),
            HitConfirmationType.MEDIUM: pygame.Color(255, 255, 200, 150),
            HitConfirmationType.HEAVY: pygame.Color(255, 200, 100, 200),
            HitConfirmationType.CRITICAL: pygame.Color(255, 200, 50, 255),
            HitConfirmationType.BLOCKED: pygame.Color(100, 150, 255, 150),
            HitConfirmationType.MISSED: pygame.Color(100, 100, 100, 100),
        }

        base_color = color_map.get(
            conf.confirmation_type,
            pygame.Color(255, 255, 255, 150),
        )

        # Expand and fade based on progress
        radius = int(20 + conf.progress * 40 * conf.intensity)
        alpha = int(base_color.a * (1.0 - conf.progress))

        if alpha > 0:
            color = pygame.Color(base_color.r, base_color.g, base_color.b, alpha)

            # Draw burst ring
            hit_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                hit_surf,
                color,
                (radius, radius),
                radius,
                width=3,
            )
            surface.blit(
                hit_surf,
                (center[0] - radius, center[1] - radius),
            )

    def _render_outlined_text(
        self,
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        position: Tuple[int, int],
        color: pygame.Color,
        outline_color: pygame.Color,
        outline_width: int = 2,
    ) -> None:
        """Render text with outline for visibility."""
        # Render outline
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx != 0 or dy != 0:
                    outline_surf = font.render(text, True, outline_color)
                    surface.blit(
                        outline_surf,
                        (position[0] + dx, position[1] + dy),
                    )

        # Render main text
        text_surf = font.render(text, True, color)
        surface.blit(text_surf, position)

    def _get_font(self, size: int) -> pygame.font.Font:
        """Get or create font of given size."""
        if size not in self._font_cache:
            pygame.font.init()
            self._font_cache[size] = pygame.font.Font(None, size)
        return self._font_cache[size]

    # -------------------------------------------------------------------------
    # Accessibility
    # -------------------------------------------------------------------------

    def set_motion_reduced(self, reduced: bool) -> None:
        """Enable or disable reduced motion mode."""
        self._motion_reduced = reduced
        self._record_event(
            "motion_reduction_changed",
            reduced=reduced,
        )

    def set_colorblind_mode(self, mode: Optional[str]) -> None:
        """Set colorblind mode for color adjustments."""
        self._colorblind_mode = mode
        self._record_event(
            "colorblind_mode_changed",
            mode=mode,
        )

    def get_combat_announcement(self) -> Optional[str]:
        """
        Get text announcement for screen readers.

        Returns announcement for significant combat events.
        """
        # Check for significant combo milestones
        if self._combo.hit_count > 0 and self._combo.hit_count % 5 == 0:
            return f"{self._combo.hit_count} hit combo! Multiplier {self._combo.multiplier:.1f}x"

        return None

    def get_rumble_state(self) -> Tuple[float, float]:
        """
        Get current controller rumble state.

        Returns:
            Tuple of (intensity, remaining_duration)
        """
        return (self._rumble_intensity, self._rumble_duration)

    # -------------------------------------------------------------------------
    # Diagnostics
    # -------------------------------------------------------------------------

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get diagnostic event history."""
        return [e.to_dict() for e in self._events]

    def _record_event(self, event_name: str, **details: Any) -> None:
        """Record a diagnostic event."""
        event = FeedbackEvent(
            name=event_name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        if len(self._events) > self._max_events:
            self._events.pop(0)
        if self._event_logger:
            try:
                self._event_logger(event)
            except Exception:
                pass
