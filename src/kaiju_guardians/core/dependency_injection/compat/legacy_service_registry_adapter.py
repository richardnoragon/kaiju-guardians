#!/usr/bin/env python3
"""Legacy ServiceRegistry compatibility shim backed by MasterContainer."""

from __future__ import annotations

import importlib
import json
import logging
import os
import sys
import time
import warnings
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Optional,
    Tuple,
    Type,
    TypeVar,
)

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))

from kaiju_guardians.core.artifacts import ArtifactHelper, ArtifactMetadata
from kaiju_guardians.core.configuration_provider import ConfigurationProvider
from kaiju_guardians.core.dependency_injection import (
    CircularDependencyError,
    ServiceDescriptor,
    ServiceLifetime,
    ServiceRegistrationError,
    ServiceResolutionError,
    get_current_scope,
)
from kaiju_guardians.core.dependency_injection import master_container as di_master
from kaiju_guardians.core.dependency_injection import (
    set_current_scope,
)
from kaiju_guardians.core.dependency_injection.exceptions import (
    CircularDependencyException as ContainerCircularDependencyException,
)
from kaiju_guardians.core.dependency_injection.exceptions import (
    ServiceNotFoundException as ContainerServiceNotFoundException,
)
from kaiju_guardians.core.dependency_injection.exceptions import (
    ServiceResolutionException as ContainerServiceResolutionException,
)
from kaiju_guardians.core.dependency_injection.interfaces import (
    i_container as di_i_container,
)
from kaiju_guardians.core.dependency_injection.interfaces import (
    i_lifetime_manager as di_i_lifetime_manager,
)

_legacy_module = importlib.import_module(
    "kaiju_guardians.core._dependency_injection_legacy"
)
ServiceStats = _legacy_module.ServiceStats
Lifetime = di_i_container.Lifetime
ILifetimeScope = di_i_lifetime_manager.ILifetimeScope
MasterContainer = di_master.MasterContainer

