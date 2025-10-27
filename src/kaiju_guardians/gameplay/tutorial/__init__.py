"""Guided tutorial orchestration utilities for UX beta.

This package exposes the tutorial sequence runner used by the game mode
runtime to manage onboarding flows and telemetry hooks.
"""

from .tutorial_sequence import (
    TutorialEvent,
    TutorialOutcome,
    TutorialSequence,
)

__all__ = [
    "TutorialEvent",
    "TutorialOutcome",
    "TutorialSequence",
]
