#!/usr/bin/env python3
"""Recruitment Campaign Manager.

Manages beta tester recruitment campaigns across multiple channels
with target tracking, analytics, and performance metrics.

Features:
- Multi-channel campaign management
- Recruitment target tracking
- Conversion funnel analytics
- A/B testing support
- Automated channel performance reporting
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from .beta_tester_registry import (
    AccessibilityNeed,
    AgeGroup,
    BetaTesterRegistry,
    GeographicRegion,
    RecruitmentChannel,
)

logger = logging.getLogger(__name__)


class CampaignStatus(Enum):
    """Status of a recruitment campaign."""

    DRAFT = auto()
    SCHEDULED = auto()
    ACTIVE = auto()
    PAUSED = auto()
    COMPLETED = auto()
    CANCELLED = auto()


class CampaignObjective(Enum):
    """Objectives for recruitment campaigns."""

    VOLUME = ("volume", "Maximize total signups")
    DEMOGRAPHIC_BALANCE = ("balance", "Balance demographic distribution")
    ACCESSIBILITY_FOCUS = ("accessibility", "Focus on accessibility testers")
    GEOGRAPHIC_EXPANSION = ("geographic", "Expand geographic coverage")
    ENGAGEMENT = ("engagement", "Maximize engaged testers")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


@dataclass
class RecruitmentTarget:
    """Target metrics for a recruitment campaign or phase."""

    target_id: UUID = field(default_factory=uuid4)
    name: str = ""

    # Volume targets
    total_signups: int = 100
    verified_testers: int = 80
    active_testers: int = 60

    # Demographic targets (percentages)
    age_8_12_pct: float = 50.0
    age_13_15_pct: float = 30.0
    adult_pct: float = 20.0

    # Accessibility target (percentage)
    accessibility_pct: float = 25.0

    # Geographic targets (percentage)
    north_america_pct: float = 40.0
    europe_pct: float = 30.0
    asia_pacific_pct: float = 20.0
    other_regions_pct: float = 10.0

    # Timeline
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": str(self.target_id),
            "name": self.name,
            "total_signups": self.total_signups,
            "verified_testers": self.verified_testers,
            "active_testers": self.active_testers,
            "age_8_12_pct": self.age_8_12_pct,
            "age_13_15_pct": self.age_13_15_pct,
            "adult_pct": self.adult_pct,
            "accessibility_pct": self.accessibility_pct,
            "north_america_pct": self.north_america_pct,
            "europe_pct": self.europe_pct,
            "asia_pacific_pct": self.asia_pacific_pct,
            "other_regions_pct": self.other_regions_pct,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
        }


@dataclass
class ChannelMetrics:
    """Performance metrics for a recruitment channel."""

    channel: RecruitmentChannel = RecruitmentChannel.OTHER

    # Volume metrics
    impressions: int = 0
    clicks: int = 0
    signups: int = 0
    verified: int = 0
    active: int = 0

    # Quality metrics
    feedback_submissions: int = 0
    bugs_reported: int = 0
    sessions_completed: int = 0

    # Cost metrics (if applicable)
    spend: float = 0.0

    @property
    def click_through_rate(self) -> float:
        """Calculate CTR from impressions to clicks."""
        return (self.clicks / self.impressions * 100) if self.impressions > 0 else 0.0

    @property
    def conversion_rate(self) -> float:
        """Calculate conversion rate from clicks to signups."""
        return (self.signups / self.clicks * 100) if self.clicks > 0 else 0.0

    @property
    def verification_rate(self) -> float:
        """Calculate rate of signups becoming verified."""
        return (self.verified / self.signups * 100) if self.signups > 0 else 0.0

    @property
    def activation_rate(self) -> float:
        """Calculate rate of verified testers becoming active."""
        return (self.active / self.verified * 100) if self.verified > 0 else 0.0

    @property
    def cost_per_signup(self) -> float:
        """Calculate cost per signup."""
        return self.spend / self.signups if self.signups > 0 else 0.0

    @property
    def cost_per_active(self) -> float:
        """Calculate cost per active tester."""
        return self.spend / self.active if self.active > 0 else 0.0

    @property
    def engagement_score(self) -> float:
        """Calculate engagement score based on activity."""
        if self.active == 0:
            return 0.0
        return (
            self.feedback_submissions * 2
            + self.bugs_reported * 3
            + self.sessions_completed
        ) / self.active

    def to_dict(self) -> Dict[str, Any]:
        return {
            "channel": self.channel.code,
            "channel_name": self.channel.description,
            "impressions": self.impressions,
            "clicks": self.clicks,
            "signups": self.signups,
            "verified": self.verified,
            "active": self.active,
            "feedback_submissions": self.feedback_submissions,
            "bugs_reported": self.bugs_reported,
            "sessions_completed": self.sessions_completed,
            "spend": self.spend,
            "click_through_rate": self.click_through_rate,
            "conversion_rate": self.conversion_rate,
            "verification_rate": self.verification_rate,
            "activation_rate": self.activation_rate,
            "cost_per_signup": self.cost_per_signup,
            "cost_per_active": self.cost_per_active,
            "engagement_score": self.engagement_score,
        }


@dataclass
class RecruitmentCampaign:
    """Recruitment campaign configuration and tracking."""

    campaign_id: UUID = field(default_factory=uuid4)
    name: str = ""
    description: str = ""

    # Configuration
    objective: CampaignObjective = CampaignObjective.VOLUME
    channels: List[RecruitmentChannel] = field(default_factory=list)
    target: RecruitmentTarget = field(default_factory=RecruitmentTarget)

    # Status
    status: CampaignStatus = CampaignStatus.DRAFT

    # Timeline
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    scheduled_start: Optional[datetime] = None
    actual_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    actual_end: Optional[datetime] = None

    # Metrics
    channel_metrics: Dict[str, ChannelMetrics] = field(default_factory=dict)

    # Budget
    total_budget: float = 0.0
    spent_budget: float = 0.0

    # Notes
    notes: List[Tuple[datetime, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Initialize channel metrics
        for channel in self.channels:
            if channel.code not in self.channel_metrics:
                self.channel_metrics[channel.code] = ChannelMetrics(channel=channel)

    def add_channel(self, channel: RecruitmentChannel) -> None:
        """Add a recruitment channel to the campaign."""
        if channel not in self.channels:
            self.channels.append(channel)
            self.channel_metrics[channel.code] = ChannelMetrics(channel=channel)

    def remove_channel(self, channel: RecruitmentChannel) -> None:
        """Remove a recruitment channel from the campaign."""
        if channel in self.channels:
            self.channels.remove(channel)
            del self.channel_metrics[channel.code]

    def start(self) -> None:
        """Start the campaign."""
        if self.status not in [
            CampaignStatus.DRAFT,
            CampaignStatus.SCHEDULED,
            CampaignStatus.PAUSED,
        ]:
            raise ValueError(f"Cannot start campaign in {self.status.name} status")
        self.status = CampaignStatus.ACTIVE
        self.actual_start = datetime.now(timezone.utc)
        self.add_note("Campaign started")

    def pause(self, reason: str = "") -> None:
        """Pause the campaign."""
        if self.status != CampaignStatus.ACTIVE:
            raise ValueError("Can only pause active campaigns")
        self.status = CampaignStatus.PAUSED
        self.add_note(f"Campaign paused: {reason}" if reason else "Campaign paused")

    def resume(self) -> None:
        """Resume a paused campaign."""
        if self.status != CampaignStatus.PAUSED:
            raise ValueError("Can only resume paused campaigns")
        self.status = CampaignStatus.ACTIVE
        self.add_note("Campaign resumed")

    def complete(self) -> None:
        """Complete the campaign."""
        if self.status not in [CampaignStatus.ACTIVE, CampaignStatus.PAUSED]:
            raise ValueError(f"Cannot complete campaign in {self.status.name} status")
        self.status = CampaignStatus.COMPLETED
        self.actual_end = datetime.now(timezone.utc)
        self.add_note("Campaign completed")

    def cancel(self, reason: str = "") -> None:
        """Cancel the campaign."""
        self.status = CampaignStatus.CANCELLED
        self.actual_end = datetime.now(timezone.utc)
        self.add_note(
            f"Campaign cancelled: {reason}" if reason else "Campaign cancelled"
        )

    def add_note(self, note: str) -> None:
        """Add a timestamped note to the campaign."""
        self.notes.append((datetime.now(timezone.utc), note))

    def record_channel_metrics(
        self,
        channel: RecruitmentChannel,
        impressions: int = 0,
        clicks: int = 0,
        spend: float = 0.0,
    ) -> None:
        """Record metrics for a channel."""
        if channel.code not in self.channel_metrics:
            self.channel_metrics[channel.code] = ChannelMetrics(channel=channel)

        metrics = self.channel_metrics[channel.code]
        metrics.impressions += impressions
        metrics.clicks += clicks
        metrics.spend += spend
        self.spent_budget += spend

    @property
    def total_signups(self) -> int:
        """Get total signups across all channels."""
        return sum(m.signups for m in self.channel_metrics.values())

    @property
    def total_verified(self) -> int:
        """Get total verified testers across all channels."""
        return sum(m.verified for m in self.channel_metrics.values())

    @property
    def total_active(self) -> int:
        """Get total active testers across all channels."""
        return sum(m.active for m in self.channel_metrics.values())

    @property
    def target_completion_pct(self) -> float:
        """Calculate percentage completion toward signup target."""
        return (
            (self.total_signups / self.target.total_signups * 100)
            if self.target.total_signups > 0
            else 0.0
        )

    @property
    def budget_utilization_pct(self) -> float:
        """Calculate budget utilization percentage."""
        return (
            (self.spent_budget / self.total_budget * 100)
            if self.total_budget > 0
            else 0.0
        )

    @property
    def duration_days(self) -> Optional[int]:
        """Calculate campaign duration in days."""
        if not self.actual_start:
            return None
        end = self.actual_end or datetime.now(timezone.utc)
        return (end - self.actual_start).days

    def get_best_performing_channel(self) -> Optional[ChannelMetrics]:
        """Get the best performing channel by engagement score."""
        if not self.channel_metrics:
            return None
        return max(self.channel_metrics.values(), key=lambda m: m.engagement_score)

    def get_worst_performing_channel(self) -> Optional[ChannelMetrics]:
        """Get the worst performing channel by engagement score."""
        if not self.channel_metrics:
            return None
        return min(self.channel_metrics.values(), key=lambda m: m.engagement_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "campaign_id": str(self.campaign_id),
            "name": self.name,
            "description": self.description,
            "objective": self.objective.code,
            "channels": [c.code for c in self.channels],
            "target": self.target.to_dict(),
            "status": self.status.name,
            "created_at": self.created_at.isoformat(),
            "scheduled_start": (
                self.scheduled_start.isoformat() if self.scheduled_start else None
            ),
            "actual_start": (
                self.actual_start.isoformat() if self.actual_start else None
            ),
            "scheduled_end": (
                self.scheduled_end.isoformat() if self.scheduled_end else None
            ),
            "actual_end": self.actual_end.isoformat() if self.actual_end else None,
            "channel_metrics": {
                k: v.to_dict() for k, v in self.channel_metrics.items()
            },
            "total_budget": self.total_budget,
            "spent_budget": self.spent_budget,
            "notes": [(ts.isoformat(), note) for ts, note in self.notes],
            "summary": {
                "total_signups": self.total_signups,
                "total_verified": self.total_verified,
                "total_active": self.total_active,
                "target_completion_pct": self.target_completion_pct,
                "budget_utilization_pct": self.budget_utilization_pct,
                "duration_days": self.duration_days,
            },
        }


class RecruitmentManager:
    """Manager for recruitment campaigns and analytics."""

    def __init__(
        self,
        registry: BetaTesterRegistry,
        data_dir: Optional[Path] = None,
    ):
        self.registry = registry
        self.data_dir = data_dir or Path("reports/ux/beta_testing/campaigns")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._campaigns: Dict[UUID, RecruitmentCampaign] = {}
        self._active_campaign: Optional[UUID] = None

        self._load_campaigns()

    def _load_campaigns(self) -> None:
        """Load campaigns from persistent storage."""
        campaigns_file = self.data_dir / "campaigns.json"
        if campaigns_file.exists():
            try:
                data = json.loads(campaigns_file.read_text(encoding="utf-8"))
                # TODO: Implement full deserialization
                logger.info(f"Loaded {len(data.get('campaigns', []))} campaigns")
            except Exception as e:
                logger.error(f"Error loading campaigns: {e}")

    def _save_campaigns(self) -> None:
        """Save campaigns to persistent storage."""
        campaigns_file = self.data_dir / "campaigns.json"
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "active_campaign": (
                str(self._active_campaign) if self._active_campaign else None
            ),
            "campaigns": [c.to_dict() for c in self._campaigns.values()],
        }
        campaigns_file.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

    def create_campaign(
        self,
        name: str,
        description: str = "",
        objective: CampaignObjective = CampaignObjective.VOLUME,
        channels: Optional[List[RecruitmentChannel]] = None,
        target: Optional[RecruitmentTarget] = None,
        budget: float = 0.0,
        scheduled_start: Optional[datetime] = None,
        scheduled_end: Optional[datetime] = None,
    ) -> RecruitmentCampaign:
        """Create a new recruitment campaign."""
        campaign = RecruitmentCampaign(
            name=name,
            description=description,
            objective=objective,
            channels=channels
            or [
                RecruitmentChannel.DISCORD,
                RecruitmentChannel.TWITTER,
                RecruitmentChannel.REDDIT,
                RecruitmentChannel.WEBSITE,
            ],
            target=target or RecruitmentTarget(name=f"{name} Targets"),
            total_budget=budget,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_end,
        )

        self._campaigns[campaign.campaign_id] = campaign
        self._save_campaigns()

        logger.info(f"Created campaign: {campaign.campaign_id} ({name})")
        return campaign

    def get_campaign(self, campaign_id: UUID) -> Optional[RecruitmentCampaign]:
        """Get campaign by ID."""
        return self._campaigns.get(campaign_id)

    def get_active_campaign(self) -> Optional[RecruitmentCampaign]:
        """Get the currently active campaign."""
        if self._active_campaign:
            return self._campaigns.get(self._active_campaign)
        return None

    def set_active_campaign(self, campaign_id: UUID) -> bool:
        """Set a campaign as the active one."""
        if campaign_id not in self._campaigns:
            return False
        self._active_campaign = campaign_id
        self._save_campaigns()
        return True

    def start_campaign(self, campaign_id: UUID) -> bool:
        """Start a campaign."""
        campaign = self._campaigns.get(campaign_id)
        if not campaign:
            return False

        campaign.start()
        self._active_campaign = campaign_id
        self._save_campaigns()
        return True

    def update_metrics_from_registry(self, campaign_id: UUID) -> None:
        """Update campaign metrics from the tester registry."""
        campaign = self._campaigns.get(campaign_id)
        if not campaign:
            return

        # Reset counts
        for metrics in campaign.channel_metrics.values():
            metrics.signups = 0
            metrics.verified = 0
            metrics.active = 0
            metrics.feedback_submissions = 0
            metrics.bugs_reported = 0
            metrics.sessions_completed = 0

        # Count testers by channel
        for tester in self.registry.get_all_testers():
            channel_code = tester.recruitment_channel.code
            if channel_code in campaign.channel_metrics:
                metrics = campaign.channel_metrics[channel_code]
                metrics.signups += 1
                if tester.is_eligible_for_testing:
                    metrics.verified += 1
                if tester.last_active:
                    metrics.active += 1
                metrics.feedback_submissions += tester.feedback_count
                metrics.bugs_reported += tester.bugs_reported
                metrics.sessions_completed += tester.sessions_completed

        self._save_campaigns()

    def generate_campaign_report(
        self,
        campaign_id: UUID,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate detailed campaign performance report."""
        campaign = self._campaigns.get(campaign_id)
        if not campaign:
            return {"error": "Campaign not found"}

        # Update metrics first
        self.update_metrics_from_registry(campaign_id)

        # Get demographic analysis
        demographics = self.registry.get_demographics_summary()

        # Calculate target achievement
        target = campaign.target
        achievement = {
            "signups": {
                "current": campaign.total_signups,
                "target": target.total_signups,
                "pct": campaign.target_completion_pct,
            },
            "verified": {
                "current": campaign.total_verified,
                "target": target.verified_testers,
                "pct": (
                    (campaign.total_verified / target.verified_testers * 100)
                    if target.verified_testers > 0
                    else 0
                ),
            },
            "active": {
                "current": campaign.total_active,
                "target": target.active_testers,
                "pct": (
                    (campaign.total_active / target.active_testers * 100)
                    if target.active_testers > 0
                    else 0
                ),
            },
        }

        # Channel performance ranking
        channel_ranking = sorted(
            campaign.channel_metrics.values(),
            key=lambda m: m.engagement_score,
            reverse=True,
        )

        # Generate recommendations
        recommendations = self._generate_recommendations(campaign, demographics)

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "campaign": campaign.to_dict(),
            "demographics": demographics,
            "target_achievement": achievement,
            "channel_ranking": [m.to_dict() for m in channel_ranking],
            "recommendations": recommendations,
            "executive_summary": {
                "status": campaign.status.name,
                "overall_progress": campaign.target_completion_pct,
                "best_channel": (
                    channel_ranking[0].channel.description if channel_ranking else "N/A"
                ),
                "days_active": campaign.duration_days,
                "budget_remaining": campaign.total_budget - campaign.spent_budget,
            },
        }

        output_path = (
            output_path or self.data_dir / f"campaign_report_{campaign_id}.json"
        )
        output_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8",
        )

        return report

    def _generate_recommendations(
        self,
        campaign: RecruitmentCampaign,
        demographics: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on campaign performance."""
        recommendations = []

        # Volume recommendations
        if campaign.target_completion_pct < 50:
            recommendations.append(
                {
                    "priority": "P0",
                    "category": "volume",
                    "finding": f"Signup target at {campaign.target_completion_pct:.1f}% completion",
                    "recommendation": "Increase recruitment efforts across all channels",
                    "severity": "critical",
                }
            )
        elif campaign.target_completion_pct < 80:
            recommendations.append(
                {
                    "priority": "P1",
                    "category": "volume",
                    "finding": f"Signup target at {campaign.target_completion_pct:.1f}% completion",
                    "recommendation": "Focus on high-performing channels to meet target",
                    "severity": "high",
                }
            )

        # Demographic balance recommendations
        age_groups = demographics.get("age_groups", {})
        total = demographics.get("total_registered", 0)

        if total > 0:
            age_8_12_pct = (age_groups.get("8-12", 0) / total) * 100
            if age_8_12_pct < 40:
                recommendations.append(
                    {
                        "priority": "P1",
                        "category": "demographics",
                        "finding": f"Primary audience (8-12) at {age_8_12_pct:.1f}% (target 50%)",
                        "recommendation": "Target kid-friendly channels: YouTube, Roblox communities",
                        "severity": "high",
                    }
                )

        # Channel performance recommendations
        best = campaign.get_best_performing_channel()
        worst = campaign.get_worst_performing_channel()

        if best and worst and best.engagement_score > worst.engagement_score * 2:
            recommendations.append(
                {
                    "priority": "P2",
                    "category": "channels",
                    "finding": f"{best.channel.description} outperforms {worst.channel.description}",
                    "recommendation": f"Reallocate budget from {worst.channel.description} to {best.channel.description}",
                    "severity": "medium",
                }
            )

        # Verification funnel
        if campaign.total_signups > 0:
            verification_rate = (campaign.total_verified / campaign.total_signups) * 100
            if verification_rate < 50:
                recommendations.append(
                    {
                        "priority": "P1",
                        "category": "funnel",
                        "finding": f"Only {verification_rate:.1f}% of signups becoming verified",
                        "recommendation": "Simplify verification process, send reminder emails",
                        "severity": "high",
                    }
                )

        return sorted(recommendations, key=lambda r: r["priority"])

    def get_all_campaigns(self) -> List[RecruitmentCampaign]:
        """Get all campaigns."""
        return list(self._campaigns.values())


# Factory function for default campaign
def create_default_beta_campaign(
    registry: BetaTesterRegistry,
    manager: RecruitmentManager,
) -> RecruitmentCampaign:
    """Create the default Kaiju Guardians beta recruitment campaign."""
    target = RecruitmentTarget(
        name="Kaiju Guardians Beta Panel Targets",
        total_signups=100,
        verified_testers=80,
        active_testers=60,
        age_8_12_pct=50.0,
        age_13_15_pct=30.0,
        adult_pct=20.0,
        accessibility_pct=25.0,
        north_america_pct=40.0,
        europe_pct=30.0,
        asia_pacific_pct=20.0,
        other_regions_pct=10.0,
    )

    campaign = manager.create_campaign(
        name="Kaiju Guardians Beta Testing Recruitment",
        description=(
            "Primary recruitment campaign for Kaiju Guardians beta testing panel. "
            "Targeting 100+ diverse beta testers across multiple demographics and "
            "accessibility needs."
        ),
        objective=CampaignObjective.DEMOGRAPHIC_BALANCE,
        channels=[
            RecruitmentChannel.DISCORD,
            RecruitmentChannel.TWITTER,
            RecruitmentChannel.REDDIT,
            RecruitmentChannel.GAMING_FORUMS,
            RecruitmentChannel.WEBSITE,
            RecruitmentChannel.NEWSLETTER,
        ],
        target=target,
        budget=500.0,  # Optional promotional budget
    )

    return campaign
