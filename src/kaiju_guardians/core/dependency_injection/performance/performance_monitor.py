#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Performance Monitor
Performance monitoring and diagnostics for dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import threading
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """Represents a single performance metric."""

    operation: str
    duration_ns: float
    service_type: str
    timestamp: float
    thread_id: int
    additional_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ServiceMetrics:
    """Aggregated metrics for a specific service."""

    service_type: str
    resolution_count: int = 0
    total_time_ns: float = 0.0
    min_time_ns: float = float("inf")
    max_time_ns: float = 0.0
    average_time_ns: float = 0.0
    last_accessed: float = 0.0

    def update(self, duration_ns: float, timestamp: float) -> None:
        """Update metrics with new measurement."""
        self.resolution_count += 1
        self.total_time_ns += duration_ns
        self.min_time_ns = min(self.min_time_ns, duration_ns)
        self.max_time_ns = max(self.max_time_ns, duration_ns)
        self.average_time_ns = self.total_time_ns / self.resolution_count
        self.last_accessed = timestamp


@dataclass
class PerformanceReport:
    """Comprehensive performance report."""

    total_resolutions: int
    total_time_ns: float
    average_resolution_time_ns: float
    fastest_service: Optional[str]
    slowest_service: Optional[str]
    most_used_service: Optional[str]
    service_metrics: Dict[str, ServiceMetrics]
    thread_metrics: Dict[int, int]
    recent_metrics: List[PerformanceMetric]

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "total_resolutions": self.total_resolutions,
            "total_time_ms": self.total_time_ns / 1_000_000,
            "average_resolution_time_ms": self.average_resolution_time_ns / 1_000_000,
            "fastest_service": self.fastest_service,
            "slowest_service": self.slowest_service,
            "most_used_service": self.most_used_service,
            "service_count": len(self.service_metrics),
            "thread_count": len(self.thread_metrics),
            "recent_metrics_count": len(self.recent_metrics),
        }


