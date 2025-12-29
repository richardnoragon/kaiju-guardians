#!/usr/bin/env python3
"""System Usability Scale (SUS) Calculator.

Implements the standardized SUS questionnaire with:
- 10-question alternating tone format
- Score calculation per Brooke (1996)
- Interpretation against industry benchmarks
- Statistical aggregation for team testing

Reference: Brooke, J. (1996). SUS: A quick and dirty usability scale.
"""

from __future__ import annotations

import json
import math
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

# SUS questions with alternating positive/negative tone
SUS_QUESTIONS: Tuple[Tuple[str, bool], ...] = (
    ("I think that I would like to use this game frequently.", True),
    ("I found the game unnecessarily complex.", False),
    ("I thought the game was easy to use.", True),
    (
        "I think that I would need the support of a technical person to be able to play this game.",
        False,
    ),
    ("I found the various functions in this game were well integrated.", True),
    ("I thought there was too much inconsistency in this game.", False),
    (
        "I would imagine that most people would learn to play this game very quickly.",
        True,
    ),
    ("I found the game very cumbersome to use.", False),
    ("I felt very confident using the game.", True),
    (
        "I needed to learn a lot of things before I could get going with this game.",
        False,
    ),
)

# Game-specific supplementary questions
SUPPLEMENTARY_QUESTIONS: Tuple[str, ...] = (
    "The game menus were easy to navigate.",
    "Tutorial instructions were clear and helpful.",
    "Combat controls felt responsive and intuitive.",
    "I could easily find accessibility options when needed.",
    "The HUD displayed information clearly during gameplay.",
)


class SUSGrade(Enum):
    """Letter grade mapping for SUS scores."""

    A_PLUS = ("A+", 84.1, 100.0, "Excellent - Best imaginable usability")
    A = ("A", 80.3, 84.0, "Excellent - Users love it")
    A_MINUS = ("A-", 78.9, 80.2, "Very Good")
    B_PLUS = ("B+", 77.2, 78.8, "Good - Above average")
    B = ("B", 74.1, 77.1, "Good")
    B_MINUS = ("B-", 72.6, 74.0, "Good - Minor issues")
    C_PLUS = ("C+", 71.1, 72.5, "Acceptable")
    C = ("C", 65.0, 71.0, "Acceptable - Needs improvement")
    C_MINUS = ("C-", 62.7, 64.9, "Below Average")
    D = ("D", 51.7, 62.6, "Poor - Significant issues")
    F = ("F", 0.0, 51.6, "Failure - Unacceptable")

    @classmethod
    def from_score(cls, score: float) -> "SUSGrade":
        """Get the grade for a given SUS score."""
        for grade in cls:
            _, min_score, max_score, _ = grade.value
            if min_score <= score <= max_score:
                return grade
        return cls.F

    @property
    def letter(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[3]


class SUSAdjective(Enum):
    """Adjective rating mapping for SUS scores."""

    BEST_IMAGINABLE = (84.1, 100.0, "Best Imaginable")
    EXCELLENT = (72.6, 84.0, "Excellent")
    GOOD = (52.0, 72.5, "Good")
    OK = (38.0, 51.9, "OK")
    POOR = (25.0, 37.9, "Poor")
    WORST_IMAGINABLE = (0.0, 24.9, "Worst Imaginable")

    @classmethod
    def from_score(cls, score: float) -> "SUSAdjective":
        for adj in cls:
            min_score, max_score, _ = adj.value
            if min_score <= score <= max_score:
                return adj
        return cls.WORST_IMAGINABLE

    @property
    def label(self) -> str:
        return self.value[2]


@dataclass(frozen=True)
class SUSResponse:
    """Single SUS questionnaire response."""

    question_index: int
    response_value: int  # 1-5 Likert scale

    def __post_init__(self) -> None:
        if not 0 <= self.question_index < 10:
            raise ValueError(f"Question index must be 0-9, got {self.question_index}")
        if not 1 <= self.response_value <= 5:
            raise ValueError(f"Response must be 1-5, got {self.response_value}")


@dataclass
class SUSScore:
    """Calculated SUS score with interpretation."""

    raw_score: float
    responses: List[int]
    participant_id: UUID
    session_id: UUID
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    supplementary_responses: Optional[List[int]] = None

    @property
    def grade(self) -> SUSGrade:
        return SUSGrade.from_score(self.raw_score)

    @property
    def adjective(self) -> SUSAdjective:
        return SUSAdjective.from_score(self.raw_score)

    @property
    def percentile(self) -> float:
        """Approximate percentile based on industry benchmarks."""
        # Based on 500+ study analysis by Sauro & Lewis
        if self.raw_score >= 80.3:
            return 96.0
        elif self.raw_score >= 74.0:
            return 85.0
        elif self.raw_score >= 68.0:
            return 68.0
        elif self.raw_score >= 51.0:
            return 50.0
        elif self.raw_score >= 25.0:
            return 25.0
        else:
            return 5.0

    @property
    def is_acceptable(self) -> bool:
        """Score >= 68 is considered acceptable usability."""
        return self.raw_score >= 68.0

    @property
    def meets_target(self) -> bool:
        """Target is SUS >= 75 (good usability)."""
        return self.raw_score >= 75.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_score": self.raw_score,
            "grade": self.grade.letter,
            "adjective": self.adjective.label,
            "percentile": self.percentile,
            "is_acceptable": self.is_acceptable,
            "meets_target": self.meets_target,
            "responses": self.responses,
            "participant_id": str(self.participant_id),
            "session_id": str(self.session_id),
            "timestamp": self.timestamp.isoformat(),
            "supplementary_responses": self.supplementary_responses,
        }


