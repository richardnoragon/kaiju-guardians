#!/usr/bin/env python3
"""
Beta Support Ticket System

Provides ticket management, routing, and tracking for beta testing support.
Integrates with Discord, email, and internal tools.

Usage:
    python scripts/support/ticket_system.py --mode [discord|email|dashboard]
"""

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("TicketSystem")


class TicketPriority(Enum):
    """Ticket priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TicketStatus(Enum):
    """Ticket lifecycle status."""

    NEW = "new"
    OPEN = "open"
    PENDING = "pending"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCategory(Enum):
    """Support ticket categories."""

    INSTALLATION = "installation"
    CRASH = "crash"
    PERFORMANCE = "performance"
    ACCESSIBILITY = "accessibility"
    GAMEPLAY = "gameplay"
    ACCOUNT = "account"
    FEEDBACK = "feedback"
    OTHER = "other"


class TicketSource(Enum):
    """Ticket origin channels."""

    DISCORD = "discord"
    EMAIL = "email"
    PORTAL = "portal"
    IN_GAME = "in_game"


class EscalationLevel(Enum):
    """Support escalation tiers."""

    TIER_1 = 1  # Community Moderators
    TIER_2 = 2  # Technical Support
    TIER_3 = 3  # Development Team


@dataclass
class TicketMessage:
    """Individual message within a ticket thread."""

    id: str
    author: str
    author_role: str  # "tester", "support", "developer"
    content: str
    timestamp: str
    attachments: List[str] = field(default_factory=list)
    is_internal: bool = False  # Internal notes not visible to tester

    @classmethod
    def create(
        cls,
        author: str,
        author_role: str,
        content: str,
        attachments: Optional[List[str]] = None,
        is_internal: bool = False,
    ) -> "TicketMessage":
        return cls(
            id=str(uuid4())[:8],
            author=author,
            author_role=author_role,
            content=content,
            timestamp=datetime.now().isoformat(),
            attachments=attachments or [],
            is_internal=is_internal,
        )


@dataclass
class SupportTicket:
    """Complete support ticket with metadata and history."""

    id: str
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    source: TicketSource

    # Tester information
    tester_id: str
    tester_name: str
    tester_email: Optional[str] = None
    tester_platform: Optional[str] = None

    # Assignment
    assigned_to: Optional[str] = None
    escalation_level: EscalationLevel = EscalationLevel.TIER_1

    # Timestamps
    created_at: str = ""
    updated_at: str = ""
    first_response_at: Optional[str] = None
    resolved_at: Optional[str] = None

    # Message thread
    messages: List[TicketMessage] = field(default_factory=list)

    # Metadata
    tags: List[str] = field(default_factory=list)
    related_tickets: List[str] = field(default_factory=list)
    system_info: Dict[str, Any] = field(default_factory=dict)
    satisfaction_score: Optional[int] = None

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at

    def add_message(
        self,
        author: str,
        author_role: str,
        content: str,
        attachments: Optional[List[str]] = None,
        is_internal: bool = False,
    ) -> TicketMessage:
        """Add a new message to the ticket thread."""
        message = TicketMessage.create(
            author=author,
            author_role=author_role,
            content=content,
            attachments=attachments,
            is_internal=is_internal,
        )
        self.messages.append(message)
        self.updated_at = datetime.now().isoformat()

        # Track first response time
        if author_role == "support" and not self.first_response_at:
            self.first_response_at = message.timestamp

        return message

    def escalate(self, level: EscalationLevel, reason: str, escalated_by: str) -> None:
        """Escalate ticket to higher support tier."""
        self.escalation_level = level
        self.status = TicketStatus.ESCALATED
        self.updated_at = datetime.now().isoformat()

        # Add internal note
        self.add_message(
            author=escalated_by,
            author_role="support",
            content=f"[ESCALATED TO {level.name}] {reason}",
            is_internal=True,
        )

    def resolve(self, resolution: str, resolved_by: str) -> None:
        """Mark ticket as resolved."""
        self.status = TicketStatus.RESOLVED
        self.resolved_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()

        self.add_message(
            author=resolved_by,
            author_role="support",
            content=f"[RESOLVED] {resolution}",
        )

    def close(self, reason: Optional[str] = None) -> None:
        """Close the ticket."""
        self.status = TicketStatus.CLOSED
        self.updated_at = datetime.now().isoformat()

    def get_response_time_minutes(self) -> Optional[float]:
        """Calculate time to first response in minutes."""
        if not self.first_response_at:
            return None

        created = datetime.fromisoformat(self.created_at)
        responded = datetime.fromisoformat(self.first_response_at)
        delta = responded - created
        return delta.total_seconds() / 60

    def get_resolution_time_hours(self) -> Optional[float]:
        """Calculate total resolution time in hours."""
        if not self.resolved_at:
            return None

        created = datetime.fromisoformat(self.created_at)
        resolved = datetime.fromisoformat(self.resolved_at)
        delta = resolved - created
        return delta.total_seconds() / 3600

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "source": self.source.value,
            "tester_id": self.tester_id,
            "tester_name": self.tester_name,
            "tester_email": self.tester_email,
            "tester_platform": self.tester_platform,
            "assigned_to": self.assigned_to,
            "escalation_level": self.escalation_level.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "first_response_at": self.first_response_at,
            "resolved_at": self.resolved_at,
            "messages": [asdict(m) for m in self.messages],
            "tags": self.tags,
            "related_tickets": self.related_tickets,
            "system_info": self.system_info,
            "satisfaction_score": self.satisfaction_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SupportTicket":
        """Create ticket from dictionary."""
        messages = [TicketMessage(**m) for m in data.get("messages", [])]

        return cls(
            id=data["id"],
            title=data["title"],
            description=data["description"],
            category=TicketCategory(data["category"]),
            priority=TicketPriority(data["priority"]),
            status=TicketStatus(data["status"]),
            source=TicketSource(data["source"]),
            tester_id=data["tester_id"],
            tester_name=data["tester_name"],
            tester_email=data.get("tester_email"),
            tester_platform=data.get("tester_platform"),
            assigned_to=data.get("assigned_to"),
            escalation_level=EscalationLevel(data.get("escalation_level", 1)),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            first_response_at=data.get("first_response_at"),
            resolved_at=data.get("resolved_at"),
            messages=messages,
            tags=data.get("tags", []),
            related_tickets=data.get("related_tickets", []),
            system_info=data.get("system_info", {}),
            satisfaction_score=data.get("satisfaction_score"),
        )


class TicketRouter:
    """Routes tickets to appropriate support agents based on rules."""

    def __init__(self):
        self.routing_rules: List[Dict[str, Any]] = []
        self.agent_queues: Dict[str, List[str]] = {}
        self._setup_default_rules()

    def _setup_default_rules(self) -> None:
        """Configure default routing rules."""
        self.routing_rules = [
            {
                "condition": lambda t: t.priority == TicketPriority.CRITICAL,
                "action": "escalate_immediately",
                "target_level": EscalationLevel.TIER_2,
            },
            {
                "condition": lambda t: t.category == TicketCategory.ACCESSIBILITY,
                "action": "assign_specialist",
                "specialist_type": "accessibility",
            },
            {
                "condition": lambda t: t.category
                in [TicketCategory.CRASH, TicketCategory.PERFORMANCE],
                "action": "assign_specialist",
                "specialist_type": "technical",
            },
            {
                "condition": lambda t: True,  # Default
                "action": "round_robin",
                "queue": "general",
            },
        ]

    def route_ticket(self, ticket: SupportTicket) -> Dict[str, Any]:
        """Determine routing for a ticket."""
        for rule in self.routing_rules:
            if rule["condition"](ticket):
                return {
                    "action": rule["action"],
                    "details": {
                        k: v
                        for k, v in rule.items()
                        if k not in ["condition", "action"]
                    },
                }

        return {"action": "unassigned", "details": {}}

    def get_next_agent(self, queue: str = "general") -> Optional[str]:
        """Get next available agent from queue (round-robin)."""
        if queue not in self.agent_queues or not self.agent_queues[queue]:
            return None

        # Rotate queue
        agent = self.agent_queues[queue].pop(0)
        self.agent_queues[queue].append(agent)
        return agent

    def register_agent(self, agent_id: str, queues: List[str]) -> None:
        """Register an agent for specific queues."""
        for queue in queues:
            if queue not in self.agent_queues:
                self.agent_queues[queue] = []
            if agent_id not in self.agent_queues[queue]:
                self.agent_queues[queue].append(agent_id)


class TicketSystem:
    """
    Main ticket management system for beta support.

    Provides:
    - Ticket creation and lifecycle management
    - Automatic routing and assignment
    - Escalation workflows
    - Metrics and reporting
    - Persistence
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or Path("data/support/tickets")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.tickets: Dict[str, SupportTicket] = {}
        self.router = TicketRouter()
        self.callbacks: Dict[str, List[Callable]] = {
            "on_create": [],
            "on_update": [],
            "on_escalate": [],
            "on_resolve": [],
            "on_close": [],
        }

        self._load_tickets()

    def _load_tickets(self) -> None:
        """Load tickets from disk."""
        tickets_file = self.data_dir / "tickets.json"
        if tickets_file.exists():
            try:
                with open(tickets_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for ticket_data in data.get("tickets", []):
                        ticket = SupportTicket.from_dict(ticket_data)
                        self.tickets[ticket.id] = ticket
                logger.info(f"Loaded {len(self.tickets)} tickets from disk")
            except Exception as e:
                logger.error(f"Error loading tickets: {e}")

    def _save_tickets(self) -> None:
        """Persist tickets to disk."""
        tickets_file = self.data_dir / "tickets.json"
        try:
            data = {
                "version": "1.0",
                "updated_at": datetime.now().isoformat(),
                "tickets": [t.to_dict() for t in self.tickets.values()],
            }
            with open(tickets_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving tickets: {e}")

    def create_ticket(
        self,
        title: str,
        description: str,
        category: TicketCategory,
        priority: TicketPriority,
        source: TicketSource,
        tester_id: str,
        tester_name: str,
        tester_email: Optional[str] = None,
        tester_platform: Optional[str] = None,
        system_info: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> SupportTicket:
        """Create a new support ticket."""
        ticket_id = (
            f"TKT-{datetime.now().strftime('%Y%m%d')}-{str(uuid4())[:6].upper()}"
        )

        ticket = SupportTicket(
            id=ticket_id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=TicketStatus.NEW,
            source=source,
            tester_id=tester_id,
            tester_name=tester_name,
            tester_email=tester_email,
            tester_platform=tester_platform,
            system_info=system_info or {},
            tags=tags or [],
        )

        # Route the ticket
        routing = self.router.route_ticket(ticket)
        if routing["action"] == "escalate_immediately":
            ticket.escalation_level = routing["details"]["target_level"]
            ticket.status = TicketStatus.ESCALATED
        elif routing["action"] in ["assign_specialist", "round_robin"]:
            queue = routing["details"].get("specialist_type", "general")
            agent = self.router.get_next_agent(queue)
            if agent:
                ticket.assigned_to = agent
                ticket.status = TicketStatus.OPEN

        self.tickets[ticket.id] = ticket
        self._save_tickets()

        # Fire callbacks
        self._fire_callbacks("on_create", ticket)

        logger.info(f"Created ticket {ticket.id}: {title}")
        return ticket

    def get_ticket(self, ticket_id: str) -> Optional[SupportTicket]:
        """Retrieve a ticket by ID."""
        return self.tickets.get(ticket_id)

    def update_ticket(self, ticket_id: str, **updates) -> Optional[SupportTicket]:
        """Update ticket fields."""
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        for key, value in updates.items():
            if hasattr(ticket, key):
                setattr(ticket, key, value)

        ticket.updated_at = datetime.now().isoformat()
        self._save_tickets()
        self._fire_callbacks("on_update", ticket)

        return ticket

    def add_response(
        self,
        ticket_id: str,
        author: str,
        author_role: str,
        content: str,
        attachments: Optional[List[str]] = None,
        is_internal: bool = False,
    ) -> Optional[TicketMessage]:
        """Add a response to a ticket."""
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        message = ticket.add_message(
            author=author,
            author_role=author_role,
            content=content,
            attachments=attachments,
            is_internal=is_internal,
        )

        # Update status if this is first support response
        if author_role == "support" and ticket.status == TicketStatus.NEW:
            ticket.status = TicketStatus.OPEN

        self._save_tickets()
        self._fire_callbacks("on_update", ticket)

        return message

    def escalate_ticket(
        self, ticket_id: str, level: EscalationLevel, reason: str, escalated_by: str
    ) -> Optional[SupportTicket]:
        """Escalate a ticket to higher support tier."""
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        ticket.escalate(level, reason, escalated_by)
        self._save_tickets()
        self._fire_callbacks("on_escalate", ticket)

        logger.info(f"Escalated ticket {ticket_id} to {level.name}")
        return ticket

    def resolve_ticket(
        self, ticket_id: str, resolution: str, resolved_by: str
    ) -> Optional[SupportTicket]:
        """Resolve a ticket."""
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        ticket.resolve(resolution, resolved_by)
        self._save_tickets()
        self._fire_callbacks("on_resolve", ticket)

        logger.info(f"Resolved ticket {ticket_id}")
        return ticket

    def close_ticket(
        self, ticket_id: str, reason: Optional[str] = None
    ) -> Optional[SupportTicket]:
        """Close a ticket."""
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        ticket.close(reason)
        self._save_tickets()
        self._fire_callbacks("on_close", ticket)

        return ticket

    def search_tickets(
        self,
        status: Optional[TicketStatus] = None,
        category: Optional[TicketCategory] = None,
        priority: Optional[TicketPriority] = None,
        assigned_to: Optional[str] = None,
        tester_id: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
    ) -> List[SupportTicket]:
        """Search tickets by various criteria."""
        results = []

        for ticket in self.tickets.values():
            if status and ticket.status != status:
                continue
            if category and ticket.category != category:
                continue
            if priority and ticket.priority != priority:
                continue
            if assigned_to and ticket.assigned_to != assigned_to:
                continue
            if tester_id and ticket.tester_id != tester_id:
                continue
            if created_after:
                ticket_date = datetime.fromisoformat(ticket.created_at)
                if ticket_date < created_after:
                    continue
            if created_before:
                ticket_date = datetime.fromisoformat(ticket.created_at)
                if ticket_date > created_before:
                    continue

            results.append(ticket)

        return results

    def get_metrics(self) -> Dict[str, Any]:
        """Calculate support metrics."""
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)

        # Basic counts
        total = len(self.tickets)
        by_status = {}
        by_category = {}
        by_priority = {}

        response_times = []
        resolution_times = []

        today_created = 0
        today_resolved = 0
        week_created = 0
        week_resolved = 0

        for ticket in self.tickets.values():
            # Status counts
            status_key = ticket.status.value
            by_status[status_key] = by_status.get(status_key, 0) + 1

            # Category counts
            cat_key = ticket.category.value
            by_category[cat_key] = by_category.get(cat_key, 0) + 1

            # Priority counts
            pri_key = ticket.priority.value
            by_priority[pri_key] = by_priority.get(pri_key, 0) + 1

            # Response times
            rt = ticket.get_response_time_minutes()
            if rt is not None:
                response_times.append(rt)

            # Resolution times
            rst = ticket.get_resolution_time_hours()
            if rst is not None:
                resolution_times.append(rst)

            # Date-based metrics
            created_dt = datetime.fromisoformat(ticket.created_at)
            if created_dt >= today_start:
                today_created += 1
            if created_dt >= week_start:
                week_created += 1

            if ticket.resolved_at:
                resolved_dt = datetime.fromisoformat(ticket.resolved_at)
                if resolved_dt >= today_start:
                    today_resolved += 1
                if resolved_dt >= week_start:
                    week_resolved += 1

        # Calculate averages
        avg_response = (
            sum(response_times) / len(response_times) if response_times else None
        )
        avg_resolution = (
            sum(resolution_times) / len(resolution_times) if resolution_times else None
        )

        return {
            "summary": {
                "total_tickets": total,
                "open_tickets": by_status.get("open", 0) + by_status.get("new", 0),
                "pending_tickets": by_status.get("pending", 0)
                + by_status.get("escalated", 0),
                "resolved_today": today_resolved,
                "created_today": today_created,
                "resolved_week": week_resolved,
                "created_week": week_created,
            },
            "by_status": by_status,
            "by_category": by_category,
            "by_priority": by_priority,
            "performance": {
                "avg_response_time_minutes": (
                    round(avg_response, 1) if avg_response else None
                ),
                "avg_resolution_time_hours": (
                    round(avg_resolution, 1) if avg_resolution else None
                ),
                "total_responses_measured": len(response_times),
                "total_resolutions_measured": len(resolution_times),
            },
            "generated_at": now.isoformat(),
        }

    def on(self, event: str, callback: Callable) -> None:
        """Register an event callback."""
        if event in self.callbacks:
            self.callbacks[event].append(callback)

    def _fire_callbacks(self, event: str, ticket: SupportTicket) -> None:
        """Fire all callbacks for an event."""
        for callback in self.callbacks.get(event, []):
            try:
                callback(ticket)
            except Exception as e:
                logger.error(f"Callback error for {event}: {e}")


def create_ticket_system(data_dir: Optional[str] = None) -> TicketSystem:
    """Factory function to create configured ticket system."""
    path = Path(data_dir) if data_dir else None
    system = TicketSystem(path)

    # Register default agents
    system.router.register_agent("mod_1", ["general", "installation"])
    system.router.register_agent("mod_2", ["general", "installation"])
    system.router.register_agent("tech_1", ["technical", "crash", "performance"])
    system.router.register_agent("a11y_1", ["accessibility"])

    return system


def main():
    """Demo the ticket system."""
    import argparse

    parser = argparse.ArgumentParser(description="Beta Support Ticket System")
    parser.add_argument(
        "--mode", choices=["demo", "metrics", "dashboard"], default="demo"
    )
    args = parser.parse_args()

    system = create_ticket_system()

    if args.mode == "demo":
        # Create sample ticket
        ticket = system.create_ticket(
            title="Game crashes when entering Crystal Caverns",
            description="The game crashes to desktop every time I try to enter the Crystal Caverns zone.",
            category=TicketCategory.CRASH,
            priority=TicketPriority.HIGH,
            source=TicketSource.DISCORD,
            tester_id="discord_123456",
            tester_name="TestUser123",
            tester_platform="Windows 11",
            system_info={"gpu": "RTX 3080", "ram": "32GB"},
            tags=["crash", "zone-transition"],
        )

        print(f"Created ticket: {ticket.id}")
        print(f"Status: {ticket.status.value}")
        print(f"Assigned to: {ticket.assigned_to}")

    elif args.mode == "metrics":
        metrics = system.get_metrics()
        print(json.dumps(metrics, indent=2))

    elif args.mode == "dashboard":
        metrics = system.get_metrics()
        print("\n" + "=" * 50)
        print("       BETA SUPPORT DASHBOARD")
        print("=" * 50)
        print(f"  Open Tickets:     {metrics['summary']['open_tickets']}")
        print(f"  Pending:          {metrics['summary']['pending_tickets']}")
        print(f"  Created Today:    {metrics['summary']['created_today']}")
        print(f"  Resolved Today:   {metrics['summary']['resolved_today']}")
        print("-" * 50)
        perf = metrics["performance"]
        if perf["avg_response_time_minutes"]:
            print(f"  Avg Response:     {perf['avg_response_time_minutes']} min")
        if perf["avg_resolution_time_hours"]:
            print(f"  Avg Resolution:   {perf['avg_resolution_time_hours']} hours")
        print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
