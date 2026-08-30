#!/usr/bin/env python3
"""Capture deterministic visual regression baselines."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from kaiju_guardians.rendering.accessibility import (  # noqa: E402
    colorblind_shaders,
)
from kaiju_guardians.telemetry.ux import models as telemetry_models  # noqa: E402
from kaiju_guardians.utils import pygame_compat  # noqa: E402
from tests.visual.utils import (  # noqa: E402
    VisualCaptureConfig,
    capture_colorblind_palette,
    capture_main_menu_frame,
    capture_text_scaling_panel,
)

ColorblindMode = colorblind_shaders.ColorblindMode
TextScale = telemetry_models.TextScale
pygame = pygame_compat.pygame

VISUAL_TEST_ROOT = PROJECT_ROOT / "tests" / "visual"
ACCESSIBILITY_DIR = VISUAL_TEST_ROOT / "test_accessibility_modes__visual__v1"
RESOLUTION_DIR = VISUAL_TEST_ROOT / "test_resolution_layouts__visual__v1"
TEXT_SCALING_DIR = VISUAL_TEST_ROOT / "test_text_scaling__visual__v1"

RESOLUTIONS: Tuple[Tuple[int, int], ...] = (
    (1280, 720),
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
)


def _ensure_display(resolution: Tuple[int, int]) -> None:
    surface = pygame.display.get_surface()
    if surface is None or surface.get_size() != resolution:
        pygame.display.set_mode(resolution)


def _save_image(array: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path)


def _capture_resolution_baselines() -> None:
    for width, height in RESOLUTIONS:
        _ensure_display((width, height))
        config = VisualCaptureConfig(resolution=(width, height), frames=8)
        array = capture_main_menu_frame(config)
        path = RESOLUTION_DIR / f"resolution_layout_{width}x{height}.png"
        _save_image(array, path)
        print(f"✔ saved resolution baseline {width}x{height}")


def _capture_text_scale_baselines() -> None:
    for scale in TextScale:
        _ensure_display((1280, 720))
        array = capture_text_scaling_panel(scale)
        path = TEXT_SCALING_DIR / f"text_scaling_{int(scale)}.png"
        _save_image(array, path)
        print(f"✔ saved text scaling baseline {int(scale)}")


def _capture_accessibility_mode_baselines() -> None:
    for mode in ColorblindMode:
        _ensure_display((960, 540))
        array = capture_colorblind_palette(mode)
        path = ACCESSIBILITY_DIR / f"accessibility_mode_{mode.value}.png"
        _save_image(array, path)
        print(f"✔ saved accessibility mode baseline {mode.value}")


def main() -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    pygame.display.init()
    try:
        _capture_resolution_baselines()
        _capture_text_scale_baselines()
        _capture_accessibility_mode_baselines()
    finally:
        pygame.display.quit()
        pygame.quit()
    print(f"✅ Baselines captured under {VISUAL_TEST_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
