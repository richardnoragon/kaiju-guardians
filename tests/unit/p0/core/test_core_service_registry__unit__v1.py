#!/usr/bin/env python3
"""
Comprehensive unit tests for the ServiceRegistry dependency injection system.

Tests cover all service lifecycles, thread safety, error conditions,
and performance characteristics to ensure robust operation in game
environments.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import json
import os
import threading
import time
from pathlib import Path
from typing import Optional, Protocol

import pytest

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.core.dependency_injection import (
    CircularDependencyError,
    ConcurrentServiceContainer,
    ServiceDescriptor,
    ServiceLifetime,
    ServiceRegistrationError,
    ServiceRegistry,
    ServiceResolutionError,
    get_current_scope,
    set_current_scope,
)
from kaiju_guardians.core.dependency_injection.compat import (
    ContainerMode,
    LegacyAdapterDiagnostics,
    LegacyServiceRegistryAdapter,
    resolve_container_mode,
)


# Test interfaces and implementations
class IAudioManager(Protocol):
    """Test audio manager interface."""

    def play_sound(self, sound_name: str) -> None: ...


class IEventDispatcher(Protocol):
    """Test event dispatcher interface."""

    def dispatch_event(self, event: str) -> None: ...


class IPuzzleFactory(Protocol):
    """Test puzzle factory interface."""

    def create_puzzle(self, puzzle_type: str) -> "IPuzzle": ...


class IPuzzle(Protocol):
    """Test puzzle interface."""

    def solve(self) -> bool: ...


class AudioManager:
    """Test audio manager implementation."""

    def __init__(self, event_dispatcher: Optional[IEventDispatcher] = None):
        self.event_dispatcher = event_dispatcher
        self.sounds_played = []

    def play_sound(self, sound_name: str) -> None:
        self.sounds_played.append(sound_name)
        if self.event_dispatcher:
            self.event_dispatcher.dispatch_event(f"sound_played:{sound_name}")


class EventDispatcher:
    """Test event dispatcher implementation."""

    def __init__(self):
        self.events = []

    def dispatch_event(self, event: str) -> None:
        self.events.append(event)


class PuzzleFactory:
    """Test puzzle factory implementation."""

    def __init__(self, audio_manager: IAudioManager):
        self.audio_manager = audio_manager
        self.puzzles_created = 0

    def create_puzzle(self, puzzle_type: str) -> "GravityPuzzle":
        self.puzzles_created += 1
        return GravityPuzzle(puzzle_type, self.audio_manager)


class GravityPuzzle:
    """Test puzzle implementation."""

    def __init__(self, puzzle_type: str, audio_manager: IAudioManager):
        self.puzzle_type = puzzle_type
        self.audio_manager = audio_manager
        self.solved = False

    def solve(self) -> bool:
        self.solved = True
        self.audio_manager.play_sound("puzzle_solved")
        return True


class DisposableService:
    """Test service with dispose method."""

    def __init__(self):
        self.disposed = False

    def dispose(self) -> None:
        self.disposed = True


class TestServiceRegistry:
    """Comprehensive test suite for ServiceRegistry."""

    def setup_method(self):
        """Set up test fixtures before each test."""
        self.registry, self.is_adapter = self._create_registry()

    def teardown_method(self):
        """Clean up after each test."""
        # Clear any active scopes
        set_current_scope(None)

    @staticmethod
    def _create_registry():
        mode = resolve_container_mode()
        if mode is ContainerMode.MASTER:
            return ServiceRegistry(), False

        adapter = LegacyServiceRegistryAdapter(
            enable_diagnostics=True,
            emit_deprecation_warning=False,
        )
        return adapter, True

    # Basic Registration Tests

    def test_register_singleton_basic(self):
        """Test basic singleton service registration."""
        self.registry.register_singleton(IAudioManager, AudioManager)

        # Verify service is registered
        descriptor = self.registry._services.get(IAudioManager)
        assert descriptor is not None
        assert descriptor.service_type == IAudioManager
        assert descriptor.implementation_type == AudioManager
        assert descriptor.lifetime == ServiceLifetime.SINGLETON

    def test_register_transient_basic(self):
        """Test basic transient service registration."""
        self.registry.register_transient(IAudioManager, AudioManager)

        descriptor = self.registry._services.get(IAudioManager)
        assert descriptor is not None
        assert descriptor.lifetime == ServiceLifetime.TRANSIENT

    def test_register_scoped_basic(self):
        """Test basic scoped service registration."""
        self.registry.register_scoped(IAudioManager, AudioManager)

        descriptor = self.registry._services.get(IAudioManager)
        assert descriptor is not None
        assert descriptor.lifetime == ServiceLifetime.SCOPED

    def test_register_factory_basic(self):
        """Test basic factory service registration."""

        def audio_factory():
            return AudioManager()

        self.registry.register_factory(
            IAudioManager, audio_factory, ServiceLifetime.SINGLETON
        )

        descriptor = self.registry._services.get(IAudioManager)
        assert descriptor is not None
        assert descriptor.factory_func == audio_factory
        assert descriptor.lifetime == ServiceLifetime.SINGLETON

    def test_register_named_service(self):
        """Test named service registration."""
        self.registry.register_singleton(IAudioManager, AudioManager, "main_audio")

        # Verify named registration
        descriptor = self.registry._named_services.get("main_audio")
        assert descriptor is not None
        assert descriptor.service_name == "main_audio"

    # Service Resolution Tests

    def test_resolve_singleton(self):
        """Test singleton service resolution."""
        self.registry.register_singleton(IAudioManager, AudioManager)

        # Resolve multiple times
        instance1 = self.registry.resolve(IAudioManager)
        instance2 = self.registry.resolve(IAudioManager)

        # Should be the same instance
        assert instance1 is instance2
        assert isinstance(instance1, AudioManager)

    def test_resolve_transient(self):
        """Test transient service resolution."""
        self.registry.register_transient(IAudioManager, AudioManager)

        # Resolve multiple times
        instance1 = self.registry.resolve(IAudioManager)
        instance2 = self.registry.resolve(IAudioManager)

        # Should be different instances
        assert instance1 is not instance2
        assert isinstance(instance1, AudioManager)
        assert isinstance(instance2, AudioManager)

    def test_resolve_scoped(self):
        """Test scoped service resolution."""
        self.registry.register_scoped(IAudioManager, AudioManager)

        with self.registry.create_scope() as scope:
            # Resolve multiple times within scope
            instance1 = self.registry.resolve(IAudioManager)
            instance2 = self.registry.resolve(IAudioManager)

            # Should be the same instance within scope
            assert instance1 is instance2
            assert isinstance(instance1, AudioManager)

        # New scope should create new instance
        with self.registry.create_scope():
            instance3 = self.registry.resolve(IAudioManager)
            assert instance3 is not instance1

    def test_resolve_by_name(self):
        """Test named service resolution."""
        self.registry.register_singleton(IAudioManager, AudioManager, "main_audio")

        instance = self.registry.resolve_by_name("main_audio")
        assert isinstance(instance, AudioManager)

    def test_resolve_factory(self):
        """Test factory service resolution."""
        call_count = 0

        def audio_factory():
            nonlocal call_count
            call_count += 1
            return AudioManager()

        self.registry.register_factory(
            IAudioManager, audio_factory, ServiceLifetime.TRANSIENT
        )

        instance1 = self.registry.resolve(IAudioManager)
        instance2 = self.registry.resolve(IAudioManager)

        assert call_count == 2  # Factory called twice for transient
        assert instance1 is not instance2

    # Dependency Injection Tests

    def test_automatic_dependency_injection(self):
        """Test automatic constructor dependency injection."""
        # Register dependencies
        self.registry.register_singleton(IEventDispatcher, EventDispatcher)
        self.registry.register_singleton(IAudioManager, AudioManager)
        self.registry.register_transient(IPuzzleFactory, PuzzleFactory)

        # Resolve service with dependencies
        puzzle_factory = self.registry.resolve(IPuzzleFactory)

        assert isinstance(puzzle_factory, PuzzleFactory)
        assert isinstance(puzzle_factory.audio_manager, AudioManager)

        # Test that dependencies work
        puzzle = puzzle_factory.create_puzzle("gravity")
        assert puzzle.solve()
        assert "puzzle_solved" in puzzle_factory.audio_manager.sounds_played

    def test_complex_dependency_chain(self):
        """Test complex multi-level dependency injection."""
        # Register services with dependency chain
        self.registry.register_singleton(IEventDispatcher, EventDispatcher)
        self.registry.register_singleton(IAudioManager, AudioManager)
        self.registry.register_transient(IPuzzleFactory, PuzzleFactory)

        # Resolve and verify entire chain works
        puzzle_factory = self.registry.resolve(IPuzzleFactory)
        puzzle = puzzle_factory.create_puzzle("temporal")

        # Verify the chain: PuzzleFactory -> AudioManager -> EventDispatcher
        assert puzzle.solve()
        audio_manager = puzzle_factory.audio_manager
        event_dispatcher = audio_manager.event_dispatcher

        assert isinstance(event_dispatcher, EventDispatcher)
        assert "sound_played:puzzle_solved" in event_dispatcher.events

    # Error Handling Tests

    def test_resolve_unregistered_service(self):
        """Test resolution of unregistered service raises error."""
        with pytest.raises(ServiceResolutionError):
            self.registry.resolve(IAudioManager)

    def test_resolve_named_unregistered_service(self):
        """Test resolution of unregistered named service raises error."""
        with pytest.raises(ServiceResolutionError):
            self.registry.resolve_by_name("nonexistent")

    def test_circular_dependency_detection(self):
        """Test circular dependency detection."""

        # Create circular dependency scenario
        class ServiceA:
            def __init__(self, service_b: "ServiceB"):
                pass

        class ServiceB:
            def __init__(self, service_a: ServiceA):
                pass

        self.registry.register_transient(ServiceA, ServiceA)
        self.registry.register_transient(ServiceB, ServiceB)

        with pytest.raises(CircularDependencyError):
            self.registry.resolve(ServiceA)

    def test_scoped_service_without_scope(self):
        """Test scoped service resolution without active scope."""
        self.registry.register_scoped(IAudioManager, AudioManager)

        with pytest.raises(ServiceResolutionError):
            self.registry.resolve(IAudioManager)

    def test_invalid_service_descriptor(self):
        """Test invalid service descriptor creation."""
        with pytest.raises(ServiceRegistrationError):
            ServiceDescriptor(
                service_type=IAudioManager,
                # Missing both implementation_type and factory_func
            )

        with pytest.raises(ServiceRegistrationError):
            ServiceDescriptor(
                service_type=IAudioManager,
                implementation_type=AudioManager,
                factory_func=lambda: AudioManager(),  # Both provided
            )

    # Thread Safety Tests

    def test_concurrent_singleton_resolution(self):
        """Test thread-safe singleton resolution."""
        self.registry.register_singleton(IAudioManager, AudioManager)

        instances = []
        errors = []

        def resolve_service():
            try:
                instance = self.registry.resolve(IAudioManager)
                instances.append(instance)
            except Exception as e:
                errors.append(e)

        # Create multiple threads resolving simultaneously
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=resolve_service)
            threads.append(thread)
            thread.start()

        # Wait for all threads
        for thread in threads:
            thread.join()

        # Verify no errors and all instances are the same
        assert len(errors) == 0
        assert len(instances) == 10
        assert all(instance is instances[0] for instance in instances)

    def test_concurrent_transient_resolution(self):
        """Test thread-safe transient resolution."""
        self.registry.register_transient(IAudioManager, AudioManager)

        instances = []
        errors = []

        def resolve_service():
            try:
                instance = self.registry.resolve(IAudioManager)
                instances.append(instance)
            except Exception as e:
                errors.append(e)

        threads = []
        for _ in range(10):
            thread = threading.Thread(target=resolve_service)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        # Verify no errors and all instances are different
        assert len(errors) == 0
        assert len(instances) == 10
        assert len(set(id(instance) for instance in instances)) == 10

    # Service Scope Tests

    def test_service_scope_lifecycle(self):
        """Test service scope creation and disposal."""
        scope = self.registry.create_scope("test_scope")

        assert scope.scope_id == "test_scope"
        assert not scope.is_disposed
        assert get_current_scope() is scope

        scope.dispose()
        assert scope.is_disposed

    def test_service_scope_context_manager(self):
        """Test service scope as context manager."""
        self.registry.register_scoped(DisposableService, DisposableService)

        service_instance = None
        with self.registry.create_scope():
            service_instance = self.registry.resolve(DisposableService)
            assert not service_instance.disposed

        # Service should be disposed after scope exit
        assert service_instance.disposed

    def test_multiple_scopes_isolation(self):
        """Test isolation between multiple scopes."""
        self.registry.register_scoped(IAudioManager, AudioManager)

        instance1 = None
        instance2 = None

        with self.registry.create_scope("scope1"):
            instance1 = self.registry.resolve(IAudioManager)

        with self.registry.create_scope("scope2"):
            instance2 = self.registry.resolve(IAudioManager)

        assert instance1 is not instance2

    # Performance and Statistics Tests

    def test_service_statistics(self):
        """Test service statistics collection."""
        # Register various services
        self.registry.register_singleton(IAudioManager, AudioManager)
        self.registry.register_transient(IEventDispatcher, EventDispatcher)
        self.registry.register_scoped(IPuzzleFactory, PuzzleFactory)

        # Resolve some services
        self.registry.resolve(IAudioManager)
        self.registry.resolve(IEventDispatcher)

        with self.registry.create_scope():
            self.registry.resolve(IPuzzleFactory)

        stats = self.registry.get_service_statistics()

        assert stats.total_services == 3
        assert stats.singleton_count == 1
        assert stats.transient_count == 1
        assert stats.scoped_count == 1
        assert stats.resolution_count >= 3
        assert stats.average_resolution_time_ns > 0

    def test_performance_benchmarking(self):
        """Test service resolution performance."""
        self.registry.register_singleton(IAudioManager, AudioManager)

        # Warm up
        self.registry.resolve(IAudioManager)

        # Benchmark resolution time
        start_time = time.perf_counter_ns()
        for _ in range(1000):
            self.registry.resolve(IAudioManager)
        end_time = time.perf_counter_ns()

        avg_time_ns = (end_time - start_time) / 1000

        # Should be very fast (target < 10ns, but allow more for test env)
        assert avg_time_ns < 1000  # 1 microsecond should be easily achievable

    def test_default_mode_prefers_adapter(self, monkeypatch):
        """The resolver defaults to adapter-backed mode when unset."""

        monkeypatch.delenv("KJ_DI_CONTAINER_MODE", raising=False)
        registry, is_adapter = self._create_registry()
        assert is_adapter
        assert isinstance(registry, LegacyServiceRegistryAdapter)

    def test_master_mode_override_available(self, monkeypatch):
        """Explicit master mode should bypass the adapter."""

        monkeypatch.setenv("KJ_DI_CONTAINER_MODE", "master")
        registry, is_adapter = self._create_registry()
        assert not is_adapter
        assert isinstance(registry, ServiceRegistry)

    # Integration Tests

    def test_game_system_integration(self):
        """Test integration with simulated game systems."""
        # Register game services
        self.registry.register_singleton(IEventDispatcher, EventDispatcher)
        self.registry.register_singleton(IAudioManager, AudioManager)
        self.registry.register_transient(IPuzzleFactory, PuzzleFactory)

        # Simulate game initialization
        event_dispatcher = self.registry.resolve(IEventDispatcher)
        audio_manager = self.registry.resolve(IAudioManager)

        # Simulate game session
        with self.registry.create_scope("game_session"):
            puzzle_factory = self.registry.resolve(IPuzzleFactory)

            # Create and solve puzzles
            for puzzle_type in ["gravity", "temporal", "light"]:
                puzzle = puzzle_factory.create_puzzle(puzzle_type)
                puzzle.solve()

            # Verify game state
            assert puzzle_factory.puzzles_created == 3
            assert len(audio_manager.sounds_played) == 3
            assert len(event_dispatcher.events) == 3

    def test_factory_with_complex_dependencies(self):
        """Test factory registration with complex dependency resolution."""
        self.registry.register_singleton(IEventDispatcher, EventDispatcher)

        def complex_audio_factory():
            # Factory can resolve other services
            dispatcher = self.registry.resolve(IEventDispatcher)
            return AudioManager(dispatcher)

        self.registry.register_factory(
            IAudioManager, complex_audio_factory, ServiceLifetime.SINGLETON
        )

        audio_manager = self.registry.resolve(IAudioManager)
        assert isinstance(audio_manager, AudioManager)
        assert isinstance(audio_manager.event_dispatcher, EventDispatcher)


class TestConcurrentServiceContainer:
    """Test suite for ConcurrentServiceContainer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.container = ConcurrentServiceContainer()

    def test_basic_operations(self):
        """Test basic container operations."""
        # Test set and get
        self.container.set("key1", "value1")
        assert self.container.get("key1") == "value1"
        assert self.container.get("nonexistent", "default") == "default"

        # Test contains
        assert self.container.contains("key1")
        assert not self.container.contains("nonexistent")

        # Test remove
        assert self.container.remove("key1")
        assert not self.container.remove("nonexistent")
        assert not self.container.contains("key1")

    def test_concurrent_access(self):
        """Test concurrent read/write operations."""
        errors = []

        def writer():
            try:
                for i in range(100):
                    self.container.set(f"key_{i}", f"value_{i}")
            except Exception as e:
                errors.append(e)

        def reader():
            try:
                for i in range(100):
                    value = self.container.get(f"key_{i}", "default")
                    # Value should be either the expected value or default
                    assert value in [f"value_{i}", "default"]
            except Exception as e:
                errors.append(e)

        # Start concurrent threads
        threads = []
        for _ in range(5):
            threads.append(threading.Thread(target=writer))
            threads.append(threading.Thread(target=reader))

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        assert len(errors) == 0

    def test_statistics(self):
        """Test container statistics."""
        stats = self.container.get_stats()
        initial_reads = stats["read_count"]
        initial_writes = stats["write_count"]

        self.container.set("test", "value")
        self.container.get("test")

        stats = self.container.get_stats()
        assert stats["write_count"] > initial_writes
        assert stats["read_count"] > initial_reads
        assert stats["size"] >= 1


