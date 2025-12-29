#!/usr/bin/env python3
"""Usability Testing Framework.

Orchestrates comprehensive usability testing including:
- Task-based testing sessions
- SUS questionnaire administration
- Think-aloud protocol
- Session recording and analysis
- Report generation
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID, uuid4

from .sus_calculator import (
    SUSCalculator,
    SUSScore,
    get_supplementary_questionnaire,
    get_sus_questionnaire,
)
from .task_protocol import (
    AssistanceLevel,
    TaskDefinition,
    TaskOutcome,
    TaskProtocol,
    TaskResult,
    TaskSession,
    get_protocol_summary,
)

logger = logging.getLogger(__name__)


@dataclass
class ParticipantProfile:
    """Profile of a test participant."""

    participant_id: UUID = field(default_factory=uuid4)
    age_group: str = ""  # e.g., "8-12", "13-15", "adult"
    gaming_experience: str = ""  # e.g., "none", "casual", "regular", "hardcore"
    accessibility_needs: List[str] = field(default_factory=list)
    device_type: str = ""  # e.g., "keyboard_mouse", "controller", "touch"
    prior_exposure: bool = False  # Has played Kaiju Guardians before
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "participant_id": str(self.participant_id),
            "age_group": self.age_group,
            "gaming_experience": self.gaming_experience,
            "accessibility_needs": self.accessibility_needs,
            "device_type": self.device_type,
            "prior_exposure": self.prior_exposure,
            "notes": self.notes,
        }


@dataclass
class UsabilitySession:
    """Complete usability testing session combining all protocols."""

    session_id: UUID = field(default_factory=uuid4)
    participant: ParticipantProfile = field(default_factory=ParticipantProfile)
    task_session: Optional[TaskSession] = None
    sus_score: Optional[SUSScore] = None
    supplementary_responses: Optional[List[int]] = None
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: Optional[datetime] = None
    facilitator_id: str = ""
    environment_notes: str = ""  # Room setup, distractions, etc.
    post_session_interview: str = ""  # Open-ended feedback

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": str(self.session_id),
            "participant": self.participant.to_dict(),
            "task_session": self.task_session.to_dict() if self.task_session else None,
            "sus_score": self.sus_score.to_dict() if self.sus_score else None,
            "supplementary_responses": self.supplementary_responses,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "facilitator_id": self.facilitator_id,
            "environment_notes": self.environment_notes,
            "post_session_interview": self.post_session_interview,
        }


class UsabilityTestFramework:
    """Orchestrator for complete usability testing sessions."""

    def __init__(
        self,
        output_dir: Optional[Path] = None,
        on_session_start: Optional[Callable[[UsabilitySession], None]] = None,
        on_session_complete: Optional[Callable[[UsabilitySession], None]] = None,
    ):
        self.output_dir = output_dir or Path("reports/ux/usability")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self._on_session_start = on_session_start
        self._on_session_complete = on_session_complete

        self.sus_calculator = SUSCalculator()
        self.task_protocol = TaskProtocol()

        self._active_sessions: Dict[UUID, UsabilitySession] = {}
        self._completed_sessions: List[UsabilitySession] = []

    def create_session(
        self,
        participant: ParticipantProfile,
        facilitator_id: str = "",
        environment_notes: str = "",
    ) -> UsabilitySession:
        """Create a new usability testing session."""
        session = UsabilitySession(
            participant=participant,
            facilitator_id=facilitator_id,
            environment_notes=environment_notes,
        )

        session.task_session = TaskSession(
            session_id=session.session_id,
            participant_id=participant.participant_id,
            participant_info=participant.to_dict(),
        )

        self._active_sessions[session.session_id] = session

        if self._on_session_start:
            self._on_session_start(session)

        logger.info(f"Created usability session {session.session_id}")
        return session

    def record_task_result(
        self,
        session_id: UUID,
        task_id: str,
        outcome: TaskOutcome,
        duration_seconds: float,
        assistance_level: AssistanceLevel,
        error_count: int = 0,
        observations: str = "",
        think_aloud_notes: str = "",
    ) -> Optional[TaskResult]:
        """Record a task result for a session."""
        session = self._active_sessions.get(session_id)
        if not session or not session.task_session:
            logger.warning(f"Session {session_id} not found")
            return None

        now = datetime.now(timezone.utc)
        result = TaskResult(
            task_id=task_id,
            participant_id=session.participant.participant_id,
            session_id=session_id,
            outcome=outcome,
            start_time=now,  # Simplified - in practice would track actual start
            end_time=now,
            duration_seconds=duration_seconds,
            assistance_level=assistance_level,
            error_count=error_count,
            observations=observations,
            think_aloud_notes=think_aloud_notes,
        )

        session.task_session.add_result(result)
        return result

    def record_sus_responses(
        self,
        session_id: UUID,
        responses: List[int],
        supplementary_responses: Optional[List[int]] = None,
    ) -> Optional[SUSScore]:
        """Record SUS questionnaire responses."""
        session = self._active_sessions.get(session_id)
        if not session:
            logger.warning(f"Session {session_id} not found")
            return None

        try:
            sus_score = self.sus_calculator.calculate_score(
                responses=responses,
                participant_id=session.participant.participant_id,
                session_id=session_id,
                supplementary_responses=supplementary_responses,
            )
            session.sus_score = sus_score
            session.supplementary_responses = supplementary_responses
            return sus_score
        except ValueError as e:
            logger.error(f"Invalid SUS responses: {e}")
            return None

    def complete_session(
        self,
        session_id: UUID,
        post_session_interview: str = "",
        facilitator_notes: str = "",
    ) -> Optional[UsabilitySession]:
        """Complete a usability testing session."""
        session = self._active_sessions.pop(session_id, None)
        if not session:
            logger.warning(f"Session {session_id} not found")
            return None

        session.ended_at = datetime.now(timezone.utc)
        session.post_session_interview = post_session_interview

        if session.task_session:
            session.task_session.end_session(facilitator_notes=facilitator_notes)

        self._completed_sessions.append(session)

        # Save individual session
        session_file = self.output_dir / f"session_{session_id}.json"
        session_file.write_text(
            json.dumps(session.to_dict(), indent=2, default=str),
            encoding="utf-8",
        )

        if self._on_session_complete:
            self._on_session_complete(session)

        logger.info(f"Completed usability session {session_id}")
        return session

    def get_protocol_info(self) -> Dict[str, Any]:
        """Get information about the testing protocol."""
        return {
            "sus_questionnaire": get_sus_questionnaire(),
            "supplementary_questionnaire": get_supplementary_questionnaire(),
            "task_protocol": get_protocol_summary(),
        }

    def generate_aggregate_report(
        self,
        sessions: Optional[List[UsabilitySession]] = None,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate aggregate report across all sessions."""
        sessions = sessions or self._completed_sessions

        if not sessions:
            return {"error": "No sessions to analyze"}

        # SUS Analysis
        sus_scores = [s.sus_score for s in sessions if s.sus_score]
        sus_analysis = (
            self.sus_calculator.generate_report(
                sus_scores,
                output_path=None,  # We'll include in main report
            )
            if sus_scores
            else {"error": "No SUS data"}
        )

        # Task Analysis
        task_sessions = [s.task_session for s in sessions if s.task_session]
        task_analysis = (
            self.task_protocol.generate_report(
                task_sessions,
                output_path=None,
            )
            if task_sessions
            else {"error": "No task data"}
        )

        # Participant Demographics
        demographics = self._analyze_demographics(sessions)

        # Cross-analysis
        cross_analysis = self._cross_analyze(sessions)

        # Generate recommendations
        recommendations = self._generate_overall_recommendations(
            sus_analysis,
            task_analysis,
            cross_analysis,
        )

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "sessions_analyzed": len(sessions),
            "participant_demographics": demographics,
            "sus_analysis": sus_analysis,
            "task_analysis": task_analysis,
            "cross_analysis": cross_analysis,
            "recommendations": recommendations,
            "executive_summary": self._generate_executive_summary(
                sessions,
                sus_analysis,
                task_analysis,
            ),
        }

        output_path = (
            output_path
            or self.output_dir
            / f"usability_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8",
        )

        logger.info(f"Generated usability report: {output_path}")
        return report

    def _analyze_demographics(
        self,
        sessions: List[UsabilitySession],
    ) -> Dict[str, Any]:
        """Analyze participant demographics."""
        age_groups: Dict[str, int] = {}
        experience_levels: Dict[str, int] = {}
        device_types: Dict[str, int] = {}
        accessibility_needs: Dict[str, int] = {}

        for session in sessions:
            p = session.participant
            age_groups[p.age_group] = age_groups.get(p.age_group, 0) + 1
            experience_levels[p.gaming_experience] = (
                experience_levels.get(p.gaming_experience, 0) + 1
            )
            device_types[p.device_type] = device_types.get(p.device_type, 0) + 1
            for need in p.accessibility_needs:
                accessibility_needs[need] = accessibility_needs.get(need, 0) + 1

        return {
            "total_participants": len(sessions),
            "age_groups": age_groups,
            "experience_levels": experience_levels,
            "device_types": device_types,
            "accessibility_needs": accessibility_needs,
            "prior_exposure_count": sum(
                1 for s in sessions if s.participant.prior_exposure
            ),
        }

    def _cross_analyze(
        self,
        sessions: List[UsabilitySession],
    ) -> Dict[str, Any]:
        """Cross-analyze SUS scores with task performance."""
        correlations = []

        for session in sessions:
            if session.sus_score and session.task_session:
                correlations.append(
                    {
                        "sus_score": session.sus_score.raw_score,
                        "task_success_rate": session.task_session.success_rate,
                        "task_efficiency": session.task_session.mean_efficiency,
                        "total_errors": session.task_session.total_errors,
                        "age_group": session.participant.age_group,
                        "experience": session.participant.gaming_experience,
                    }
                )

        if not correlations:
            return {"error": "Insufficient data for cross-analysis"}

        # Group by experience level
        by_experience: Dict[str, List[Dict]] = {}
        for c in correlations:
            exp = c["experience"]
            if exp not in by_experience:
                by_experience[exp] = []
            by_experience[exp].append(c)

        experience_insights = {}
        for exp, data in by_experience.items():
            experience_insights[exp] = {
                "count": len(data),
                "mean_sus": sum(d["sus_score"] for d in data) / len(data),
                "mean_success_rate": sum(d["task_success_rate"] for d in data)
                / len(data),
            }

        return {
            "sample_size": len(correlations),
            "by_experience": experience_insights,
            "correlations": correlations,
        }

    def _generate_overall_recommendations(
        self,
        sus_analysis: Dict[str, Any],
        task_analysis: Dict[str, Any],
        cross_analysis: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Generate prioritized recommendations from all analyses."""
        recommendations = []

        # SUS-based recommendations
        sus_recs = sus_analysis.get("recommendations", [])
        for rec in sus_recs:
            rec["source"] = "sus_analysis"
            recommendations.append(rec)

        # Task-based recommendations
        task_recs = task_analysis.get("recommendations", [])
        for rec in task_recs:
            rec["source"] = "task_analysis"
            recommendations.append(rec)

        # Cross-analysis insights
        by_exp = cross_analysis.get("by_experience", {})

        # Check if casual players struggle more
        casual = by_exp.get("casual", {})
        regular = by_exp.get("regular", {})

        if casual and regular:
            if casual.get("mean_sus", 100) < regular.get("mean_sus", 0) - 10:
                recommendations.append(
                    {
                        "priority": "P1",
                        "source": "cross_analysis",
                        "category": "onboarding",
                        "finding": "Casual players score significantly lower than regular gamers",
                        "recommendation": "Enhance onboarding and tutorial for inexperienced players",
                        "severity": "high",
                    }
                )

        return sorted(recommendations, key=lambda x: x.get("priority", "P3"))

    def _generate_executive_summary(
        self,
        sessions: List[UsabilitySession],
        sus_analysis: Dict[str, Any],
        task_analysis: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate executive summary for stakeholders."""
        sus_summary = sus_analysis.get("summary", {})
        task_summary = task_analysis.get("overall_metrics", {})

        mean_sus = sus_summary.get("mean", 0)
        meets_target = mean_sus >= 75

        return {
            "total_participants": len(sessions),
            "sus_score": {
                "mean": mean_sus,
                "grade": sus_summary.get("overall_grade", "N/A"),
                "meets_target_75": meets_target,
                "target_achievement_pct": sus_summary.get("meets_target_pct", 0),
            },
            "task_performance": {
                "success_rate": task_summary.get("mean_success_rate", 0),
                "unassisted_rate": task_summary.get("mean_unassisted_rate", 0),
                "efficiency": task_summary.get("mean_efficiency", 0),
            },
            "key_findings": self._extract_key_findings(sus_analysis, task_analysis),
            "overall_assessment": (
                "PASS"
                if meets_target and task_summary.get("mean_success_rate", 0) >= 80
                else "NEEDS_IMPROVEMENT"
            ),
            "priority_actions": [
                rec
                for rec in sus_analysis.get("recommendations", [])
                + task_analysis.get("recommendations", [])
                if rec.get("priority") == "P0"
            ][:5],
        }

    def _extract_key_findings(
        self,
        sus_analysis: Dict[str, Any],
        task_analysis: Dict[str, Any],
    ) -> List[str]:
        """Extract key findings for executive summary."""
        findings = []

        mean_sus = sus_analysis.get("summary", {}).get("mean", 0)
        if mean_sus >= 75:
            findings.append(
                f"✅ SUS score ({mean_sus:.1f}) meets target of 75 (Good Usability)"
            )
        else:
            findings.append(f"❌ SUS score ({mean_sus:.1f}) below target of 75")

        success_rate = task_analysis.get("overall_metrics", {}).get(
            "mean_success_rate", 0
        )
        if success_rate >= 80:
            findings.append(f"✅ Task success rate ({success_rate:.1f}%) is acceptable")
        else:
            findings.append(
                f"❌ Task success rate ({success_rate:.1f}%) needs improvement"
            )

        problem_areas = sus_analysis.get("problem_areas", [])
        if problem_areas:
            findings.append(
                f"⚠️ {len(problem_areas)} SUS questions identified as problem areas"
            )

        problem_tasks = task_analysis.get("problem_tasks", [])
        if problem_tasks:
            findings.append(
                f"⚠️ {len(problem_tasks)} tasks have below-threshold performance"
            )

        return findings


def create_sample_sessions(count: int = 10) -> List[UsabilitySession]:
    """Create sample sessions for testing/demonstration."""
    import random

    age_groups = ["8-12", "13-15", "adult"]
    experience_levels = ["none", "casual", "regular", "hardcore"]
    device_types = ["keyboard_mouse", "controller"]

    sessions = []
    framework = UsabilityTestFramework()

    for i in range(count):
        participant = ParticipantProfile(
            age_group=random.choice(age_groups),
            gaming_experience=random.choice(experience_levels),
            device_type=random.choice(device_types),
            prior_exposure=random.random() > 0.7,
        )

        session = framework.create_session(
            participant=participant,
            facilitator_id=f"QA_TESTER_{i % 3 + 1}",
        )

        # Simulate task results
        for task in framework.task_protocol.get_task_sequence():
            outcome = random.choices(
                [
                    TaskOutcome.SUCCESS,
                    TaskOutcome.SUCCESS_WITH_HELP,
                    TaskOutcome.FAILURE,
                ],
                weights=[0.7, 0.2, 0.1],
            )[0]

            assistance = random.choices(
                [AssistanceLevel.NONE, AssistanceLevel.HINT, AssistanceLevel.GUIDANCE],
                weights=[0.6, 0.3, 0.1],
            )[0]

            duration = task.expected_time_seconds * random.uniform(0.5, 2.0)
            errors = random.randint(0, 3) if random.random() > 0.6 else 0

            framework.record_task_result(
                session_id=session.session_id,
                task_id=task.task_id,
                outcome=outcome,
                duration_seconds=duration,
                assistance_level=assistance,
                error_count=errors,
            )

        # Simulate SUS responses (somewhat realistic distribution)
        base_score = random.gauss(70, 15)
        sus_responses = []
        for j in range(10):
            if j % 2 == 0:  # Positive questions
                r = max(1, min(5, int(random.gauss(3.5 + base_score / 50, 0.8))))
            else:  # Negative questions
                r = max(1, min(5, int(random.gauss(2.5 - base_score / 100, 0.8))))
            sus_responses.append(r)

        framework.record_sus_responses(
            session_id=session.session_id,
            responses=sus_responses,
        )

        framework.complete_session(
            session_id=session.session_id,
            post_session_interview=f"Sample interview notes for participant {i+1}",
        )

        sessions.append(session)

    return framework._completed_sessions
