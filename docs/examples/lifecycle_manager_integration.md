# LifecycleManager Integration Examples
## Kaiju Guardians: Earth's Protectors - Real-World Usage Scenarios

> **Document Version**: 1.0  
> **Last Updated**: 2025-08-10  
> **Examples**: Production-Ready Integration Patterns

---

## 🎯 Overview

This document provides comprehensive, real-world examples of integrating the LifecycleManager with the Kaiju Guardians game systems. These examples demonstrate practical usage patterns, best practices, and advanced scenarios for production game development.

---

## 📋 Example 1: Basic Game Application Lifecycle

### Complete Game Startup and Shutdown

```python
#!/usr/bin/env python3
"""
Basic game application lifecycle example.
Demonstrates fundamental LifecycleManager usage with core game systems.
"""

from typing import Protocol
import time
import logging

from src.kaiju_guardians.core.dependency_injection import ServiceRegistry
from src.kaiju_guardians.core.lifecycle_manager import (
    LifecycleManager, ServiceStartupPriority, ILifecycleAware,
    IStartupService, IShutdownService, LifecyclePhase
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Game service interfaces
class IEventDispatcher(Protocol):
    def dispatch(self, event_type: str, data: dict) -> None: ...
    def subscribe(self, event_type: str, handler: callable) -> None: ...

class IAudioManager(Protocol):
    def play_sound_effect(self, sound_name: str) -> None: ...
    def play_background_music(self, track_name: str) -> None: ...
    def set_volume(self, volume: float) -> None: ...

class IInputManager(Protocol):
    def get_input_state(self) -> dict: ...
    def register_key_handler(self, key: str, handler: callable) -> None: ...

class IGameEngine(Protocol):
    def update(self, delta_time: float) -> None: ...
    def render(self) -> None: ...

# Service implementations
class EventDispatcher(ILifecycleAware):
    def __init__(self):
        self.subscribers = {}
        self.event_history = []
        logger.info("EventDispatcher created")
    
    def dispatch(self, event_type: str, data: dict) -> None:
        logger.debug(f"Dispatching event: {event_type}")
        self.event_history.append({"type": event_type, "data": data, "timestamp": time.time()})
        
        if event_type in self.subscribers:
            for handler in self.subscribers[event_type]:
                try:
                    handler(data)
                except Exception as e:
                    logger.error(f"Error in event handler: {e}")
    
    def subscribe(self, event_type: str, handler: callable) -> None:
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)
        logger.debug(f"Subscribed to event: {event_type}")
    
    def on_startup(self) -> None:
        logger.info("EventDispatcher startup complete")
        self.dispatch("system_ready", {"system": "EventDispatcher"})
    
    def on_shutdown(self) -> None:
        logger.info("EventDispatcher shutting down")
        self.dispatch("system_shutdown", {"system": "EventDispatcher"})

class AudioManager(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.current_volume = 1.0
        self.current_music = None
        self.sound_effects_played = []
        self.initialized = False
        logger.info("AudioManager created")
    
    def initialize(self) -> bool:
        logger.info("Initializing audio system...")
        # Simulate audio system initialization
        time.sleep(0.1)  # Simulate initialization time
        self.initialized = True
        return True
    
    def start(self) -> bool:
        if not self.initialized:
            return False
        logger.info("Starting audio system...")
        return True
    
    def is_healthy(self) -> bool:
        return self.initialized
    
    def play_sound_effect(self, sound_name: str) -> None:
        if self.initialized:
            logger.debug(f"Playing sound effect: {sound_name}")
            self.sound_effects_played.append(sound_name)
            self.event_dispatcher.dispatch("sound_played", {"sound": sound_name})
    
    def play_background_music(self, track_name: str) -> None:
        if self.initialized:
            logger.info(f"Playing background music: {track_name}")
            self.current_music = track_name
            self.event_dispatcher.dispatch("music_changed", {"track": track_name})
    
    def set_volume(self, volume: float) -> None:
        self.current_volume = max(0.0, min(1.0, volume))
        logger.debug(f"Volume set to: {self.current_volume:.1%}")
    
    def on_startup(self) -> None:
        logger.info("AudioManager startup complete")
        self.play_background_music("main_theme")
    
    def on_shutdown(self) -> None:
        logger.info("AudioManager shutting down")
        self.current_music = None
    
    def stop(self) -> bool:
        logger.info("Stopping audio system...")
        return True
    
    def cleanup(self) -> None:
        logger.info("Cleaning up audio resources...")
        self.initialized = False
        self.sound_effects_played.clear()

class InputManager(ILifecycleAware, IStartupService):
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.key_handlers = {}
        self.input_state = {}
        self.initialized = False
        logger.info("InputManager created")
    
    def initialize(self) -> bool:
        logger.info("Initializing input system...")
        self.initialized = True
        return True
    
    def start(self) -> bool:
        if not self.initialized:
            return False
        logger.info("Starting input system...")
        return True
    
    def is_healthy(self) -> bool:
        return self.initialized
    
    def get_input_state(self) -> dict:
        return self.input_state.copy()
    
    def register_key_handler(self, key: str, handler: callable) -> None:
        self.key_handlers[key] = handler
        logger.debug(f"Registered key handler for: {key}")
    
    def on_startup(self) -> None:
        logger.info("InputManager startup complete")
        # Register default key handlers
        self.register_key_handler("ESC", lambda: self.event_dispatcher.dispatch("quit_requested", {}))

class GameEngine(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, audio_manager: IAudioManager, input_manager: IInputManager, event_dispatcher: IEventDispatcher):
        self.audio_manager = audio_manager
        self.input_manager = input_manager
        self.event_dispatcher = event_dispatcher
        self.running = False
        self.frame_count = 0
        logger.info("GameEngine created")
    
    def initialize(self) -> bool:
        logger.info("Initializing game engine...")
        # Subscribe to quit events
        self.event_dispatcher.subscribe("quit_requested", self._on_quit_requested)
        return True
    
    def start(self) -> bool:
        logger.info("Starting game engine...")
        self.running = True
        return True
    
    def is_healthy(self) -> bool:
        return self.running
    
    def update(self, delta_time: float) -> None:
        if self.running:
            # Simulate game logic update
            self.frame_count += 1
            
            # Trigger some audio events occasionally
            if self.frame_count % 300 == 0:  # Every 5 seconds at 60 FPS
                self.audio_manager.play_sound_effect("ambient_sound")
    
    def render(self) -> None:
        if self.running:
            # Simulate rendering
            pass
    
    def on_startup(self) -> None:
        logger.info("GameEngine startup complete - Game is ready!")
        self.event_dispatcher.dispatch("game_ready", {"frame_count": self.frame_count})
    
    def on_shutdown(self) -> None:
        logger.info("GameEngine shutting down")
        self.running = False
    
    def stop(self) -> bool:
        logger.info("Stopping game engine...")
        self.running = False
        return True
    
    def cleanup(self) -> None:
        logger.info("Cleaning up game engine...")
        self.frame_count = 0
    
    def _on_quit_requested(self, data: dict) -> None:
        logger.info("Quit requested - stopping game engine")
        self.running = False

def example_1_basic_game_lifecycle():
    """
    Example 1: Basic Game Application Lifecycle
    
    Demonstrates:
    - Service registration with dependencies
    - Lifecycle management with priorities
    - Proper startup and shutdown sequences
    - Event-driven communication between services
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 1: Basic Game Application Lifecycle")
    print("=" * 60)
    
    # Create service registry and lifecycle manager
    registry = ServiceRegistry()
    lifecycle_manager = LifecycleManager(registry)
    
    # Register services with the registry (for dependency injection)
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)
    registry.register_singleton(IInputManager, InputManager)
    registry.register_singleton(IGameEngine, GameEngine)
    
    # Register services for lifecycle management with priorities and dependencies
    lifecycle_manager.register_startup_service(
        IEventDispatcher,
        priority=ServiceStartupPriority.CRITICAL,
        required=True,
        startup_timeout=10.0
    )
    
    lifecycle_manager.register_startup_service(
        IAudioManager,
        priority=ServiceStartupPriority.HIGH,
        dependencies=[IEventDispatcher],
        required=True,
        startup_timeout=30.0
    )
    
    lifecycle_manager.register_startup_service(
        IInputManager,
        priority=ServiceStartupPriority.HIGH,
        dependencies=[IEventDispatcher],
        required=True,
        startup_timeout=15.0
    )
    
    lifecycle_manager.register_startup_service(
        IGameEngine,
        priority=ServiceStartupPriority.NORMAL,
        dependencies=[IAudioManager, IInputManager, IEventDispatcher],
        required=True,
        startup_timeout=45.0
    )
    
    # Register shutdown hooks
    def save_game_state():
        logger.info("Saving game state...")
    
    def cleanup_temp_files():
        logger.info("Cleaning up temporary files...")
    
    lifecycle_manager.register_shutdown_hook(save_game_state, priority=10)
    lifecycle_manager.register_shutdown_hook(cleanup_temp_files, priority=5)
    
    # Start the application
    print("\n🚀 Starting game application...")
    startup_success = lifecycle_manager.start_application(timeout=60.0)
    
    if startup_success:
        print("✅ Application started successfully!")
        
        # Get startup statistics
        startup_time = lifecycle_manager.get_startup_time()
        print(f"📊 Startup completed in {startup_time:.2f} seconds")
        
        # Show service status
        service_status = lifecycle_manager.get_service_status()
        print("\n📋 Service Status:")
        for service_type, status in service_status.items():
            print(f"  {service_type.__name__}: {status}")
        
        # Simulate game running
        print("\n🎮 Game is running...")
        game_engine = registry.resolve(IGameEngine)
        
        # Run for a few seconds
        start_time = time.time()
        frame_time = 1.0 / 60.0  # 60 FPS
        
        while lifecycle_manager.is_running() and (time.time() - start_time) < 3.0:
            game_engine.update(frame_time)
            game_engine.render()
            time.sleep(frame_time)
        
        # Get runtime statistics
        stats = lifecycle_manager.get_statistics()
        print(f"\n📈 Runtime Statistics:")
        print(f"  Uptime: {stats.uptime_seconds:.1f} seconds")
        print(f"  Services started: {stats.services_started}")
        print(f"  Error count: {stats.error_count}")
        
        # Shutdown the application
        print("\n🛑 Shutting down application...")
        shutdown_success = lifecycle_manager.shutdown_application(timeout=30.0)
        
        if shutdown_success:
            print("✅ Application shutdown completed successfully!")
        else:
            print("❌ Application shutdown had issues")
            error = lifecycle_manager.get_last_error()
            if error:
                print(f"Last error: {error}")
    
    else:
        print("❌ Application startup failed!")
        error = lifecycle_manager.get_last_error()
        if error:
            print(f"Startup error: {error}")

if __name__ == "__main__":
    example_1_basic_game_lifecycle()
```

