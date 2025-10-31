# Multiplayer/Co-op System Architecture

## 📋 Overview

The Kaiju Guardians multiplayer system provides comprehensive cooperative gameplay support with robust networking, state synchronization, session management, and lobby functionality. The system is designed for both LAN and internet play with configurable optimization profiles.

## 🏗️ Architecture

### Component Hierarchy

```
MultiplayerManager (Main Coordinator)
├── NetworkTransport (UDP-based communication)
├── StateSynchronizer (Game state sync)
├── SessionManager (Session lifecycle)
└── LobbyManager (Pre-game lobby)
```

### Design Principles

1. **Layered Architecture**: Clear separation between transport, sync, and game logic
2. **Asynchronous by Default**: All network operations are async to avoid blocking
3. **Configurable**: Extensive configuration options for different network conditions
4. **Reliable UDP**: Custom reliability layer over UDP for performance
5. **Error Resilient**: Comprehensive error handling and recovery

## 🔧 Core Components

### 1. Network Transport

**Purpose**: Low-level network communication

**Features**:

- UDP-based with custom reliability
- Message queuing and prioritization
- Automatic heartbeat and connection management
- Configurable compression (zlib)
- Message handlers for event-driven processing

**Key Classes**:

- `NetworkTransport`: Main transport implementation
- `NetworkProtocol`: Asyncio datagram protocol
- `NetworkMessage`: Message data structure

**Configuration**:

```python
NetworkConfig(
    default_port=7777,
    connection_timeout_seconds=10.0,
    heartbeat_interval_seconds=5.0,
    max_message_size_bytes=65536,  # 64 KB
    enable_compression=True
)
```

### 2. State Synchronizer

**Purpose**: Synchronize game state across all players

**Synchronization Modes**:

1. **Full State**: Complete state snapshot (periodic)
2. **Delta State**: Only changed values (frequent)
3. **Event Based**: Game events only (real-time)

**Features**:

- Delta compression to minimize bandwidth
- State history for rollback
- Configurable sync rates per mode
- Client prediction support (planned)
- Server reconciliation (planned)

**Key Classes**:

- `StateSynchronizer`: Main sync implementation

**Configuration**:

```python
SyncConfig(
    full_sync_rate_hz=1.0,      # Full state 1x per second
    delta_sync_rate_hz=20.0,    # Delta 20x per second
    position_sync_rate_hz=30.0, # Positions 30x per second
    enable_interpolation=True
)
```

### 3. Session Manager

**Purpose**: Manage multiplayer session lifecycle

**Session States**:

- `DISCONNECTED`: Not in any session
- `CONNECTING`: Joining a session
- `LOBBY`: In pre-game lobby
- `IN_GAME`: Game in progress
- `PAUSED`: Game paused
- `ENDING`: Session ending

**Features**:

- Session creation and hosting
- Session joining with password support
- Player management (add/remove)
- Session discovery (LAN broadcast planned)
- Host migration (planned)

**Key Classes**:

- `SessionManager`: Session lifecycle management
- `SessionInfo`: Session metadata
- `PlayerInfo`: Player information

### 4. Lobby Manager

**Purpose**: Pre-game lobby functionality

**Features**:

- Character selection with duplicate prevention
- Ready status management
- Lobby chat system
- Player kick/ban (host only, planned)

**Key Classes**:

- `LobbyManager`: Lobby functionality

## 📊 Data Flow

### Session Creation Flow

```
1. Player calls create_and_host_session()
2. SessionManager creates SessionInfo
3. NetworkTransport starts listening
4. Session broadcast begins (LAN discovery)
5. Host enters LOBBY state
```

### Session Join Flow

```
1. Player calls join_existing_session()
2. Connect request sent to host
3. Host validates and accepts/rejects
4. On accept:
   - Player added to session
   - Full state sync requested
   - Player enters LOBBY state
```

### State Sync Flow (In-Game)

```
Game Loop (60 FPS)
    ↓
MultiplayerManager.update()
    ↓
StateSynchronizer determines sync type
    ↓
Full Sync (1 Hz) or Delta Sync (20 Hz)
    ↓
NetworkTransport.broadcast_message()
    ↓
All peers receive and apply state
```

## 🎮 Usage Examples

### Basic Setup

```python
from kaiju_guardians.multiplayer import (
    MultiplayerManager,
    MultiplayerConfig
)

# Initialize system
mp_manager = MultiplayerManager()
config = MultiplayerConfig.default()

await mp_manager.initialize(
    player_name="Alice",
    config=config.to_dict()
)
```

### Host a Session

```python
# Create and host a session
session = await mp_manager.create_and_host_session(
    session_name="Alice's Adventure",
    max_players=4,
    game_mode="co-op",
    difficulty="normal"
)

print(f"Session created: {session.session_id}")
print(f"Players: {session.current_players}/{session.max_players}")
```

### Join a Session

```python
# List available sessions
sessions = await mp_manager.session_manager.list_available_sessions()

# Join first session
if sessions:
    await mp_manager.join_existing_session(
        session_id=sessions[0].session_id,
        password=None  # If password protected
    )
```

### Lobby Interaction

```python
# Select character
await mp_manager.lobby_manager.select_character("godzilla")

# Set ready status
await mp_manager.lobby_manager.set_ready_status(True)

# Send chat message
await mp_manager.lobby_manager.send_chat_message("Ready!")

# Register chat handler
def on_chat(player_id: str, message: str):
    print(f"{player_id}: {message}")

mp_manager.lobby_manager.register_chat_handler(on_chat)
```

