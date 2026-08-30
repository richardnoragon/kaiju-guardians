#!/usr/bin/env python3
"""Kaiju Guardians master dependency injection container."""

from __future__ import annotations

import importlib
import inspect
import logging
import threading
import time
from pathlib import Path
from types import ModuleType
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)

try:  # Python 3.10+ exposes ForwardRef from typing
    from typing import ForwardRef
except ImportError:  # pragma: no cover - defensive
    ForwardRef = None  # type: ignore[assignment]

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.rendering.accessibility.profile_service import (
    AccessibilityProfileService,
)
from kaiju_guardians.save_system.settings_manager import (
    SettingsEvent,
    SettingsManager,
)
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.models import UXSessionMetric
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker

from .builders.registration_builder import (
    RegistrationBuilder,
    ServiceRegistrationDescriptor,
)
from .exceptions import (
    CircularDependencyException,
    ServiceNotFoundException,
    ServiceResolutionException,
)
from .interfaces.i_container import IContainer, Lifetime
from .interfaces.i_lifetime_manager import ILifetimeScope
from .interfaces.i_registration_builder import IRegistrationBuilder
from .lifetime.lifetime_manager import LifetimeManager

T = TypeVar("T")
logger = logging.getLogger(__name__)

_PRIMITIVE_TYPES: tuple[type, ...] = (
    bool,
    bytes,
    complex,
    dict,
    float,
    frozenset,
    int,
    list,
    set,
    str,
    tuple,
)
_UNSET = object()
_LEGACY_DI_MODULE: Optional[ModuleType] = None


def _resolve_current_scope_id() -> Optional[str]:
    """Return the current legacy adapter scope identifier if available."""

    global _LEGACY_DI_MODULE

    if _LEGACY_DI_MODULE is None:
        try:
            _LEGACY_DI_MODULE = importlib.import_module(
                "kaiju_guardians.core.dependency_injection"
            )
        except Exception:  # pragma: no cover - defensive
            return None

    get_scope = getattr(_LEGACY_DI_MODULE, "get_current_scope", None)
    if get_scope is None:
        return None

    scope = get_scope()
    if scope is None:
        return None

    return getattr(scope, "scope_id", None)


def _describe_service(service: Union[Type[Any], str]) -> str:
    """Return a readable identifier for diagnostics."""

    if isinstance(service, str):
        return service

    return getattr(
        service,
        "__qualname__",
        getattr(service, "__name__", repr(service)),
    )