class TestLegacyAdapterDiagnosticsBehavior:
    """Runtime diagnostics coverage for the legacy adapter."""

    def _build_adapter(
        self,
        helper: ArtifactHelper,
        monkeypatch: pytest.MonkeyPatch,
        *,
        diag_value: str,
    ) -> LegacyServiceRegistryAdapter:
        monkeypatch.setenv("KJ_DIAG_ENABLE", diag_value)
        return LegacyServiceRegistryAdapter(
            artifact_helper=helper,
            enable_diagnostics=True,
            emit_deprecation_warning=False,
        )

    def test_emit_diagnostics_generates_artifact(self, tmp_path, monkeypatch):
        base_dir = tmp_path / "reports"
        helper = ArtifactHelper(base_directory=base_dir)
        adapter = self._build_adapter(helper, monkeypatch, diag_value="1")
        adapter.register_singleton(IAudioManager, AudioManager)

        adapter.resolve(IAudioManager)

        metadata = adapter.get_last_artifact_metadata()
        assert metadata is not None

        payload = json.loads(metadata.path.read_text(encoding="utf-8"))
        assert isinstance(payload, list)
        assert payload
        assert {
            "service_type",
            "implementation_type",
            "service_name",
            "lifetime",
            "dependencies",
        }.issubset(payload[0].keys())

        diagnostics_entries = adapter.iter_legacy_diagnostics()
        assert diagnostics_entries
        latest = diagnostics_entries[-1]
        assert isinstance(latest, LegacyAdapterDiagnostics)
        assert latest.diagnostics_enabled is True
        assert "singleton_cache_miss" in latest.warnings
        assert latest.artifact_path == str(metadata.path)
        assert latest.artifact_checksum == metadata.checksum

        diagnostics_dict = latest.to_dict()
        assert diagnostics_dict["diagnosticsEnabled"] is True
        assert diagnostics_dict["artifactPath"] == str(metadata.path)

    def test_diagnostics_disabled_skips_artifact(self, tmp_path, monkeypatch):
        base_dir = tmp_path / "reports"
        helper = ArtifactHelper(base_directory=base_dir)
        adapter = self._build_adapter(helper, monkeypatch, diag_value="0")
        adapter.register_singleton(IAudioManager, AudioManager)

        adapter.resolve(IAudioManager)

        assert adapter.get_last_artifact_metadata() is None

        diagnostics_entries = adapter.iter_legacy_diagnostics()
        assert diagnostics_entries
        latest = diagnostics_entries[-1]
        assert not latest.diagnostics_enabled
        assert "diagnostics_disabled_via_toggle" in latest.warnings
        assert latest.artifact_path is None

        emitted = (
            list(base_dir.rglob("service_graph_*.json")) if base_dir.exists() else []
        )
        assert not emitted


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
