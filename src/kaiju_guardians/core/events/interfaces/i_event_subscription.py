#!/usr/bin/env python3
"""
Event Subscription Interface
Interface for managing event subscriptions.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from .i_event import IEvent
from .i_event_handler import IEventHandler


class IEventSubscription(ABC):
    """
    Interface for event subscriptions.

    Event subscriptions represent the relationship between
    event types and their handlers.
    """

    @property
    @abstractmethod
    def subscription_id(self) -> str:
        """Get the unique subscription ID."""
        pass

    @property
    @abstractmethod
    def event_type(self) -> str:
        """Get the event type for this subscription."""
        pass

    @property
    @abstractmethod
    def handler(self) -> IEventHandler:
        """Get the handler for this subscription."""
        pass

    @property
    @abstractmethod
    def priority(self) -> int:
        """Get the priority of this subscription."""
        pass

    @property
    @abstractmethod
    def is_active(self) -> bool:
        """Check if the subscription is active."""
        pass

    @abstractmethod
    def activate(self) -> bool:
        """
        Activate the subscription.

        Returns:
            True if activated successfully
        """
        pass

    @abstractmethod
    def deactivate(self) -> bool:
        """
        Deactivate the subscription.

        Returns:
            True if deactivated successfully
        """
        pass

    @abstractmethod
    def can_handle(self, event: IEvent) -> bool:
        """
        Check if this subscription can handle the event.

        Args:
            event: Event to check

        Returns:
            True if subscription can handle the event
        """
        pass

    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get subscription statistics.

        Returns:
            Dictionary containing subscription statistics
        """
        pass


class IEventSubscriptionManager(ABC):
    """
    Interface for managing event subscriptions.

    Subscription managers handle the lifecycle and organization
    of event subscriptions.
    """

    @abstractmethod
    def create_subscription(
        self, event_type: str, handler: IEventHandler, priority: int = 0, **kwargs: Any
    ) -> IEventSubscription:
        """
        Create a new event subscription.

        Args:
            event_type: Type of event to subscribe to
            handler: Handler for the subscription
            priority: Priority of the subscription
            **kwargs: Additional subscription parameters

        Returns:
            New event subscription
        """
        pass

    @abstractmethod
    def get_subscription(self, subscription_id: str) -> Optional[IEventSubscription]:
        """
        Get a subscription by ID.

        Args:
            subscription_id: ID of the subscription

        Returns:
            Subscription if found, None otherwise
        """
        pass

    @abstractmethod
    def get_subscriptions_for_type(self, event_type: str) -> List[IEventSubscription]:
        """
        Get all subscriptions for an event type.

        Args:
            event_type: Event type to get subscriptions for

        Returns:
            List of subscriptions for the event type
        """
        pass

    @abstractmethod
    def get_subscriptions_for_handler(
        self, handler: IEventHandler
    ) -> List[IEventSubscription]:
        """
        Get all subscriptions for a handler.

        Args:
            handler: Handler to get subscriptions for

        Returns:
            List of subscriptions for the handler
        """
        pass

    @abstractmethod
    def get_all_subscriptions(self) -> List[IEventSubscription]:
        """
        Get all subscriptions.

        Returns:
            List of all subscriptions
        """
        pass

    @abstractmethod
    def remove_subscription(self, subscription_id: str) -> bool:
        """
        Remove a subscription by ID.

        Args:
            subscription_id: ID of subscription to remove

        Returns:
            True if subscription was removed
        """
        pass

    @abstractmethod
    def remove_subscriptions_for_handler(self, handler: IEventHandler) -> int:
        """
        Remove all subscriptions for a handler.

        Args:
            handler: Handler to remove subscriptions for

        Returns:
            Number of subscriptions removed
        """
        pass

    @abstractmethod
    def remove_subscriptions_for_type(self, event_type: str) -> int:
        """
        Remove all subscriptions for an event type.

        Args:
            event_type: Event type to remove subscriptions for

        Returns:
            Number of subscriptions removed
        """
        pass

    @abstractmethod
    def clear_all_subscriptions(self) -> int:
        """
        Remove all subscriptions.

        Returns:
            Number of subscriptions removed
        """
        pass

    @abstractmethod
    def get_subscription_count(self) -> int:
        """
        Get total number of subscriptions.

        Returns:
            Total subscription count
        """
        pass

    @abstractmethod
    def get_subscription_count_for_type(self, event_type: str) -> int:
        """
        Get number of subscriptions for an event type.

        Args:
            event_type: Event type to count subscriptions for

        Returns:
            Number of subscriptions for the event type
        """
        pass

    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get subscription manager statistics.

        Returns:
            Dictionary containing statistics
        """
        pass


class EventSubscriptionConfig:
    """Configuration for event subscriptions."""

    def __init__(
        self,
        max_subscriptions_per_type: int = 100,
        max_subscriptions_per_handler: int = 50,
        enable_subscription_metrics: bool = True,
        enable_auto_cleanup: bool = True,
        cleanup_interval_seconds: int = 300,
    ):
        """
        Initialize subscription configuration.

        Args:
            max_subscriptions_per_type: Maximum subscriptions per event type
            max_subscriptions_per_handler: Maximum subscriptions per handler
            enable_subscription_metrics: Whether to collect metrics
            enable_auto_cleanup: Whether to auto-cleanup inactive subscriptions
            cleanup_interval_seconds: Interval for auto-cleanup
        """
        self.max_subscriptions_per_type = max_subscriptions_per_type
        self.max_subscriptions_per_handler = max_subscriptions_per_handler
        self.enable_subscription_metrics = enable_subscription_metrics
        self.enable_auto_cleanup = enable_auto_cleanup
        self.cleanup_interval_seconds = cleanup_interval_seconds

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "max_subscriptions_per_type": self.max_subscriptions_per_type,
            "max_subscriptions_per_handler": self.max_subscriptions_per_handler,
            "enable_subscription_metrics": self.enable_subscription_metrics,
            "enable_auto_cleanup": self.enable_auto_cleanup,
            "cleanup_interval_seconds": self.cleanup_interval_seconds,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventSubscriptionConfig":
        """Create configuration from dictionary."""
        return cls(**data)

    def __repr__(self) -> str:
        """String representation of configuration."""
        return f"EventSubscriptionConfig({self.to_dict()})"
