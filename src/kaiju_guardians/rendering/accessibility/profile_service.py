"""Accessibility profile service managing CRUD operations and persistence."""

from __future__ import annotations

from collections import deque
from dataclasses import replace
from datetime import datetime, timezone
from typing import Callable, Deque, Dict, List, Mapping, Optional
from uuid import UUID, uuid4

from kaiju_guardians.save_system.settings_manager import (
    SettingsEvent,
    SettingsManager,
)

from .conflict_resolver import AccessibilityConflictResolver
from .models import (
    AccessibilityProfile,
    AccessibilityProfileValidationError,
    InputModality,
    MotionReductionLevel,
    ProfileDict,
    merge_profile_defaults,
    profile_to_dict,
    update_profile_timestamp,
    validate_profile,
)

MAX_EVENT_HISTORY = 200


class ProfileServiceEvent:
    """Structured event payload captured by the profile service."""

    __slots__ = ("name", "timestamp", "details")

    def __init__(
        self,
        name: str,
        details: Optional[Dict[str, object]] = None,
    ) -> None:
        self.name = name
        self.timestamp = datetime.now(timezone.utc)
        self.details: Dict[str, object] = details or {}

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class AccessibilityProfileService:
    """CRUD operations and settings persistence for accessibility profiles."""

    def __init__(
        self,
        settings_manager: SettingsManager,
        *,
        default_tester_id: Optional[UUID] = None,
        event_logger: Optional[Callable[[ProfileServiceEvent], None]] = None,
        conflict_resolver: Optional[AccessibilityConflictResolver] = None,
    ) -> None:
        self._settings_manager = settings_manager
        self._default_tester_id = default_tester_id or uuid4()
        self._event_logger = event_logger
        self._profiles: Dict[UUID, AccessibilityProfile] = {}
        self._active_profile_id: Optional[UUID] = None
        self._events: Deque[ProfileServiceEvent] = deque(
            maxlen=MAX_EVENT_HISTORY,
        )
        self._listener_id: Optional[str] = None
        self._conflict_resolver = conflict_resolver or AccessibilityConflictResolver()

        self._seed_from_settings()
        self._listener_id = self._settings_manager.add_change_listener(
            self._on_settings_event
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def list_profiles(self) -> List[AccessibilityProfile]:
        """Return all known profiles sorted by recency."""

        return sorted(
            self._profiles.values(),
            key=lambda profile: profile.last_updated,
            reverse=True,
        )

    def get_active_profile(self) -> Optional[AccessibilityProfile]:
        if self._active_profile_id is None:
            return None
        return self._profiles.get(self._active_profile_id)

    def get_profile(self, profile_id: UUID) -> Optional[AccessibilityProfile]:
        return self._profiles.get(profile_id)

    def create_profile(
        self,
        profile: AccessibilityProfile,
        *,
        activate: bool = False,
    ) -> AccessibilityProfile:
        """Register a new profile and optionally activate it immediately."""

        validate_profile(profile)
        if profile.profile_id in self._profiles:
            raise AccessibilityProfileValidationError("profile_id already exists")

        self._profiles[profile.profile_id] = profile
        self._record_event(
            "profile_created",
            {
                "profile_id": str(profile.profile_id),
                "tester_id": str(profile.tester_id),
                "activate": activate,
            },
        )
        if activate:
            self.set_active_profile(profile.profile_id)
        return profile

    def create_profile_from_dict(
        self,
        payload: Mapping[str, object],
        *,
        activate: bool = False,
    ) -> AccessibilityProfile:
        tester_value = payload.get("tester_id")
        if isinstance(tester_value, UUID):
            resolved_tester = tester_value
        elif tester_value is not None:
            resolved_tester = UUID(str(tester_value))
        else:
            resolved_tester = self._default_tester_id
        profile = merge_profile_defaults(
            resolved_tester,
            payload,
        )
        return self.create_profile(profile, activate=activate)

    def update_profile(
        self,
        profile_id: UUID,
        updates: Mapping[str, object],
    ) -> AccessibilityProfile:
        """Apply updates to an existing profile and persist if active."""

        existing = self._require_profile(profile_id)
        merged = merge_profile_defaults(
            existing.tester_id,
            updates,
            profile_id=profile_id,
            base=existing,
        )
        merged = update_profile_timestamp(merged)
        validate_profile(merged)
        self._profiles[profile_id] = merged
        self._record_event(
            "profile_updated",
            {
                "profile_id": str(profile_id),
                "fields": sorted(str(field) for field in updates.keys()),
            },
        )
        if self._active_profile_id == profile_id:
            self._apply_to_settings(merged)
        return merged

    def delete_profile(self, profile_id: UUID) -> bool:
        """Delete a profile. Returns ``True`` when deletion occurred."""

        if profile_id not in self._profiles:
            return False
        removed = self._profiles.pop(profile_id)
        self._record_event(
            "profile_deleted",
            {
                "profile_id": str(profile_id),
                "tester_id": str(removed.tester_id),
            },
        )
        if self._active_profile_id == profile_id:
            self._active_profile_id = None
            self._record_event(
                "active_profile_cleared",
                {"profile_id": str(profile_id)},
            )
        return True

    def set_active_profile(self, profile_id: UUID) -> AccessibilityProfile:
        """Mark the provided profile as active and sync settings."""

        profile = self._require_profile(profile_id)
        self._active_profile_id = profile_id
        self._record_event(
            "profile_activated",
            {
                "profile_id": str(profile_id),
                "tester_id": str(profile.tester_id),
            },
        )
        self._apply_to_settings(profile)
        return profile

    def export_profiles(self) -> List[ProfileDict]:
        """Return serialisable profile snapshots for telemetry or support."""

        return [profile_to_dict(profile) for profile in self.list_profiles()]

    def get_event_history(self) -> List[Dict[str, object]]:
        """Expose a copy of the event history for troubleshooting."""

        return [event.to_dict() for event in self._events]

    def close(self) -> None:
        """Detach listeners and release resources."""

        if self._listener_id is not None:
            self._settings_manager.remove_change_listener(self._listener_id)
            self._listener_id = None
            self._record_event("listener_removed", {})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _seed_from_settings(self) -> None:
        settings_profile = self._settings_manager.load_settings()
        raw_motion_level = getattr(
            settings_profile.accessibility,
            "motion_reduction_level",
            None,
        )
        try:
            motion_level = MotionReductionLevel(str(raw_motion_level))
        except (TypeError, ValueError):
            motion_level = (
                MotionReductionLevel.REDUCED
                if settings_profile.accessibility.motion_reduction
                else MotionReductionLevel.OFF
            )
        seed = merge_profile_defaults(
            self._default_tester_id,
            {
                "colorblind_mode": settings_profile.accessibility.colorblind_mode,
                "text_scale": settings_profile.accessibility.text_scale,
                "high_contrast_enabled": (
                    settings_profile.accessibility.high_contrast_mode
                ),
                "motion_reduction_level": motion_level,
                # Default to keyboard when no historical data exists yet.
                "input_modality": InputModality.KEYBOARD,
            },
        )
        self._profiles[seed.profile_id] = seed
        self._active_profile_id = seed.profile_id
        self._record_event(
            "profile_seeded",
            {
                "profile_id": str(seed.profile_id),
                "tester_id": str(seed.tester_id),
            },
        )

    def _apply_to_settings(self, profile: AccessibilityProfile) -> None:
        resolution = self._conflict_resolver.resolve(
            colorblind_mode=profile.colorblind_mode,
            high_contrast_enabled=profile.high_contrast_enabled,
        )
        if resolution.conflicted:
            adjusted = replace(
                profile,
                high_contrast_enabled=resolution.high_contrast_enabled,
            )
            adjusted = update_profile_timestamp(adjusted)
            validate_profile(adjusted)
            self._profiles[profile.profile_id] = adjusted
            profile = adjusted
            self._record_event(
                "accessibility_conflict_resolved",
                {
                    "profile_id": str(profile.profile_id),
                    "warnings": list(resolution.warnings),
                    "changes": dict(resolution.changes),
                },
            )

        settings_profile = self._settings_manager.load_settings()
        accessibility = settings_profile.accessibility
        accessibility.colorblind_mode = profile.colorblind_mode.value
        accessibility.text_scale = int(profile.text_scale)
        accessibility.high_contrast_mode = profile.high_contrast_enabled
        accessibility.motion_reduction_level = profile.motion_reduction_level.value
        accessibility.motion_reduction = (
            profile.motion_reduction_level != MotionReductionLevel.OFF
        )
        persisted = self._settings_manager.save_settings(
            settings_profile,
            source="accessibility_profile_service",
        )
        self._record_event(
            "settings_synced",
            {
                "profile_id": str(profile.profile_id),
                "persisted": bool(persisted),
            },
        )

    def _on_settings_event(self, event: SettingsEvent) -> None:
        self._record_event(
            "settings_event_received",
            {
                "event": event.name,
                "timestamp": event.timestamp.isoformat().replace(
                    "+00:00",
                    "Z",
                ),
            },
        )

    def _record_event(
        self,
        name: str,
        details: Optional[Dict[str, object]],
    ) -> None:
        event = ProfileServiceEvent(name, details)
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)

    def _require_profile(self, profile_id: UUID) -> AccessibilityProfile:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise AccessibilityProfileValidationError("profile not found")
        return profile

    def __enter__(self) -> "AccessibilityProfileService":
        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ) -> None:  # noqa: D401 - context manager support
        self.close()


__all__ = [
    "AccessibilityProfileService",
    "ProfileServiceEvent",
]
