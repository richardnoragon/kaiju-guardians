"""Visual regression tests validating text scaling samples."""

from __future__ import annotations

from typing import Callable

import pytest

from kaiju_guardians.telemetry.ux.models import TextScale
from tests.visual.utils import capture_text_scaling_panel, encode_png

pytestmark = pytest.mark.visual


@pytest.mark.usefixtures("pygame_headless_display")
@pytest.mark.parametrize(
    "scale",
    tuple(TextScale),
    ids=lambda value: f"scale_{int(value)}",
)
def test_text_scaling_visual(
    scale: TextScale,
    image_regression,
    record_test_event: Callable[..., None],
) -> None:
    """Compare text scaling panels across supported levels."""

    frame = capture_text_scaling_panel(scale)
    record_test_event(
        "text_scaling_visual_frame_captured",
        scale=int(scale),
        frame_shape=list(frame.shape),
    )

    image_regression.check(
        encode_png(frame),
        diff_threshold=1.0,
        basename=f"text_scaling_{int(scale)}",
    )
