# 🎯 Event System Integration Guide
## Kaiju Guardians: Earth's Protectors - Complete Integration Examples

> **Document Version**: 1.0  
> **Guide Date**: 2025-08-10  
> **Status**: Complete Integration Examples  
> **Audience**: Developers, System Architects

---

## 📋 Table of Contents

- [🎯 Event System Integration Guide](#-event-system-integration-guide)
  - [Kaiju Guardians: Earth's Protectors - Complete Integration Examples](#kaiju-guardians-earths-protectors---complete-integration-examples)
  - [📋 Table of Contents](#-table-of-contents)
  - [🚀 Quick Start Guide](#-quick-start-guide)
    - [5-Minute Setup](#5-minute-setup)
  - [🔄 Advanced Patterns](#-advanced-patterns)
    - [Event Filtering Pattern](#event-filtering-pattern)
    - [Event Chain Pattern](#event-chain-pattern)
    - [Event State Machine Pattern](#event-state-machine-pattern)
  - [⚡ Performance Optimization](#-performance-optimization)
    - [Batch Event Processing](#batch-event-processing)
    - [Event Pooling](#event-pooling)
  - [🧪 Testing Integration](#-testing-integration)
    - [Unit Testing Events](#unit-testing-events)
    - [Integration Testing](#integration-testing)

---

## 🚀 Quick Start Guide

### 5-Minute Setup

Get the EventDispatcher running in your game system in 5 minutes:

```python
# 1. Import required components
from kaiju_guardians.core.events import IEventDispatcher, CharacterMovedEvent
from kaiju_guardians.core.dependency_injection import MasterContainer

# 2. Set up dependency injection
container = MasterContainer()
# Event system will auto-register when container is configured

# 3. Get event dispatcher
event_dispatcher = container.resolve(IEventDispatcher)
event_dispatcher.start()

# 4. Create a simple handler
def handle_character_movement(event: CharacterMovedEvent):
    print(f"Character {event.character_id} moved to {event.new_position}")

# 5. Subscribe to events
subscription_id = event_dispatcher.subscribe(CharacterMovedEvent, handle_character_movement)

# 6. Dispatch your first event
event = CharacterMovedEvent(
    character_id="godzilla",
    old_position=(0, 0),
    new_position=(10, 5)
)
event_dispatcher.dispatch(event)

# Output: Character godzilla moved to (10, 5)
```

---

## 🔄 Advanced Patterns

### Event Filtering Pattern

```python
class EventFilter:
    """Filter events based on various criteria."""
    
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.filters = {}
        self.subscriptions = []
    
    def add_filter(self, event_type: Type[BaseEvent], filter_func: Callable[[BaseEvent], bool], 
                  handler: Callable[[BaseEvent], None], priority: EventPriority = EventPriority.NORMAL):
        """Add a filtered event handler."""
        filter_id = f"{event_type.__name__}_{id(filter_func)}"
        
        def filtered_handler(event):
            if filter_func(event):
                handler(event)
        
        subscription_id = self.event_dispatcher.subscribe(event_type, filtered_handler, priority)
        
        self.filters[filter_id] = {
            'subscription_id': subscription_id,
            'filter_func': filter_func,
            'handler': handler
        }
        
        return filter_id
    
    def remove_filter(self, filter_id: str):
        """Remove a filtered event handler."""
        if filter_id in self.filters:
            subscription_id = self.filters[filter_id]['subscription_id']
            self.event_dispatcher.unsubscribe(subscription_id)
            del self.filters[filter_id]

# Usage examples
event_filter = EventFilter(event_dispatcher)

# Filter for high damage events only
def high_damage_filter(event: DamageDealtEvent) -> bool:
    return event.damage_amount > 100

def handle_high_damage(event: DamageDealtEvent):
    print(f"High damage dealt: {event.damage_amount}")

high_damage_filter_id = event_filter.add_filter(
    DamageDealtEvent, 
    high_damage_filter, 
    handle_high_damage,
    EventPriority.HIGH
)

# Filter for specific character movements
def godzilla_movement_filter(event: CharacterMovedEvent) -> bool:
    return event.character_id == "godzilla"

def handle_godzilla_movement(event: CharacterMovedEvent):
    print(f"Godzilla moved to {event.new_position}")

godzilla_filter_id = event_filter.add_filter(
    CharacterMovedEvent,
    godzilla_movement_filter,
    handle_godzilla_movement
)
```

### Event Chain Pattern

```python
class EventChain:
    """Chain multiple events together with conditional logic."""
    
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.chains = {}
        self.subscriptions = []
    
    def create_chain(self, chain_id: str, trigger_event_type: Type[BaseEvent], 
                    chain_steps: List[Dict[str, Any]]):
        """Create an event chain."""
        self.chains[chain_id] = {
            'trigger_type': trigger_event_type,
            'steps': chain_steps,
            'current_step': 0,
            'active': False,
            'context': {}
        }
        
        # Subscribe to trigger event
        subscription_id = self.event_dispatcher.subscribe(
            trigger_event_type,
            lambda event: self.handle_chain_trigger(chain_id, event)
        )
        self.subscriptions.append(subscription_id)
    
    def handle_chain_trigger(self, chain_id: str, trigger_event: BaseEvent):
        """Handle chain trigger event."""
        chain = self.chains.get(chain_id)
        if not chain or chain['active']:
            return
        
        # Check trigger condition
        first_step = chain['steps'][0]
        if 'condition' in first_step:
            if not first_step['condition'](trigger_event):
                return
        
        # Start chain execution
        chain['active'] = True
        chain['current_step'] = 0
        chain['context']['trigger_event'] = trigger_event
        
        self.execute_chain_step(chain_id)
    
    def execute_chain_step(self, chain_id: str):
        """Execute current step in the chain."""
        chain = self.chains.get(chain_id)
        if not chain or not chain['active']:
            return
        
        if chain['current_step'] >= len(chain['steps']):
            # Chain completed
            chain['active'] = False
            return
        
        step = chain['steps'][chain['current_step']]
        
        # Execute step action
        if 'action' in step:
            step['action'](chain['context'])
        
        # Dispatch step event if specified
        if 'event' in step:
            event = step['event'](chain['context'])
            self.event_dispatcher.dispatch(event, step.get('priority', EventPriority.NORMAL))
        
        # Move to next step
        chain['current_step'] += 1
        
        # Schedule next step if delay specified
        if 'delay' in step:
            import threading
            timer = threading.Timer(step['delay'], lambda: self.execute_chain_step(chain_id))
            timer.start()
        else:
            self.execute_chain_step(chain_id)

# Usage example: Puzzle completion chain
def create_puzzle_completion_chain(event_dispatcher: IEventDispatcher):
    event_chain = EventChain(event_dispatcher)
    
    def puzzle_completion_condition(event: PuzzleCompletedEvent) -> bool:
        return event.perfect_solution
    
    def award_bonus_experience(context):
        trigger_event = context['trigger_event']
        print(f"Awarding bonus experience for perfect solution!")
        context['bonus_awarded'] = True
    
    def create_achievement_event(context):
        trigger_event = context['trigger_event']
        return AchievementUnlockedEvent(
            achievement_id="perfect_solver",
            player_id=trigger_event.player_id,
            puzzle_id=trigger_event.puzzle_id
        )
    
    def unlock_next_puzzle(context):
        trigger_event = context['trigger_event']
        print(f"Unlocking next puzzle in sequence")
    
    chain_steps = [
        {
            'condition': puzzle_completion_condition,
            'action': award_bonus_experience,
            'delay': 0.5
        },
        {
            'event': create_achievement_event,
            'priority': EventPriority.HIGH,
            'delay': 1.0
        },
        {
            'action': unlock_next_puzzle
        }
    ]
    
    event_chain.create_chain("puzzle_perfect_completion", PuzzleCompletedEvent, chain_steps)
    return event_chain
```

### Event State Machine Pattern

```python
from enum import Enum, auto

class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    COMBAT = auto()
    PUZZLE = auto()
    GAME_OVER = auto()

class EventStateMachine:
    """State machine driven by events."""
    
    def __init__(self, event_dispatcher: IEventDispatcher, initial_state: GameState):
        self.event_dispatcher = event_dispatcher
        self.current_state = initial_state
        self.state_transitions = {}
        self.state_handlers = {}
        self.subscriptions = []
        self._setup_event_subscriptions()
    
    def _setup_event_subscriptions(self):
        """Set up event subscriptions for state management."""
        # Subscribe to all game events
        self.subscriptions.extend([
            self.event_dispatcher.subscribe(PuzzleStartedEvent, self.handle_puzzle_started),
            self.event_dispatcher.subscribe(PuzzleCompletedEvent, self.handle_puzzle_completed),
            self.event_dispatcher.subscribe(CombatStartedEvent, self.handle_combat_started),
            self.event_dispatcher.subscribe(CombatEndedEvent, self.handle_combat_ended),
            self.event_dispatcher.subscribe(GamePausedEvent, self.handle_game_paused),
            self.event_dispatcher.subscribe(GameResumedEvent, self.handle_game_resumed),
        ])
    
    def add_transition(self, from_state: GameState, to_state: GameState, 
                      event_type: Type[BaseEvent], condition: Callable = None):
        """Add a state transition."""
        if from_state not in self.state_transitions:
            self.state_transitions[from_state] = []
        
        self.state_transitions[from_state].append({
            'to_state': to_state,
            'event_type': event_type,
            'condition': condition
        })
    
    def add_state_handler(self, state: GameState, enter_handler: Callable = None, 
                         exit_handler: Callable = None):
        """Add handlers for state enter/exit."""
        self.state_handlers[state] = {
            'enter': enter_handler,
            'exit': exit_handler
        }
    
    def transition_to(self, new_state: GameState, event: BaseEvent = None):
        """Transition to a new state."""
        if new_state == self.current_state:
            return
        
        old_state = self.current_state
        
        # Call exit handler for current state
        if old_state in self.state_handlers and self.state_handlers[old_state]['exit']:
            self.state_handlers[old_state]['exit'](old_state, new_state, event)
        
        # Change state
        self.current_state = new_state
        
        # Call enter handler for new state
        if new_state in self.state_handlers and self.state_handlers[new_state]['enter']:
            self.state_handlers[new_state]['enter'](old_state, new_state, event)
        
        # Publish state change event
        state_change_event = GameStateChangedEvent(
            old_state=old_state.name,
            new_state=new_state.name,
            trigger_event_id=event.event_id if event else None
        )
        self.event_dispatcher.dispatch(state_change_event, EventPriority.HIGH)
    
    def handle_event(self, event: BaseEvent):
        """Handle event and check for state transitions."""
        if self.current_state not in self.state_transitions:
            return
        
        for transition in self.state_transitions[self.current_state]:
            if isinstance(event, transition['event_type']):
                # Check condition if specified
                if transition['condition'] and not transition['condition'](event):
                    continue
                
                # Perform transition
                self.transition_to(transition['to_state'], event)
                break
    
    def handle_puzzle_started(self, event: PuzzleStartedEvent):
        self.handle_event(event)
    
    def handle_puzzle_completed(self, event: PuzzleCompletedEvent):
        self.handle_event(event)
    
    def handle_combat_started(self, event: CombatStartedEvent):
        self.handle_event(event)
    
    def handle_combat_ended(self, event: CombatEndedEvent):
        self.handle_event(event)
    
    def handle_game_paused(self, event: GamePausedEvent):
        self.handle_event(event)
    
    def handle_game_resumed(self, event: GameResumedEvent):
        self.handle_event(event)

# Usage example
def setup_game_state_machine(event_dispatcher: IEventDispatcher):
    state_machine = EventStateMachine(event_dispatcher, GameState.MENU)
    
    # Define state transitions
    state_machine.add_transition(GameState.MENU, GameState.PLAYING, GameStartedEvent)
    state_machine.add_transition(GameState.PLAYING, GameState.PUZZLE, PuzzleStartedEvent)
    state_machine.add_transition(GameState.PUZZLE, GameState.PLAYING, PuzzleCompletedEvent)
    state_machine.add_transition(GameState.PLAYING, GameState.COMBAT, CombatStartedEvent)
    state_machine.add_transition(GameState.COMBAT, GameState.PLAYING, CombatEndedEvent)
    state_machine.add_transition(GameState.PLAYING, GameState.PAUSED, GamePausedEvent)
    state_machine.add_transition(GameState.PAUSED, GameState.PLAYING, GameResumedEvent)
    
    # Define state handlers
    def enter_combat(old_state, new_state, event):
        print(f"Entering combat mode from {old_state.name}")
        # Switch UI, music, etc.
    
    def exit_combat(old_state, new_state, event):
        print(f"Exiting combat mode to {new_state.name}")
        # Restore UI, music, etc.
    
    state_machine.add_state_handler(GameState.COMBAT, enter_combat, exit_combat)
    
    return state_machine
```

---

## ⚡ Performance Optimization

### Batch Event Processing

```python
class BatchEventProcessor:
    """Process events in batches for better performance."""
    
    def __init__(self, event_dispatcher: IEventDispatcher, batch_size: int = 100, 
                 batch_timeout: float = 0.1):
        self.event_dispatcher = event_dispatcher
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        self.event_batches = defaultdict(list)
        self.last_batch_time = defaultdict(float)
        self.subscriptions = []
        self._setup_batch_processing()
    
    def _setup_batch_processing(self):
        """Set up batch processing for high-frequency events."""
        # Batch movement events
        self.subscriptions.append(
            self.event_dispatcher.subscribe(
                CharacterMovedEvent, 
                self.batch_movement_event,
                EventPriority.LOW
            )
        )
        
        # Batch damage events
        self.subscriptions.append(
            self.event_dispatcher.subscribe(
                DamageDealtEvent,
                self.batch_damage_event,
                EventPriority.LOW
            )
        )
    
    def batch_movement_event(self, event: CharacterMovedEvent):
        """Add movement event to batch."""
        batch_key = f"movement_{event.character_id}"
        self.add_to_batch(batch_key, event, self.process_movement_batch)
    
    def batch_damage_event(self, event: DamageDealtEvent):
        """Add damage event to batch."""
        batch_key = f"damage_{event.combat_id}"
        self.add_to_batch(batch_key, event, self.process_damage_batch)
    
    def add_to_batch(self, batch_key: str, event: BaseEvent, processor: Callable):
        """Add event to batch and process if needed."""
        current_time = time.time()
        
        # Initialize batch if needed
        if batch_key not in self.event_batches:
            self.last_batch_time[batch_key] = current_time
        
        self.event_batches[batch_key].append(event)
        
        # Process batch if size or timeout reached
        should_process = (
            len(self.event_batches[batch_key]) >= self.batch_size or
            current_time - self.last_batch_time[batch_key] >= self.batch_timeout
        )
        
        if should_process:
            processor(batch_key, self.event_batches[batch_key])
            self.event_batches[batch_key].clear()
            self.last_batch_time[batch_key] = current_time
    
    def process_movement_batch(self, batch_key: str, events: List[CharacterMovedEvent]):
        """Process a batch of movement events."""
        if not events:
            return
        
        character_id = events[0].character_id
        
        # Calculate movement statistics
        total_distance = 0.0
        positions = [events[0].old_position] + [event.new_position for event in events]
        
        for i in range(1, len(positions)):
            dx = positions[i][0] - positions[i-1][0]
            dy = positions[i][1] - positions[i-1][1]
            total_distance += (dx*dx + dy*dy) ** 0.5
        
        # Create batch summary event
        summary_event = MovementBatchSummaryEvent(
            character_id=character_id,
            movement_count=len(events),
            total_distance=total_distance,
            start_position=events[0].old_position,
            end_position=events[-1].new_position,
            time_span=events[-1].timestamp - events[0].timestamp
        )
        
        self.event_dispatcher.dispatch(summary_event, EventPriority.LOW)
    
    def process_damage_batch(self, batch_key: str, events: List[DamageDealtEvent]):
        """Process a batch of damage events."""
        if not events:
            return
        
        combat_id = events[0].combat_id
        
        # Calculate damage statistics
        total_damage = sum(event.damage_amount for event in events)
        damage_by_type = defaultdict(float)
        critical_hits = sum(1 for event in events if event.critical_hit)
        
        for event in events:
            damage_by_type[event.damage_type] += event.damage_amount
        
        # Create batch summary event
        summary_event = DamageBatchSummaryEvent(
            combat_id=combat_id,
            total_damage=total_damage,
            damage_by_type=dict(damage_by_type),
            critical_hits=critical_hits,
            event_count=len(events),
            time_span=events[-1].timestamp - events[0].timestamp
        )
        
        self.event_dispatcher.dispatch(summary_event, EventPriority.LOW)
```

### Event Pooling

```python
class EventPool:
    """Pool frequently used events to reduce garbage collection."""
    
    def __init__(self, pool_size: int = 1000):
        self.pool_size = pool_size
        self.pools = {}
        self.active_events = set()
    
    def get_event(self, event_type: Type[T], **kwargs) -> T:
        """Get an event from the pool or create new one."""
        pool_key = event_type.__name__
        
        if pool_key not in self.pools:
            self.pools[pool_key] = deque()
        
        pool = self.pools[pool_key]
        
        if pool:
            # Reuse pooled event
            event = pool.popleft()
            # Reset event data
            for key, value in kwargs.items():
                setattr(event, key, value)
            # Reset timestamp and event ID
            event.timestamp = time.time()
            event.event_id = str(uuid.uuid4())
        else:
            # Create new event
            event = event_type(**kwargs)
        
        self.active_events.add(event)
        return event
    
    def return_event(self, event: BaseEvent):
        """Return an event to the pool."""
        if event not in self.active_events:
            return
        
        self.active_events.remove(event)
        
        pool_key = type(event).__name__
        if pool_key not in self.pools:
            self.pools[pool_key] = deque()
        
        pool = self.pools[pool_key]
        
        if len(pool) < self.pool_size:
            # Clear sensitive data
            event.metadata.clear()
            pool.append(event)

# Usage with event dispatcher
class PooledEventDispatcher:
    """Event dispatcher with event pooling."""
    
    def __init__(self, base_dispatcher: IEventDispatcher, pool_size: int = 1000):
        self.base_dispatcher = base_dispatcher
        self.event_pool = EventPool(pool_size)
        self.auto_return_events = True
    
    def dispatch_pooled(self, event_type: Type[T], priority: EventPriority = EventPriority.NORMAL, **kwargs) -> None:
        """Dispatch a pooled event."""
        event = self.event_pool.get_event(event_type, **kwargs)
        
        try:
            self.base_dispatcher.dispatch(event, priority)
        finally:
            if self.auto_return_events:
                self.event_pool.return_event(event)
    
    def __getattr__(self, name):
        """Delegate other methods to base dispatcher."""
        return getattr(self.base_dispatcher, name)

# Usage example
pooled_dispatcher = PooledEventDispatcher(event_dispatcher)

# Use pooled events for high-frequency events
for i in range(10000):
    pooled_dispatcher.dispatch_pooled(
        CharacterMovedEvent,
        character_id="godzilla",
        old_position=(i, i),
        new_position=(i+1, i+1)
    )
```

---

## 🧪 Testing Integration

### Unit Testing Events

```python
import unittest
from unittest.mock import Mock, patch
from kaiju_guardians.core.events import *

class EventSystemTestCase(unittest.TestCase):
    """Base test case for event system testing."""
    
    def setUp(self):
        """Set up test environment."""
        self.event_dispatcher = Mock(spec=IEventDispatcher)
        self.handler_calls = []
        self.dispatched_events = []
        
        # Mock dispatch method to capture events
        def mock_dispatch(event, priority=EventPriority.NORMAL):
            self.dispatched_events.append((event, priority))
        
        self.event_dispatcher.dispatch.side_effect = mock_dispatch
    
    def create_test_handler(self, handler_name: str):
        """Create a test event handler."""
        def handler(event):
            self.handler_calls.append((handler_name, event))
        return handler
    
    def assert_event_dispatched(self, event_type: Type[BaseEvent], count: int = 1):
        """Assert that an event type was dispatched."""
        matching_events = [e for e, p in self.dispatched_events if isinstance(e, event_type)]
        self.assertEqual(len(matching_events), count, 
                        f"Expected {count} {event_type.__name__} events, got {len(matching_events)}")
    
    def assert_handler_called(self, handler_name: str, count: int = 1):
        """Assert that a handler was called."""
        matching_calls = [c for c in self.handler_calls if c[0] == handler_name]
        self.assertEqual(len(matching_calls), count,
                        f"Expected handler '{handler_name}' to be called {count} times, got {len(matching_calls)}")
    
    def get_dispatched_events(self, event_type: Type[BaseEvent]) -> List[BaseEvent]:
        """Get all dispatched events of a specific type."""
        return [e for e, p in self.dispatched_events if isinstance(e, event_type)]

class CharacterSystemEventTests(EventSystemTestCase):
    """Test character system event integration."""
    
    def setUp(self):
        super().setUp()
        self.character_system = CharacterSystem(self.event_dispatcher)
    
    def test_character_movement_dispatches_event(self):
        """Test that character movement dispatches the correct event."""
        # Arrange
        character_id = "godzilla"
        old_position = (0, 0)
        new_position = (10, 5)
        
        # Create mock character
        mock_character = Mock()
        mock_character.position = old_position
        mock_character.current_movement_type = "walk"
        self.character_system.characters[character_id] = mock_character
        
        # Act
        self.character_system.move_character(character_id, new_position)
        
        # Assert
        self.assert_event_dispatched(CharacterMovedEvent, 1)
        
        movement_events = self.get_dispatched_events(CharacterMovedEvent)
        event = movement_events[0]
        
        self.assertEqual(event.character_id, character_id)
        self.assertEqual(event.old_position, old_position)
        self.assertEqual(event.new_position, new_position)
        self.assertEqual(event.movement_type, "walk")
    
    def test_ability_usage_dispatches_event(self):
        """Test that ability usage dispatches the correct event."""
        # Arrange
        character_id = "godzilla"
        ability_id = "atomic_breath"
        target_position = (20, 10)
        
        # Create mock character and ability
        mock_ability = Mock()
        mock_ability.is_available.return_value = True
        mock_ability.power_level = 5.0
        mock_ability.cooldown_remaining = 10.0
        
        mock_character = Mock()
        mock_character.get_ability.return_value = mock_ability
        self.character_system.characters[character_id] = mock_character
        
        # Act
        self.character_system.use_ability(character_id, ability_id, target_position)
        
        # Assert
        self.assert_event_dispatched(CharacterAbilityUsedEvent, 1)
        
        ability_events = self.get_dispatched_events(CharacterAbilityUsedEvent)
        event = ability_events[0]
        
        self.assertEqual(event.character_id, character_id)
        self.assertEqual(event.ability_id, ability_id)
        self.assertEqual(event.target_position, target_position)
        self.assertEqual(event.ability_power, 5.0)

class PuzzleSystemEventTests(EventSystemTestCase):
    """Test puzzle system event integration."""
    
    def setUp(self):
        super().setUp()
        self.character_system = Mock()
        self.puzzle_system = PuzzleSystem(self.event_dispatcher, self.character_system)
    
    def test_puzzle_start_dispatches_event(self):
        """Test that starting a puzzle dispatches the correct event."""
        # Arrange
        puzzle_id = "gravity_collapse_001"
        puzzle_type = "gravity_collapse"
        player_id = "player_1"
        difficulty = 3
        
        # Create mock puzzle template
        mock_puzzle = Mock()
        mock_puzzle.time_limit = 60.0
        
        mock_template = Mock()
        mock_template.create_instance.return_value = mock_puzzle
        self.puzzle_system.puzzle_templates[puzzle_type] = mock_template
        
        # Act
        self.puzzle_system.start_puzzle(puzzle_id, puzzle_type, player_id, difficulty)
        
        # Assert
        self.assert_event_dispatched(PuzzleStartedEvent, 1)
        
        started_events = self.get_dispatched_events(PuzzleStartedEvent)
        event = started_events[0]
        
        self.assertEqual(event.puzzle_id, puzzle_id)
        self.assertEqual(event.puzzle_type, puzzle_type)
        self.assertEqual(event.difficulty_level, difficulty)
        self.assertEqual(event.player_id, player_id)
        self.assertEqual(event.time_limit, 60.0)
```

### Integration Testing

```python
class EventSystemIntegrationTests(unittest.TestCase):
    """Integration tests for event system with real components."""
    
    def setUp(self):
        """Set up integration test environment."""
        # Create real container and event dispatcher
        self.container = MasterContainer("test_container")
        EventSystemRegistration.register_event_system(self.container)
        
        self.event_dispatcher = self.container.resolve(IEventDispatcher)
        self.event_dispatcher.start()
        
        # Track events for verification
        self.received_events = []
        
        # Subscribe to all events for tracking
        self.event_dispatcher.subscribe(BaseEvent, self.track_event, EventPriority.LOW)
    
    def tearDown(self):
        """Clean up after tests."""
        self.event_dispatcher.stop()
    
    def track_event(self, event: BaseEvent):
        """Track all events for verification."""
        self.received_events.append(event)
    
    def test_character_puzzle_integration(self):
        """Test integration between character and puzzle systems."""
        # Arrange
        character_system = CharacterSystem(self.event_dispatcher)
        puzzle_system = PuzzleSystem(self.event_dispatcher, character_system)
        
        # Set up puzzle template
        mock_template = Mock()
        mock_puzzle = Mock()
        mock_puzzle.time_limit = 30.0
        mock_puzzle.is_position_in_trigger_zone.return_value = True
        mock_template.create_instance.return_value = mock_puzzle
        puzzle_system.puzzle_templates["test_puzzle"] = mock_template
        
        # Set up character
        mock_character = Mock()
        mock_character.position = (0, 0)
        mock_character.current_movement_type = "walk"
        character_system.characters["test_character"] = mock_character
        
        # Act - Start puzzle
        puzzle_system.start_puzzle("test_puzzle_001", "test_puzzle", "player_1")
        
        # Act - Move character into trigger zone
        character_system.move_character("test_character", (5, 5))
        
        # Assert - Check event sequence
        puzzle_started_events = [e for e in self.received_events if isinstance(e, PuzzleStartedEvent)]
        character_moved_events = [e for e in self.received_events if isinstance(e, CharacterMovedEvent)]
        
        self.assertEqual(len(puzzle_started_events), 1)
        self.assertEqual(len(character_moved_events), 1)
        
        # Verify event data
        puzzle_event = puzzle_started_events[0]
        self.assertEqual(puzzle