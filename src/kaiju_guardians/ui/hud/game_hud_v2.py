"""
Game HUD v2.0 - Enhanced Heads-Up Display

Optimized HUD for Kaiju Guardians with improved clarity and accessibility.
Implements "Glance and understand in <1 second" design principle.

Features:
- Clear visual hierarchy for health/energy bars
- Intuitive ability cooldown icons
- Always-visible co-op partner status
- Dynamic objective tracker
- Context-aware minimap with zoom levels
- WCAG 2.1 AA accessibility compliance
- Motion reduction support
- Full telemetry integration

Author: Kaiju Guardians UX Team
Version: 2.0.0
Date: December 22, 2025
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from math import pi, sin
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.components.health_bar import HealthBar
from kaiju_guardians.ui.components.label import Label
from kaiju_guardians.ui.components.panel import Panel
from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    AnimationPresets,
    EasingType,
    apply_easing,
    lerp_with_easing,
)
from kaiju_guardians.ui.core.ui_component_base import AccessibilityInfo, UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme, UIComponentState
from kaiju_guardians.ui.themes.default_theme import DefaultTheme

# -----------------------------------------------------------------------------
# Enums and Data Classes
# -----------------------------------------------------------------------------


class HUDLayout(Enum):
    """HUD layout presets for different screen configurations."""

    STANDARD = auto()  # 16:9 standard layout
    COMPACT = auto()  # For smaller screens (720p)
    ULTRAWIDE = auto()  # 21:9 / 32:9 layouts
    MINIMAL = auto()  # Combat-only view


class HUDSection(Enum):
    """Identifiers for HUD sections for customization."""

    PLAYER_STATUS = auto()
    PARTNER_STATUS = auto()
    ABILITY_BAR = auto()
    OBJECTIVE_TRACKER = auto()
    MINIMAP = auto()
    SCORE_DISPLAY = auto()
    COMBO_METER = auto()


class AbilityState(Enum):
    """State of an ability for display purposes."""

    READY = auto()
    ON_COOLDOWN = auto()
    INSUFFICIENT_ENERGY = auto()
    LOCKED = auto()
    CHANNELING = auto()


class ObjectivePriority(Enum):
    """Priority level for objectives."""

    PRIMARY = auto()
    SECONDARY = auto()
    BONUS = auto()


@dataclass
class AbilityInfo:
    """Information for displaying an ability in the HUD."""

    ability_id: str
    name: str
    icon_key: str
    hotkey: str
    cooldown_max: float
    cooldown_current: float = 0.0
    energy_cost: float = 0.0
    state: AbilityState = AbilityState.READY
    accessible_name: str = ""

    @property
    def cooldown_percent(self) -> float:
        """Get cooldown percentage (0.0 = ready, 1.0 = full cooldown)."""
        if self.cooldown_max <= 0:
            return 0.0
        return min(1.0, max(0.0, self.cooldown_current / self.cooldown_max))

    @property
    def is_ready(self) -> bool:
        """Check if ability is ready to use."""
        return self.state == AbilityState.READY and self.cooldown_current <= 0


@dataclass
class ObjectiveInfo:
    """Information for an objective in the tracker."""

    objective_id: str
    title: str
    description: str
    priority: ObjectivePriority = ObjectivePriority.PRIMARY
    progress_current: int = 0
    progress_max: int = 1
    show_progress: bool = True
    waypoint_direction: Optional[float] = None  # Angle in degrees
    waypoint_distance: Optional[float] = None  # Distance in game units
    completed: bool = False

    @property
    def progress_percent(self) -> float:
        """Get progress as percentage."""
        if self.progress_max <= 0:
            return 0.0
        return min(1.0, max(0.0, self.progress_current / self.progress_max))


@dataclass
class PartnerInfo:
    """Information for co-op partner display."""

    partner_id: str
    name: str
    character_type: str
    health_current: float
    health_max: float
    energy_current: float
    energy_max: float
    is_connected: bool = True
    is_downed: bool = False
    status_effects: List[str] = field(default_factory=list)


@dataclass
class MinimapConfig:
    """Configuration for minimap display."""

    zoom_level: float = 1.0
    rotation_enabled: bool = True
    show_enemies: bool = True
    show_objectives: bool = True
    show_collectibles: bool = True
    opacity: float = 0.85
    size: int = 150  # Diameter in pixels


@dataclass
class HUDEvent:
    """Structured diagnostic payload for HUD activity."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {"name": self.name, "timestamp": self.timestamp}
        payload.update(self.details)
        return payload


HUDLogger = Callable[[HUDEvent], None]


# -----------------------------------------------------------------------------
# HUD Component Classes
# -----------------------------------------------------------------------------


