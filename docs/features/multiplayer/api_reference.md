# Multiplayer System API Reference

## 📚 Core Classes

### MultiplayerManager

Main coordinator for all multiplayer functionality.

#### Methods

##### `async initialize(player_name: str, config: Dict[str, Any]) -> None`

Initialize the multiplayer system.

**Parameters**:

- `player_name` (str): Display name for the local player
- `config` (Dict[str, Any]): Configuration dictionary

**Raises**:

- `NetworkError`: If already initialized or initialization fails

**Example**:

```python
manager = MultiplayerManager()
config = MultiplayerConfig.default().to_dict()
await manager.initialize("Alice", config)
```

##### `async shutdown() -> None`

Shutdown the multiplayer system.

**Example**:

```python
await manager.shutdown()
```

##### `async update(delta_time: float) -> None`

Update multiplayer system (call every frame).

**Parameters**:

- `delta_time` (float): Time since last update in seconds

##### `async create_and_host_session(session_name: str, max_players: int = 4, **kwargs) -> SessionInfo`

Create and host a new session.

**Parameters**:

- `session_name` (str): Name for the session
- `max_players` (int): Maximum players (default: 4)
- `**kwargs`: Additional session parameters

**Returns**:

- `SessionInfo`: Information about created session

**Example**:

```python
session = await manager.create_and_host_session(
    "My Game",
    max_players=4,
    game_mode="co-op",
    difficulty="hard"
)
```

##### `async join_existing_session(session_id: str, password: Optional[str] = None) -> bool`

Join an existing session.

**Parameters**:

- `session_id` (str): Session to join
- `password` (Optional[str]): Password if required

**Returns**:

- `bool`: True if joined successfully

#### Properties

##### `transport -> INetworkTransport`

Get network transport instance.

##### `synchronizer -> IStateSynchronizer`

Get state synchronizer instance.

##### `session_manager -> ISessionManager`

Get session manager instance.

##### `lobby_manager -> ILobbyManager`

Get lobby manager instance.

#### Utility Methods

##### `get_local_player_id() -> str`

Get the local player's unique ID.

##### `is_host() -> bool`

Check if local player is session host.

##### `get_network_role() -> NetworkRole`

Get network role (SERVER/CLIENT/PEER).

##### `is_initialized() -> bool`

Check if system is initialized.

##### `is_in_session() -> bool`

Check if currently in a session.

---

### NetworkTransport

Low-level network communication layer.

#### Methods

##### `async initialize(host: str, port: int) -> None`

Initialize network transport.

**Parameters**:

- `host` (str): Host address to bind to
- `port` (int): Port number

##### `async shutdown() -> None`

Shutdown network transport.

##### `async send_message(peer_id: str, message: NetworkMessage) -> bool`

Send message to specific peer.

**Parameters**:

- `peer_id` (str): Target peer ID
- `message` (NetworkMessage): Message to send

**Returns**:

- `bool`: True if sent successfully

##### `async broadcast_message(message: NetworkMessage, exclude: List[str] = None) -> int`

Broadcast message to all peers.

**Parameters**:

- `message` (NetworkMessage): Message to broadcast
- `exclude` (List[str]): Peer IDs to exclude

**Returns**:

- `int`: Number of peers message was sent to

##### `async receive_message(timeout: float = 0.0) -> Optional[NetworkMessage]`

Receive a message from network.

**Parameters**:

- `timeout` (float): Timeout in seconds (0 = non-blocking)

**Returns**:

- `Optional[NetworkMessage]`: Received message or None

##### `register_message_handler(message_type: MessageType, handler: MessageHandler) -> None`

Register handler for message type.

**Parameters**:

- `message_type` (MessageType): Type to handle
- `handler` (MessageHandler): Handler function

**Example**:

```python
def handle_chat(msg: NetworkMessage):
    print(f"Chat: {msg.data['message']}")

transport.register_message_handler(
    MessageType.PLAYER_CHAT,
    handle_chat
)
```

##### `get_connection_info(peer_id: str) -> Optional[ConnectionInfo]`

Get connection information for peer.

##### `get_connected_peers() -> List[str]`

Get list of connected peer IDs.

---

### StateSynchronizer

Game state synchronization system.

#### Methods