T = TypeVar("T")

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyAdapterDiagnostics:
    """Structured diagnostics emitted by the legacy adapter bridge."""

    adapter_id: str
    legacy_registration: str
    resolved_binding: str
    diagnostics_enabled: bool
    warnings: List[str] = field(default_factory=list)
    artifact_path: Optional[str] = None
    artifact_checksum: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON serialisable representation."""

        return {
            "adapterId": self.adapter_id,
            "legacyRegistration": self.legacy_registration,
            "resolvedBinding": self.resolved_binding,
            "diagnosticsEnabled": self.diagnostics_enabled,
            "warnings": list(self.warnings),
            "artifactPath": self.artifact_path,
            "artifactChecksum": self.artifact_checksum,
        }


@dataclass(frozen=True)
class AdapterDiagnosticsSnapshot:
    """Lightweight view used by integration tests for adapter metadata."""

    adapter_id: str
    diagnostics_enabled: bool
    seed: Optional[str]


@dataclass(frozen=True)
class ResolutionRecord:
    """Data captured for each service resolution attempt."""

    service_type: Type[Any]
    service_name: Optional[str]
    lifetime: ServiceLifetime
    duration_ns: int
    timestamp_ns: int
    resolved_type: str
    cache_hit: bool


class ServiceRegistryDiagnostics:
    """Runtime diagnostics used by integration tests."""

    def __init__(self) -> None:
        self._enabled = False
        self._records: List[ResolutionRecord] = []

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False
        self._records.clear()

    def record(self, record: ResolutionRecord) -> None:
        if not self._enabled:
            return
        self._records.append(record)

    def iter_records(self) -> Iterable[ResolutionRecord]:
        return tuple(self._records)

    def export(self, output_path: Path) -> None:
        if not self._records:
            return

        payload = [
            {
                "service_type": (
                    f"{record.service_type.__module__}."
                    f"{record.service_type.__qualname__}"
                ),
                "service_name": record.service_name,
                "lifetime": record.lifetime.name,
                "duration_ns": record.duration_ns,
                "timestamp_ns": record.timestamp_ns,
                "resolved_type": record.resolved_type,
                "cache_hit": record.cache_hit,
            }
            for record in self._records
        ]

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


class LegacyServiceRegistryAdapter:
    """Compatibility shim that forwards to ``MasterContainer``."""

    _DEPRECATION_MESSAGE = (
        "LegacyServiceRegistryAdapter will be removed once the game ships. "
        "Migrate to MasterContainer APIs when possible."
    )

    def __init__(
        self,
        *,
        container: Optional[MasterContainer] = None,
        configuration_provider: Optional[ConfigurationProvider] = None,
        artifact_helper: Optional[ArtifactHelper] = None,
        adapter_id: Optional[str] = None,
        seed: Optional[str] = None,
        enable_diagnostics: bool = False,
        emit_deprecation_warning: bool = True,
    ) -> None:
        if emit_deprecation_warning:
            warnings.warn(
                self._DEPRECATION_MESSAGE,
                PendingDeprecationWarning,
                stacklevel=2,
            )

        self._container = container or MasterContainer(
            "legacy_service_registry_adapter"
        )
        self._adapter_id = adapter_id or "legacy-service-adapter"
        self._seed = seed
        resolved_provider = (
            configuration_provider or self._resolve_configuration_provider()
        )
        self._configuration_provider = resolved_provider or ConfigurationProvider()
        self._artifact_helper_override = artifact_helper
        self._last_artifact_metadata: Optional[ArtifactMetadata] = None
        self._diagnostic_entries: List[LegacyAdapterDiagnostics] = []
        self._initial_diagnostics_enabled = enable_diagnostics
        self._cached_diagnostics_state = enable_diagnostics
        self._descriptors: Dict[
            Type[Any],
            Dict[Optional[str], ServiceDescriptor],
        ] = defaultdict(dict)
        self._named_descriptors: Dict[str, ServiceDescriptor] = {}
        self._singleton_cache: Dict[Tuple[Type[Any], Optional[str]], Any] = {}
        self._resolution_times: List[int] = []
        self._resolution_count = 0
        self._circular_dependency_errors = 0
        self._cache_hits = 0
        self._cache_misses = 0
        self._active_scopes: Dict[str, ILifetimeScope] = {}
        self._diagnostics = ServiceRegistryDiagnostics()

        self._seed_diagnostics_toggle(enable_diagnostics)

        self._sync_diagnostics_state()

    @property
    def diagnostics(self) -> ServiceRegistryDiagnostics:
        return self._diagnostics

    @property
    def container(self) -> MasterContainer:
        return self._container

    def _resolve_configuration_provider(
        self,
    ) -> Optional[ConfigurationProvider]:
        """Reuse a configuration provider registered in the container."""

        candidates = (ConfigurationProvider, "config_provider")

        for token in candidates:
            try:
                if not self._container.is_registered(token):
                    continue
                resolved = self._container.resolve(token)
            except Exception as exc:  # pragma: no cover - defensive
                logger.debug(
                    "Configuration provider lookup failed for %r: %s",
                    token,
                    exc,
                )
                continue

            if resolved is not None:
                return resolved

        return None

    def _seed_diagnostics_toggle(self, enable_diagnostics: bool) -> None:
        """Ensure diagnostics toggle key exists to avoid noisy logs."""

        key = "diagnostics.legacy_adapter.enabled"
        env_value = os.environ.get("KJ_DIAG_ENABLE")
        seeded = enable_diagnostics
        if env_value is not None:
            seeded = self._configuration_provider._coerce_bool_toggle(  # type: ignore[attr-defined]
                env_value,
                enable_diagnostics,
            )
        try:
            if not self._configuration_provider.has(key):
                self._configuration_provider.set(key, seeded)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug(
                "Unable to seed diagnostics toggle '%s': %s",
                key,
                exc,
            )

    @property
    def _services(self) -> Dict[Type[Any], ServiceDescriptor]:
        return {
            service_type: name_map.get(None)
            for service_type, name_map in self._descriptors.items()
            if None in name_map
        }

    @property
    def _named_services(self) -> Dict[str, ServiceDescriptor]:
        return dict(self._named_descriptors)

    def register_singleton(
        self,
        service_type: Type[T],
        implementation_type: Type[T],
        service_name: Optional[str] = None,
    ) -> None:
        self._register_descriptor(
            ServiceDescriptor(
                service_type=service_type,
                implementation_type=implementation_type,
                lifetime=ServiceLifetime.SINGLETON,
                service_name=service_name,
            )
        )

    def register_transient(
        self,
        service_type: Type[T],
        implementation_type: Type[T],
        service_name: Optional[str] = None,
    ) -> None:
        self._register_descriptor(
            ServiceDescriptor(
                service_type=service_type,
                implementation_type=implementation_type,
                lifetime=ServiceLifetime.TRANSIENT,
                service_name=service_name,
            )
        )

    def register_scoped(
        self,
        service_type: Type[T],
        implementation_type: Type[T],
        service_name: Optional[str] = None,
    ) -> None:
        self._register_descriptor(
            ServiceDescriptor(
                service_type=service_type,
                implementation_type=implementation_type,
                lifetime=ServiceLifetime.SCOPED,
                service_name=service_name,
            )
        )

    def register_factory(
        self,
        service_type: Type[T],
        factory_func: Callable[[], T],
        lifetime: ServiceLifetime = ServiceLifetime.TRANSIENT,
        service_name: Optional[str] = None,
    ) -> None:
        self._register_descriptor(
            ServiceDescriptor(
                service_type=service_type,
                factory_func=factory_func,
                lifetime=lifetime,
                service_name=service_name,
            )
        )

    def resolve(self, service_type: Type[T]) -> T:
        return self._resolve_internal(service_type, None)

    def resolve_by_name(self, service_name: str) -> Any:
        descriptor = self._named_descriptors.get(service_name)
        if descriptor is None:
            raise ServiceResolutionError(
                f"Named service '{service_name}' is not registered"
            )
        return self._resolve_internal(descriptor.service_type, service_name)

    def try_resolve(self, service_type: Type[T]) -> Optional[T]:
        try:
            return self.resolve(service_type)
        except ServiceResolutionError:
            return None

    def create_scope(self, scope_id: Optional[str] = None) -> ILifetimeScope:
        scope = self._container.create_scope(scope_id)
        self._active_scopes[scope.scope_id] = scope
        set_current_scope(scope)
        return scope

    def dispose_scope(self, scope: ILifetimeScope) -> None:
        try:
            scope.dispose()
        finally:
            self._active_scopes.pop(scope.scope_id, None)
            if get_current_scope() is scope:
                set_current_scope(None)

    def is_registered(
        self,
        service_type: Type[Any],
        service_name: Optional[str] = None,
    ) -> bool:
        descriptors = self._descriptors.get(service_type)
        if not descriptors:
            return False

        key = service_name if service_name is not None else None
        return key in descriptors

    def get_service_descriptor(
        self,
        service_type: Type[Any],
        service_name: Optional[str] = None,
    ) -> Optional[ServiceDescriptor]:
        descriptors = self._descriptors.get(service_type)
        if not descriptors:
            return None
        key = service_name if service_name is not None else None
        return descriptors.get(key)

    def get_service_statistics(self) -> Any:
        stats = ServiceStats()
        descriptor_entries = [
            descriptor
            for name_map in self._descriptors.values()
            for descriptor in name_map.values()
        ]

        stats.total_services = len(descriptor_entries)
        stats.singleton_count = sum(
            1
            for descriptor in descriptor_entries
            if descriptor.lifetime == ServiceLifetime.SINGLETON
        )
        stats.transient_count = sum(
            1
            for descriptor in descriptor_entries
            if descriptor.lifetime == ServiceLifetime.TRANSIENT
        )
        stats.scoped_count = sum(
            1
            for descriptor in descriptor_entries
            if descriptor.lifetime == ServiceLifetime.SCOPED
        )
        stats.resolution_count = self._resolution_count

        if self._resolution_times:
            average_time = sum(self._resolution_times) / len(self._resolution_times)
            stats.average_resolution_time_ns = average_time

        stats.memory_usage_bytes = self._estimate_memory_usage(stats.total_services)
        stats.active_scopes = len(self._active_scopes)
        stats.circular_dependency_errors = self._circular_dependency_errors

        cache_events = self._cache_hits + self._cache_misses
        if cache_events:
            stats.cache_hit_rate = self._cache_hits / cache_events

        return stats

    def export_service_graph(self, output_path: Path) -> None:
        payload = self._build_service_graph_payload()
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _register_descriptor(self, descriptor: ServiceDescriptor) -> None:
        if descriptor.service_type is None:
            raise ServiceRegistrationError("Service type cannot be None")

        mapped_lifetime = self._map_lifetime(descriptor.lifetime)

        if descriptor.factory_func is not None:
            self._container.register_factory(
                descriptor.service_type,
                descriptor.factory_func,
                lifetime=mapped_lifetime,
                name=descriptor.service_name,
            )
        elif descriptor.implementation_type is not None:
            self._container.register(
                descriptor.service_type,
                descriptor.implementation_type,
                lifetime=mapped_lifetime,
                name=descriptor.service_name,
            )
        else:
            raise ServiceRegistrationError(
                "A registration requires an implementation or factory"
            )

        descriptor_map = self._descriptors.setdefault(
            descriptor.service_type,
            {},
        )
        if descriptor.service_name is not None:
            key = descriptor.service_name
        else:
            key = None
        descriptor_map[key] = descriptor

        if descriptor.service_name:
            self._named_descriptors[descriptor.service_name] = descriptor

    def get_diagnostics(self) -> AdapterDiagnosticsSnapshot:
        """Return summary diagnostics used by cooperative tests."""

        diagnostics_enabled = self._is_diagnostics_enabled()
        return AdapterDiagnosticsSnapshot(
            adapter_id=self._adapter_id,
            diagnostics_enabled=diagnostics_enabled,
            seed=self._seed,
        )

    def _resolve_internal(
        self,
        service_type: Type[T],
        service_name: Optional[str],
    ) -> T:
        descriptor = self.get_service_descriptor(service_type, service_name)
        if descriptor is None:
            raise ServiceResolutionError(f"Service '{service_type}' is not registered")

        cache_key = (service_type, service_name)
        diagnostics_enabled = self._is_diagnostics_enabled()

        cache_hit = False
        if descriptor.lifetime == ServiceLifetime.SINGLETON:
            cached_instance = self._singleton_cache.get(cache_key)
            if cached_instance is not None:
                cache_hit = True
                self._cache_hits += 1
                self._resolution_count += 1

                return cached_instance

        start_time = time.perf_counter_ns()

        try:
            if service_name is not None:
                instance: T = self._container.resolve(
                    service_type,
                    name=service_name,
                )
            else:
                instance = self._container.resolve(service_type)
        except ContainerServiceNotFoundException as exc:
            raise ServiceResolutionError(str(exc)) from exc
        except ContainerCircularDependencyException as exc:
            self._circular_dependency_errors += 1
            raise CircularDependencyError(str(exc)) from exc
        except ContainerServiceResolutionException as exc:
            raise ServiceResolutionError(str(exc)) from exc

        duration_ns = time.perf_counter_ns() - start_time
        self._resolution_times.append(duration_ns)
        if len(self._resolution_times) > 1000:
            self._resolution_times.pop(0)
        self._resolution_count += 1

        if descriptor.lifetime == ServiceLifetime.SINGLETON:
            cached_instance = self._singleton_cache.get(cache_key)
            if cached_instance is instance:
                cache_hit = True
                self._cache_hits += 1
            else:
                self._singleton_cache[cache_key] = instance
                self._cache_misses += 1
        else:
            self._cache_misses += 1

        if diagnostics_enabled:
            self._diagnostics.record(
                ResolutionRecord(
                    service_type=service_type,
                    service_name=service_name,
                    lifetime=descriptor.lifetime,
                    duration_ns=duration_ns,
                    timestamp_ns=time.perf_counter_ns(),
                    resolved_type=type(instance).__qualname__,
                    cache_hit=cache_hit,
                )
            )

        self._capture_diagnostics(
            descriptor=descriptor,
            service_name=service_name,
            resolved_instance=instance,
            diagnostics_enabled=diagnostics_enabled,
            cache_hit=cache_hit,
        )

        return instance

    @staticmethod
    def _map_lifetime(lifetime: ServiceLifetime) -> Lifetime:
        if lifetime == ServiceLifetime.SINGLETON:
            return Lifetime.SINGLETON
        if lifetime == ServiceLifetime.SCOPED:
            return Lifetime.SCOPED
        return Lifetime.TRANSIENT

    @staticmethod
    def _estimate_memory_usage(total_services: int) -> int:
        base_size = 2048
        service_overhead = total_services * 512
        scope_overhead = 256
        return base_size + service_overhead + scope_overhead

    def _capture_diagnostics(
        self,
        *,
        descriptor: ServiceDescriptor,
        service_name: Optional[str],
        resolved_instance: Any,
        diagnostics_enabled: bool,
        cache_hit: bool,
    ) -> LegacyAdapterDiagnostics:
        warnings_list: List[str] = []

        if descriptor.lifetime == ServiceLifetime.SINGLETON and not cache_hit:
            warnings_list.append("singleton_cache_miss")

        if not diagnostics_enabled:
            warnings_list.append("diagnostics_disabled_via_toggle")

        entry = LegacyAdapterDiagnostics(
            adapter_id=self._adapter_id,
            legacy_registration=self._format_service_identifier(
                descriptor.service_type,
                service_name,
            ),
            resolved_binding=(self._format_type_name(type(resolved_instance)) or ""),
            diagnostics_enabled=diagnostics_enabled,
            warnings=warnings_list,
        )

        if diagnostics_enabled:
            metadata = self._ensure_service_graph_emitted()
            if metadata:
                entry = LegacyAdapterDiagnostics(
                    adapter_id=entry.adapter_id,
                    legacy_registration=entry.legacy_registration,
                    resolved_binding=entry.resolved_binding,
                    diagnostics_enabled=entry.diagnostics_enabled,
                    warnings=list(entry.warnings),
                    artifact_path=str(metadata.path),
                    artifact_checksum=metadata.checksum,
                )

        self._diagnostic_entries.append(entry)
        return entry

    def _ensure_service_graph_emitted(self) -> Optional[ArtifactMetadata]:
        helper = self._resolve_artifact_helper()
        if helper is None:
            logger.debug("ArtifactHelper unavailable; diagnostics emission skipped")
            return None

        if self._last_artifact_metadata is None:
            self._last_artifact_metadata = self._emit_service_graph(helper)

        return self._last_artifact_metadata

    def _resolve_artifact_helper(self) -> Optional[ArtifactHelper]:
        if self._artifact_helper_override is not None:
            return self._artifact_helper_override

        try:
            return self._container.resolve(ArtifactHelper)
        except (
            ContainerServiceResolutionException,
            ContainerServiceNotFoundException,
        ) as exc:
            logger.debug("Failed to resolve ArtifactHelper: %s", exc)
            return None

    def _emit_service_graph(self, helper: ArtifactHelper) -> ArtifactMetadata:
        payload = self._build_service_graph_payload()
        filename = helper.timestamped_name("service_graph", extension=".json")
        content = json.dumps(payload, indent=2)
        return helper.write_text_artifact(
            "di",
            filename=filename,
            content=content,
        )

    def _build_service_graph_payload(self) -> List[Dict[str, Any]]:
        payload: List[Dict[str, Any]] = []
        for service_type, name_map in self._descriptors.items():
            for service_name, descriptor in name_map.items():
                payload.append(
                    {
                        "service_type": self._format_type_name(service_type),
                        "implementation_type": self._format_type_name(
                            descriptor.implementation_type
                        ),
                        "service_name": service_name,
                        "lifetime": descriptor.lifetime.name,
                        "dependencies": [
                            self._format_type_name(dep)
                            for dep in descriptor.dependencies
                        ],
                        "factory": getattr(
                            descriptor.factory_func,
                            "__qualname__",
                            None,
                        ),
                    }
                )
        return payload

    def _is_diagnostics_enabled(self) -> bool:
        return self._cached_diagnostics_state

    def _read_diagnostics_toggle(self) -> bool:
        provider = self._configuration_provider
        raw_enabled = provider.get_legacy_adapter_diagnostics_enabled(
            default=self._initial_diagnostics_enabled
        )
        return bool(raw_enabled)

    def _sync_diagnostics_state(self) -> bool:
        enabled = self._read_diagnostics_toggle()

        if enabled:
            self._diagnostics.enable()
        else:
            self._diagnostics.disable()

        self._cached_diagnostics_state = enabled
        return enabled

    @staticmethod
    def _format_type_name(obj: Optional[Type[Any]]) -> Optional[str]:
        if obj is None:
            return None
        return f"{obj.__module__}.{obj.__qualname__}"

    @staticmethod
    def _format_service_identifier(
        service_type: Type[Any],
        service_name: Optional[str],
    ) -> str:
        base = f"{service_type.__module__}.{service_type.__qualname__}"
        if service_name:
            return f"{base}::{service_name}"
        return base

    def iter_legacy_diagnostics(self) -> Iterable[LegacyAdapterDiagnostics]:
        return tuple(self._diagnostic_entries)

    def get_last_artifact_metadata(self) -> Optional[ArtifactMetadata]:
        return self._last_artifact_metadata

    def emit_diagnostics(self) -> Optional[ArtifactMetadata]:
        if not self._is_diagnostics_enabled():
            logger.info("Legacy adapter diagnostics disabled; emission skipped")
            return None

        helper = self._resolve_artifact_helper()
        if helper is None:
            logger.error("ArtifactHelper unavailable; cannot emit diagnostics")
            return None

        self._last_artifact_metadata = self._emit_service_graph(helper)
        return self._last_artifact_metadata

    def __repr__(self) -> str:
        return (
            "LegacyServiceRegistryAdapter("  # pragma: no cover - debug helper
            f"services={len(self._descriptors)}, "
            f"resolutions={self._resolution_count}, "
            f"scopes={len(self._active_scopes)}"
            ")"
        )


__all__ = [
    "LegacyServiceRegistryAdapter",
    "ServiceRegistryDiagnostics",
    "ResolutionRecord",
    "ServiceStats",
    "LegacyAdapterDiagnostics",
    "AdapterDiagnosticsSnapshot",
]