class AbilityIcon(UIComponentBase):
    """
    Individual ability icon with cooldown visualization.

    Displays:
    - Ability icon
    - Cooldown sweep animation
    - Hotkey label
    - Ready/unavailable states
    """

    ICON_SIZE = 56
    COOLDOWN_SWEEP_COLOR = (0, 0, 0, 180)
    READY_PULSE_DURATION = 0.5
    # VIS-007 A05: Smooth cooldown lerp timing
    COOLDOWN_LERP_MS = AnimationDuration.COOLDOWN_LERP  # 150ms
    COOLDOWN_EASING = EasingType.EASE_OUT

    def __init__(
        self,
        position: Tuple[int, int],
        ability: AbilityInfo,
        theme: Optional[IUITheme] = None,
        show_hotkey: bool = True,
        component_id: Optional[str] = None,
    ):
        """Initialize ability icon."""
        super().__init__(
            component_id=component_id or f"ability_{ability.ability_id}",
            position=position,
            size=(self.ICON_SIZE, self.ICON_SIZE),
            focusable=False,
            accessible_name=ability.accessible_name or ability.name,
            accessible_role="img",
            accessible_description=f"Ability: {ability.name}, Hotkey: {ability.hotkey}",
        )

        self._ability = ability
        self._theme = theme
        self._show_hotkey = show_hotkey
        self._surface: Optional[pygame.Surface] = None
        self._needs_redraw = True
        self._pulse_time = 0.0
        self._last_ready_state = ability.is_ready
        # VIS-007 A05: Smooth cooldown display
        self._display_cooldown_percent = ability.cooldown_percent
        self._cooldown_lerp_elapsed = 0.0

    @property
    def ability(self) -> AbilityInfo:
        """Get ability info."""
        return self._ability

    @ability.setter
    def ability(self, value: AbilityInfo) -> None:
        """Update ability info."""
        self._ability = value
        self._needs_redraw = True

        # Trigger pulse when becoming ready
        if value.is_ready and not self._last_ready_state:
            self._pulse_time = self.READY_PULSE_DURATION
        self._last_ready_state = value.is_ready

    def update(self, delta_time: float) -> None:
        """Update ability icon animations."""
        super().update(delta_time)

        if self._pulse_time > 0:
            self._pulse_time = max(0, self._pulse_time - delta_time)
            self._needs_redraw = True

        # VIS-007 A05: Smooth cooldown lerp animation
        target_cooldown = self._ability.cooldown_percent
        if abs(self._display_cooldown_percent - target_cooldown) > 0.001:
            self._cooldown_lerp_elapsed += delta_time * 1000
            progress = min(1.0, self._cooldown_lerp_elapsed / self.COOLDOWN_LERP_MS)
            eased = apply_easing(progress, self.COOLDOWN_EASING)
            start_value = self._display_cooldown_percent
            self._display_cooldown_percent = lerp_with_easing(
                start_value, target_cooldown, eased
            )
            if progress >= 1.0:
                self._display_cooldown_percent = target_cooldown
                self._cooldown_lerp_elapsed = 0.0
            self._needs_redraw = True
        else:
            self._cooldown_lerp_elapsed = 0.0

        # Always redraw if on cooldown (for sweep animation)
        if self._ability.cooldown_current > 0:
            self._needs_redraw = True

    def render(self, surface: pygame.Surface) -> None:
        """Render ability icon."""
        if not self._visible:
            return

        self._ensure_surface()
        surface.blit(self._surface, self.position)

    def _ensure_surface(self) -> None:
        """Create or update the cached surface."""
        if self._surface is None:
            self._surface = pygame.Surface(
                (self.ICON_SIZE, self.ICON_SIZE), pygame.SRCALPHA
            )
            self._needs_redraw = True

        if not self._needs_redraw:
            return

        self._surface.fill((0, 0, 0, 0))

        # Draw background
        bg_color = self._get_background_color()
        pygame.draw.rect(
            self._surface,
            bg_color,
            (0, 0, self.ICON_SIZE, self.ICON_SIZE),
            border_radius=9,  # Design System v2.0: BorderRadiusScale.LG (panels/containers)
        )

        # Draw icon placeholder (would load actual icon in full implementation)
        icon_color = self._get_icon_color()
        icon_rect = pygame.Rect(8, 8, self.ICON_SIZE - 16, self.ICON_SIZE - 16)
        pygame.draw.rect(
            self._surface,
            icon_color,
            icon_rect,
            border_radius=3,  # Design System v2.0: BorderRadiusScale.SM (small elements)
        )

        # Draw ability letter as placeholder
        if self._theme:
            font = self._theme.get_font("default", 20)
            letter = self._ability.name[0].upper() if self._ability.name else "?"
            text_color = self._theme.get_color("text")
            text = font.render(letter, True, text_color)
            text_rect = text.get_rect(center=(self.ICON_SIZE // 2, self.ICON_SIZE // 2))
            self._surface.blit(text, text_rect)

        # Draw cooldown sweep
        if self._ability.cooldown_current > 0:
            self._draw_cooldown_sweep()

        # Draw hotkey label
        if self._show_hotkey:
            self._draw_hotkey_label()

        # Draw ready pulse effect
        if self._pulse_time > 0:
            self._draw_ready_pulse()

        # Draw locked overlay
        if self._ability.state == AbilityState.LOCKED:
            self._draw_locked_overlay()

        # Draw border
        border_color = self._get_border_color()
        pygame.draw.rect(
            self._surface,
            border_color,
            (0, 0, self.ICON_SIZE, self.ICON_SIZE),
            width=2,
            border_radius=9,  # Design System v2.0: BorderRadiusScale.LG (panels/containers)
        )

        self._needs_redraw = False

    def _get_background_color(self) -> pygame.Color:
        """Get background color based on ability state."""
        # Use theme colors with fallbacks
        if self._ability.state == AbilityState.LOCKED:
            return (
                self._theme.get_color("background")
                if self._theme
                else pygame.Color(40, 40, 40)
            )
        elif self._ability.state == AbilityState.INSUFFICIENT_ENERGY:
            # Red-tinted background for insufficient energy
            return (
                self._theme.get_color("error")
                if self._theme
                else pygame.Color(60, 30, 30)
            )
        elif self._ability.cooldown_current > 0:
            # Muted primary for cooldown
            if self._theme:
                base = self._theme.get_color("primary")
                return pygame.Color(base.r // 3, base.g // 3, base.b // 3)
            return pygame.Color(30, 30, 50)
        else:
            return (
                self._theme.get_color("background")
                if self._theme
                else pygame.Color(40, 50, 70)
            )

    def _get_icon_color(self) -> pygame.Color:
        """Get icon tint color based on state."""
        if self._ability.state == AbilityState.LOCKED:
            return (
                self._theme.get_color("background")
                if self._theme
                else pygame.Color(60, 60, 60)
            )
        elif not self._ability.is_ready:
            return (
                self._theme.get_color("border")
                if self._theme
                else pygame.Color(80, 80, 100)
            )
        else:
            return (
                self._theme.get_color("primary")
                if self._theme
                else pygame.Color(100, 150, 220)
            )

    def _get_border_color(self) -> pygame.Color:
        """Get border color based on state."""
        if self._ability.is_ready:
            return (
                self._theme.get_color("accent")
                if self._theme
                else pygame.Color(100, 180, 255)
            )
        else:
            return (
                self._theme.get_color("border")
                if self._theme
                else pygame.Color(60, 60, 80)
            )

    def _draw_cooldown_sweep(self) -> None:
        """Draw radial cooldown sweep overlay."""
        # VIS-007 A05: Use smooth lerped display value
        if self._display_cooldown_percent <= 0:
            return

        # Create sweep surface
        sweep_surf = pygame.Surface((self.ICON_SIZE, self.ICON_SIZE), pygame.SRCALPHA)

        center = (self.ICON_SIZE // 2, self.ICON_SIZE // 2)
        radius = self.ICON_SIZE // 2 - 2

        # Draw pie slice from top, clockwise
        start_angle = -90  # Start from top
        end_angle = start_angle + (360 * self._display_cooldown_percent)

        # Simple rectangle-based approximation
        # (Full implementation would use pie drawing)
        overlay_height = int(self.ICON_SIZE * self._display_cooldown_percent)
        pygame.draw.rect(
            sweep_surf,
            self.COOLDOWN_SWEEP_COLOR,
            (2, 2, self.ICON_SIZE - 4, overlay_height),
            border_radius=6,
        )

        self._surface.blit(sweep_surf, (0, 0))

        # Draw cooldown text
        if self._theme and self._ability.cooldown_current >= 1:
            font = self._theme.get_font("default", 14)
            cd_text = f"{int(self._ability.cooldown_current)}s"
            text_color = self._theme.get_color("text")
            text = font.render(cd_text, True, text_color)
            text_rect = text.get_rect(center=center)
            self._surface.blit(text, text_rect)

    def _draw_hotkey_label(self) -> None:
        """Draw hotkey label in corner."""
        if not self._theme:
            return

        font = self._theme.get_font("default", 12)  # Typography.CAPTION
        text_color = self._theme.get_color("text")
        text = font.render(self._ability.hotkey, True, text_color)

        # Position in bottom-right corner
        label_bg = pygame.Rect(self.ICON_SIZE - 18, self.ICON_SIZE - 16, 16, 14)
        bg_color = self._theme.get_color("background")
        label_bg_color = pygame.Color(bg_color.r, bg_color.g, bg_color.b, 200)
        pygame.draw.rect(
            self._surface,
            label_bg_color,
            label_bg,
            border_radius=2,
        )
        text_rect = text.get_rect(center=label_bg.center)
        self._surface.blit(text, text_rect)

    def _draw_ready_pulse(self) -> None:
        """Draw pulse effect when ability becomes ready."""
        alpha = int(180 * (self._pulse_time / self.READY_PULSE_DURATION))
        # Use theme accent for pulse effect
        if self._theme:
            base = self._theme.get_color("accent")
            pulse_color = pygame.Color(base.r, base.g, base.b, alpha)
        else:
            pulse_color = pygame.Color(100, 200, 255, alpha)

        pygame.draw.rect(
            self._surface,
            pulse_color,
            (0, 0, self.ICON_SIZE, self.ICON_SIZE),
            width=3,
            border_radius=9,  # Design System v2.0: BorderRadiusScale.LG (panels/containers)
        )

    def _draw_locked_overlay(self) -> None:
        """Draw locked state overlay with lock icon."""
        # Dark overlay - use theme background
        overlay = pygame.Surface((self.ICON_SIZE, self.ICON_SIZE), pygame.SRCALPHA)
        if self._theme:
            bg = self._theme.get_color("background")
            overlay.fill(pygame.Color(bg.r, bg.g, bg.b, 150))
        else:
            overlay.fill(pygame.Color(0, 0, 0, 150))
        self._surface.blit(overlay, (0, 0))

        # Lock icon (simple representation) - use theme border color
        center = (self.ICON_SIZE // 2, self.ICON_SIZE // 2)
        lock_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(100, 100, 100)
        )
        pygame.draw.circle(
            self._surface,
            lock_color,
            center,
            8,
            width=2,
        )


class AbilityBar(UIComponentBase):
    """
    Horizontal bar of ability icons with cooldown displays.

    Features:
    - Up to 6 ability slots
    - Keyboard shortcut hints
    - Visual cooldown progress
    - Energy requirement indicators
    """

    ABILITY_SPACING = 8
    MAX_ABILITIES = 6

    def __init__(
        self,
        position: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        component_id: Optional[str] = None,
    ):
        """Initialize ability bar."""
        bar_width = (AbilityIcon.ICON_SIZE * self.MAX_ABILITIES) + (
            self.ABILITY_SPACING * (self.MAX_ABILITIES - 1)
        )

        super().__init__(
            component_id=component_id or "ability_bar",
            position=position,
            size=(bar_width, AbilityIcon.ICON_SIZE),
            focusable=False,
            accessible_name="Ability bar",
            accessible_role="toolbar",
            accessible_description="Shows available abilities and their cooldowns",
        )

        self._theme = theme
        self._ability_icons: List[AbilityIcon] = []
        self._abilities: List[AbilityInfo] = []

    def set_abilities(self, abilities: List[AbilityInfo]) -> None:
        """Set the abilities to display."""
        self._abilities = abilities[: self.MAX_ABILITIES]
        self._rebuild_icons()

    def update_ability(self, ability_id: str, **updates: Any) -> None:
        """Update a specific ability's properties."""
        for i, ability in enumerate(self._abilities):
            if ability.ability_id == ability_id:
                for key, value in updates.items():
                    if hasattr(ability, key):
                        setattr(ability, key, value)
                if i < len(self._ability_icons):
                    self._ability_icons[i].ability = ability
                break

    def _rebuild_icons(self) -> None:
        """Rebuild ability icon components."""
        self._ability_icons.clear()

        for i, ability in enumerate(self._abilities):
            x = self.position[0] + (i * (AbilityIcon.ICON_SIZE + self.ABILITY_SPACING))
            icon = AbilityIcon(
                position=(x, self.position[1]),
                ability=ability,
                theme=self._theme,
                show_hotkey=True,
            )
            self._ability_icons.append(icon)

    def update(self, delta_time: float) -> None:
        """Update all ability icons."""
        super().update(delta_time)
        for icon in self._ability_icons:
            icon.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render all ability icons."""
        if not self._visible:
            return
        for icon in self._ability_icons:
            icon.render(surface)


class ObjectiveTracker(UIComponentBase):
    """
    Dynamic objective tracker with progress indicators.

    Features:
    - Primary/secondary/bonus objective display
    - Progress bars for multi-step objectives
    - Waypoint direction indicators
    - Smooth animation for objective updates
    - Smart positioning to avoid gameplay occlusion
    """

    OBJECTIVE_HEIGHT = 45
    OBJECTIVE_WIDTH = 280
    OBJECTIVE_SPACING = 8
    MAX_VISIBLE_OBJECTIVES = 4
    # VIS-007 A13: Progress bar easing constants
    PROGRESS_ANIMATION_MS = AnimationDuration.STANDARD  # 200ms
    PROGRESS_EASING = EasingType.EASE_OUT

    def __init__(
        self,
        position: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        component_id: Optional[str] = None,
    ):
        """Initialize objective tracker."""
        height = (
            (self.OBJECTIVE_HEIGHT * self.MAX_VISIBLE_OBJECTIVES)
            + (self.OBJECTIVE_SPACING * (self.MAX_VISIBLE_OBJECTIVES - 1))
            + 30
        )  # +header

        super().__init__(
            component_id=component_id or "objective_tracker",
            position=position,
            size=(self.OBJECTIVE_WIDTH, height),
            focusable=False,
            accessible_name="Objective tracker",
            accessible_role="region",
            accessible_description="Shows current mission objectives and progress",
        )

        # VIS-011: Add aria-live for dynamic objective updates
        self._accessibility.live_region = "polite"

        self._theme = theme
        self._objectives: List[ObjectiveInfo] = []
        self._surface: Optional[pygame.Surface] = None
        self._needs_redraw = True
        self._collapsed = False
        self._animation_progress: Dict[str, float] = {}  # objective_id -> animation
        # VIS-007 A13: Track display progress for smooth lerp
        self._display_progress: Dict[str, float] = {}  # objective_id -> display percent
        self._progress_lerp_elapsed: Dict[str, float] = {}  # lerp timers

    def set_objectives(self, objectives: List[ObjectiveInfo]) -> None:
        """Set current objectives to display."""
        self._objectives = sorted(
            objectives,
            key=lambda o: (o.completed, o.priority.value),
        )[: self.MAX_VISIBLE_OBJECTIVES]
        self._needs_redraw = True

    def update_objective_progress(
        self,
        objective_id: str,
        progress: int,
        completed: bool = False,
    ) -> None:
        """Update progress for a specific objective."""
        for obj in self._objectives:
            if obj.objective_id == objective_id:
                obj.progress_current = progress
                obj.completed = completed
                self._animation_progress[objective_id] = 1.0  # Trigger animation
                self._needs_redraw = True
                break

    def toggle_collapsed(self) -> None:
        """Toggle collapsed/expanded state."""
        self._collapsed = not self._collapsed
        self._needs_redraw = True

    def update(self, delta_time: float) -> None:
        """Update animations."""
        super().update(delta_time)

        # Decay animation progress (highlight effect)
        for obj_id in list(self._animation_progress.keys()):
            self._animation_progress[obj_id] -= delta_time * 2
            if self._animation_progress[obj_id] <= 0:
                del self._animation_progress[obj_id]
            self._needs_redraw = True

        # VIS-007 A13: Smooth progress bar lerp with easing
        for obj in self._objectives:
            obj_id = obj.objective_id
            target = obj.progress_percent
            current = self._display_progress.get(obj_id, target)
            if abs(current - target) > 0.001:
                elapsed = self._progress_lerp_elapsed.get(obj_id, 0.0)
                elapsed += delta_time * 1000
                progress = min(1.0, elapsed / self.PROGRESS_ANIMATION_MS)
                eased = apply_easing(progress, self.PROGRESS_EASING)
                self._display_progress[obj_id] = lerp_with_easing(
                    current, target, eased
                )
                self._progress_lerp_elapsed[obj_id] = elapsed
                if progress >= 1.0:
                    self._display_progress[obj_id] = target
                    self._progress_lerp_elapsed[obj_id] = 0.0
                self._needs_redraw = True
            else:
                self._display_progress[obj_id] = target
                self._progress_lerp_elapsed[obj_id] = 0.0

    def render(self, surface: pygame.Surface) -> None:
        """Render objective tracker."""
        if not self._visible:
            return

        self._ensure_surface()
        surface.blit(self._surface, self.position)

    def _ensure_surface(self) -> None:
        """Create or update cached surface."""
        if self._surface is None:
            self._surface = pygame.Surface(self.size, pygame.SRCALPHA)
            self._needs_redraw = True

        if not self._needs_redraw:
            return

        self._surface.fill((0, 0, 0, 0))

        # Draw background panel - use theme background color
        bg_rect = pygame.Rect(0, 0, self.OBJECTIVE_WIDTH, self.size[1])
        if self._theme:
            bg = self._theme.get_color("background")
            panel_color = pygame.Color(bg.r, bg.g, bg.b, 200)
        else:
            panel_color = pygame.Color(20, 25, 35, 200)
        pygame.draw.rect(
            self._surface,
            panel_color,
            bg_rect,
            border_radius=9,  # Design System v2.0: BorderRadiusScale.LG (panels)
        )

        # Draw header - use theme text color
        if self._theme:
            font = self._theme.get_font("default", 14)
            header_color = self._theme.get_color("text")
            header = font.render("OBJECTIVES", True, header_color)
            self._surface.blit(header, (8, 8))  # Design System v2.0: SpacingScale.SM

        if self._collapsed:
            # Just show header when collapsed - use theme border color
            arrow_color = (
                self._theme.get_color("border")
                if self._theme
                else pygame.Color(150, 150, 170)
            )
            pygame.draw.polygon(
                self._surface,
                arrow_color,
                [
                    (self.OBJECTIVE_WIDTH - 20, 12),
                    (self.OBJECTIVE_WIDTH - 12, 12),
                    (self.OBJECTIVE_WIDTH - 16, 18),
                ],
            )
        else:
            # Draw objectives
            y_offset = 32  # Design System v2.0: SpacingScale.XXL
            for obj in self._objectives:
                self._draw_objective(obj, y_offset)
                y_offset += self.OBJECTIVE_HEIGHT + self.OBJECTIVE_SPACING

        self._needs_redraw = False

    def _draw_objective(self, objective: ObjectiveInfo, y: int) -> None:
        """Draw a single objective entry."""
        if not self._theme:
            return

        # Priority indicator color - use theme semantic colors
        priority_colors = {
            ObjectivePriority.PRIMARY: self._theme.get_color(
                "warning"
            ),  # Gold/yellow for primary
            ObjectivePriority.SECONDARY: self._theme.get_color(
                "accent"
            ),  # Blue for secondary
            ObjectivePriority.BONUS: self._theme.get_color(
                "primary"
            ),  # Purple for bonus
        }
        priority_color = priority_colors.get(
            objective.priority, self._theme.get_color("border")
        )

        # Completed styling - use theme success color
        if objective.completed:
            priority_color = self._theme.get_color("success")

        # Draw priority indicator
        pygame.draw.rect(
            self._surface,
            priority_color,
            (8, y, 3, self.OBJECTIVE_HEIGHT - 5),
            border_radius=2,  # Design System v2.0: BorderRadiusScale.XS (fine elements)
        )

        # Draw title - use theme text and border colors
        font = self._theme.get_font("default", 14)  # Typography.BODY_SM
        title_color = (
            self._theme.get_color("border")
            if objective.completed
            else self._theme.get_color("text")
        )

        display_title = objective.title
        if objective.completed:
            display_title = f"✓ {display_title}"

        title_text = font.render(display_title, True, title_color)
        self._surface.blit(title_text, (16, y + 2))

        # Draw progress bar if applicable
        if objective.show_progress and not objective.completed:
            bar_y = y + 22
            bar_width = self.OBJECTIVE_WIDTH - 32
            bar_height = 8

            # Background - use theme background color
            bg = self._theme.get_color("background")
            bar_bg = pygame.Color(bg.r + 20, bg.g + 20, bg.b + 15)
            pygame.draw.rect(
                self._surface,
                bar_bg,
                (16, bar_y, bar_width, bar_height),
                border_radius=3,  # Design System v2.0: BorderRadiusScale.SM (progress bars)
            )

            # VIS-007 A13: Use smoothly animated display progress
            display_pct = self._display_progress.get(
                objective.objective_id, objective.progress_percent
            )
            fill_width = int(bar_width * display_pct)
            if fill_width > 0:
                # Highlight color if recently updated
                fill_color = priority_color
                if objective.objective_id in self._animation_progress:
                    alpha = int(self._animation_progress[objective.objective_id] * 50)
                    fill_color = pygame.Color(
                        min(255, fill_color.r + alpha),
                        min(255, fill_color.g + alpha),
                        fill_color.b,
                    )

                pygame.draw.rect(
                    self._surface,
                    fill_color,
                    (16, bar_y, fill_width, bar_height),
                    border_radius=3,  # Design System v2.0: BorderRadiusScale.SM (progress bars)
                )

            # Progress text - use theme text color
            small_font = self._theme.get_font("default", 12)  # Typography.CAPTION
            progress_text = f"{objective.progress_current}/{objective.progress_max}"
            text_color = self._theme.get_color("text")
            text = small_font.render(progress_text, True, text_color)
            text_rect = text.get_rect(
                right=self.OBJECTIVE_WIDTH - 16,
                centery=bar_y + bar_height // 2,
            )
            self._surface.blit(text, text_rect)

        # Draw waypoint indicator if available
        if objective.waypoint_direction is not None and not objective.completed:
            self._draw_waypoint_indicator(
                objective.waypoint_direction,
                objective.waypoint_distance,
                y + self.OBJECTIVE_HEIGHT - 18,
            )

    def _draw_waypoint_indicator(
        self,
        direction: float,
        distance: Optional[float],
        y: int,
    ) -> None:
        """Draw directional waypoint indicator."""
        indicator_x = self.OBJECTIVE_WIDTH - 40

        # Draw arrow pointing in direction
        import math

        angle = math.radians(direction)
        arrow_len = 8

        center = (indicator_x, y + 5)
        end_x = center[0] + int(math.cos(angle) * arrow_len)
        end_y = center[1] - int(math.sin(angle) * arrow_len)

        # Waypoint arrow - use theme warning color
        arrow_color = (
            self._theme.get_color("warning")
            if self._theme
            else pygame.Color(255, 200, 100)
        )
        pygame.draw.line(
            self._surface,
            arrow_color,
            center,
            (end_x, end_y),
            2,
        )

        # Draw distance text if available - use theme text color
        if distance is not None and self._theme:
            small_font = self._theme.get_font("default", 12)  # Typography.CAPTION
            dist_text = (
                f"{int(distance)}m" if distance < 1000 else f"{distance/1000:.1f}km"
            )
            text_color = self._theme.get_color("text")
            text = small_font.render(dist_text, True, text_color)
            self._surface.blit(text, (indicator_x + 12, y))


class MiniMap(UIComponentBase):
    """
    Context-aware minimap with dynamic zoom levels.

    Features:
    - Circular or rectangular display modes
    - Rotation following player direction
    - Enemy/objective/collectible markers
    - Zoom levels adapting to environment
    - Fog of war support
    """

    # VIS-007 A14: Zoom animation constants
    ZOOM_ANIMATION_MS = AnimationDuration.STANDARD  # 200ms
    ZOOM_EASING = EasingType.EASE_OUT

    def __init__(
        self,
        position: Tuple[int, int],
        config: Optional[MinimapConfig] = None,
        theme: Optional[IUITheme] = None,
        component_id: Optional[str] = None,
    ):
        """Initialize minimap."""
        self._config = config or MinimapConfig()
        size = (self._config.size, self._config.size)

        super().__init__(
            component_id=component_id or "minimap",
            position=position,
            size=size,
            focusable=False,
            accessible_name="Minimap",
            accessible_role="img",
            accessible_description="Shows nearby area with markers for enemies and objectives",
        )

        self._theme = theme
        self._player_position: Tuple[float, float] = (0, 0)
        self._player_rotation: float = 0
        self._markers: List[Dict[str, Any]] = []
        self._surface: Optional[pygame.Surface] = None
        self._needs_redraw = True
        # VIS-007 A14: Smooth zoom animation
        self._display_zoom = self._config.zoom_level
        self._target_zoom = self._config.zoom_level
        self._zoom_lerp_elapsed = 0.0

    def set_player_position(self, x: float, y: float, rotation: float = 0) -> None:
        """Update player position and rotation."""
        self._player_position = (x, y)
        self._player_rotation = rotation
        self._needs_redraw = True

    def set_markers(self, markers: List[Dict[str, Any]]) -> None:
        """Set markers to display on the minimap."""
        self._markers = markers
        self._needs_redraw = True

    def set_zoom(self, zoom_level: float) -> None:
        """Set zoom level (0.5 = zoomed out, 2.0 = zoomed in)."""
        # VIS-007 A14: Animate to target zoom instead of instant change
        new_zoom = max(0.5, min(2.0, zoom_level))
        if new_zoom != self._target_zoom:
            self._target_zoom = new_zoom
            self._zoom_lerp_elapsed = 0.0
        self._config.zoom_level = new_zoom

    def update(self, delta_time: float) -> None:
        """Update minimap."""
        super().update(delta_time)

        # VIS-007 A14: Smooth zoom lerp with easing
        if abs(self._display_zoom - self._target_zoom) > 0.001:
            self._zoom_lerp_elapsed += delta_time * 1000
            progress = min(1.0, self._zoom_lerp_elapsed / self.ZOOM_ANIMATION_MS)
            eased = apply_easing(progress, self.ZOOM_EASING)
            self._display_zoom = lerp_with_easing(
                self._display_zoom, self._target_zoom, eased
            )
            if progress >= 1.0:
                self._display_zoom = self._target_zoom
                self._zoom_lerp_elapsed = 0.0
            self._needs_redraw = True

    def render(self, surface: pygame.Surface) -> None:
        """Render minimap."""
        if not self._visible:
            return

        self._ensure_surface()
        surface.blit(self._surface, self.position)

    def _ensure_surface(self) -> None:
        """Create or update cached surface."""
        size = self._config.size
        if self._surface is None:
            self._surface = pygame.Surface((size, size), pygame.SRCALPHA)
            self._needs_redraw = True

        if not self._needs_redraw:
            return

        self._surface.fill((0, 0, 0, 0))
        center = (size // 2, size // 2)
        radius = size // 2 - 4

        # Draw circular background - use theme background color
        if self._theme:
            bg = self._theme.get_color("background")
            bg_color = pygame.Color(
                bg.r, bg.g + 10, bg.b + 10, int(255 * self._config.opacity)
            )
        else:
            bg_color = pygame.Color(20, 30, 40, int(255 * self._config.opacity))
        pygame.draw.circle(self._surface, bg_color, center, radius)

        # Draw grid/terrain (placeholder) - use theme border color with alpha
        if self._theme:
            grd = self._theme.get_color("border")
            grid_color = pygame.Color(grd.r, grd.g, grd.b, 100)
        else:
            grid_color = pygame.Color(40, 50, 60, 100)
        for i in range(-2, 3):
            offset = int(i * 30 / self._config.zoom_level)
            pygame.draw.line(
                self._surface,
                grid_color,
                (center[0] + offset, center[1] - radius),
                (center[0] + offset, center[1] + radius),
            )
            pygame.draw.line(
                self._surface,
                grid_color,
                (center[0] - radius, center[1] + offset),
                (center[0] + radius, center[1] + offset),
            )

        # Draw markers
        for marker in self._markers:
            self._draw_marker(marker, center, radius)

        # Draw player indicator (always at center)
        self._draw_player_indicator(center)

        # Draw border - use theme border color
        border_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(80, 100, 120)
        )
        pygame.draw.circle(self._surface, border_color, center, radius, width=2)

        # Draw cardinal directions - use theme text color
        if self._theme:
            font = self._theme.get_font("default", 12)  # Typography.CAPTION
            text_color = self._theme.get_color("text")
            n_text = font.render("N", True, text_color)
            self._surface.blit(n_text, (center[0] - 4, 6))

        self._needs_redraw = False

    def _draw_player_indicator(self, center: Tuple[int, int]) -> None:
        """Draw player position indicator."""
        import math

        # Triangle pointing in rotation direction
        angle = math.radians(self._player_rotation - 90)
        size = 8

        points = []
        for i in range(3):
            point_angle = angle + (i * 2 * math.pi / 3)
            if i == 0:  # Front point
                r = size
            else:
                r = size * 0.6
            px = center[0] + int(math.cos(point_angle) * r)
            py = center[1] + int(math.sin(point_angle) * r)
            points.append((px, py))

        # Player indicator colors - use theme accent
        fill_color = (
            self._theme.get_color("accent")
            if self._theme
            else pygame.Color(100, 200, 255)
        )
        pygame.draw.polygon(
            self._surface,
            fill_color,
            points,
        )
        # Lighter border
        if self._theme:
            base = self._theme.get_color("accent")
            outline = pygame.Color(
                min(255, base.r + 50), min(255, base.g + 20), min(255, base.b), base.a
            )
        else:
            outline = pygame.Color(150, 220, 255)
        pygame.draw.polygon(
            self._surface,
            outline,
            points,
            width=1,
        )

    def _draw_marker(
        self,
        marker: Dict[str, Any],
        center: Tuple[int, int],
        radius: int,
    ) -> None:
        """Draw a single marker on the minimap."""
        marker_type = marker.get("type", "default")
        world_x = marker.get("x", 0)
        world_y = marker.get("y", 0)

        # Calculate relative position
        rel_x = (world_x - self._player_position[0]) * self._config.zoom_level
        rel_y = (world_y - self._player_position[1]) * self._config.zoom_level

        # Convert to screen position
        screen_x = int(center[0] + rel_x * 2)  # Scale factor
        screen_y = int(center[1] - rel_y * 2)  # Y inverted

        # Check if within bounds
        dist_from_center = (
            (screen_x - center[0]) ** 2 + (screen_y - center[1]) ** 2
        ) ** 0.5
        if dist_from_center > radius - 4:
            return

        # Draw based on type - use theme colors where applicable
        if self._theme:
            marker_colors = {
                "enemy": self._theme.get_color("error"),
                "objective": self._theme.get_color("warning"),
                "collectible": self._theme.get_color("success"),
                "ally": self._theme.get_color("accent"),
                "default": self._theme.get_color("border"),
            }
        else:
            marker_colors = {
                "enemy": pygame.Color(255, 80, 80),
                "objective": pygame.Color(255, 200, 50),
                "collectible": pygame.Color(100, 255, 150),
                "ally": pygame.Color(100, 180, 255),
                "default": pygame.Color(200, 200, 200),
            }
        color = marker_colors.get(marker_type, marker_colors["default"])

        if marker_type == "enemy":
            # Diamond shape for enemies
            points = [
                (screen_x, screen_y - 4),
                (screen_x + 4, screen_y),
                (screen_x, screen_y + 4),
                (screen_x - 4, screen_y),
            ]
            pygame.draw.polygon(self._surface, color, points)
        elif marker_type == "objective":
            # Star/highlighted circle for objectives - use theme text for highlight
            pygame.draw.circle(self._surface, color, (screen_x, screen_y), 5)
            highlight = (
                self._theme.get_color("text")
                if self._theme
                else pygame.Color(255, 255, 255)
            )
            pygame.draw.circle(self._surface, highlight, (screen_x, screen_y), 5, 1)
        else:
            # Simple circle
            pygame.draw.circle(self._surface, color, (screen_x, screen_y), 3)


class ComboMeter(UIComponentBase):
    """
    Visual combo multiplier display.

    Features:
    - Animated combo counter
    - Decay timer visualization
    - Multiplier effects
    - Screen positioning near action
    """

    DECAY_BAR_WIDTH = 120
    DECAY_BAR_HEIGHT = 6
    # VIS-007 A04: Animation timing constants with proper easing
    SCALE_ANIMATION_MS = AnimationDuration.COMBO_SCALE  # 200ms
    SCALE_EASING = EasingType.EASE_OUT  # Smooth deceleration

    def __init__(
        self,
        position: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        component_id: Optional[str] = None,
    ):
        """Initialize combo meter."""
        super().__init__(
            component_id=component_id or "combo_meter",
            position=position,
            size=(self.DECAY_BAR_WIDTH + 40, 60),
            focusable=False,
            accessible_name="Combo meter",
            accessible_role="status",
            accessible_description="Shows current combo count and multiplier",
        )

        # VIS-011: Add aria-live for dynamic combo updates (assertive for combat importance)
        self._accessibility.live_region = "assertive"

        self._theme = theme
        self._combo_count = 0
        self._multiplier = 1.0
        self._decay_progress = 1.0  # 1.0 = full, 0.0 = expired
        self._surface: Optional[pygame.Surface] = None
        self._needs_redraw = True
        self._animation_scale = 1.0
        self._animation_elapsed_ms = 0.0  # VIS-007 A04: Track animation time
        self._last_combo_time = 0.0

    def set_combo(
        self,
        count: int,
        multiplier: float = 1.0,
        decay_progress: float = 1.0,
    ) -> None:
        """Update combo state."""
        if count > self._combo_count:
            self._animation_scale = 1.3  # Pop animation
            self._animation_elapsed_ms = 0.0  # VIS-007 A04: Reset animation timer
        self._combo_count = count
        self._multiplier = multiplier
        self._decay_progress = max(0, min(1, decay_progress))
        self._needs_redraw = True
        self._visible = count > 0

    def update(self, delta_time: float) -> None:
        """Update animations."""
        super().update(delta_time)

        # VIS-007 A04: Use eased scale animation instead of linear decay
        if self._animation_scale > 1.0:
            self._animation_elapsed_ms += delta_time * 1000
            progress = min(1.0, self._animation_elapsed_ms / self.SCALE_ANIMATION_MS)
            eased_progress = apply_easing(progress, self.SCALE_EASING)
            # Animate from 1.3 to 1.0 with easing
            self._animation_scale = 1.3 - (0.3 * eased_progress)
            if progress >= 1.0:
                self._animation_scale = 1.0
                self._animation_elapsed_ms = 0.0
            self._needs_redraw = True

    def render(self, surface: pygame.Surface) -> None:
        """Render combo meter."""
        if not self._visible or self._combo_count <= 0:
            return

        self._ensure_surface()
        surface.blit(self._surface, self.position)

    def _ensure_surface(self) -> None:
        """Create or update cached surface."""
        if self._surface is None:
            self._surface = pygame.Surface(self.size, pygame.SRCALPHA)
            self._needs_redraw = True

        if not self._needs_redraw:
            return

        self._surface.fill((0, 0, 0, 0))

        # Draw combo count
        if self._theme:
            # Large combo number
            size = int(32 * self._animation_scale)
            font = self._theme.get_font("default", size)

            combo_text = f"{self._combo_count}x"
            color = self._get_combo_color()

            text = font.render(combo_text, True, color)
            text_rect = text.get_rect(center=(self.size[0] // 2, 20))
            self._surface.blit(text, text_rect)

            # Multiplier label - use theme warning color
            if self._multiplier > 1.0:
                mult_font = self._theme.get_font("default", 14)
                mult_text = f"×{self._multiplier:.1f}"
                mult_color = self._theme.get_color("warning")
                mult_surf = mult_font.render(mult_text, True, mult_color)
                mult_rect = mult_surf.get_rect(center=(self.size[0] // 2, 40))
                self._surface.blit(mult_surf, mult_rect)

        # Draw decay bar
        bar_y = self.size[1] - self.DECAY_BAR_HEIGHT - 4
        bar_x = (self.size[0] - self.DECAY_BAR_WIDTH) // 2

        # Background - use theme background color
        if self._theme:
            bg = self._theme.get_color("background")
            bar_bg = pygame.Color(bg.r + 20, bg.g + 20, bg.b + 15, 150)
        else:
            bar_bg = pygame.Color(40, 40, 50, 150)
        pygame.draw.rect(
            self._surface,
            bar_bg,
            (bar_x, bar_y, self.DECAY_BAR_WIDTH, self.DECAY_BAR_HEIGHT),
            border_radius=3,
        )

        # Fill
        fill_width = int(self.DECAY_BAR_WIDTH * self._decay_progress)
        if fill_width > 0:
            fill_color = self._get_decay_color()
            pygame.draw.rect(
                self._surface,
                fill_color,
                (bar_x, bar_y, fill_width, self.DECAY_BAR_HEIGHT),
                border_radius=3,
            )

        self._needs_redraw = False

    def _get_combo_color(self) -> pygame.Color:
        """Get color based on combo count - uses theme colors when available."""
        if self._theme:
            if self._combo_count >= 20:
                return self._theme.get_color("primary")  # Epic - purple
            elif self._combo_count >= 10:
                return self._theme.get_color("warning")  # Gold
            elif self._combo_count >= 5:
                return self._theme.get_color("accent")  # Blue
            else:
                return self._theme.get_color("text")  # White/default
        else:
            # Fallback colors
            if self._combo_count >= 20:
                return pygame.Color(255, 100, 255)  # Purple - epic
            elif self._combo_count >= 10:
                return pygame.Color(255, 180, 50)  # Gold
            elif self._combo_count >= 5:
                return pygame.Color(100, 200, 255)  # Blue
            else:
                return pygame.Color(255, 255, 255)  # White

    def _get_decay_color(self) -> pygame.Color:
        """Get decay bar color based on remaining time - uses theme colors."""
        if self._theme:
            if self._decay_progress > 0.5:
                return self._theme.get_color("success")  # Green
            elif self._decay_progress > 0.25:
                return self._theme.get_color("warning")  # Yellow
            else:
                return self._theme.get_color("error")  # Red
        else:
            # Fallback colors
            if self._decay_progress > 0.5:
                return pygame.Color(100, 200, 100)  # Green
            elif self._decay_progress > 0.25:
                return pygame.Color(255, 200, 50)  # Yellow
            else:
                return pygame.Color(255, 80, 80)  # Red


# -----------------------------------------------------------------------------
# Main HUD Class
# -----------------------------------------------------------------------------


class GameHUDV2:
    """
    Enhanced Game HUD v2.0 with clarity optimizations.

    Implements "Glance and understand in <1 second" design principle.

    Components:
    - Player health/energy bars with visual hierarchy
    - Co-op partner status (always visible)
    - Ability cooldown bar with intuitive icons
    - Dynamic objective tracker
    - Context-aware minimap
    - Combo meter display
    - Score/level indicators

    Diagnostics:
    - hud_v2_initialized (layout, theme, screen_size)
    - hud_v2_visibility_changed (section, visible)
    - hud_v2_health_updated (current/max/percent)
    - hud_v2_energy_updated (current/max/percent)
    - hud_v2_ability_used (ability_id, cooldown)
    - hud_v2_objective_updated (objective_id, progress)
    - hud_v2_combo_changed (count, multiplier)
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        layout: HUDLayout = HUDLayout.STANDARD,
        event_logger: Optional[HUDLogger] = None,
        motion_reduced: bool = False,
    ):
        """
        Initialize enhanced game HUD.

        Args:
            screen_size: Screen dimensions (width, height)
            theme: UI theme for styling
            layout: HUD layout preset
            event_logger: Optional callback for diagnostic events
            motion_reduced: Enable reduced motion mode
        """
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._layout = layout
        self._event_logger = event_logger
        self._motion_reduced = motion_reduced
        self._events: List[HUDEvent] = []
        self._max_event_history = 100

        # Section visibility
        self._section_visibility: Dict[HUDSection, bool] = {
            section: True for section in HUDSection
        }

        # Initialize components based on layout
        self._init_layout()

        self._visible = True
        self._last_score = 0
        self._last_level = 1
        self._last_character = "Character"

        self._record_event(
            "hud_v2_initialized",
            layout=layout.name,
            width=screen_size[0],
            height=screen_size[1],
            theme=self._theme.__class__.__name__,
            motion_reduced=motion_reduced,
        )

    def _init_layout(self) -> None:
        """Initialize HUD components based on layout."""
        w, h = self._screen_size

        # Determine positions based on layout
        if self._layout == HUDLayout.COMPACT:
            self._init_compact_layout(w, h)
        elif self._layout == HUDLayout.ULTRAWIDE:
            self._init_ultrawide_layout(w, h)
        elif self._layout == HUDLayout.MINIMAL:
            self._init_minimal_layout(w, h)
        else:
            self._init_standard_layout(w, h)

    def _init_standard_layout(self, w: int, h: int) -> None:
        """Initialize standard 16:9 layout."""
        # Main container (top bar) - use theme background color
        if self._theme:
            bg = self._theme.get_color("background")
            panel_bg = pygame.Color(bg.r, bg.g + 5, bg.b + 10, 200)
        else:
            panel_bg = pygame.Color(15, 20, 30, 200)
        self._top_panel = Panel(
            position=(0, 0),
            size=(w, 90),
            theme=self._theme,
            background_color=panel_bg,
        )

        # Player health bar (prominent position)
        self._player_health = HealthBar(
            position=(24, 16),  # Design System v2.0: SpacingScale.XL, LG
            size=(250, 28),
            current_health=100.0,
            max_health=100.0,
            theme=self._theme,
            show_text=True,
            character_name="Player",
        )

        # Player energy bar (below health)
        self._player_energy = HealthBar(
            position=(24, 48),  # Design System v2.0: SpacingScale.XL, XXXL
            size=(200, 20),
            current_health=100.0,
            max_health=100.0,
            theme=self._theme,
            show_text=True,
            character_name="Player energy",
        )

        # Character name label
        self._character_label = Label(
            text="GODZILLA",
            position=(280, 20),
            theme=self._theme,
            font_size=20,
        )

        # Score display (top right)
        self._score_label = Label(
            text="SCORE: 0",
            position=(w - 180, 15),
            theme=self._theme,
            font_size=20,  # Typography.H5
        )

        # Level indicator
        self._level_label = Label(
            text="Zone 1",
            position=(w - 180, 45),
            theme=self._theme,
            font_size=16,
        )

        # Ability bar (bottom center)
        ability_bar_width = (AbilityIcon.ICON_SIZE * 6) + (8 * 5)
        self._ability_bar = AbilityBar(
            position=((w - ability_bar_width) // 2, h - 80),
            theme=self._theme,
        )

        # Objective tracker (top right area)
        self._objective_tracker = ObjectiveTracker(
            position=(w - 300, 100),
            theme=self._theme,
        )

        # Minimap (bottom right)
        minimap_config = MinimapConfig(size=150)
        self._minimap = MiniMap(
            position=(w - 170, h - 170),
            config=minimap_config,
            theme=self._theme,
        )

        # Combo meter (left side, vertically centered)
        self._combo_meter = ComboMeter(
            position=(20, h // 2 - 30),
            theme=self._theme,
        )

        # Partner status (for co-op, below player status)
        self._partner_panel: Optional[Panel] = None
        self._partner_health: Optional[HealthBar] = None
        self._partner_label: Optional[Label] = None

    def _init_compact_layout(self, w: int, h: int) -> None:
        """Initialize compact layout for smaller screens."""
        # Same structure but smaller sizes
        self._init_standard_layout(w, h)
        # Would adjust sizes here for compact layout

    def _init_ultrawide_layout(self, w: int, h: int) -> None:
        """Initialize ultrawide layout with safe zones."""
        # Calculate safe area for 16:9 content
        safe_width = int(h * 16 / 9)
        left_margin = (w - safe_width) // 2

        self._init_standard_layout(safe_width, h)
        # Offset positions by left_margin

    def _init_minimal_layout(self, w: int, h: int) -> None:
        """Initialize minimal combat-only layout."""
        # Only essential elements
        self._init_standard_layout(w, h)
        self._section_visibility[HUDSection.OBJECTIVE_TRACKER] = False
        self._section_visibility[HUDSection.SCORE_DISPLAY] = False

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    @property
    def visible(self) -> bool:
        """Whether HUD is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set HUD visibility."""
        if self._visible == value:
            return
        self._visible = value
        self._record_event("hud_v2_visibility_changed", section="all", visible=value)

    def set_section_visible(self, section: HUDSection, visible: bool) -> None:
        """Set visibility for a specific HUD section."""
        if self._section_visibility.get(section) == visible:
            return
        self._section_visibility[section] = visible
        self._record_event(
            "hud_v2_visibility_changed",
            section=section.name,
            visible=visible,
        )

    def update_player_health(self, current: float, maximum: float) -> None:
        """Update player health display."""
        self._player_health.max_health = max(1.0, maximum)
        self._player_health.current_health = max(0.0, min(current, maximum))
        self._record_event(
            "hud_v2_health_updated",
            current=current,
            maximum=maximum,
            percent=current / maximum if maximum > 0 else 0,
        )

    def update_player_energy(self, current: float, maximum: float) -> None:
        """Update player energy display."""
        self._player_energy.max_health = max(1.0, maximum)
        self._player_energy.current_health = max(0.0, min(current, maximum))
        self._record_event(
            "hud_v2_energy_updated",
            current=current,
            maximum=maximum,
            percent=current / maximum if maximum > 0 else 0,
        )

    def update_character_name(self, name: str) -> None:
        """Update character name display."""
        if name == self._last_character:
            return
        self._last_character = name
        self._character_label.text = name.upper()
        self._record_event("hud_v2_character_updated", character=name)

    def update_score(self, score: int) -> None:
        """Update score display."""
        if score == self._last_score:
            return
        self._last_score = score
        self._score_label.text = f"SCORE: {score:,}"
        self._record_event("hud_v2_score_updated", score=score)

    def update_level(self, level: int, zone_name: str = "") -> None:
        """Update level/zone display."""
        if level == self._last_level:
            return
        self._last_level = level
        display_text = f"Zone {level}" if not zone_name else zone_name
        self._level_label.text = display_text
        self._record_event("hud_v2_level_updated", level=level, zone=zone_name)

    def set_abilities(self, abilities: List[AbilityInfo]) -> None:
        """Set abilities to display in the ability bar."""
        self._ability_bar.set_abilities(abilities)

    def update_ability_cooldown(
        self,
        ability_id: str,
        cooldown_current: float,
        state: AbilityState = AbilityState.READY,
    ) -> None:
        """Update cooldown for a specific ability."""
        self._ability_bar.update_ability(
            ability_id,
            cooldown_current=cooldown_current,
            state=state,
        )
        self._record_event(
            "hud_v2_ability_cooldown",
            ability_id=ability_id,
            cooldown=cooldown_current,
        )

    def set_objectives(self, objectives: List[ObjectiveInfo]) -> None:
        """Set objectives to display."""
        self._objective_tracker.set_objectives(objectives)

    def update_objective_progress(
        self,
        objective_id: str,
        progress: int,
        completed: bool = False,
    ) -> None:
        """Update progress for an objective."""
        self._objective_tracker.update_objective_progress(
            objective_id, progress, completed
        )
        self._record_event(
            "hud_v2_objective_updated",
            objective_id=objective_id,
            progress=progress,
            completed=completed,
        )

    def update_combo(
        self,
        count: int,
        multiplier: float = 1.0,
        decay_progress: float = 1.0,
    ) -> None:
        """Update combo meter display."""
        self._combo_meter.set_combo(count, multiplier, decay_progress)
        self._record_event(
            "hud_v2_combo_changed",
            count=count,
            multiplier=multiplier,
        )

    def update_minimap(
        self,
        player_x: float,
        player_y: float,
        player_rotation: float,
        markers: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Update minimap state."""
        self._minimap.set_player_position(player_x, player_y, player_rotation)
        if markers is not None:
            self._minimap.set_markers(markers)

    def set_partner_info(self, partner: Optional[PartnerInfo]) -> None:
        """Set or clear partner info for co-op mode."""
        if partner is None:
            self._partner_panel = None
            self._partner_health = None
            self._partner_label = None
            return

        if self._partner_panel is None:
            # Create partner UI elements - use theme background color
            if self._theme:
                bg = self._theme.get_color("background")
                partner_bg = pygame.Color(bg.r, bg.g + 5, bg.b + 5, 180)
            else:
                partner_bg = pygame.Color(20, 25, 35, 180)
            self._partner_panel = Panel(
                position=(24, 80),  # Design System v2.0: SpacingScale.XL, MASSIVE
                size=(200, 48),  # Height from 50 to 48 (SpacingScale.XXXL)
                theme=self._theme,
                background_color=partner_bg,
            )
            self._partner_health = HealthBar(
                position=(24, 96),  # Design System v2.0: SpacingScale.XL, GIANT
                size=(150, 18),
                theme=self._theme,
                show_text=True,
                character_name=partner.name,
            )
            self._partner_label = Label(
                text=partner.name,
                position=(24, 80),  # Design System v2.0: SpacingScale.XL, MASSIVE
                theme=self._theme,
                font_size=14,  # Typography.BODY_SM
            )

        # Update partner info
        self._partner_health.max_health = partner.health_max
        self._partner_health.current_health = partner.health_current
        self._partner_label.text = partner.name

    # -------------------------------------------------------------------------
    # Update and Render
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update all HUD components."""
        if not self._visible:
            return

        self._player_health.update(delta_time)
        self._player_energy.update(delta_time)
        self._ability_bar.update(delta_time)
        self._objective_tracker.update(delta_time)
        self._minimap.update(delta_time)
        self._combo_meter.update(delta_time)

        if self._partner_health:
            self._partner_health.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render HUD to surface."""
        if not self._visible:
            return

        # Render in layer order (back to front)

        # Top bar background
        self._top_panel.render(surface)

        # Player status
        if self._section_visibility[HUDSection.PLAYER_STATUS]:
            self._player_health.render(surface)
            self._player_energy.render(surface)
            self._character_label.render(surface)

        # Partner status
        if self._section_visibility[HUDSection.PARTNER_STATUS]:
            if self._partner_panel:
                self._partner_panel.render(surface)
            if self._partner_health:
                self._partner_health.render(surface)
            if self._partner_label:
                self._partner_label.render(surface)

        # Score display
        if self._section_visibility[HUDSection.SCORE_DISPLAY]:
            self._score_label.render(surface)
            self._level_label.render(surface)

        # Ability bar
        if self._section_visibility[HUDSection.ABILITY_BAR]:
            self._ability_bar.render(surface)

        # Objective tracker
        if self._section_visibility[HUDSection.OBJECTIVE_TRACKER]:
            self._objective_tracker.render(surface)

        # Minimap
        if self._section_visibility[HUDSection.MINIMAP]:
            self._minimap.render(surface)

        # Combo meter
        if self._section_visibility[HUDSection.COMBO_METER]:
            self._combo_meter.render(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle pygame events."""
        if not self._visible:
            return False
        # HUD is typically non-interactive, but could handle
        # things like minimap clicks, objective tracker expand/collapse
        return False

    # -------------------------------------------------------------------------
    # Diagnostics
    # -------------------------------------------------------------------------

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Return diagnostic event history as dictionaries."""
        return [event.to_dict() for event in self._events]

    def _record_event(self, event_name: str, **details: Any) -> None:
        """Record a diagnostic event."""
        event = HUDEvent(
            name=event_name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        if len(self._events) > self._max_event_history:
            self._events.pop(0)
        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception:
                pass  # Diagnostics should not break HUD