@dataclass
class SUSCalculator:
    """Calculator for System Usability Scale scores."""

    def calculate_score(
        self,
        responses: List[int],
        participant_id: Optional[UUID] = None,
        session_id: Optional[UUID] = None,
        supplementary_responses: Optional[List[int]] = None,
    ) -> SUSScore:
        """
        Calculate SUS score from 10 responses.

        Algorithm (Brooke, 1996):
        - For odd-numbered questions (positive): score = response - 1
        - For even-numbered questions (negative): score = 5 - response
        - Sum all scores and multiply by 2.5

        Args:
            responses: List of 10 responses (1-5 each)
            participant_id: UUID of the participant
            session_id: UUID of the test session
            supplementary_responses: Optional game-specific questions (1-5 each)

        Returns:
            SUSScore with calculated metrics
        """
        if len(responses) != 10:
            raise ValueError(f"SUS requires exactly 10 responses, got {len(responses)}")

        for i, r in enumerate(responses):
            if not 1 <= r <= 5:
                raise ValueError(f"Response {i+1} must be 1-5, got {r}")

        total = 0.0
        for i, response in enumerate(responses):
            is_positive = SUS_QUESTIONS[i][1]
            if is_positive:
                # Odd questions (1, 3, 5, 7, 9) - positive tone
                contribution = response - 1
            else:
                # Even questions (2, 4, 6, 8, 10) - negative tone
                contribution = 5 - response
            total += contribution

        raw_score = total * 2.5

        return SUSScore(
            raw_score=raw_score,
            responses=responses,
            participant_id=participant_id or uuid4(),
            session_id=session_id or uuid4(),
            supplementary_responses=supplementary_responses,
        )

    def aggregate_scores(self, scores: List[SUSScore]) -> Dict[str, Any]:
        """
        Aggregate multiple SUS scores for team analysis.

        Args:
            scores: List of individual SUS scores

        Returns:
            Statistical summary
        """
        if not scores:
            return {
                "count": 0,
                "mean": 0.0,
                "median": 0.0,
                "std_dev": 0.0,
                "min": 0.0,
                "max": 0.0,
                "meets_target_pct": 0.0,
                "is_acceptable_pct": 0.0,
                "grade_distribution": {},
            }

        raw_scores = [s.raw_score for s in scores]

        grade_dist: Dict[str, int] = {}
        for score in scores:
            letter = score.grade.letter
            grade_dist[letter] = grade_dist.get(letter, 0) + 1

        return {
            "count": len(scores),
            "mean": statistics.mean(raw_scores),
            "median": statistics.median(raw_scores),
            "std_dev": statistics.stdev(raw_scores) if len(raw_scores) > 1 else 0.0,
            "min": min(raw_scores),
            "max": max(raw_scores),
            "meets_target_pct": (sum(1 for s in scores if s.meets_target) / len(scores))
            * 100,
            "is_acceptable_pct": (
                sum(1 for s in scores if s.is_acceptable) / len(scores)
            )
            * 100,
            "grade_distribution": grade_dist,
            "overall_grade": SUSGrade.from_score(statistics.mean(raw_scores)).letter,
        }

    def get_question_analysis(self, scores: List[SUSScore]) -> List[Dict[str, Any]]:
        """
        Analyze responses by question for identifying weak areas.

        Returns per-question statistics showing where usability suffers most.
        """
        if not scores:
            return []

        analysis = []
        for i, (question_text, is_positive) in enumerate(SUS_QUESTIONS):
            question_responses = [s.responses[i] for s in scores]

            # Calculate normalized score (0-10 scale) for comparison
            if is_positive:
                normalized = [(r - 1) * 2.5 for r in question_responses]
            else:
                normalized = [(5 - r) * 2.5 for r in question_responses]

            analysis.append(
                {
                    "question_number": i + 1,
                    "question_text": question_text,
                    "is_positive": is_positive,
                    "mean_response": statistics.mean(question_responses),
                    "mean_normalized": statistics.mean(normalized),
                    "std_dev": (
                        statistics.stdev(question_responses)
                        if len(question_responses) > 1
                        else 0.0
                    ),
                    "min_response": min(question_responses),
                    "max_response": max(question_responses),
                    "needs_attention": statistics.mean(normalized) < 5.0,
                }
            )

        # Sort by normalized score to highlight problem areas
        return sorted(analysis, key=lambda x: x["mean_normalized"])

    def generate_report(
        self,
        scores: List[SUSScore],
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive SUS analysis report.
        """
        aggregate = self.aggregate_scores(scores)
        question_analysis = self.get_question_analysis(scores)

        # Identify top problem areas (normalized score < 5)
        problem_areas = [q for q in question_analysis if q["needs_attention"]][:3]

        # Calculate confidence interval (95%)
        if len(scores) >= 2:
            n = len(scores)
            raw_scores = [s.raw_score for s in scores]
            mean = statistics.mean(raw_scores)
            std_err = statistics.stdev(raw_scores) / math.sqrt(n)
            ci_95 = (mean - 1.96 * std_err, mean + 1.96 * std_err)
        else:
            ci_95 = (0.0, 0.0)

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                **aggregate,
                "confidence_interval_95": ci_95,
            },
            "question_analysis": question_analysis,
            "problem_areas": problem_areas,
            "individual_scores": [s.to_dict() for s in scores],
            "recommendations": self._generate_recommendations(aggregate, problem_areas),
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report

    def _generate_recommendations(
        self,
        aggregate: Dict[str, Any],
        problem_areas: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on findings."""
        recommendations = []

        mean_score = aggregate.get("mean", 0.0)

        # Overall usability recommendations
        if mean_score < 68:
            recommendations.append(
                {
                    "priority": "P0",
                    "category": "overall_usability",
                    "finding": f"Mean SUS score ({mean_score:.1f}) is below acceptable threshold (68)",
                    "recommendation": "Conduct focused usability sessions to identify and fix major pain points",
                    "severity": "critical",
                }
            )
        elif mean_score < 75:
            recommendations.append(
                {
                    "priority": "P1",
                    "category": "overall_usability",
                    "finding": f"Mean SUS score ({mean_score:.1f}) is below target (75)",
                    "recommendation": "Address identified problem areas before beta release",
                    "severity": "high",
                }
            )

        # Per-question recommendations
        for area in problem_areas:
            q_num = area["question_number"]
            q_text = area["question_text"]
            score = area["mean_normalized"]

            rec = {
                "priority": "P1" if score < 3.0 else "P2",
                "category": f"question_{q_num}",
                "finding": f"Q{q_num} '{q_text[:50]}...' has low score ({score:.1f}/10)",
                "recommendation": "",
                "severity": "high" if score < 3.0 else "medium",
            }

            # Specific recommendations based on question
            if q_num == 2:  # Complexity
                rec["recommendation"] = (
                    "Simplify game mechanics and reduce cognitive load"
                )
            elif q_num == 4:  # Technical support
                rec["recommendation"] = "Improve in-game help and tutorial guidance"
            elif q_num == 6:  # Inconsistency
                rec["recommendation"] = "Standardize UI patterns and interaction models"
            elif q_num == 8:  # Cumbersome
                rec["recommendation"] = (
                    "Streamline workflows and reduce unnecessary steps"
                )
            elif q_num == 10:  # Learning curve
                rec["recommendation"] = "Enhance onboarding and progressive disclosure"
            else:
                rec["recommendation"] = "Review and improve related game elements"

            recommendations.append(rec)

        return recommendations


def get_sus_questionnaire() -> List[Dict[str, Any]]:
    """Get the full SUS questionnaire for UI rendering."""
    return [
        {
            "number": i + 1,
            "text": question,
            "is_positive": is_positive,
            "scale": [
                {"value": 1, "label": "Strongly Disagree"},
                {"value": 2, "label": "Disagree"},
                {"value": 3, "label": "Neutral"},
                {"value": 4, "label": "Agree"},
                {"value": 5, "label": "Strongly Agree"},
            ],
        }
        for i, (question, is_positive) in enumerate(SUS_QUESTIONS)
    ]


def get_supplementary_questionnaire() -> List[Dict[str, Any]]:
    """Get game-specific supplementary questions."""
    return [
        {
            "number": i + 1,
            "text": question,
            "scale": [
                {"value": 1, "label": "Strongly Disagree"},
                {"value": 2, "label": "Disagree"},
                {"value": 3, "label": "Neutral"},
                {"value": 4, "label": "Agree"},
                {"value": 5, "label": "Strongly Agree"},
            ],
        }
        for i, question in enumerate(SUPPLEMENTARY_QUESTIONS)
    ]