class MasterContainer(IContainer):
    """Primary dependency injection container for the game."""

    def __init__(self, name: str = "master") -> None:
        self._name = name
        self._lifetime_manager = LifetimeManager()
        self._child_containers: Dict[str, IContainer] = {}
        self._parent_container: Optional[IContainer] = None

        self._resolution_stack: Dict[int, List[Union[Type[Any], str]]] = {}
        self._resolution_lock = threading.RLock()

        self._resolution_count = 0
        self._resolution_times: List[int] = []
        self._stats_lock = threading.RLock()

        self._service_descriptors: Dict[
            str,
            ServiceRegistrationDescriptor,
        ] = {}

        logger.info("MasterContainer '%s' initialized", name)
        self._register_core_services()

    # ------------------------------------------------------------------
    # Registration API

    def register(
        self,
        service_type: Union[Type[Any], str],
        implementation_type: Optional[Type[Any]] = None,
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> IRegistrationBuilder:
        if implementation_type is None:
            if isinstance(service_type, type):
                implementation_type = service_type
            else:
                raise ServiceResolutionException(
                    "Named registration requires explicit implementation",
                )

        descriptor = ServiceRegistrationDescriptor(
            service_type=service_type,
            implementation_type=implementation_type,
        )
        descriptor.lifetime = lifetime
        descriptor.name = name

        builder = RegistrationBuilder(self, descriptor)
        self._register_descriptor(descriptor)

        logger.debug(
            "Registered %s -> %s (%s)",
            _describe_service(service_type),
            _describe_service(implementation_type),
            lifetime.name,
        )

        return builder

    def register_factory(
        self,
        service_type: Union[Type[Any], str],
        factory: Callable[[], T],
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> IRegistrationBuilder:
        descriptor = ServiceRegistrationDescriptor(
            service_type=service_type,
            implementation_type=None,
        )
        descriptor.factory = factory
        descriptor.lifetime = lifetime
        descriptor.name = name

        builder = RegistrationBuilder(self, descriptor)
        self._register_descriptor(descriptor)

        logger.debug(
            "Registered factory for %s (%s)",
            _describe_service(service_type),
            lifetime.name,
        )

        return builder

    def register_singleton(
        self,
        service_type: Union[Type[Any], str],
        implementation: Optional[Union[Type[Any], Callable[[], Any], Any]] = None,
        name: Optional[str] = None,
    ) -> IRegistrationBuilder:
        if implementation is None and not isinstance(service_type, type):
            raise ServiceResolutionException(
                "Named singleton registration requires implementation",
            )

        if implementation is None:
            return self.register(
                service_type,
                lifetime=Lifetime.SINGLETON,
                name=name,
            )

        if inspect.isclass(implementation):
            return self.register(
                service_type,
                implementation_type=implementation,
                lifetime=Lifetime.SINGLETON,
                name=name,
            )

        if callable(implementation):
            factory = implementation  # type: ignore[assignment]
        else:
            instance = implementation

            def factory(instance: Any = instance) -> Any:
                return instance

        return self.register_factory(
            service_type,
            factory,  # type: ignore[arg-type]
            lifetime=Lifetime.SINGLETON,
            name=name,
        )

    # ------------------------------------------------------------------
    # Resolution API

    def resolve(
        self,
        service_type: Union[Type[Any], str],
        name: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> Any:
        start_time = time.perf_counter_ns()

        try:
            thread_id = threading.get_ident()

            with self._resolution_lock:
                if thread_id not in self._resolution_stack:
                    self._resolution_stack[thread_id] = []

                if service_type in self._resolution_stack[thread_id]:
                    chain = self._resolution_stack[thread_id] + [service_type]
                    raise CircularDependencyException(chain)

                self._resolution_stack[thread_id].append(service_type)

            try:
                instance = self._resolve_internal(service_type, name, parameters)

                resolution_time = time.perf_counter_ns() - start_time
                with self._stats_lock:
                    self._resolution_count += 1
                    self._resolution_times.append(resolution_time)
                    if len(self._resolution_times) > 1000:
                        self._resolution_times.pop(0)

                return instance

            finally:
                with self._resolution_lock:
                    stack = self._resolution_stack.get(thread_id)
                    if stack:
                        stack.pop()
                        if not stack:
                            del self._resolution_stack[thread_id]

        except ServiceNotFoundException:
            raise
        except Exception as exc:
            logger.error(
                "Failed to resolve %s: %s",
                _describe_service(service_type),
                exc,
            )
            raise

    def try_resolve(
        self,
        service_type: Union[Type[Any], str],
        name: Optional[str] = None,
    ) -> Optional[Any]:
        try:
            return self.resolve(service_type, name)
        except ServiceNotFoundException:
            return None

    def resolve_all(self, service_type: Union[Type[Any], str]) -> List[Any]:
        try:
            return [self.resolve(service_type)]
        except ServiceNotFoundException:
            return []

    def is_registered(
        self,
        service_type: Union[Type[Any], str],
        name: Optional[str] = None,
    ) -> bool:
        key = self._get_service_key(service_type, name)
        return key in self._service_descriptors

    def create_child_container(self, name: str) -> IContainer:
        child = MasterContainer(name)
        child.set_parent_container(self)
        self._child_containers[name] = child
        logger.debug("Created child container: %s", name)
        return child

    def set_parent_container(self, parent: Optional[IContainer]) -> None:
        self._parent_container = parent

    def create_scope(self, scope_id: Optional[str] = None) -> ILifetimeScope:
        return self._lifetime_manager.create_scope(scope_id)

    def dispose_scope(self, scope_id: str) -> None:
        self._lifetime_manager.dispose_scope(scope_id)

    # ------------------------------------------------------------------
    # Internal helpers

    def _resolve_internal(
        self,
        service_type: Union[Type[Any], str],
        name: Optional[str],
        parameters: Optional[Dict[str, Any]],
    ) -> Any:
        key = self._get_service_key(service_type, name)

        descriptor = self._service_descriptors.get(key)
        if descriptor is not None:
            return self._create_instance(descriptor, parameters)

        if self._parent_container:
            return self._parent_container.resolve(service_type, name, parameters)

        raise ServiceNotFoundException(service_type, self._name)

    def _create_instance(
        self,
        descriptor: ServiceRegistrationDescriptor,
        parameters: Optional[Dict[str, Any]],
    ) -> Any:
        if descriptor.factory is not None:
            factory = descriptor.factory
        else:
            factory = self._create_constructor_factory(descriptor, parameters)

        key = self._get_service_key(descriptor.service_type, descriptor.name)

        if descriptor.lifetime == Lifetime.SINGLETON:
            return self._lifetime_manager.get_singleton_instance(key, factory)
        if descriptor.lifetime == Lifetime.SCOPED:
            scope_id = _resolve_current_scope_id()
            try:
                return self._lifetime_manager.get_scoped_instance(
                    key,
                    factory,
                    scope_id=scope_id,
                )
            except RuntimeError as exc:
                raise ServiceResolutionException(str(exc)) from exc
        return self._lifetime_manager.get_transient_instance(factory)

    def _create_constructor_factory(
        self,
        descriptor: ServiceRegistrationDescriptor,
        parameters: Optional[Dict[str, Any]],
    ) -> Callable[[], Any]:
        implementation_type = descriptor.implementation_type
        if implementation_type is None:
            raise ServiceResolutionException(
                "No implementation type for "
                f"{_describe_service(descriptor.service_type)}",
            )

        type_hints = self._safe_get_type_hints(implementation_type.__init__)

        def factory() -> Any:
            kwargs: Dict[str, Any] = {}
            signature = inspect.signature(implementation_type.__init__)

            for param_name, param in signature.parameters.items():
                if param_name == "self":
                    continue

                if parameters and param_name in parameters:
                    kwargs[param_name] = parameters[param_name]
                    continue

                if param_name in descriptor.parameters:
                    kwargs[param_name] = descriptor.parameters[param_name]
                    continue

                param_type = type_hints.get(param_name, param.annotation)
                if param_type == inspect.Parameter.empty:
                    continue

                resolved_value = self._resolve_constructor_parameter(
                    param_type,
                    param,
                    implementation_type,
                )

                if resolved_value is not _UNSET:
                    kwargs[param_name] = resolved_value

            return implementation_type(**kwargs)

        return factory

    def _resolve_constructor_parameter(
        self,
        param_type: Any,
        param: inspect.Parameter,
        implementation_type: Type[Any],
    ) -> Any:
        default_available = param.default != inspect.Parameter.empty

        if ForwardRef is not None and isinstance(param_type, ForwardRef):
            param_type = self._resolve_forward_reference(
                param_type.__forward_arg__,
                implementation_type,
            )

        if isinstance(param_type, str):
            param_type = self._resolve_forward_reference(
                param_type,
                implementation_type,
            )

        origin = get_origin(param_type)
        if origin is Union:
            optional_value = self._resolve_optional_union(
                param_type,
                implementation_type,
            )
            if optional_value is not _UNSET:
                return optional_value
            if default_available:
                return param.default
            if type(None) in get_args(param_type):  # noqa: E721
                return None
            raise ServiceNotFoundException(
                param_type,
                "dependency of " + _describe_service(implementation_type),
            )

        if isinstance(param_type, type) and param_type in _PRIMITIVE_TYPES:
            if default_available:
                return param.default
            return param_type()

        try:
            return self.resolve(param_type)
        except ServiceNotFoundException as exc:
            if default_available:
                return param.default
            raise ServiceNotFoundException(
                param_type,
                "dependency of " + _describe_service(implementation_type),
            ) from exc

    def _resolve_optional_union(
        self,
        union_type: Any,
        implementation_type: Type[Any],
    ) -> Any:
        for candidate in get_args(union_type):
            if candidate is type(None):  # noqa: E721 - sentinel comparison
                continue
            try:
                return self.resolve(candidate)
            except ServiceNotFoundException:
                continue
        return _UNSET

    def _safe_get_type_hints(self, constructor: Callable[..., Any]) -> Dict[str, Any]:
        try:
            return get_type_hints(constructor)
        except NameError:
            return dict(getattr(constructor, "__annotations__", {}))

    def _resolve_forward_reference(
        self,
        type_name: str,
        implementation_type: Type[Any],
    ) -> Type[Any]:
        module_name = getattr(implementation_type, "__module__", None)
        if module_name:
            try:
                module = importlib.import_module(module_name)
                candidate = getattr(module, type_name, None)
                if isinstance(candidate, type):
                    return candidate
            except Exception:  # pragma: no cover - defensive
                logger.debug(
                    "Forward reference '%s' not found in module '%s'",
                    type_name,
                    module_name,
                )

        for descriptor in self._iter_descriptors():
            for candidate in (
                descriptor.service_type,
                descriptor.implementation_type,
            ):
                if isinstance(candidate, type) and candidate.__name__ == type_name:
                    return candidate

        raise ServiceResolutionException(
            "Could not resolve forward reference '"
            f"{type_name}' declared on "
            f"{_describe_service(implementation_type)}",
        )

    def _iter_descriptors(self) -> Iterable[ServiceRegistrationDescriptor]:
        yield from self._service_descriptors.values()
        parent = self._parent_container
        if isinstance(parent, MasterContainer):
            yield from parent._iter_descriptors()  # pylint: disable=protected-access

    def _register_descriptor(
        self,
        descriptor: ServiceRegistrationDescriptor,
    ) -> None:
        key = self._get_service_key(descriptor.service_type, descriptor.name)
        self._service_descriptors[key] = descriptor

    def _get_service_key(
        self,
        service_type: Union[Type[Any], str],
        name: Optional[str],
    ) -> str:
        if isinstance(service_type, str):
            base_key = f"named::{service_type}"
        else:
            module = getattr(service_type, "__module__", "unknown")
            qualname = getattr(service_type, "__qualname__", str(service_type))
            base_key = f"{module}.{qualname}"
        if name:
            return f"{base_key}#{name}"
        return base_key

    # ------------------------------------------------------------------
    # Diagnostics & statistics

    def get_performance_stats(self) -> Dict[str, Any]:
        with self._stats_lock:
            avg_time = (
                sum(self._resolution_times) / len(self._resolution_times)
                if self._resolution_times
                else 0.0
            )

            return {
                "container_name": self._name,
                "resolution_count": self._resolution_count,
                "average_resolution_time_ns": avg_time,
                "registered_services": len(self._service_descriptors),
                "child_containers": len(self._child_containers),
                "active_scopes": self._lifetime_manager.get_active_scopes(),
                "singleton_count": self._lifetime_manager.get_singleton_count(),
            }

    def get_registered_services(self) -> List[str]:
        return [
            _describe_service(descriptor.service_type)
            for descriptor in self._service_descriptors.values()
        ]

    # ------------------------------------------------------------------
    # Representation helpers

    def __repr__(self) -> str:
        return (
            "MasterContainer(name='{name}', services={services}, "
            "children={children})"
        ).format(
            name=self._name,
            services=len(self._service_descriptors),
            children=len(self._child_containers),
        )

    def _register_core_services(self) -> None:
        if not self.is_registered(ArtifactHelper):
            self.register(
                ArtifactHelper,
                ArtifactHelper,
                lifetime=Lifetime.SINGLETON,
            )
        self._register_settings_and_telemetry_services()

    def _register_settings_and_telemetry_services(self) -> None:
        telemetry_dir = Path("reports") / "ux" / "telemetry"

        if not self.is_registered(TelemetryExporter):
            self.register_singleton(
                TelemetryExporter,
                lambda: TelemetryExporter(telemetry_dir),
            )

        if not self.is_registered(SessionTracker):
            self.register_singleton(
                SessionTracker,
                lambda: SessionTracker(event_hook=self._log_session_event),
            )

        if not self.is_registered(UXTelemetryCollector):
            self.register_singleton(
                UXTelemetryCollector,
                self._build_ux_telemetry_collector,
            )

        if not self.is_registered(SettingsManager):
            self.register_singleton(
                SettingsManager,
                self._build_settings_manager,
            )

        if not self.is_registered(AccessibilityProfileService):
            self.register_singleton(
                AccessibilityProfileService,
                self._build_accessibility_profile_service,
            )

    def _build_ux_telemetry_collector(self) -> UXTelemetryCollector:
        tracker = self.resolve(SessionTracker)
        exporter = self.resolve(TelemetryExporter)
        return UXTelemetryCollector(tracker, exporter)

    def _build_settings_manager(self) -> SettingsManager:
        manager = SettingsManager()
        manager.add_change_listener(self._log_settings_event)
        return manager

    def _build_accessibility_profile_service(
        self,
    ) -> AccessibilityProfileService:
        manager = self.resolve(SettingsManager)
        return AccessibilityProfileService(manager)

    def _log_session_event(
        self,
        event_name: str,
        metric: UXSessionMetric,
    ) -> None:
        details = {
            "session_id": str(metric.session_id),
            "tester_id": str(metric.tester_id),
            "event": event_name,
            "duration_seconds": metric.duration_seconds,
            "menu_clicks": metric.menu_navigation_clicks,
        }
        logger.info("UX session event: %s", details)

    def _log_settings_event(self, event: SettingsEvent) -> None:
        summary: Dict[str, Any] = {}
        for key, value in event.details.items():
            if key == "profile" and isinstance(value, dict):
                summary["profile_keys"] = sorted(value.keys())
            else:
                summary[key] = str(value)

        summary.setdefault("timestamp", event.timestamp.isoformat())
        summary.setdefault("name", event.name)
        logger.info("SettingsManager event: %s", summary)
