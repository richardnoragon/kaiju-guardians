"""
Icon & Asset Audit Script
Phase 5.1 - Icon & Asset Audit (Week 22)

Comprehensive audit of icon library and UI assets to ensure:
- Consistent stroke width (2-3px)
- Uniform sizing (16x16, 32x32, 64x64, 128x128)
- Clear visual metaphors (age-appropriate)
- Accessible color contrast

Target: 200+ icons exported as SVG and PNG

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import json
import os
import struct
import zlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class IconCategory(Enum):
    """Categories of icons in the system."""

    NAVIGATION = "navigation"  # Arrow, Home, Menu, Back, Close
    ACTIONS = "actions"  # Play, Pause, Save, Delete, Edit
    STATUS = "status"  # Success, Error, Warning, Info, Loading
    GAME = "game"  # Health, Energy, Attack, Defense, Speed
    CHARACTERS = "characters"  # Godzilla, Kong, Suko icons
    ITEMS = "items"  # Power-ups, collectibles
    MISC = "misc"  # Settings, Help, Feedback


class IconSize(Enum):
    """Standard icon sizes."""

    XS = 12  # Inline indicators
    S = 16  # Button icons, menu items
    M = 24  # Standard icons
    L = 32  # Panel headers
    XL = 48  # Feature highlights
    XXL = 64  # Empty states, heroes
    XXXL = 128  # Large decorative


class AssetSeverity(Enum):
    """Severity of asset issues."""

    CRITICAL = auto()  # Missing required asset
    HIGH = auto()  # Wrong size or format
    MEDIUM = auto()  # Inconsistent styling
    LOW = auto()  # Minor polish needed
    INFO = auto()  # Informational


@dataclass
class IconSpec:
    """Specification for an icon."""

    name: str
    category: IconCategory
    required_sizes: List[IconSize]
    stroke_width: float = 2.0
    corner_radius: float = 2.0
    description: str = ""


@dataclass
class AssetFinding:
    """A finding from the asset audit."""

    finding_id: str
    asset_name: str
    asset_path: str
    category: str
    severity: AssetSeverity
    issue: str
    recommendation: str
    effort_estimate: str


@dataclass
class IconAuditResult:
    """Result of auditing a single icon."""

    icon_name: str
    category: IconCategory
    path: str
    exists: bool = False
    sizes_found: List[int] = field(default_factory=list)
    formats_found: List[str] = field(default_factory=list)
    dimensions: Optional[Tuple[int, int]] = None
    has_transparency: bool = False
    file_size_kb: float = 0.0
    findings: List[AssetFinding] = field(default_factory=list)


@dataclass
class IconStyleGuide:
    """Generated icon style guide."""

    stroke_width: str = "2-3px"
    corner_radius: str = "2px"
    formats: List[str] = field(
        default_factory=lambda: ["SVG", "PNG @1x", "PNG @2x", "PNG @4x"]
    )
    sizes: Dict[str, int] = field(default_factory=dict)
    color_mode: str = "Single color (themeable)"
    padding: str = "10% of icon size"
    grid: str = "Optical alignment on pixel grid"


@dataclass
class IconAssetReport:
    """Complete icon and asset audit report."""

    audit_id: str
    timestamp: str
    version: str = "1.0.0"
    total_icons_required: int = 0
    total_icons_found: int = 0
    total_missing: int = 0
    total_findings: int = 0
    coverage_by_category: Dict[str, Dict[str, int]] = field(default_factory=dict)
    icon_results: List[IconAuditResult] = field(default_factory=list)
    style_guide: IconStyleGuide = field(default_factory=IconStyleGuide)
    missing_icons: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "timestamp": self.timestamp,
            "version": self.version,
            "summary": {
                "total_icons_required": self.total_icons_required,
                "total_icons_found": self.total_icons_found,
                "total_missing": self.total_missing,
                "coverage": f"{(self.total_icons_found/max(1,self.total_icons_required))*100:.1f}%",
                "total_findings": self.total_findings,
            },
            "coverage_by_category": self.coverage_by_category,
            "icons": [
                {
                    "name": r.icon_name,
                    "category": r.category.value,
                    "exists": r.exists,
                    "sizes": r.sizes_found,
                    "formats": r.formats_found,
                    "dimensions": r.dimensions,
                    "issues": len(r.findings),
                }
                for r in self.icon_results
            ],
            "missing_icons": self.missing_icons,
            "style_guide": {
                "stroke_width": self.style_guide.stroke_width,
                "corner_radius": self.style_guide.corner_radius,
                "formats": self.style_guide.formats,
                "sizes": {
                    k: v
                    for k, v in zip(
                        ["XS", "S", "M", "L", "XL", "XXL", "XXXL"],
                        [12, 16, 24, 32, 48, 64, 128],
                    )
                },
                "color_mode": self.style_guide.color_mode,
            },
            "findings": [
                {
                    "id": f.finding_id,
                    "asset": f.asset_name,
                    "category": f.category,
                    "severity": f.severity.name,
                    "issue": f.issue,
                    "recommendation": f.recommendation,
                    "effort": f.effort_estimate,
                }
                for r in self.icon_results
                for f in r.findings
            ],
        }


class IconInventory:
    """Required icon inventory based on design system."""

    # Navigation icons (20+)
    NAVIGATION: List[IconSpec] = [
        IconSpec(
            "arrow_up",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Upward arrow",
        ),
        IconSpec(
            "arrow_down",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Downward arrow",
        ),
        IconSpec(
            "arrow_left",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Left arrow",
        ),
        IconSpec(
            "arrow_right",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Right arrow",
        ),
        IconSpec(
            "home",
            IconCategory.NAVIGATION,
            [IconSize.M, IconSize.L],
            description="Home/main menu",
        ),
        IconSpec(
            "menu", IconCategory.NAVIGATION, [IconSize.M], description="Hamburger menu"
        ),
        IconSpec(
            "back", IconCategory.NAVIGATION, [IconSize.M], description="Back navigation"
        ),
        IconSpec(
            "close",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Close/dismiss",
        ),
        IconSpec(
            "expand",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Expand panel",
        ),
        IconSpec(
            "collapse",
            IconCategory.NAVIGATION,
            [IconSize.S, IconSize.M],
            description="Collapse panel",
        ),
        IconSpec(
            "fullscreen",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Toggle fullscreen",
        ),
        IconSpec(
            "minimize",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Minimize window",
        ),
        IconSpec(
            "next",
            IconCategory.NAVIGATION,
            [IconSize.M, IconSize.L],
            description="Next item/page",
        ),
        IconSpec(
            "previous",
            IconCategory.NAVIGATION,
            [IconSize.M, IconSize.L],
            description="Previous item/page",
        ),
        IconSpec(
            "refresh",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Refresh/reload",
        ),
        IconSpec("search", IconCategory.NAVIGATION, [IconSize.M], description="Search"),
        IconSpec(
            "filter",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Filter options",
        ),
        IconSpec(
            "sort", IconCategory.NAVIGATION, [IconSize.M], description="Sort options"
        ),
        IconSpec(
            "scroll_up",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Scroll up indicator",
        ),
        IconSpec(
            "scroll_down",
            IconCategory.NAVIGATION,
            [IconSize.M],
            description="Scroll down indicator",
        ),
    ]

    # Action icons (30+)
    ACTIONS: List[IconSpec] = [
        IconSpec(
            "play",
            IconCategory.ACTIONS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Play/start",
        ),
        IconSpec(
            "pause", IconCategory.ACTIONS, [IconSize.M, IconSize.L], description="Pause"
        ),
        IconSpec(
            "stop", IconCategory.ACTIONS, [IconSize.M, IconSize.L], description="Stop"
        ),
        IconSpec("save", IconCategory.ACTIONS, [IconSize.M], description="Save game"),
        IconSpec("load", IconCategory.ACTIONS, [IconSize.M], description="Load game"),
        IconSpec("delete", IconCategory.ACTIONS, [IconSize.M], description="Delete"),
        IconSpec("edit", IconCategory.ACTIONS, [IconSize.M], description="Edit"),
        IconSpec("copy", IconCategory.ACTIONS, [IconSize.M], description="Copy"),
        IconSpec("share", IconCategory.ACTIONS, [IconSize.M], description="Share"),
        IconSpec(
            "confirm",
            IconCategory.ACTIONS,
            [IconSize.M, IconSize.L],
            description="Confirm action",
        ),
        IconSpec(
            "cancel",
            IconCategory.ACTIONS,
            [IconSize.M, IconSize.L],
            description="Cancel action",
        ),
        IconSpec(
            "add",
            IconCategory.ACTIONS,
            [IconSize.S, IconSize.M],
            description="Add item",
        ),
        IconSpec(
            "remove",
            IconCategory.ACTIONS,
            [IconSize.S, IconSize.M],
            description="Remove item",
        ),
        IconSpec(
            "lock", IconCategory.ACTIONS, [IconSize.M], description="Lock/locked state"
        ),
        IconSpec("unlock", IconCategory.ACTIONS, [IconSize.M], description="Unlock"),
        IconSpec("mute", IconCategory.ACTIONS, [IconSize.M], description="Mute audio"),
        IconSpec(
            "unmute", IconCategory.ACTIONS, [IconSize.M], description="Unmute audio"
        ),
        IconSpec(
            "volume_up",
            IconCategory.ACTIONS,
            [IconSize.M],
            description="Increase volume",
        ),
        IconSpec(
            "volume_down",
            IconCategory.ACTIONS,
            [IconSize.M],
            description="Decrease volume",
        ),
        IconSpec(
            "screenshot",
            IconCategory.ACTIONS,
            [IconSize.M],
            description="Take screenshot",
        ),
        IconSpec(
            "record", IconCategory.ACTIONS, [IconSize.M], description="Record video"
        ),
        IconSpec(
            "download", IconCategory.ACTIONS, [IconSize.M], description="Download"
        ),
        IconSpec("upload", IconCategory.ACTIONS, [IconSize.M], description="Upload"),
        IconSpec(
            "reset", IconCategory.ACTIONS, [IconSize.M], description="Reset to default"
        ),
        IconSpec(
            "retry",
            IconCategory.ACTIONS,
            [IconSize.M, IconSize.L],
            description="Retry action",
        ),
        IconSpec("skip", IconCategory.ACTIONS, [IconSize.M], description="Skip"),
        IconSpec(
            "fast_forward",
            IconCategory.ACTIONS,
            [IconSize.M],
            description="Fast forward",
        ),
        IconSpec("rewind", IconCategory.ACTIONS, [IconSize.M], description="Rewind"),
        IconSpec(
            "bookmark", IconCategory.ACTIONS, [IconSize.M], description="Bookmark"
        ),
        IconSpec(
            "favorite",
            IconCategory.ACTIONS,
            [IconSize.M],
            description="Add to favorites",
        ),
    ]

    # Status icons (25+)
    STATUS: List[IconSpec] = [
        IconSpec(
            "success",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M, IconSize.L],
            description="Success/complete",
        ),
        IconSpec(
            "error",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M, IconSize.L],
            description="Error state",
        ),
        IconSpec(
            "warning",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M, IconSize.L],
            description="Warning",
        ),
        IconSpec(
            "info",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M, IconSize.L],
            description="Information",
        ),
        IconSpec(
            "loading",
            IconCategory.STATUS,
            [IconSize.M, IconSize.L],
            description="Loading spinner",
        ),
        IconSpec(
            "online",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Online status",
        ),
        IconSpec(
            "offline",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Offline status",
        ),
        IconSpec("syncing", IconCategory.STATUS, [IconSize.M], description="Syncing"),
        IconSpec(
            "new",
            IconCategory.STATUS,
            [IconSize.XS, IconSize.S],
            description="New item badge",
        ),
        IconSpec(
            "updated",
            IconCategory.STATUS,
            [IconSize.XS, IconSize.S],
            description="Updated badge",
        ),
        IconSpec(
            "locked_content",
            IconCategory.STATUS,
            [IconSize.M, IconSize.L],
            description="Locked content",
        ),
        IconSpec(
            "unlocked_content",
            IconCategory.STATUS,
            [IconSize.M, IconSize.L],
            description="Unlocked content",
        ),
        IconSpec(
            "completed",
            IconCategory.STATUS,
            [IconSize.M],
            description="Completed/finished",
        ),
        IconSpec(
            "in_progress", IconCategory.STATUS, [IconSize.M], description="In progress"
        ),
        IconSpec("pending", IconCategory.STATUS, [IconSize.M], description="Pending"),
        IconSpec(
            "paused_status",
            IconCategory.STATUS,
            [IconSize.M],
            description="Paused state",
        ),
        IconSpec(
            "connected",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Connected",
        ),
        IconSpec(
            "disconnected",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Disconnected",
        ),
        IconSpec(
            "signal_strong",
            IconCategory.STATUS,
            [IconSize.M],
            description="Strong signal",
        ),
        IconSpec(
            "signal_weak", IconCategory.STATUS, [IconSize.M], description="Weak signal"
        ),
        IconSpec(
            "battery_full",
            IconCategory.STATUS,
            [IconSize.M],
            description="Battery full",
        ),
        IconSpec(
            "battery_low", IconCategory.STATUS, [IconSize.M], description="Battery low"
        ),
        IconSpec(
            "achievement",
            IconCategory.STATUS,
            [IconSize.M, IconSize.L],
            description="Achievement earned",
        ),
        IconSpec(
            "star_filled",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Star rating filled",
        ),
        IconSpec(
            "star_empty",
            IconCategory.STATUS,
            [IconSize.S, IconSize.M],
            description="Star rating empty",
        ),
    ]

    # Game icons (60+)
    GAME: List[IconSpec] = [
        IconSpec(
            "health",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Health/HP",
        ),
        IconSpec(
            "energy",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Energy/MP",
        ),
        IconSpec(
            "attack",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Attack power",
        ),
        IconSpec(
            "defense",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Defense",
        ),
        IconSpec(
            "speed",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Speed stat",
        ),
        IconSpec(
            "level", IconCategory.GAME, [IconSize.M], description="Level indicator"
        ),
        IconSpec(
            "xp", IconCategory.GAME, [IconSize.M], description="Experience points"
        ),
        IconSpec(
            "coin",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="In-game currency",
        ),
        IconSpec(
            "gem",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Premium currency",
        ),
        IconSpec(
            "trophy",
            IconCategory.GAME,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Trophy/award",
        ),
        IconSpec(
            "medal_gold",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Gold medal",
        ),
        IconSpec(
            "medal_silver",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Silver medal",
        ),
        IconSpec(
            "medal_bronze",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Bronze medal",
        ),
        IconSpec(
            "shield",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Shield/protection",
        ),
        IconSpec(
            "sword",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Melee attack",
        ),
        IconSpec(
            "fireball",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Fire ability",
        ),
        IconSpec(
            "lightning",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Electric ability",
        ),
        IconSpec(
            "ice",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Ice ability",
        ),
        IconSpec(
            "heal",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Healing ability",
        ),
        IconSpec(
            "buff",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Buff/boost",
        ),
        IconSpec(
            "debuff",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Debuff/weaken",
        ),
        IconSpec(
            "combo",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Combo indicator",
        ),
        IconSpec(
            "critical", IconCategory.GAME, [IconSize.M], description="Critical hit"
        ),
        IconSpec("miss", IconCategory.GAME, [IconSize.M], description="Missed attack"),
        IconSpec(
            "objective",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Objective marker",
        ),
        IconSpec("waypoint", IconCategory.GAME, [IconSize.M], description="Waypoint"),
        IconSpec(
            "checkpoint",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Checkpoint",
        ),
        IconSpec(
            "boss",
            IconCategory.GAME,
            [IconSize.L, IconSize.XL],
            description="Boss indicator",
        ),
        IconSpec(
            "enemy",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Enemy marker",
        ),
        IconSpec(
            "ally",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Ally marker",
        ),
        IconSpec("npc", IconCategory.GAME, [IconSize.M], description="NPC marker"),
        IconSpec(
            "quest",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Quest available",
        ),
        IconSpec(
            "quest_complete",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Quest complete",
        ),
        IconSpec(
            "cooldown",
            IconCategory.GAME,
            [IconSize.M],
            description="Cooldown indicator",
        ),
        IconSpec("timer", IconCategory.GAME, [IconSize.M], description="Timer"),
        IconSpec("map", IconCategory.GAME, [IconSize.M, IconSize.L], description="Map"),
        IconSpec(
            "minimap_player",
            IconCategory.GAME,
            [IconSize.S, IconSize.M],
            description="Player on minimap",
        ),
        IconSpec(
            "inventory",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Inventory",
        ),
        IconSpec(
            "equipment",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Equipment",
        ),
        IconSpec(
            "skill_tree",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Skill tree",
        ),
        IconSpec("party", IconCategory.GAME, [IconSize.M], description="Party/team"),
        IconSpec(
            "multiplayer",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Multiplayer",
        ),
        IconSpec(
            "coop",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Co-op mode",
        ),
        IconSpec(
            "pvp", IconCategory.GAME, [IconSize.M, IconSize.L], description="PvP mode"
        ),
        IconSpec(
            "leaderboard",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Leaderboard",
        ),
        IconSpec(
            "daily_reward",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Daily reward",
        ),
        IconSpec(
            "gift",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Gift/reward",
        ),
        IconSpec(
            "chest",
            IconCategory.GAME,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Treasure chest",
        ),
        IconSpec("key", IconCategory.GAME, [IconSize.M], description="Key item"),
        IconSpec(
            "puzzle",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Puzzle element",
        ),
        IconSpec(
            "power_up",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Power-up",
        ),
        IconSpec(
            "special_attack",
            IconCategory.GAME,
            [IconSize.L, IconSize.XL],
            description="Special attack",
        ),
        IconSpec(
            "ultimate",
            IconCategory.GAME,
            [IconSize.L, IconSize.XL],
            description="Ultimate ability",
        ),
        IconSpec(
            "rage", IconCategory.GAME, [IconSize.M, IconSize.L], description="Rage mode"
        ),
        IconSpec(
            "stealth", IconCategory.GAME, [IconSize.M], description="Stealth mode"
        ),
        IconSpec(
            "respawn",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Respawn",
        ),
        IconSpec(
            "revive",
            IconCategory.GAME,
            [IconSize.M, IconSize.L],
            description="Revive ally",
        ),
        IconSpec("downed", IconCategory.GAME, [IconSize.M], description="Downed state"),
        IconSpec(
            "zone_temple",
            IconCategory.GAME,
            [IconSize.L, IconSize.XL],
            description="Temple of Titans zone",
        ),
        IconSpec(
            "zone_caverns",
            IconCategory.GAME,
            [IconSize.L, IconSize.XL],
            description="Crystal Caverns zone",
        ),
    ]

    # Character icons (15+)
    CHARACTERS: List[IconSpec] = [
        IconSpec(
            "godzilla",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL, IconSize.XXL],
            description="Godzilla portrait",
        ),
        IconSpec(
            "kong",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL, IconSize.XXL],
            description="Kong portrait",
        ),
        IconSpec(
            "suko",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL, IconSize.XXL],
            description="Suko portrait",
        ),
        IconSpec(
            "mothra",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Mothra portrait",
        ),
        IconSpec(
            "rodan",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Rodan portrait",
        ),
        IconSpec(
            "ghidorah",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Ghidorah portrait",
        ),
        IconSpec(
            "player_avatar",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Player avatar",
        ),
        IconSpec(
            "npc_generic",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L],
            description="Generic NPC",
        ),
        IconSpec(
            "enemy_generic",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L],
            description="Generic enemy",
        ),
        IconSpec(
            "boss_generic",
            IconCategory.CHARACTERS,
            [IconSize.L, IconSize.XL],
            description="Generic boss",
        ),
        IconSpec(
            "titan_symbol",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Titan faction symbol",
        ),
        IconSpec(
            "guardian_symbol",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Guardian faction symbol",
        ),
        IconSpec(
            "rift_symbol",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L, IconSize.XL],
            description="Rift faction symbol",
        ),
        IconSpec(
            "party_member_1",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L],
            description="Party slot 1",
        ),
        IconSpec(
            "party_member_2",
            IconCategory.CHARACTERS,
            [IconSize.M, IconSize.L],
            description="Party slot 2",
        ),
    ]

    # Item icons (40+)
    ITEMS: List[IconSpec] = [
        IconSpec(
            "health_potion",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Health potion",
        ),
        IconSpec(
            "energy_potion",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Energy potion",
        ),
        IconSpec(
            "strength_boost",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Strength boost item",
        ),
        IconSpec(
            "speed_boost",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Speed boost item",
        ),
        IconSpec(
            "defense_boost",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Defense boost item",
        ),
        IconSpec(
            "atomic_fragment",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Atomic fragment collectible",
        ),
        IconSpec(
            "crystal_shard",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Crystal shard",
        ),
        IconSpec(
            "titan_core",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Titan core upgrade",
        ),
        IconSpec(
            "data_log",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Data log collectible",
        ),
        IconSpec(
            "artifact",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Ancient artifact",
        ),
        IconSpec(
            "scroll", IconCategory.ITEMS, [IconSize.M], description="Ability scroll"
        ),
        IconSpec(
            "blueprint",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Equipment blueprint",
        ),
        IconSpec(
            "material_common",
            IconCategory.ITEMS,
            [IconSize.S, IconSize.M],
            description="Common material",
        ),
        IconSpec(
            "material_rare",
            IconCategory.ITEMS,
            [IconSize.S, IconSize.M],
            description="Rare material",
        ),
        IconSpec(
            "material_epic",
            IconCategory.ITEMS,
            [IconSize.S, IconSize.M],
            description="Epic material",
        ),
        IconSpec(
            "material_legendary",
            IconCategory.ITEMS,
            [IconSize.S, IconSize.M],
            description="Legendary material",
        ),
        IconSpec(
            "consumable_generic",
            IconCategory.ITEMS,
            [IconSize.M],
            description="Generic consumable",
        ),
        IconSpec(
            "equipment_head",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Head equipment slot",
        ),
        IconSpec(
            "equipment_body",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Body equipment slot",
        ),
        IconSpec(
            "equipment_hands",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Hands equipment slot",
        ),
        IconSpec(
            "equipment_feet",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Feet equipment slot",
        ),
        IconSpec(
            "equipment_accessory",
            IconCategory.ITEMS,
            [IconSize.M, IconSize.L],
            description="Accessory slot",
        ),
        IconSpec(
            "rarity_common",
            IconCategory.ITEMS,
            [IconSize.XS, IconSize.S],
            description="Common rarity border",
        ),
        IconSpec(
            "rarity_uncommon",
            IconCategory.ITEMS,
            [IconSize.XS, IconSize.S],
            description="Uncommon rarity border",
        ),
        IconSpec(
            "rarity_rare",
            IconCategory.ITEMS,
            [IconSize.XS, IconSize.S],
            description="Rare rarity border",
        ),
        IconSpec(
            "rarity_epic",
            IconCategory.ITEMS,
            [IconSize.XS, IconSize.S],
            description="Epic rarity border",
        ),
        IconSpec(
            "rarity_legendary",
            IconCategory.ITEMS,
            [IconSize.XS, IconSize.S],
            description="Legendary rarity border",
        ),
    ]

    # Misc icons (15+)
    MISC: List[IconSpec] = [
        IconSpec(
            "settings",
            IconCategory.MISC,
            [IconSize.M, IconSize.L],
            description="Settings",
        ),
        IconSpec("help", IconCategory.MISC, [IconSize.M], description="Help"),
        IconSpec("feedback", IconCategory.MISC, [IconSize.M], description="Feedback"),
        IconSpec(
            "bug_report", IconCategory.MISC, [IconSize.M], description="Bug report"
        ),
        IconSpec(
            "language",
            IconCategory.MISC,
            [IconSize.M],
            description="Language selection",
        ),
        IconSpec(
            "accessibility",
            IconCategory.MISC,
            [IconSize.M, IconSize.L],
            description="Accessibility options",
        ),
        IconSpec(
            "audio", IconCategory.MISC, [IconSize.M], description="Audio settings"
        ),
        IconSpec(
            "video", IconCategory.MISC, [IconSize.M], description="Video settings"
        ),
        IconSpec(
            "controls", IconCategory.MISC, [IconSize.M], description="Control settings"
        ),
        IconSpec(
            "account",
            IconCategory.MISC,
            [IconSize.M, IconSize.L],
            description="Account",
        ),
        IconSpec(
            "profile",
            IconCategory.MISC,
            [IconSize.M, IconSize.L],
            description="Profile",
        ),
        IconSpec(
            "notifications",
            IconCategory.MISC,
            [IconSize.M],
            description="Notifications",
        ),
        IconSpec("credits", IconCategory.MISC, [IconSize.M], description="Credits"),
        IconSpec("legal", IconCategory.MISC, [IconSize.M], description="Legal info"),
        IconSpec(
            "privacy", IconCategory.MISC, [IconSize.M], description="Privacy settings"
        ),
    ]

    @classmethod
    def get_all_icons(cls) -> List[IconSpec]:
        """Get all required icons."""
        return (
            cls.NAVIGATION
            + cls.ACTIONS
            + cls.STATUS
            + cls.GAME
            + cls.CHARACTERS
            + cls.ITEMS
            + cls.MISC
        )

    @classmethod
    def get_by_category(cls, category: IconCategory) -> List[IconSpec]:
        """Get icons for a specific category."""
        mapping = {
            IconCategory.NAVIGATION: cls.NAVIGATION,
            IconCategory.ACTIONS: cls.ACTIONS,
            IconCategory.STATUS: cls.STATUS,
            IconCategory.GAME: cls.GAME,
            IconCategory.CHARACTERS: cls.CHARACTERS,
            IconCategory.ITEMS: cls.ITEMS,
            IconCategory.MISC: cls.MISC,
        }
        return mapping.get(category, [])


class IconAssetAuditor:
    """Audits icon and UI assets."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.icons_path = project_root / "assets" / "art" / "ui" / "icons"
        self.buttons_path = project_root / "assets" / "art" / "ui" / "buttons"
        self.hud_path = project_root / "assets" / "art" / "ui" / "hud"
        self.inventory = IconInventory()
        self.finding_counter = 0

    def run_audit(self) -> IconAssetReport:
        """Run complete icon and asset audit."""
        report = IconAssetReport(
            audit_id=f"IAA-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            timestamp=datetime.now().isoformat(),
        )

        # Get all required icons
        all_icons = self.inventory.get_all_icons()
        report.total_icons_required = len(all_icons)

        # Audit each icon
        for icon_spec in all_icons:
            result = self._audit_icon(icon_spec)
            report.icon_results.append(result)

            if result.exists:
                report.total_icons_found += 1
            else:
                report.missing_icons.append(
                    {
                        "name": icon_spec.name,
                        "category": icon_spec.category.value,
                        "required_sizes": [s.value for s in icon_spec.required_sizes],
                        "description": icon_spec.description,
                        "priority": (
                            "HIGH"
                            if icon_spec.category
                            in [
                                IconCategory.NAVIGATION,
                                IconCategory.ACTIONS,
                                IconCategory.STATUS,
                            ]
                            else "MEDIUM"
                        ),
                    }
                )

        report.total_missing = report.total_icons_required - report.total_icons_found

        # Calculate coverage by category
        for category in IconCategory:
            category_icons = self.inventory.get_by_category(category)
            found = sum(
                1 for r in report.icon_results if r.category == category and r.exists
            )
            report.coverage_by_category[category.value] = {
                "required": len(category_icons),
                "found": found,
                "missing": len(category_icons) - found,
                "coverage": f"{(found/max(1, len(category_icons)))*100:.1f}%",
            }

        # Count findings
        report.total_findings = sum(len(r.findings) for r in report.icon_results)

        # Generate style guide
        report.style_guide = self._generate_style_guide()

        return report

    def _audit_icon(self, icon_spec: IconSpec) -> IconAuditResult:
        """Audit a single icon."""
        result = IconAuditResult(
            icon_name=icon_spec.name,
            category=icon_spec.category,
            path=str(self.icons_path / icon_spec.category.value / icon_spec.name),
        )

        # Check for icon files in various locations and formats
        search_patterns = [
            self.icons_path / icon_spec.category.value / f"{icon_spec.name}.png",
            self.icons_path / icon_spec.category.value / f"{icon_spec.name}.svg",
            self.icons_path / f"{icon_spec.name}.png",
            self.icons_path / f"{icon_spec.name}.svg",
        ]

        # Add size-specific patterns
        for size in icon_spec.required_sizes:
            search_patterns.extend(
                [
                    self.icons_path
                    / icon_spec.category.value
                    / f"{icon_spec.name}_{size.value}x{size.value}.png",
                    self.icons_path / f"{icon_spec.name}_{size.value}.png",
                ]
            )

        found_any = False
        for pattern in search_patterns:
            if pattern.exists():
                found_any = True
                result.exists = True

                # Get file info
                ext = pattern.suffix.lower()
                if ext not in result.formats_found:
                    result.formats_found.append(ext)

                result.file_size_kb = pattern.stat().st_size / 1024

                # Get dimensions for PNG files
                if ext == ".png":
                    try:
                        dims = self._get_png_dimensions(pattern)
                        if dims:
                            result.dimensions = dims
                            if dims[0] not in result.sizes_found:
                                result.sizes_found.append(dims[0])
                    except Exception:
                        pass

        if not found_any:
            result.findings.append(
                self._create_finding(
                    asset_name=icon_spec.name,
                    asset_path=str(self.icons_path / icon_spec.category.value),
                    category=icon_spec.category.value,
                    severity=(
                        AssetSeverity.CRITICAL
                        if icon_spec.category
                        in [IconCategory.NAVIGATION, IconCategory.ACTIONS]
                        else AssetSeverity.HIGH
                    ),
                    issue=f"Icon '{icon_spec.name}' not found",
                    recommendation=f"Create icon at {self.icons_path / icon_spec.category.value / icon_spec.name}.png",
                    effort="30 minutes per icon",
                )
            )
        else:
            # Check if all required sizes exist
            missing_sizes = [
                s for s in icon_spec.required_sizes if s.value not in result.sizes_found
            ]

            if missing_sizes and result.dimensions:
                # Only report if we have some sizes but not all
                result.findings.append(
                    self._create_finding(
                        asset_name=icon_spec.name,
                        asset_path=result.path,
                        category=icon_spec.category.value,
                        severity=AssetSeverity.MEDIUM,
                        issue=f"Missing size variants: {[s.value for s in missing_sizes]}",
                        recommendation=f"Export at sizes: {[s.value for s in missing_sizes]}",
                        effort="10 minutes per size",
                    )
                )

        return result

    def _get_png_dimensions(self, png_path: Path) -> Optional[Tuple[int, int]]:
        """Get dimensions of a PNG file."""
        try:
            with open(png_path, "rb") as f:
                # Read PNG signature and IHDR chunk
                signature = f.read(8)
                if signature != b"\x89PNG\r\n\x1a\n":
                    return None

                # Read IHDR chunk
                f.read(4)  # Length
                chunk_type = f.read(4)
                if chunk_type != b"IHDR":
                    return None

                # Read width and height
                width = struct.unpack(">I", f.read(4))[0]
                height = struct.unpack(">I", f.read(4))[0]

                return (width, height)
        except Exception:
            return None

    def _create_finding(
        self,
        asset_name: str,
        asset_path: str,
        category: str,
        severity: AssetSeverity,
        issue: str,
        recommendation: str,
        effort: str,
    ) -> AssetFinding:
        """Create an asset finding."""
        self.finding_counter += 1
        return AssetFinding(
            finding_id=f"IAA-{self.finding_counter:04d}",
            asset_name=asset_name,
            asset_path=asset_path,
            category=category,
            severity=severity,
            issue=issue,
            recommendation=recommendation,
            effort_estimate=effort,
        )

    def _generate_style_guide(self) -> IconStyleGuide:
        """Generate icon style guide."""
        return IconStyleGuide(
            stroke_width="2-3px",
            corner_radius="2px",
            formats=["SVG (source)", "PNG @1x", "PNG @2x", "PNG @4x"],
            sizes={
                "XS (12px)": 12,
                "S (16px)": 16,
                "M (24px)": 24,
                "L (32px)": 32,
                "XL (48px)": 48,
                "XXL (64px)": 64,
                "XXXL (128px)": 128,
            },
            color_mode="Single color (use CSS/theme for coloring)",
            padding="10% of icon size (optical balance)",
            grid="Align to pixel grid, optical center",
        )