---

## 📋 Example 2: Advanced Service Management with Health Monitoring

### Services with Health Checks and Automatic Restart

```python
#!/usr/bin/env python3
"""
Advanced service management example.
Demonstrates health monitoring, automatic restart, and error recovery.
"""

import random
import threading
from typing import Protocol, Optional

class INetworkManager(Protocol):
    def connect(self) -> bool: ...
    def disconnect(self) -> None: ...
    def send_data(self, data: dict) -> bool: ...
    def is_connected(self) -> bool: ...

class IAnalyticsService(Protocol):
    def track_event(self, event_name: str, properties: dict) -> None: ...
    def flush_events(self) -> bool: ...

class NetworkManager(ILifecycleAware, IStartupService, IShutdownService):
    """Network manager with simulated connection issues for health monitoring demo."""
    
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.connected = False
        self.connection_attempts = 0
        self.max_connection_attempts = 3
        self.health_check_failures = 0
        logger.info("NetworkManager created")
    
    def initialize(self) -> bool:
        logger.info("Initializing network manager...")
        return True
    
    def start(self) -> bool:
        logger.info("Starting network manager...")
        return self.connect()
    
    def connect(self) -> bool:
        self.connection_attempts += 1
        logger.info(f"Attempting network connection (attempt {self.connection_attempts})...")
        
        # Simulate connection success/failure
        if self.connection_attempts <= self.max_connection_attempts:
            # Simulate 70% success rate
            success = random.random() < 0.7
            if success:
                self.connected = True
                self.health_check_failures = 0
                logger.info("Network connection established")
                self.event_dispatcher.dispatch("network_connected", {})
                return True
            else:
                logger.warning("Network connection failed")
                return False
        else:
            logger.error("Max connection attempts exceeded")
            return False
    
    def disconnect(self) -> None:
        if self.connected:
            self.connected = False
            logger.info("Network disconnected")
            self.event_dispatcher.dispatch("network_disconnected", {})
    
    def send_data(self, data: dict) -> bool:
        if not self.connected:
            return False
        
        # Simulate occasional send failures
        success = random.random() < 0.9
        if success:
            logger.debug(f"Data sent: {data}")
            return True
        else:
            logger.warning("Failed to send data")
            return False
    
    def is_connected(self) -> bool:
        return self.connected
    
    def is_healthy(self) -> bool:
        """Health check with simulated intermittent failures."""
        if not self.connected:
            return False
        
        # Simulate health check failures
        healthy = random.random() < 0.85  # 85% success rate
        if not healthy:
            self.health_check_failures += 1
            logger.warning(f"Network health check failed (failure #{self.health_check_failures})")
        else:
            self.health_check_failures = 0
        
        return healthy
    
    def on_startup(self) -> None:
        logger.info("NetworkManager startup complete")
    
    def on_shutdown(self) -> None:
        logger.info("NetworkManager shutting down")
        self.disconnect()
    
    def stop(self) -> bool:
        logger.info("Stopping network manager...")
        self.disconnect()
        return True
    
    def cleanup(self) -> None:
        logger.info("Cleaning up network resources...")
        self.connected = False
        self.connection_attempts = 0
        self.health_check_failures = 0

class AnalyticsService(ILifecycleAware, IStartupService, IShutdownService):
    """Analytics service that depends on network connectivity."""
    
    def __init__(self, network_manager: INetworkManager, event_dispatcher: IEventDispatcher):
        self.network_manager = network_manager
        self.event_dispatcher = event_dispatcher
        self.event_queue = []
        self.initialized = False
        self.flush_timer: Optional[threading.Timer] = None
        logger.info("AnalyticsService created")
    
    def initialize(self) -> bool:
        logger.info("Initializing analytics service...")
        self.initialized = True
        return True
    
    def start(self) -> bool:
        if not self.initialized:
            return False
        
        logger.info("Starting analytics service...")
        # Start periodic flush timer
        self._schedule_flush()
        return True
    
    def is_healthy(self) -> bool:
        # Analytics service is healthy if it's initialized and network is available
        return self.initialized and self.network_manager.is_connected()
    
    def track_event(self, event_name: str, properties: dict) -> None:
        if self.initialized:
            event_data = {
                "event": event_name,
                "properties": properties,
                "timestamp": time.time()
            }
            self.event_queue.append(event_data)
            logger.debug(f"Tracked event: {event_name}")
    
    def flush_events(self) -> bool:
        if not self.event_queue:
            return True
        
        if not self.network_manager.is_connected():
            logger.warning("Cannot flush events - network not connected")
            return False
        
        logger.info(f"Flushing {len(self.event_queue)} analytics events...")
        
        # Simulate sending events
        for event in self.event_queue:
            if not self.network_manager.send_data(event):
                logger.warning("Failed to send analytics event")
                return False
        
        self.event_queue.clear()
        logger.info("Analytics events flushed successfully")
        return True
    
    def _schedule_flush(self) -> None:
        """Schedule periodic event flushing."""
        if self.initialized:
            self.flush_events()
            self.flush_timer = threading.Timer(10.0, self._schedule_flush)  # Flush every 10 seconds
            self.flush_timer.start()
    
    def on_startup(self) -> None:
        logger.info("AnalyticsService startup complete")
        self.track_event("application_started", {"version": "1.0.0"})
    
    def on_shutdown(self) -> None:
        logger.info("AnalyticsService shutting down")
        self.track_event("application_shutdown", {"uptime": time.time()})
        self.flush_events()  # Final flush
    
    def stop(self) -> bool:
        logger.info("Stopping analytics service...")
        if self.flush_timer:
            self.flush_timer.cancel()
        return True
    
    def cleanup(self) -> None:
        logger.info("Cleaning up analytics resources...")
        self.event_queue.clear()
        self.initialized = False

def example_2_advanced_service_management():
    """
    Example 2: Advanced Service Management with Health Monitoring
    
    Demonstrates:
    - Services with health checks
    - Automatic service restart on health failure
    - Optional services that don't block startup
    - Network-dependent services
    - Error recovery mechanisms
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Advanced Service Management")
    print("=" * 60)
    
    # Create service registry and lifecycle manager
    registry = ServiceRegistry()
    lifecycle_manager = LifecycleManager(registry)
    
    # Register services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(INetworkManager, NetworkManager)
    registry.register_singleton(IAnalyticsService, AnalyticsService)
    
    # Register for lifecycle management
    lifecycle_manager.register_startup_service(
        IEventDispatcher,
        priority=ServiceStartupPriority.CRITICAL,
        required=True
    )
    
    # Network manager - required but with retry logic
    lifecycle_manager.register_startup_service(
        INetworkManager,
        priority=ServiceStartupPriority.HIGH,
        dependencies=[IEventDispatcher],
        required=True,  # Required for this example
        startup_timeout=20.0
    )
    
    # Analytics service - optional, depends on network
    lifecycle_manager.register_startup_service(
        IAnalyticsService,
        priority=ServiceStartupPriority.LOW,
        dependencies=[INetworkManager, IEventDispatcher],
        required=False,  # Optional service
        startup_timeout=15.0
    )
    
    # Add event listener to monitor network events
    class NetworkEventListener:
        def __init__(self):
            self.connection_events = []
        
        def on_network_connected(self, data: dict) -> None:
            logger.info("🌐 Network connection established!")
            self.connection_events.append(("connected", time.time()))
        
        def on_network_disconnected(self, data: dict) -> None:
            logger.warning("🌐 Network connection lost!")
            self.connection_events.append(("disconnected", time.time()))
    
    # Start the application
    print("\n🚀 Starting application with health monitoring...")
    startup_success = lifecycle_manager.start_application(timeout=60.0)
    
    if startup_success:
        print("✅ Application started successfully!")
        
        # Set up network event monitoring
        event_dispatcher = registry.resolve(IEventDispatcher)
        network_listener = NetworkEventListener()
        event_dispatcher.subscribe("network_connected", network_listener.on_network_connected)
        event_dispatcher.subscribe("network_disconnected", network_listener.on_network_disconnected)
        
        # Get services
        network_manager = registry.resolve(INetworkManager)
        analytics_service = registry.resolve(IAnalyticsService)
        
        # Simulate application running with health monitoring
        print("\n🔍 Running with health monitoring...")
        print("(Health checks will run automatically in the background)")
        
        # Track some analytics events
        analytics_service.track_event("user_action", {"action": "game_started"})
        analytics_service.track_event("user_action", {"action": "level_loaded", "level": 1})
        
        # Run for a while to see health monitoring in action
        start_time = time.time()
        while lifecycle_manager.is_running() and (time.time() - start_time) < 15.0:
            # Simulate some network activity
            if network_manager.is_connected():
                network_manager.send_data({"type": "heartbeat", "timestamp": time.time()})
            
            # Track occasional events
            if random.random() < 0.1:  # 10% chance per iteration
                analytics_service.track_event("user_action", {"action": "random_event"})
            
            time.sleep(1.0)  # Check every second
            
            # Show current service status
            if int(time.time() - start_time) % 5 == 0:  # Every 5 seconds
                service_status = lifecycle_manager.get_service_status()
                print(f"\n📊 Service Status (t={int(time.time() - start_time)}s):")
                for service_type, status in service_status.items():
                    print(f"  {service_type.__name__}: {status}")
        
        # Show final statistics
        stats = lifecycle_manager.get_statistics()
        print(f"\n📈 Final Statistics:")
        print(f"  Uptime: {stats.uptime_seconds:.1f} seconds")
        print(f"  Services started: {stats.services_started}")
        print(f"  Services restarted: {stats.services_restarted}")
        print(f"  Error count: {stats.error_count}")
        
        # Show network events
        print(f"\n🌐 Network Events:")
        for event_type, timestamp in network_listener.connection_events:
            print(f"  {event_type} at {timestamp:.1f}")
        
        # Shutdown
        print("\n🛑 Shutting down application...")
        lifecycle_manager.shutdown_application()
        print("✅ Shutdown complete!")
    
    else:
        print("❌ Application startup failed!")
        error = lifecycle_manager.get_last_error()
        if error:
            print(f"Error: {error}")

if __name__ == "__main__":
    example_2_advanced_service_management()
```

