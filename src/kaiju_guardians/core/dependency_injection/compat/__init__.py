"""Compatibility helpers for legacy dependency injection consumers."""

from .container_mode import ContainerMode, resolve_container_mode
from .diagnostics_client import (
    DiagnosticsClient,
    DiagnosticsClientError,
    DiagnosticsResponse,
)
from .legacy_service_registry_adapter import (
    LegacyAdapterDiagnostics,
    LegacyServiceRegistryAdapter,
    ResolutionRecord,
    ServiceRegistryDiagnostics,
    ServiceStats,
)

__all__ = [
    "LegacyServiceRegistryAdapter",
    "ServiceRegistryDiagnostics",
    "ServiceStats",
    "ResolutionRecord",
    "LegacyAdapterDiagnostics",
    "ContainerMode",
    "resolve_container_mode",
    "DiagnosticsClient",
    "DiagnosticsClientError",
    "DiagnosticsResponse",
]