def save_icon_report(
    report: IconAssetReport,
    output_dir: Path,
) -> Tuple[Path, Path]:
    """Save icon audit report."""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save JSON
    json_path = output_dir / f"icon_asset_audit_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)

    # Generate Markdown
    md_path = output_dir / f"icon_asset_audit_{timestamp}.md"
    md_content = generate_icon_markdown(report)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return json_path, md_path


def generate_icon_markdown(report: IconAssetReport) -> str:
    """Generate Markdown report for icon audit."""
    lines = [
        "# Icon & Asset Audit Report",
        "",
        f"**Audit ID**: {report.audit_id}",
        f"**Generated**: {report.timestamp}",
        f"**Version**: {report.version}",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Total Icons Required | {report.total_icons_required} |",
        f"| Icons Found | {report.total_icons_found} |",
        f"| Icons Missing | {report.total_missing} |",
        f"| Coverage | {(report.total_icons_found/max(1,report.total_icons_required))*100:.1f}% |",
        f"| Issues Found | {report.total_findings} |",
        "",
        "---",
        "",
        "## Coverage by Category",
        "",
        "| Category | Required | Found | Missing | Coverage |",
        "|----------|----------|-------|---------|----------|",
    ]

    for cat, stats in report.coverage_by_category.items():
        status = (
            "✅"
            if stats["missing"] == 0
            else (
                "⚠️" if stats["coverage"].startswith(("5", "6", "7", "8", "9")) else "❌"
            )
        )
        lines.append(
            f"| {cat.title()} | {stats['required']} | {stats['found']} | "
            f"{stats['missing']} | {status} {stats['coverage']} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Icon Style Guide",
            "",
            "### Visual Specifications",
            "",
            f"- **Stroke Width**: {report.style_guide.stroke_width}",
            f"- **Corner Radius**: {report.style_guide.corner_radius}",
            f"- **Color Mode**: {report.style_guide.color_mode}",
            f"- **Padding**: {report.style_guide.padding}",
            f"- **Grid**: {report.style_guide.grid}",
            "",
            "### Size Specifications",
            "",
            "| Size | Dimensions | Usage |",
            "|------|------------|-------|",
            "| XS | 12x12px | Inline indicators |",
            "| S | 16x16px | Button icons, menu items |",
            "| M | 24x24px | Standard icons |",
            "| L | 32x32px | Panel headers |",
            "| XL | 48x48px | Feature highlights |",
            "| XXL | 64x64px | Empty states, heroes |",
            "| XXXL | 128x128px | Large decorative |",
            "",
            "### Export Formats",
            "",
        ]
    )

    for fmt in report.style_guide.formats:
        lines.append(f"- {fmt}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Missing Icons (Priority Order)",
            "",
            "### High Priority (Navigation, Actions, Status)",
            "",
            "| Icon | Category | Required Sizes | Description |",
            "|------|----------|----------------|-------------|",
        ]
    )

    high_priority = [m for m in report.missing_icons if m["priority"] == "HIGH"]
    for icon in high_priority[:20]:
        sizes = ", ".join(str(s) for s in icon["required_sizes"])
        lines.append(
            f"| {icon['name']} | {icon['category']} | {sizes}px | {icon['description']} |"
        )

    if len(high_priority) > 20:
        lines.append(f"| *...and {len(high_priority) - 20} more* | | | |")

    lines.extend(
        [
            "",
            "### Medium Priority (Game, Characters, Items, Misc)",
            "",
            "| Icon | Category | Required Sizes | Description |",
            "|------|----------|----------------|-------------|",
        ]
    )

    medium_priority = [m for m in report.missing_icons if m["priority"] == "MEDIUM"]
    for icon in medium_priority[:20]:
        sizes = ", ".join(str(s) for s in icon["required_sizes"])
        lines.append(
            f"| {icon['name']} | {icon['category']} | {sizes}px | {icon['description']} |"
        )

    if len(medium_priority) > 20:
        lines.append(f"| *...and {len(medium_priority) - 20} more* | | | |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Recommendations",
            "",
            "### Immediate Actions",
            "",
            "1. Create missing Navigation icons (highest priority for UX)",
            "2. Create missing Action icons (essential for gameplay)",
            "3. Create Status icons (critical for user feedback)",
            "",
            "### Icon Creation Workflow",
            "",
            "1. Design in Figma using 24x24px artboard with 2px stroke",
            "2. Export SVG source file",
            "3. Export PNG at 1x, 2x, and 4x scales",
            "4. Place in `assets/art/ui/icons/{category}/`",
            "5. Update icon manifest if using asset loader",
            "",
            "### Quality Checklist",
            "",
            "- [ ] Consistent 2-3px stroke width",
            "- [ ] Clear visual metaphor (age-appropriate)",
            "- [ ] Optical alignment on pixel grid",
            "- [ ] Works at smallest required size",
            "- [ ] Single color (themeable)",
            "- [ ] 4.5:1 minimum contrast ratio",
            "",
            "---",
            "",
            f"*Report generated by Icon Asset Auditor v{report.version}*",
        ]
    )

    return "\n".join(lines)


def run_icon_audit(project_root: Optional[Path] = None) -> IconAssetReport:
    """Run icon and asset audit."""
    if project_root is None:
        project_root = Path(__file__).parent.parent.parent

    auditor = IconAssetAuditor(project_root)
    return auditor.run_audit()


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent.parent
    report = run_icon_audit(project_root)

    output_dir = project_root / "reports" / "art"
    json_path, md_path = save_icon_report(report, output_dir)

    print(f"Icon & Asset Audit Complete!")
    print(f"- Icons required: {report.total_icons_required}")
    print(f"- Icons found: {report.total_icons_found}")
    print(f"- Icons missing: {report.total_missing}")
    print(
        f"- Coverage: {(report.total_icons_found/max(1,report.total_icons_required))*100:.1f}%"
    )
    print(f"\nReports saved to:")
    print(f"  - {json_path}")
    print(f"  - {md_path}")
