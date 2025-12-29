"""
Dialogue & Narrative UI Module

Provides polished dialogue system components for Kaiju Guardians.

Components:
- DialogueBox: Main dialogue display with character portraits
- DialogueChoice: Choice selection UI with branching support
- SubtitleOverlay: Subtitle display system for voice acting
- DialogueManager: Orchestrates dialogue flow and sequences

Features:
- WCAG 2.1 AA accessibility compliance
- Full keyboard/controller navigation
- Screen reader announcements
- Multi-language localization ready
- Configurable text speeds
- Timed choices with visual countdown
- Voice acting integration support

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 22, 2025
"""

from kaiju_guardians.ui.dialogue.dialogue_box import (
    DialogueBox,
    DialogueBoxConfig,
    DialogueEntry,
    DialogueState,
    DialogueEvent,
    TextSpeed,
    CharacterEmotion,
    PortraitPosition,
    DialogueCallback,
)
from kaiju_guardians.ui.dialogue.dialogue_choice import (
    DialogueChoice,
    ChoicePanelConfig,
    Choice,
    ChoiceType,
    ChoiceState,
    ChoicePanelState,
    ChoiceEvent,
    ChoiceCallback,
)
from kaiju_guardians.ui.dialogue.subtitle_overlay import (
    SubtitleOverlay,
    SubtitleConfig,
    SubtitleEntry,
    SubtitleTrack,
    SubtitlePosition,
    SubtitleStyle,
    BackgroundStyle,
    SubtitleEvent,
    SubtitleLanguageManager,
)
from kaiju_guardians.ui.dialogue.dialogue_manager import (
    DialogueManager,
    DialogueManagerConfig,
    DialogueSequence,
    DialogueNode,
    DialogueNodeType,
    DialogueManagerState,
    DialogueHistoryEntry,
    DialogueManagerEvent,
    DialogueEventCallback,
    ConditionEvaluator,
    EventHandler,
)

__all__ = [
    # Dialogue Box
    "DialogueBox",
    "DialogueBoxConfig",
    "DialogueEntry",
    "DialogueState",
    "DialogueEvent",
    "TextSpeed",
    "CharacterEmotion",
    "PortraitPosition",
    "DialogueCallback",
    # Choice System
    "DialogueChoice",
    "ChoicePanelConfig",
    "Choice",
    "ChoiceType",
    "ChoiceState",
    "ChoicePanelState",
    "ChoiceEvent",
    "ChoiceCallback",
    # Subtitles
    "SubtitleOverlay",
    "SubtitleConfig",
    "SubtitleEntry",
    "SubtitleTrack",
    "SubtitlePosition",
    "SubtitleStyle",
    "BackgroundStyle",
    "SubtitleEvent",
    "SubtitleLanguageManager",
    # Manager
    "DialogueManager",
    "DialogueManagerConfig",
    "DialogueSequence",
    "DialogueNode",
    "DialogueNodeType",
    "DialogueManagerState",
    "DialogueHistoryEntry",
    "DialogueManagerEvent",
    "DialogueEventCallback",
    "ConditionEvaluator",
    "EventHandler",
]