---

## 📋 Example 3: Event-Driven Lifecycle Integration

### Comprehensive Event System Integration

```python
#!/usr/bin/env python3
"""
Event-driven lifecycle integration example.
Demonstrates comprehensive event system integration with lifecycle management.
"""

from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class GameEvent:
    """Game-specific event data structure."""
    event_type: str
    source: str
    data: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)

class IGameEventDispatcher(Protocol):
    def dispatch_game_event(self, event: GameEvent) -> None: ...
    def subscribe_to_game_events(self, event_type: str, handler: callable) -> None: ...

class GameEventDispatcher(ILifecycleAware, IStartupService):
    """Enhanced event dispatcher with game-specific events."""
    
    def __init__(self, base_dispatcher: IEventDispatcher):
        self.base_dispatcher = base_dispatcher
        self.game_event_handlers = {}
        self.event_history: List[GameEvent] = []
        self.initialized = False
        logger.info("GameEventDispatcher created")
    
    def initialize(self) -> bool:
        logger.info("Initializing game event dispatcher...")
        self.initialized = True
        return True
    
    def start(self) -> bool:
        if not self.initialized:
            return False
        
        logger.info("Starting game event dispatcher...")
        # Subscribe to lifecycle events
        self.base_dispatcher.subscribe("system_ready", self._on_system_ready)
        self.base_dispatcher.subscribe("system_shutdown", self._on_system_shutdown)
        return True
    
    def is_healthy(self) -> bool:
        return self.initialized
    
    def dispatch_game_event(self, event: GameEvent) -> None:
        if not self.initialized:
            return
        
        logger.debug(f"Dispatching game event: {event.event_type} from {event.source}")
        self.event_history.append(event)
        
        # Notify game event handlers
        if event.event_type in self.game_event_handlers:
            for handler in self.game_event_handlers[event.event_type]:
                try:
                    handler(event)
                except Exception as e:
                    logger.error(f"Error in game event handler: {e}")
        
        # Also dispatch through base event system
        self.base_dispatcher.dispatch(f"game_{event.event_type}", {
            "source": event.source,
            "data": event.data,
            "timestamp": event.timestamp
        })
    
    def subscribe_to_game_events(self, event_type: str, handler: callable) -> None:
        if event_type not in self.game_event_handlers:
            self.game_event_handlers[event_type] = []
        self.game_event_handlers[event_type].append(handler)
        logger.debug(f"Subscribed to game event: {event_type}")
    
    def on_startup(self) -> None:
        logger.info("GameEventDispatcher startup complete")
        self.dispatch_game_event(GameEvent(
            event_type="dispatcher_ready",
            source="GameEventDispatcher",
            data={"handlers_count": len(self.game_event_handlers)}
        ))
    
    def _on_system_ready(self, data: dict) -> None:
        system_name = data.get("system", "unknown")
        self.dispatch_game_event(GameEvent(
            event_type="system_online",
            source="LifecycleManager",
            data={"system": system_name}
        ))
    
    def _on_system_shutdown(self, data: dict) -> None:
        system_name = data.get("system", "unknown")
        self.dispatch_game_event(GameEvent(
            event_type="system_offline",
            source="LifecycleManager",
            data={"system": system_name}
        ))

class GameLifecycleMonitor(ILifecycleListener):
    """Comprehensive lifecycle monitor with event tracking."""
    
    def __init__(self, game_event_dispatcher: IGameEventDispatcher):
        self.game_event_dispatcher = game_event_dispatcher
        self.lifecycle_events: List[LifecycleEvent] = []
        self.phase_transitions: List[tuple] = []
        self.startup_metrics = {}
        logger.info("GameLifecycleMonitor created")
    
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        self.lifecycle_events.append(event)
        
        if event.phase == LifecyclePhase.INITIALIZING:
            logger.info("🔄 Application initialization started")
            self.startup_metrics["init_start"] = event.timestamp
        
        elif event.phase == LifecyclePhase.STARTING:
            logger.info("🚀 Application startup phase began")
            self.startup_metrics["startup_start"] = event.timestamp
        
        elif event.phase == LifecyclePhase.RUNNING:
            logger.info("✅ Application is now running!")
            self.startup_metrics["running_start"] = event.timestamp
            
            # Calculate startup phases
            if "init_start" in self.startup_metrics:
                init_time = self.startup_metrics["startup_start"] - self.startup_metrics["init_start"]
                startup_time = self.startup_metrics["running_start"] - self.startup_metrics["startup_start"]
                total_time = self.startup_metrics["running_start"] - self.startup_metrics["init_start"]
                
                logger.info(f"📊 Startup Metrics:")
                logger.info(f"  