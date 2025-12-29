"""Utilities for capturing visual regression frames."""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import TYPE_CHECKING, Tuple

import numpy as np
from PIL import Image

from kaiju_guardians.rendering.accessibility.colorblind_shaders import (
    ColorblindMode,
    ColorblindShader,
)
from kaiju_guardians.telemetry.ux.models import TextScale
from kaiju_guardians.ui.interfaces import UIComponentState
from kaiju_guardians.ui.menus import MainMenuV2  # Updated to use MainMenuV2
from kaiju_guardians.ui.themes.high_contrast_theme import HighContrastTheme
from kaiju_guardians.ui.themes.text_scaling import TextScalingController
from kaiju_guardians.utils.pygame_compat import pygame

if TYPE_CHECKING:
    from pygame.surface import Surface as PygameSurface

RGBA = Tuple[int, int, int, int]


@dataclass(frozen=True)
class VisualCaptureConfig:
    """Capture parameters shared by the visual regression helpers."""

    resolution: Tuple[int, int]
    frames: int = 6
    delta_time: float = 1 / 60


_PREFERRED_FONT_STACK: Tuple[str, ...] = (
    "segoe ui",
    "arial",
    "verdana",
    "dejavusans",
)

_SAMPLE_PALETTE: Tuple[Tuple[int, int, int], ...] = (
    (250, 80, 60),
    (254, 180, 40),
    (80, 180, 250),
    (90, 210, 140),
    (180, 90, 220),
    (255, 240, 200),
    (32, 40, 64),
    (18, 28, 58),
)


def _ensure_display(resolution: Tuple[int, int]) -> None:
    surface = pygame.display.get_surface()
    if surface is None or surface.get_size() != resolution:
        pygame.display.set_mode(resolution)


def _surface_to_array(surface: "PygameSurface") -> np.ndarray:
    array3d = pygame.surfarray.array3d(surface)
    # pygame returns (width, height, channels); transpose so numpy uses HWC.
    array_hwc = np.transpose(array3d, (1, 0, 2))
    return np.ascontiguousarray(array_hwc.astype(np.uint8, copy=False))


def encode_png(frame: np.ndarray) -> bytes:
    """Encode a numpy frame as PNG bytes for regression fixtures."""

    buffer = io.BytesIO()
    Image.fromarray(frame).save(buffer, format="PNG")
    return buffer.getvalue()


def capture_main_menu_frame(config: VisualCaptureConfig) -> np.ndarray:
    """Render the main menu and return the frame as a numpy array."""

    _ensure_display(config.resolution)
    canvas = pygame.Surface(config.resolution).convert()
    canvas.fill((0, 0, 0))

    menu = MainMenuV2(config.resolution)  # Updated to use MainMenuV2
    for _ in range(config.frames):
        pygame.event.pump()
        menu.update(config.delta_time)
    menu.render(canvas)

    return _surface_to_array(canvas)


def capture_text_scaling_panel(
    scale: TextScale,
    *,
    resolution: Tuple[int, int] = (1280, 720),
) -> np.ndarray:
    """Render a diagnostic panel showing scaled typography samples."""

    _ensure_display(resolution)
    surface = pygame.Surface(resolution, flags=pygame.SRCALPHA).convert()
    surface.fill((18, 24, 36))

    controller = TextScalingController()
    font_sizes = (18, 22, 26, 32)

    header_font = _resolve_font(36, bold=True)
    header = header_font.render(
        f"Text Scale {int(scale)}%",
        True,
        (245, 245, 245),
    )
    surface.blit(header, (40, 32))

    y = 120
    for base_size in font_sizes:
        scaled_size = controller.scale_font_size(base_size, scale)
        font = _resolve_font(scaled_size)
        factor = controller.get_scale_factor(scale)
        sample = f"Base {base_size}px -> {scaled_size}px " f"(factor {factor:.2f})"
        text_surface = font.render(sample, True, (240, 240, 240))
        surface.blit(text_surface, (40, y))
        y += scaled_size + 16

    body_font = _resolve_font(controller.scale_font_size(20, scale))
    guidance_lines = [
        "Accessibility reviewers confirm legibility at each scaling tier.",
        "Baseline captured via pytest-regressions for automated diffing.",
        "Use Ctrl+Plus/Ctrl+Minus in settings to audit live adjustments.",
    ]
    for line in guidance_lines:
        text_surface = body_font.render(line, True, (200, 210, 220))
        surface.blit(text_surface, (40, y))
        y += controller.scale_font_size(24, scale)

    return _surface_to_array(surface)


def capture_colorblind_palette(
    mode: ColorblindMode,
    *,
    resolution: Tuple[int, int] = (960, 540),
) -> np.ndarray:
    """Render a palette comparison with high-contrast annotations."""

    _ensure_display(resolution)
    surface = pygame.Surface(resolution, flags=pygame.SRCALPHA).convert()
    surface.fill((12, 16, 24))

    shader = ColorblindShader(mode)
    block_width = resolution[0] // len(_SAMPLE_PALETTE)
    block_height = resolution[1] // 2

    for index, color in enumerate(_SAMPLE_PALETTE):
        rect_top = pygame.Rect(
            index * block_width,
            0,
            block_width,
            block_height,
        )
        rect_bottom = pygame.Rect(
            index * block_width,
            block_height,
            block_width,
            block_height,
        )
        surface.fill(color, rect_top)
        transformed = shader.transform_color(color)
        surface.fill(transformed, rect_bottom)

    theme = HighContrastTheme()
    overlay_height = 120
    overlay_rect = pygame.Rect(
        0,
        resolution[1] - overlay_height,
        resolution[0],
        overlay_height,
    )
    background_color = theme.get_color("background", UIComponentState.NORMAL)
    surface.fill(background_color, overlay_rect)

    heading_font = _resolve_font(32, bold=True)
    heading = heading_font.render(
        "High-Contrast Theme Preview",
        True,
        theme.get_color("text", UIComponentState.NORMAL),
    )
    surface.blit(heading, (24, resolution[1] - overlay_height + 16))

    accent = theme.get_color("accent", UIComponentState.NORMAL)
    primary = theme.get_color("primary", UIComponentState.NORMAL)
    pygame.draw.rect(
        surface,
        primary,
        pygame.Rect(24, resolution[1] - 56, 180, 36),
        border_radius=6,
    )

    caption_font = _resolve_font(20, bold=True)
    button_label = caption_font.render(
        "Primary Action",
        True,
        background_color,
    )
    surface.blit(button_label, (36, resolution[1] - 50))

    badge_font = _resolve_font(20)
    badge = badge_font.render(f"Mode: {mode.value.capitalize()}", True, accent)
    surface.blit(badge, (220, resolution[1] - 48))

    return _surface_to_array(surface)


def _resolve_font(size: int, *, bold: bool = False):
    pygame.font.init()
    for font_name in _PREFERRED_FONT_STACK:
        try:
            font = pygame.font.SysFont(font_name, size, bold=bold)
            if font is not None:
                return font
        except Exception:  # pragma: no cover - fallback if font missing
            continue
    return pygame.font.SysFont(None, size, bold=bold)


__all__ = [
    "VisualCaptureConfig",
    "capture_main_menu_frame",
    "capture_text_scaling_panel",
    "capture_colorblind_palette",
    "encode_png",
]
