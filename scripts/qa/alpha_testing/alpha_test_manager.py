#!/usr/bin/env python3
"""Alpha Test Manager.

Manages closed alpha testing sessions with 20 selected testers,
tracking focus areas, session scheduling, and participant progress.

Features:
- 2-week intensive testing coordination
- Focus area tracking (FTUE, menus, tutorial, accessibility, co-op)
- Session scheduling and management
- Participant progress tracking
- Structured interview scheduling
- Discord feedback channel integration
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from uuid import UUID, uuid4

logger = logging.getLogger(__name__)


class AlphaTestPhase(Enum):
    """Phases of the closed alpha test."""

    PREPARATION = ("prep", "Preparation", "Setting up test environment and invitations")
    WEEK_1_FTUE = (
        "w1_ftue",
        "Week 1 - FTUE Focus",
        "First-time user experience testing",
    )
    WEEK_1_MENUS = ("w1_menus", "Week 1 - Menu Testing", "Menu navigation and settings")
    WEEK_2_TUTORIAL = (
        "w2_tutorial",
        "Week 2 - Tutorial",
        "Tutorial effectiveness testing",
    )
    WEEK_2_ACCESSIBILITY = (
        "w2_access",
        "Week 2 - Accessibility",
        "Accessibility feature testing",
    )
    WEEK_2_COOP = ("w2_coop", "Week 2 - Co-op", "Co-op session setup and stability")
    WRAP_UP = ("wrap", "Wrap-up", "Final interviews and summary collection")
    COMPLETED = ("done", "Completed", "Alpha testing finished")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def name(self) -> str:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


class FocusArea(Enum):
    """Focus areas for alpha testing."""

    FTUE = (
        "ftue",
        "First-Time User Experience",
        [
            "Initial game launch experience",
            "Character selection flow",
            "First mission clarity",
            "Early game onboarding",
            "Initial difficulty calibration",
        ],
    )
    MENU_NAVIGATION = (
        "menus",
        "Menu Navigation",
        [
            "Main menu clarity",
            "Settings organization",
            "Navigation intuitiveness",
            "Button responsiveness",
            "Breadcrumb navigation",
        ],
    )
    TUTORIAL = (
        "tutorial",
        "Tutorial Effectiveness",
        [
            "Tutorial pacing",
            "Instruction clarity",
            "Interactive prompts",
            "Skip/replay options",
            "Learning curve assessment",
        ],
    )
    ACCESSIBILITY = (
        "accessibility",
        "Accessibility Features",
        [
            "Colorblind mode usage",
            "Text scaling effectiveness",
            "Controller remapping",
            "Motion reduction settings",
            "High contrast mode",
        ],
    )
    COOP = (
        "coop",
        "Co-op Experience",
        [
            "Session setup ease",
            "Matchmaking flow",
            "Connection stability",
            "Shared objectives clarity",
            "Communication tools",
        ],
    )

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def name(self) -> str:
        return self.value[1]

    @property
    def test_points(self) -> List[str]:
        return self.value[2]


class TestSessionStatus(Enum):
    """Status of an alpha test session."""

    SCHEDULED = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    MISSED = auto()
    RESCHEDULED = auto()
    CANCELLED = auto()


@dataclass
class AlphaParticipant:
    """Alpha test participant tracking."""

    participant_id: UUID = field(default_factory=uuid4)
    tester_id: UUID = field(default_factory=uuid4)  # Reference to BetaTester

    # Contact info
    email: str = ""
    username: str = ""
    discord_handle: str = ""

    # Scheduling
    timezone: str = "UTC"
    preferred_times: List[str] = field(
        default_factory=list
    )  # e.g., ["weekday_evening", "weekend_morning"]

    # Progress
    sessions_scheduled: int = 0
    sessions_completed: int = 0
    sessions_missed: int = 0

    # Focus area completion
    focus_areas_completed: Set[str] = field(default_factory=set)

    # Feedback
    feedback_submitted: int = 0
    bugs_reported: int = 0
    interview_completed: bool = False

    # Engagement
    first_login: Optional[datetime] = None
    last_active: Optional[datetime] = None
    total_playtime_minutes: int = 0

    # Notes
    notes: str = ""

    @property
    def completion_rate(self) -> float:
        """Calculate session completion rate."""
        total = self.sessions_scheduled
        return (self.sessions_completed / total * 100) if total > 0 else 0.0

    @property
    def is_active(self) -> bool:
        """Check if participant is actively engaged."""
        if not self.last_active:
            return False
        return (datetime.now(timezone.utc) - self.last_active).days < 3

    @property
    def engagement_score(self) -> float:
        """Calculate engagement score (0-100)."""
        score = 0.0

        # Session completion (40 points max)
        score += self.completion_rate * 0.4

        # Feedback submission (30 points max)
        feedback_score = min(30, self.feedback_submitted * 5)
        score += feedback_score

        # Bug reports (20 points max)
        bug_score = min(20, self.bugs_reported * 4)
        score += bug_score

        # Interview completion (10 points)
        if self.interview_completed:
            score += 10

        return min(100, score)

    def record_session_complete(self, focus_area: FocusArea) -> None:
        """Record completion of a test session."""
        self.sessions_completed += 1
        self.focus_areas_completed.add(focus_area.code)
        self.last_active = datetime.now(timezone.utc)

    def record_login(self) -> None:
        """Record participant login."""
        now = datetime.now(timezone.utc)
        if not self.first_login:
            self.first_login = now
        self.last_active = now

    def to_dict(self) -> Dict[str, Any]:
        return {
            "participant_id": str(self.participant_id),
            "tester_id": str(self.tester_id),
            "email": self.email,
            "username": self.username,
            "discord_handle": self.discord_handle,
            "timezone": self.timezone,
            "preferred_times": self.preferred_times,
            "sessions_scheduled": self.sessions_scheduled,
            "sessions_completed": self.sessions_completed,
            "sessions_missed": self.sessions_missed,
            "focus_areas_completed": list(self.focus_areas_completed),
            "feedback_submitted": self.feedback_submitted,
            "bugs_reported": self.bugs_reported,
            "interview_completed": self.interview_completed,
            "first_login": self.first_login.isoformat() if self.first_login else None,
            "last_active": self.last_active.isoformat() if self.last_active else None,
            "total_playtime_minutes": self.total_playtime_minutes,
            "notes": self.notes,
            "completion_rate": self.completion_rate,
            "engagement_score": self.engagement_score,
            "is_active": self.is_active,
        }


@dataclass
class AlphaTestSession:
    """Individual alpha test session."""

    session_id: UUID = field(default_factory=uuid4)

    # Participant
    participant_id: UUID = field(default_factory=uuid4)

    # Session details
    focus_area: FocusArea = FocusArea.FTUE
    phase: AlphaTestPhase = AlphaTestPhase.WEEK_1_FTUE

    # Scheduling
    scheduled_start: Optional[datetime] = None
    scheduled_duration_minutes: int = 60
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None

    # Status
    status: TestSessionStatus = TestSessionStatus.SCHEDULED

    # Session content
    tasks_assigned: List[str] = field(default_factory=list)
    tasks_completed: List[str] = field(default_factory=list)

    # Facilitator
    facilitator_id: str = ""
    facilitator_notes: str = ""

    # Think-aloud observations
    think_aloud_notes: str = ""

    # Technical issues
    technical_issues: List[str] = field(default_factory=list)

    # Session type
    is_interview: bool = False
    interview_questions: List[str] = field(default_factory=list)
    interview_responses: Dict[str, str] = field(default_factory=dict)

    def start(self) -> None:
        """Start the test session."""
        self.actual_start = datetime.now(timezone.utc)
        self.status = TestSessionStatus.IN_PROGRESS

    def complete(self, notes: str = "") -> None:
        """Complete the test session."""
        self.actual_end = datetime.now(timezone.utc)
        self.status = TestSessionStatus.COMPLETED
        if notes:
            self.facilitator_notes = notes

    def mark_missed(self, reason: str = "") -> None:
        """Mark session as missed."""
        self.status = TestSessionStatus.MISSED
        if reason:
            self.facilitator_notes = f"Missed: {reason}"

    def reschedule(self, new_time: datetime) -> None:
        """Reschedule the session."""
        self.scheduled_start = new_time
        self.status = TestSessionStatus.RESCHEDULED

    @property
    def actual_duration_minutes(self) -> Optional[int]:
        """Calculate actual session duration."""
        if not self.actual_start or not self.actual_end:
            return None
        return int((self.actual_end - self.actual_start).total_seconds() / 60)

    @property
    def task_completion_rate(self) -> float:
        """Calculate task completion rate."""
        if not self.tasks_assigned:
            return 100.0
        return (len(self.tasks_completed) / len(self.tasks_assigned)) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": str(self.session_id),
            "participant_id": str(self.participant_id),
            "focus_area": self.focus_area.code,
            "focus_area_name": self.focus_area.name,
            "phase": self.phase.code,
            "scheduled_start": (
                self.scheduled_start.isoformat() if self.scheduled_start else None
            ),
            "scheduled_duration_minutes": self.scheduled_duration_minutes,
            "actual_start": (
                self.actual_start.isoformat() if self.actual_start else None
            ),
            "actual_end": self.actual_end.isoformat() if self.actual_end else None,
            "actual_duration_minutes": self.actual_duration_minutes,
            "status": self.status.name,
            "tasks_assigned": self.tasks_assigned,
            "tasks_completed": self.tasks_completed,
            "task_completion_rate": self.task_completion_rate,
            "facilitator_id": self.facilitator_id,
            "facilitator_notes": self.facilitator_notes,
            "think_aloud_notes": self.think_aloud_notes,
            "technical_issues": self.technical_issues,
            "is_interview": self.is_interview,
            "interview_questions": self.interview_questions,
            "interview_responses": self.interview_responses,
        }


class AlphaTestManager:
    """Manager for closed alpha testing program."""

    TARGET_PARTICIPANTS: int = 20
    TEST_DURATION_WEEKS: int = 2

    # Standard interview questions
    STANDARD_INTERVIEW_QUESTIONS = [
        "What was your overall impression of the game?",
        "What did you find most enjoyable?",
        "What frustrated you the most?",
        "Were the controls intuitive? What would you change?",
        "How would you rate the tutorial (1-10)? Why?",
        "Did you encounter any accessibility barriers?",
        "Would you recommend this game to friends? Why or why not?",
        "What single improvement would most enhance your experience?",
        "How does this compare to similar games you've played?",
        "Any additional comments or suggestions?",
    ]

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        on_session_complete: Optional[Callable[[AlphaTestSession], None]] = None,
    ):
        self.data_dir = data_dir or Path("reports/ux/alpha_testing")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._participants: Dict[UUID, AlphaParticipant] = {}
        self._sessions: Dict[UUID, AlphaTestSession] = {}
        self._current_phase: AlphaTestPhase = AlphaTestPhase.PREPARATION

        self._on_session_complete = on_session_complete

        # Timeline
        self._start_date: Optional[datetime] = None
        self._end_date: Optional[datetime] = None

        self._load_data()

    def _load_data(self) -> None:
        """Load alpha test data from storage."""
        data_file = self.data_dir / "alpha_test_data.json"
        if data_file.exists():
            try:
                data = json.loads(data_file.read_text(encoding="utf-8"))
                # Load participants
                for p_data in data.get("participants", []):
                    participant = AlphaParticipant(
                        participant_id=UUID(p_data.get("participant_id", str(uuid4()))),
                        tester_id=UUID(p_data.get("tester_id", str(uuid4()))),
                        email=p_data.get("email", ""),
                        username=p_data.get("username", ""),
                        discord_handle=p_data.get("discord_handle", ""),
                        sessions_scheduled=p_data.get("sessions_scheduled", 0),
                        sessions_completed=p_data.get("sessions_completed", 0),
                        sessions_missed=p_data.get("sessions_missed", 0),
                        feedback_submitted=p_data.get("feedback_submitted", 0),
                        bugs_reported=p_data.get("bugs_reported", 0),
                        interview_completed=p_data.get("interview_completed", False),
                        total_playtime_minutes=p_data.get("total_playtime_minutes", 0),
                    )
                    participant.focus_areas_completed = set(
                        p_data.get("focus_areas_completed", [])
                    )
                    self._participants[participant.participant_id] = participant

                logger.info(f"Loaded {len(self._participants)} alpha participants")
            except Exception as e:
                logger.error(f"Error loading alpha test data: {e}")

    def _save_data(self) -> None:
        """Save alpha test data to storage."""
        data_file = self.data_dir / "alpha_test_data.json"
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "current_phase": self._current_phase.code,
            "start_date": self._start_date.isoformat() if self._start_date else None,
            "end_date": self._end_date.isoformat() if self._end_date else None,
            "participants": [p.to_dict() for p in self._participants.values()],
            "sessions": [s.to_dict() for s in self._sessions.values()],
        }
        data_file.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

    def add_participant(
        self,
        tester_id: UUID,
        email: str,
        username: str,
        discord_handle: str = "",
        timezone: str = "UTC",
        preferred_times: Optional[List[str]] = None,
    ) -> AlphaParticipant:
        """Add a participant to the alpha test."""
        if len(self._participants) >= self.TARGET_PARTICIPANTS:
            logger.warning("Alpha test is at capacity")

        participant = AlphaParticipant(
            tester_id=tester_id,
            email=email,
            username=username,
            discord_handle=discord_handle,
            timezone=timezone,
            preferred_times=preferred_times or ["weekday_evening"],
        )

        self._participants[participant.participant_id] = participant
        self._save_data()

        logger.info(f"Added alpha participant: {participant.participant_id}")
        return participant

    def get_participant(self, participant_id: UUID) -> Optional[AlphaParticipant]:
        """Get participant by ID."""
        return self._participants.get(participant_id)

    def get_all_participants(self) -> List[AlphaParticipant]:
        """Get all participants."""
        return list(self._participants.values())

    def schedule_session(
        self,
        participant_id: UUID,
        focus_area: FocusArea,
        scheduled_start: datetime,
        duration_minutes: int = 60,
        facilitator_id: str = "",
        tasks: Optional[List[str]] = None,
    ) -> Optional[AlphaTestSession]:
        """Schedule a test session for a participant."""
        participant = self._participants.get(participant_id)
        if not participant:
            logger.error(f"Participant {participant_id} not found")
            return None

        session = AlphaTestSession(
            participant_id=participant_id,
            focus_area=focus_area,
            phase=self._current_phase,
            scheduled_start=scheduled_start,
            scheduled_duration_minutes=duration_minutes,
            facilitator_id=facilitator_id,
            tasks_assigned=tasks or focus_area.test_points.copy(),
        )

        self._sessions[session.session_id] = session
        participant.sessions_scheduled += 1

        self._save_data()
        logger.info(
            f"Scheduled session {session.session_id} for {participant.username}"
        )
        return session

    def schedule_interview(
        self,
        participant_id: UUID,
        scheduled_start: datetime,
        facilitator_id: str = "",
        custom_questions: Optional[List[str]] = None,
    ) -> Optional[AlphaTestSession]:
        """Schedule a wrap-up interview session."""
        participant = self._participants.get(participant_id)
        if not participant:
            return None

        session = AlphaTestSession(
            participant_id=participant_id,
            focus_area=FocusArea.FTUE,  # Generic
            phase=AlphaTestPhase.WRAP_UP,
            scheduled_start=scheduled_start,
            scheduled_duration_minutes=30,
            facilitator_id=facilitator_id,
            is_interview=True,
            interview_questions=custom_questions
            or self.STANDARD_INTERVIEW_QUESTIONS.copy(),
        )

        self._sessions[session.session_id] = session
        participant.sessions_scheduled += 1

        self._save_data()
        return session

    def complete_session(
        self,
        session_id: UUID,
        tasks_completed: Optional[List[str]] = None,
        facilitator_notes: str = "",
        think_aloud_notes: str = "",
        technical_issues: Optional[List[str]] = None,
    ) -> Optional[AlphaTestSession]:
        """Complete a test session."""
        session = self._sessions.get(session_id)
        if not session:
            return None

        session.complete(facilitator_notes)

        if tasks_completed:
            session.tasks_completed = tasks_completed
        if think_aloud_notes:
            session.think_aloud_notes = think_aloud_notes
        if technical_issues:
            session.technical_issues = technical_issues

        # Update participant
        participant = self._participants.get(session.participant_id)
        if participant:
            participant.record_session_complete(session.focus_area)

            if session.is_interview:
                participant.interview_completed = True

        self._save_data()

        if self._on_session_complete:
            self._on_session_complete(session)

        return session

    def record_interview_response(
        self,
        session_id: UUID,
        question: str,
        response: str,
    ) -> bool:
        """Record an interview response."""
        session = self._sessions.get(session_id)
        if not session or not session.is_interview:
            return False

        session.interview_responses[question] = response
        self._save_data()
        return True

    def start_alpha_test(self, start_date: Optional[datetime] = None) -> None:
        """Start the alpha test program."""
        self._start_date = start_date or datetime.now(timezone.utc)
        self._end_date = self._start_date + timedelta(weeks=self.TEST_DURATION_WEEKS)
        self._current_phase = AlphaTestPhase.WEEK_1_FTUE
        self._save_data()
        logger.info(f"Alpha test started: {self._start_date} - {self._end_date}")

    def advance_phase(self) -> AlphaTestPhase:
        """Advance to the next phase."""
        phases = list(AlphaTestPhase)
        current_idx = phases.index(self._current_phase)

        if current_idx < len(phases) - 1:
            self._current_phase = phases[current_idx + 1]
            self._save_data()
            logger.info(f"Advanced to phase: {self._current_phase.name}")

        return self._current_phase

    def get_progress_summary(self) -> Dict[str, Any]:
        """Get alpha test progress summary."""
        participants = self.get_all_participants()
        sessions = list(self._sessions.values())

        # Session statistics
        total_sessions = len(sessions)
        completed_sessions = len(
            [s for s in sessions if s.status == TestSessionStatus.COMPLETED]
        )
        missed_sessions = len(
            [s for s in sessions if s.status == TestSessionStatus.MISSED]
        )

        # Participant engagement
        active_participants = len([p for p in participants if p.is_active])
        avg_engagement = (
            sum(p.engagement_score for p in participants) / len(participants)
            if participants
            else 0
        )

        # Focus area coverage
        focus_coverage = {}
        for area in FocusArea:
            participants_completed = len(
                [p for p in participants if area.code in p.focus_areas_completed]
            )
            focus_coverage[area.name] = {
                "completed": participants_completed,
                "total": len(participants),
                "percentage": (
                    (participants_completed / len(participants) * 100)
                    if participants
                    else 0
                ),
            }

        # Interviews
        interviews_completed = len([p for p in participants if p.interview_completed])

        return {
            "current_phase": self._current_phase.name,
            "phase_description": self._current_phase.description,
            "start_date": self._start_date.isoformat() if self._start_date else None,
            "end_date": self._end_date.isoformat() if self._end_date else None,
            "participants": {
                "total": len(participants),
                "target": self.TARGET_PARTICIPANTS,
                "active": active_participants,
                "avg_engagement_score": avg_engagement,
            },
            "sessions": {
                "total": total_sessions,
                "completed": completed_sessions,
                "missed": missed_sessions,
                "completion_rate": (
                    (completed_sessions / total_sessions * 100)
                    if total_sessions > 0
                    else 0
                ),
            },
            "focus_area_coverage": focus_coverage,
            "interviews": {
                "completed": interviews_completed,
                "total": len(participants),
                "percentage": (
                    (interviews_completed / len(participants) * 100)
                    if participants
                    else 0
                ),
            },
        }

    def get_sessions_for_participant(
        self, participant_id: UUID
    ) -> List[AlphaTestSession]:
        """Get all sessions for a participant."""
        return [
            s for s in self._sessions.values() if s.participant_id == participant_id
        ]

    def get_sessions_by_focus_area(
        self, focus_area: FocusArea
    ) -> List[AlphaTestSession]:
        """Get all sessions for a focus area."""
        return [s for s in self._sessions.values() if s.focus_area == focus_area]

    def generate_schedule(
        self,
        start_date: Optional[datetime] = None,
        sessions_per_participant: int = 5,
    ) -> List[AlphaTestSession]:
        """Generate a test schedule for all participants."""
        start = start_date or datetime.now(timezone.utc)
        generated_sessions = []

        # Focus areas to cover
        focus_areas = [
            (FocusArea.FTUE, AlphaTestPhase.WEEK_1_FTUE),
            (FocusArea.MENU_NAVIGATION, AlphaTestPhase.WEEK_1_MENUS),
            (FocusArea.TUTORIAL, AlphaTestPhase.WEEK_2_TUTORIAL),
            (FocusArea.ACCESSIBILITY, AlphaTestPhase.WEEK_2_ACCESSIBILITY),
            (FocusArea.COOP, AlphaTestPhase.WEEK_2_COOP),
        ]

        for i, participant in enumerate(self._participants.values()):
            # Stagger sessions across participants
            participant_start = start + timedelta(hours=i * 2)

            for j, (focus_area, phase) in enumerate(
                focus_areas[:sessions_per_participant]
            ):
                session_time = participant_start + timedelta(days=j * 2)

                session = self.schedule_session(
                    participant_id=participant.participant_id,
                    focus_area=focus_area,
                    scheduled_start=session_time,
                    duration_minutes=60,
                )

                if session:
                    session.phase = phase
                    generated_sessions.append(session)

            # Schedule interview at the end
            interview_time = participant_start + timedelta(days=12)
            interview = self.schedule_interview(
                participant_id=participant.participant_id,
                scheduled_start=interview_time,
            )
            if interview:
                generated_sessions.append(interview)

        self._save_data()
        return generated_sessions

    def export_calendar(self, output_path: Optional[Path] = None) -> str:
        """Export test schedule as iCal format."""
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Kaiju Guardians//Alpha Testing//EN",
        ]

        for session in self._sessions.values():
            if not session.scheduled_start:
                continue

            participant = self._participants.get(session.participant_id)
            participant_name = participant.username if participant else "Unknown"

            start_str = session.scheduled_start.strftime("%Y%m%dT%H%M%SZ")
            end_time = session.scheduled_start + timedelta(
                minutes=session.scheduled_duration_minutes
            )
            end_str = end_time.strftime("%Y%m%dT%H%M%SZ")

            summary = f"Alpha Test: {participant_name} - {session.focus_area.name}"
            if session.is_interview:
                summary = f"Alpha Interview: {participant_name}"

            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:{session.session_id}@kaijuguardians.com",
                    f"DTSTART:{start_str}",
                    f"DTEND:{end_str}",
                    f"SUMMARY:{summary}",
                    f"DESCRIPTION:Focus Area: {session.focus_area.name}\\nPhase: {session.phase.name}",
                    "END:VEVENT",
                ]
            )

        lines.append("END:VCALENDAR")
        ical = "\n".join(lines)

        if output_path:
            output_path.write_text(ical, encoding="utf-8")

        return ical


# Factory functions
def create_alpha_test_from_beta_panel(
    manager: AlphaTestManager,
    selected_testers: List[
        Tuple[UUID, str, str, str]
    ],  # (tester_id, email, username, discord)
) -> List[AlphaParticipant]:
    """Create alpha participants from selected beta testers."""
    participants = []

    for tester_id, email, username, discord in selected_testers[:20]:
        participant = manager.add_participant(
            tester_id=tester_id,
            email=email,
            username=username,
            discord_handle=discord,
        )
        participants.append(participant)

    return participants