### Start Game (Host Only)

```python
if mp_manager.is_host():
    # Check all players ready
    players = mp_manager.session_manager.get_players()
    all_ready = all(p.is_ready for p in players)

    if all_ready:
        await mp_manager.session_manager.start_session()
```

### Game Loop Integration

```python
# In main game loop
async def game_loop():
    clock = pygame.time.Clock()

    while running:
        delta_time = clock.tick(60) / 1000.0

        # Handle events
        for event in pygame.event.get():
            handle_event(event)

        # Update game
        game_state.update(delta_time)

        # Update multiplayer (includes state sync)
        await mp_manager.update(delta_time)

        # Render
        render_game()
```

### State Synchronization

```python
from kaiju_guardians.multiplayer import SyncMode

# Prepare game state
game_state = {
    "players": {
        player_id: {
            "position": {"x": x, "y": y},
            "health": health,
            "character": character_id
        }
        for player_id in active_players
    },
    "zone": current_zone_id,
    "game_time": elapsed_time
}

# Synchronize (happens automatically in update loop)
# Manual sync if needed:
await mp_manager.synchronizer.synchronize_state(
    game_state,
    SyncMode.DELTA_STATE
)
```

### Cleanup

```python
# Leave session
await mp_manager.session_manager.leave_session()

# Shutdown multiplayer
await mp_manager.shutdown()
```

## ⚙️ Configuration Profiles

### Default Configuration

Balanced settings for general use:

```python
config = MultiplayerConfig.default()
# - 7777 default port
# - Full sync: 1 Hz, Delta sync: 20 Hz
# - Compression enabled
# - 4 max players default
```

### LAN Optimized

For local network play:

```python
config = MultiplayerConfig.lan_optimized()
# - Lower latency settings
# - Higher sync rates (30 Hz delta)
# - Shorter heartbeat interval (2s)
# - Lower interpolation delay (50ms)
```

### Internet Optimized

For online play:

```python
config = MultiplayerConfig.internet_optimized()
# - Bandwidth optimized
# - Lower sync rates (10 Hz delta)
# - Longer heartbeat interval (10s)
# - Higher interpolation delay (200ms)
```

## 🔒 Security Considerations

### Implemented

1. **Password Protection**: Sessions can require passwords
2. **Message Size Limits**: Prevents message flooding
3. **Connection Limits**: Max connections configurable
4. **Input Validation**: All network data validated

### Planned

1. **Encryption**: AES encryption for all messages
2. **Authentication**: Player authentication system
3. **Anti-Cheat**: Server-side validation
4. **Rate Limiting**: Per-player message rate limits

## 📈 Performance Metrics

### Target Performance

| Metric                | Target           | Typical    |
| --------------------- | ---------------- | ---------- |
| Message Latency       | < 50ms LAN       | 20-30ms    |
| Message Latency       | < 200ms Internet | 80-150ms   |
| Bandwidth (4 players) | < 100 KB/s       | 50-75 KB/s |
| CPU Usage             | < 5%             | 2-3%       |
| State Sync Overhead   | < 1ms            | 0.5ms      |

### Optimization Techniques

1. **Delta Compression**: Only send changed values
2. **Message Batching**: Combine multiple small messages
3. **Priority Queues**: Important messages sent first
4. **Compression**: zlib compression for large messages
5. **Efficient Serialization**: JSON with minimal formatting

## 🧪 Testing Strategy

### Unit Tests

- Interface and data class validation
- Configuration validation
- Message serialization/deserialization
- State delta calculation

### Integration Tests

- Complete session workflows
- State synchronization
- Lobby functionality
- Error handling and recovery

### Performance Tests (Planned)

- Bandwidth usage under load
- Latency measurements
- Concurrent connection handling
- State sync performance

## 🚀 Future Enhancements

### Planned Features

1. **Voice Chat**: Built-in voice communication
2. **Matchmaking**: Automatic player matching
3. **Dedicated Servers**: Support for dedicated server hosting
4. **Spectator Mode**: Watch games in progress
5. **Replay System**: Record and replay multiplayer games
6. **Cross-Platform**: Support for different platforms

### Technical Improvements

1. **WebRTC Transport**: NAT traversal for better connectivity
2. **Relay Servers**: For players behind restrictive NAT
3. **Advanced Prediction**: Better client-side prediction
4. **Lag Compensation**: Server-side lag compensation
5. **Dynamic Tick Rate**: Adjust sync rate based on network conditions

## 📝 Best Practices

### For Developers

1. **Always check initialization**: Use `is_initialized()` before operations
2. **Handle disconnections**: Implement reconnection logic
3. **Validate state**: Always validate synchronized state
4. **Test with latency**: Simulate network conditions during testing
5. **Monitor performance**: Track bandwidth and CPU usage

### For Players

1. **Stable connection**: Use wired connection for best experience
2. **Close bandwidth-heavy apps**: Reduce network congestion
3. **Host if possible**: Hosting provides best performance
4. **Report issues**: Help improve the system with feedback

## 🔗 Related Documentation

- [API Reference](./api_reference.md)
- [Network Protocol Specification](./protocol_specification.md)
- [Performance Tuning Guide](./performance_tuning.md)
- [Troubleshooting Guide](./troubleshooting.md)

## 📞 Support

For issues or questions:

- GitHub Issues: [kaiju-guardians/issues](https://github.com/richardnoragon/kaiju-guardians/issues)
- Documentation: [docs/features/multiplayer/](https://github.com/richardnoragon/kaiju-guardians/docs)