##### `async synchronize_state(state_data: Dict[str, Any], mode: SyncMode) -> None`

Synchronize game state with peers.

**Parameters**:

- `state_data` (Dict[str, Any]): State to synchronize
- `mode` (SyncMode): Synchronization mode

**Example**:

```python
await synchronizer.synchronize_state(
    {"player_pos": {"x": 100, "y": 200}},
    SyncMode.DELTA_STATE
)
```

##### `async request_state_sync(peer_id: str) -> Dict[str, Any]`

Request full state from peer.

**Parameters**:

- `peer_id` (str): Peer to request from

**Returns**:

- `Dict[str, Any]`: Synchronized state

##### `get_state_delta(previous: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]`

Calculate state delta.

**Parameters**:

- `previous` (Dict[str, Any]): Previous state
- `current` (Dict[str, Any]): Current state

**Returns**:

- `Dict[str, Any]`: Delta containing only changes

##### `apply_state_delta(current: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]`

Apply delta to current state.

**Parameters**:

- `current` (Dict[str, Any]): Current state
- `delta` (Dict[str, Any]): Delta to apply

**Returns**:

- `Dict[str, Any]`: Updated state

##### `set_sync_rate(rate_hz: float) -> None`

Set synchronization rate.

**Parameters**:

- `rate_hz` (float): Sync rate in Hz

---

### SessionManager

Session lifecycle management.

#### Methods

##### `async create_session(session_name: str, max_players: int = 4, password: Optional[str] = None, **kwargs) -> SessionInfo`

Create a new session.

##### `async join_session(session_id: str, password: Optional[str] = None) -> bool`

Join an existing session.

##### `async leave_session() -> None`

Leave the current session.

##### `async start_session() -> bool`

Start the game session (host only).

##### `async end_session() -> None`

End the current session.

##### `get_session_info() -> Optional[SessionInfo]`

Get current session information.

##### `get_players() -> List[PlayerInfo]`

Get list of players in session.

##### `get_player_info(player_id: str) -> Optional[PlayerInfo]`

Get specific player information.

##### `async list_available_sessions() -> List[SessionInfo]`

List all available sessions.

---

### LobbyManager

Pre-game lobby functionality.

#### Methods

##### `async set_ready_status(is_ready: bool) -> None`

Set player ready status.

**Parameters**:

- `is_ready` (bool): Ready status

##### `async select_character(character_id: str) -> bool`

Select a character.

**Parameters**:

- `character_id` (str): Character to select

**Returns**:

- `bool`: True if selection successful

**Example**:

```python
success = await lobby.select_character("godzilla")
if not success:
    print("Character already taken!")
```

##### `get_available_characters() -> List[str]`

Get list of available characters.

**Returns**:

- `List[str]`: Available character IDs

##### `async send_chat_message(message: str) -> None`

Send a chat message.

**Parameters**:

- `message` (str): Chat message (max 256 chars)

##### `register_chat_handler(handler: Callable[[str, str], None]) -> None`

Register chat message handler.

**Parameters**:

- `handler`: Function(player_id, message)

**Example**:

```python
def on_chat(player_id: str, message: str):
    print(f"{player_id}: {message}")

lobby.register_chat_handler(on_chat)
```

---

## 📦 Data Classes

### NetworkMessage

Network message structure.

**Fields**:

- `message_type` (MessageType): Type of message
- `sender_id` (str): Sender player ID
- `timestamp` (float): Unix timestamp
- `sequence` (int): Sequence number
- `data` (Dict[str, Any]): Message payload

**Methods**:

- `to_dict() -> Dict[str, Any]`: Convert to dictionary
- `from_dict(data: Dict[str, Any]) -> NetworkMessage`: Create from dictionary

### PlayerInfo

Player information.

**Fields**:

- `player_id` (str): Unique player ID
- `player_name` (str): Display name
- `character_id` (Optional[str]): Selected character
- `is_ready` (bool): Ready status
- `ping_ms` (float): Ping in milliseconds
- `joined_at` (Optional[datetime]): Join timestamp
- `custom_data` (Dict[str, Any]): Custom data

### SessionInfo

Session information.

**Fields**:

- `session_id` (str): Unique session ID
- `session_name` (str): Display name
- `host_id` (str): Host player ID
- `max_players` (int): Maximum players
- `current_players` (int): Current player count
- `state` (SessionState): Current state
- `is_password_protected` (bool): Has password
- `created_at` (datetime): Creation timestamp
- `game_mode` (str): Game mode
- `zone_name` (Optional[str]): Current zone
- `difficulty` (str): Difficulty level
- `custom_data` (Dict[str, Any]): Custom data

### ConnectionInfo

Connection information.

**Fields**:

- `peer_id` (str): Peer ID
- `address` (Tuple[str, int]): IP and port
- `connected_at` (datetime): Connection time
- `last_heartbeat` (float): Last heartbeat timestamp
- `latency_ms` (float): Latency in milliseconds
- `packet_loss` (float): Packet loss percentage
- `is_active` (bool): Connection active

---

## 🎯 Enums

### NetworkRole

Network role of client.

**Values**:

- `SERVER`: Hosting/authoritative
- `CLIENT`: Connected client
- `PEER`: Peer-to-peer

### SessionState

State of a session.

**Values**:

- `DISCONNECTED`: Not connected
- `CONNECTING`: Connecting
- `LOBBY`: In lobby
- `IN_GAME`: Game in progress
- `PAUSED`: Game paused
- `ENDING`: Session ending

### MessageType

Type of network message.

**Connection**:

- `CONNECT_REQUEST`
- `CONNECT_ACCEPT`
- `CONNECT_REJECT`
- `DISCONNECT`
- `HEARTBEAT`

**Session**:

- `SESSION_CREATE`
- `SESSION_JOIN`
- `SESSION_LEAVE`
- `SESSION_START`
- `SESSION_END`
- `SESSION_UPDATE`

**State Sync**:

- `STATE_FULL`
- `STATE_DELTA`
- `STATE_REQUEST`

**Player Actions**:

- `PLAYER_INPUT`
- `PLAYER_POSITION`
- `PLAYER_ACTION`
- `PLAYER_CHAT`

**Game Events**:

- `GAME_EVENT`
- `COMBAT_EVENT`
- `PUZZLE_EVENT`
- `ZONE_EVENT`

### SyncMode

State synchronization mode.

**Values**:

- `FULL_STATE`: Complete state snapshot
- `DELTA_STATE`: Only changes
- `EVENT_BASED`: Events only

---

## ⚙️ Configuration Classes

### MultiplayerConfig

Complete multiplayer configuration.

**Fields**:

- `network` (NetworkConfig): Network settings
- `sync` (SyncConfig): Sync settings
- `session` (SessionConfig): Session settings
- `lobby` (LobbyConfig): Lobby settings

**Class Methods**:

- `default() -> MultiplayerConfig`: Default configuration
- `lan_optimized() -> MultiplayerConfig`: LAN optimized
- `internet_optimized() -> MultiplayerConfig`: Internet optimized

### NetworkConfig

Network transport configuration.

**Key Fields**:

- `default_port` (int): 7777
- `connection_timeout_seconds` (float): 10.0
- `heartbeat_interval_seconds` (float): 5.0
- `max_message_size_bytes` (int): 65536
- `enable_compression` (bool): True

### SyncConfig

State synchronization configuration.

**Key Fields**:

- `full_sync_rate_hz` (float): 1.0
- `delta_sync_rate_hz` (float): 20.0
- `position_sync_rate_hz` (float): 30.0
- `enable_interpolation` (bool): True
- `enable_client_prediction` (bool): True

### SessionConfig

Session management configuration.

**Key Fields**:

- `max_players_default` (int): 4
- `max_players_max` (int): 8
- `enable_lan_discovery` (bool): True
- `save_session_state` (bool): True

### LobbyConfig

Lobby functionality configuration.

**Key Fields**:

- `max_chat_message_length` (int): 256
- `allow_duplicate_characters` (bool): False
- `require_all_ready` (bool): True
- `host_can_force_start` (bool): True

---

## 🚨 Exceptions

### NetworkError

Base exception for network operations.

### ConnectionError

Connection-related errors.

### SyncError

State synchronization errors.

### SessionError

Session management errors.

---

## 💡 Usage Examples

See [architecture.md](./architecture.md) for comprehensive usage examples.