class PerformanceMonitor:
    """
    Monitors dependency injection system performance.

    Provides comprehensive performance tracking including:
    - Service resolution times
    - Thread-specific metrics
    - Service usage patterns
    - Performance bottleneck identification
    """

    def __init__(self, max_metrics: int = 10000):
        """
        Initialize performance monitor.

        Args:
            max_metrics: Maximum number of metrics to keep in memory
        """
        self._max_metrics = max_metrics
        self._enabled = False
        self._metrics: List[PerformanceMetric] = []
        self._service_metrics: Dict[str, ServiceMetrics] = {}
        self._thread_metrics: Dict[int, int] = defaultdict(int)
        self._lock = threading.RLock()

        logger.debug("PerformanceMonitor initialized")

    def enable(self) -> None:
        """Enable performance monitoring."""
        with self._lock:
            self._enabled = True
            logger.info("Performance monitoring enabled")

    def disable(self) -> None:
        """Disable performance monitoring."""
        with self._lock:
            self._enabled = False
            logger.info("Performance monitoring disabled")

    def is_enabled(self) -> bool:
        """Check if monitoring is enabled."""
        return self._enabled

    def record_resolution(
        self,
        service_type: type,
        duration_ns: float,
        additional_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Record a service resolution event.

        Args:
            service_type: Type of service resolved
            duration_ns: Resolution time in nanoseconds
            additional_data: Optional additional metrics data
        """
        if not self._enabled:
            return

        timestamp = time.time()
        thread_id = threading.get_ident()
        service_name = service_type.__name__

        metric = PerformanceMetric(
            operation="resolve",
            duration_ns=duration_ns,
            service_type=service_name,
            timestamp=timestamp,
            thread_id=thread_id,
            additional_data=additional_data or {},
        )

        with self._lock:
            # Add to metrics list
            self._metrics.append(metric)

            # Trim metrics if needed
            if len(self._metrics) > self._max_metrics:
                self._metrics.pop(0)

            # Update service metrics
            if service_name not in self._service_metrics:
                self._service_metrics[service_name] = ServiceMetrics(service_name)

            self._service_metrics[service_name].update(duration_ns, timestamp)

            # Update thread metrics
            self._thread_metrics[thread_id] += 1

    def record_container_operation(
        self,
        operation: str,
        duration_ns: float,
        additional_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Record a container operation event.

        Args:
            operation: Type of operation (e.g., 'register', 'create_scope')
            duration_ns: Operation time in nanoseconds
            additional_data: Optional additional metrics data
        """
        if not self._enabled:
            return

        timestamp = time.time()
        thread_id = threading.get_ident()

        metric = PerformanceMetric(
            operation=operation,
            duration_ns=duration_ns,
            service_type="container",
            timestamp=timestamp,
            thread_id=thread_id,
            additional_data=additional_data or {},
        )

        with self._lock:
            self._metrics.append(metric)

            if len(self._metrics) > self._max_metrics:
                self._metrics.pop(0)

            self._thread_metrics[thread_id] += 1

    def get_average_resolution_time(self, service_type: Optional[type] = None) -> float:
        """
        Get average resolution time in nanoseconds.

        Args:
            service_type: Optional service type to filter by

        Returns:
            Average resolution time in nanoseconds
        """
        with self._lock:
            if service_type:
                service_name = service_type.__name__
                if service_name in self._service_metrics:
                    return self._service_metrics[service_name].average_time_ns
                return 0.0

            resolution_metrics = [m for m in self._metrics if m.operation == "resolve"]

            if not resolution_metrics:
                return 0.0

            total_time = sum(m.duration_ns for m in resolution_metrics)
            return total_time / len(resolution_metrics)

    def get_slowest_services(self, count: int = 5) -> List[tuple]:
        """
        Get the slowest services by average resolution time.

        Args:
            count: Number of services to return

        Returns:
            List of (service_name, average_time_ns) tuples
        """
        with self._lock:
            sorted_services = sorted(
                self._service_metrics.items(),
                key=lambda x: x[1].average_time_ns,
                reverse=True,
            )

            return [
                (name, metrics.average_time_ns)
                for name, metrics in sorted_services[:count]
            ]

    def get_fastest_services(self, count: int = 5) -> List[tuple]:
        """
        Get the fastest services by average resolution time.

        Args:
            count: Number of services to return

        Returns:
            List of (service_name, average_time_ns) tuples
        """
        with self._lock:
            sorted_services = sorted(
                self._service_metrics.items(), key=lambda x: x[1].average_time_ns
            )

            return [
                (name, metrics.average_time_ns)
                for name, metrics in sorted_services[:count]
            ]

    def get_most_used_services(self, count: int = 5) -> List[tuple]:
        """
        Get the most frequently used services.

        Args:
            count: Number of services to return

        Returns:
            List of (service_name, resolution_count) tuples
        """
        with self._lock:
            sorted_services = sorted(
                self._service_metrics.items(),
                key=lambda x: x[1].resolution_count,
                reverse=True,
            )

            return [
                (name, metrics.resolution_count)
                for name, metrics in sorted_services[:count]
            ]

    def get_performance_report(self) -> PerformanceReport:
        """
        Generate comprehensive performance report.

        Returns:
            Detailed performance report
        """
        with self._lock:
            resolution_metrics = [m for m in self._metrics if m.operation == "resolve"]

            total_resolutions = len(resolution_metrics)
            total_time = sum(m.duration_ns for m in resolution_metrics)
            avg_time = total_time / total_resolutions if total_resolutions > 0 else 0.0

            # Find fastest and slowest services
            fastest_service = None
            slowest_service = None
            most_used_service = None

            if self._service_metrics:
                fastest = min(
                    self._service_metrics.items(), key=lambda x: x[1].average_time_ns
                )
                fastest_service = fastest[0]

                slowest = max(
                    self._service_metrics.items(), key=lambda x: x[1].average_time_ns
                )
                slowest_service = slowest[0]

                most_used = max(
                    self._service_metrics.items(), key=lambda x: x[1].resolution_count
                )
                most_used_service = most_used[0]

            return PerformanceReport(
                total_resolutions=total_resolutions,
                total_time_ns=total_time,
                average_resolution_time_ns=avg_time,
                fastest_service=fastest_service,
                slowest_service=slowest_service,
                most_used_service=most_used_service,
                service_metrics=dict(self._service_metrics),
                thread_metrics=dict(self._thread_metrics),
                recent_metrics=self._metrics[-100:],  # Last 100 metrics
            )

    def get_service_metrics(self, service_type: type) -> Optional[ServiceMetrics]:
        """
        Get metrics for a specific service.

        Args:
            service_type: Service type to get metrics for

        Returns:
            Service metrics or None if not found
        """
        service_name = service_type.__name__
        with self._lock:
            return self._service_metrics.get(service_name)

    def clear_metrics(self) -> None:
        """Clear all collected metrics."""
        with self._lock:
            self._metrics.clear()
            self._service_metrics.clear()
            self._thread_metrics.clear()
            logger.info("Performance metrics cleared")

    def get_metrics_count(self) -> int:
        """Get the number of collected metrics."""
        with self._lock:
            return len(self._metrics)

    def get_memory_usage_estimate(self) -> int:
        """
        Estimate memory usage of collected metrics.

        Returns:
            Estimated memory usage in bytes
        """
        with self._lock:
            # Rough estimation
            metric_size = 200  # Estimated bytes per metric
            service_metric_size = 100  # Estimated bytes per service metric

            return (
                len(self._metrics) * metric_size
                + len(self._service_metrics) * service_metric_size
            )

    def __repr__(self) -> str:
        """String representation of the monitor."""
        status = "enabled" if self._enabled else "disabled"
        return (
            f"PerformanceMonitor(status={status}, "
            f"metrics={len(self._metrics)}, "
            f"services={len(self._service_metrics)})"
        )
