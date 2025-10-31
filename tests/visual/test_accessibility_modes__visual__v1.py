"""Visual regressions covering colorblind and high-contrast accessibility modes."""

from __future__ import annotations

from typing import Callable

import pytest

from kaiju_guardians.rendering.accessibility.colorblind_shaders import ColorblindMode
from tests.visual.utils import capture_colorblind_palette, encode_png

pytestmark = pytest.mark.visual


@pytest.mark.usefixtures("pygame_headless_display")
@pytest.mark.parametrize(
    "mode",
    (
        ColorblindMode.OFF,
        ColorblindMode.PROTANOPIA,
        ColorblindMode.DEUTERANOPIA,
        ColorblindMode.TRITANOPIA,
        ColorblindMode.MONOCHROME,
    ),
    ids=lambda item: f"mode_{item.value}",
)
def test_accessibility_modes_visual(
    mode: ColorblindMode,
    image_regression,
    record_test_event: Callable[..., None],
) -> None:
    """Ensure colorblind shaders and high-contrast previews match baselines."""

    frame = capture_colorblind_palette(mode)
    record_test_event(
        "accessibility_mode_visual_frame_captured",
        mode=mode.value,
        frame_shape=list(frame.shape),
    )

    image_regression.check(
        encode_png(frame),
        diff_threshold=1.2,
        basename=f"accessibility_mode_{mode.value}",
    )
