"""Visual regression suite covering responsive main menu layouts."""

from __future__ import annotations

from typing import Callable, Tuple

import pytest

from tests.visual.utils import (
    VisualCaptureConfig,
    capture_main_menu_frame,
    encode_png,
)

pytestmark = pytest.mark.visual


@pytest.mark.usefixtures("pygame_headless_display")
@pytest.mark.parametrize(
    "resolution",
    (
        (1280, 720),
        (1920, 1080),
        (2560, 1440),
        (3840, 2160),
    ),
    ids=lambda value: f"{value[0]}x{value[1]}",
)
def test_resolution_layouts_visual(
    resolution: Tuple[int, int],
    image_regression,
    record_test_event: Callable[..., None],
) -> None:
    """Compare rendered main menu frames against captured baselines."""

    config = VisualCaptureConfig(resolution=resolution, frames=8)
    frame = capture_main_menu_frame(config)
    record_test_event(
        "resolution_visual_frame_captured",
        resolution=f"{resolution[0]}x{resolution[1]}",
        frame_shape=list(frame.shape),
    )

    image_regression.check(
        encode_png(frame),
        diff_threshold=1.5,
        basename=f"resolution_layout_{resolution[0]}x{resolution[1]}",
    )
