"""
Unit tests for the multiplayer system interfaces and data classes.
"""

import time
from datetime import datetime

import pytest

from kaiju_guardians.multiplayer.interfaces import (
    MessageType,
    NetworkMessage,
    NetworkRole,
    PlayerInfo,
    SessionInfo,
    SessionState,
    SyncMode,
)


class TestNetworkMessage:
    """Test NetworkMessage data class."""

    def test_create_message(self):
        """Test creating a network message."""
        msg = NetworkMessage(
            message_type=MessageType.HEARTBEAT,
            sender_id="player1",
            timestamp=time.time(),
            sequence=1,
            data={"test": "value"},
        )

        assert msg.message_type == MessageType.HEARTBEAT
        assert msg.sender_id == "player1"
        assert msg.sequence == 1
        assert msg.data["test"] == "value"

    def test_message_to_dict(self):
        """Test converting message to dictionary."""
        msg = NetworkMessage(
            message_type=MessageType.STATE_FULL,
            sender_id="player1",
            timestamp=123.456,
            sequence=5,
            data={"state": "data"},
        )

        msg_dict = msg.to_dict()

        assert msg_dict["message_type"] == "state_full"
        assert msg_dict["sender_id"] == "player1"
        assert msg_dict["timestamp"] == 123.456
        assert msg_dict["sequence"] == 5
        assert msg_dict["data"]["state"] == "data"

    def test_message_from_dict(self):
        """Test creating message from dictionary."""
        msg_dict = {
            "message_type": "connect_request",
            "sender_id": "player2",
            "timestamp": 456.789,
            "sequence": 10,
            "data": {"info": "test"},
        }

        msg = NetworkMessage.from_dict(msg_dict)

        assert msg.message_type == MessageType.CONNECT_REQUEST
        assert msg.sender_id == "player2"
        assert msg.timestamp == 456.789
        assert msg.sequence == 10
        assert msg.data["info"] == "test"


class TestPlayerInfo:
    """Test PlayerInfo data class."""

    def test_create_player_info(self):
        """Test creating player info."""
        player = PlayerInfo(
            player_id="p1",
            player_name="Alice",
            character_id="godzilla",
            is_ready=True,
            ping_ms=50.0,
        )

        assert player.player_id == "p1"
        assert player.player_name == "Alice"
        assert player.character_id == "godzilla"
        assert player.is_ready is True
        assert player.ping_ms == 50.0

    def test_player_to_dict(self):
        """Test converting player to dictionary."""
        joined_time = datetime.now()
        player = PlayerInfo(
            player_id="p1",
            player_name="Bob",
            character_id="kong",
            is_ready=False,
            ping_ms=75.0,
            joined_at=joined_time,
        )

        player_dict = player.to_dict()

        assert player_dict["player_id"] == "p1"
        assert player_dict["player_name"] == "Bob"
        assert player_dict["character_id"] == "kong"
        assert player_dict["is_ready"] is False
        assert player_dict["ping_ms"] == 75.0
        assert player_dict["joined_at"] == joined_time.isoformat()

    def test_player_from_dict(self):
        """Test creating player from dictionary."""
        player_dict = {
            "player_id": "p2",
            "player_name": "Charlie",
            "character_id": "suko",
            "is_ready": True,
            "ping_ms": 100.0,
            "joined_at": datetime.now().isoformat(),
        }

        player = PlayerInfo.from_dict(player_dict)

        assert player.player_id == "p2"
        assert player.player_name == "Charlie"
        assert player.character_id == "suko"
        assert player.is_ready is True
        assert player.ping_ms == 100.0
        assert player.joined_at is not None


class TestSessionInfo:
    """Test SessionInfo data class."""

    def test_create_session_info(self):
        """Test creating session info."""
        created = datetime.now()
        session = SessionInfo(
            session_id="s1",
            session_name="Test Game",
            host_id="p1",
            max_players=4,
            current_players=2,
            state=SessionState.LOBBY,
            is_password_protected=False,
            created_at=created,
        )

        assert session.session_id == "s1"
        assert session.session_name == "Test Game"
        assert session.host_id == "p1"
        assert session.max_players == 4
        assert session.current_players == 2
        assert session.state == SessionState.LOBBY
        assert session.is_password_protected is False
        assert session.created_at == created

    def test_session_to_dict(self):
        """Test converting session to dictionary."""
        created = datetime.now()
        session = SessionInfo(
            session_id="s2",
            session_name="Co-op Adventure",
            host_id="p2",
            max_players=4,
            current_players=3,
            state=SessionState.IN_GAME,
            is_password_protected=True,
            created_at=created,
            zone_name="Temple of Titans",
            difficulty="hard",
        )

        session_dict = session.to_dict()

        assert session_dict["session_id"] == "s2"
        assert session_dict["session_name"] == "Co-op Adventure"
        assert session_dict["host_id"] == "p2"
        assert session_dict["max_players"] == 4
        assert session_dict["current_players"] == 3
        assert session_dict["state"] == "in_game"
        assert session_dict["is_password_protected"] is True
        assert session_dict["zone_name"] == "Temple of Titans"
        assert session_dict["difficulty"] == "hard"

    def test_session_from_dict(self):
        """Test creating session from dictionary."""
        session_dict = {
            "session_id": "s3",
            "session_name": "Quick Match",
            "host_id": "p3",
            "max_players": 2,
            "current_players": 1,
            "state": "lobby",
            "is_password_protected": False,
            "created_at": datetime.now().isoformat(),
            "game_mode": "co-op",
            "difficulty": "normal",
        }

        session = SessionInfo.from_dict(session_dict)

        assert session.session_id == "s3"
        assert session.session_name == "Quick Match"
        assert session.host_id == "p3"
        assert session.max_players == 2
        assert session.state == SessionState.LOBBY
        assert session.game_mode == "co-op"


class TestEnums:
    """Test enum types."""

    def test_network_role_enum(self):
        """Test NetworkRole enum."""
        assert NetworkRole.SERVER.value == "server"
        assert NetworkRole.CLIENT.value == "client"
        assert NetworkRole.PEER.value == "peer"

    def test_session_state_enum(self):
        """Test SessionState enum."""
        assert SessionState.DISCONNECTED.value == "disconnected"
        assert SessionState.CONNECTING.value == "connecting"
        assert SessionState.LOBBY.value == "lobby"
        assert SessionState.IN_GAME.value == "in_game"
        assert SessionState.PAUSED.value == "paused"
        assert SessionState.ENDING.value == "ending"

    def test_message_type_enum(self):
        """Test MessageType enum values."""
        # Connection types
        assert MessageType.CONNECT_REQUEST.value == "connect_request"
        assert MessageType.DISCONNECT.value == "disconnect"
        assert MessageType.HEARTBEAT.value == "heartbeat"

        # Session types
        assert MessageType.SESSION_CREATE.value == "session_create"
        assert MessageType.SESSION_JOIN.value == "session_join"
        assert MessageType.SESSION_START.value == "session_start"

        # State sync types
        assert MessageType.STATE_FULL.value == "state_full"
        assert MessageType.STATE_DELTA.value == "state_delta"

        # Player action types
        assert MessageType.PLAYER_INPUT.value == "player_input"
        assert MessageType.PLAYER_POSITION.value == "player_position"
        assert MessageType.PLAYER_CHAT.value == "player_chat"

    def test_sync_mode_enum(self):
        """Test SyncMode enum."""
        assert SyncMode.FULL_STATE.value == "full_state"
        assert SyncMode.DELTA_STATE.value == "delta_state"
        assert SyncMode.EVENT_BASED.value == "event_based"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
