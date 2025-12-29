"""QA Usability Testing Module.

Provides infrastructure for:
- System Usability Scale (SUS) questionnaires
- Task-based testing protocols
- Think-aloud session recording
- Usability metrics collection
"""

from .sus_calculator import (
    SUPPLEMENTARY_QUESTIONS,
    SUS_QUESTIONS,
    SUSAdjective,
    SUSCalculator,
    SUSGrade,
    SUSScore,
    get_supplementary_questionnaire,
    get_sus_questionnaire,
)
from .task_protocol import (
    STANDARD_TASK_PROTOCOL,
    AssistanceLevel,
    TaskDefinition,
    TaskOutcome,
    TaskProtocol,
    TaskResult,
    TaskSession,
)
from .usability_framework import (
    ParticipantProfile,
    UsabilitySession,
    UsabilityTestFramework,
)

__all__ = [
    # SUS Calculator
    "SUSCalculator",
    "SUSScore",
    "SUSGrade",
    "SUSAdjective",
    "SUS_QUESTIONS",
    "SUPPLEMENTARY_QUESTIONS",
    "get_sus_questionnaire",
    "get_supplementary_questionnaire",
    # Task Protocol
    "TaskProtocol",
    "TaskResult",
    "TaskSession",
    "TaskDefinition",
    "TaskOutcome",
    "AssistanceLevel",
    "STANDARD_TASK_PROTOCOL",
    # Framework
    "UsabilityTestFramework",
    "UsabilitySession",
    "ParticipantProfile",
]
