"""
Integration tests for multiplayer system.

Tests complete multiplayer workflows including session creation,
joining, state synchronization, and lobby functionality.
"""

import asyncio

import pytest

from kaiju_guardians.multiplayer import (
    MultiplayerConfig,
    MultiplayerManager,
    SessionState,
)


class TestMultiplayerIntegration:
    """Integration tests for complete multiplayer workflows."""

    @pytest.fixture
    async def host_manager(self):
        """Create a host multiplayer manager."""
        manager = MultiplayerManager()
        config = MultiplayerConfig.lan_optimized()
        config_dict = config.to_dict()
        config_dict["host"] = "127.0.0.1"
        config_dict["port"] = 8000

        await manager.initialize("HostPlayer", config_dict)
        yield manager

        await manager.shutdown()

    @pytest.fixture
    async def client_manager(self):
        """Create a client multiplayer manager."""
        manager = MultiplayerManager()
        config = MultiplayerConfig.lan_optimized()
        config_dict = config.to_dict()
        config_dict["host"] = "127.0.0.1"
        config_dict["port"] = 8001

        await manager.initialize("ClientPlayer", config_dict)
        yield manager

        await manager.shutdown()

    @pytest.mark.asyncio
    async def test_create_and_host_session(self, host_manager):
        """Test creating and hosting a session."""
        session = await host_manager.create_and_host_session(
            "Integration Test Game", max_players=4
        )

        assert session is not None
        assert session.session_name == "Integration Test Game"
        assert session.max_players == 4
        assert session.current_players == 1
        assert session.state == SessionState.LOBBY
        assert host_manager.is_host()
        assert host_manager.is_in_session()

        # Verify host is in player list
        players = host_manager.session_manager.get_players()
        assert len(players) == 1
        assert players[0].player_name == "HostPlayer"

    @pytest.mark.asyncio
    async def test_lobby_ready_status(self, host_manager):
        """Test setting player ready status in lobby."""
        await host_manager.create_and_host_session("Ready Test", max_players=2)

        # Set ready status
        await host_manager.lobby_manager.set_ready_status(True)

        # Verify status
        player = host_manager.session_manager.get_player_info(
            host_manager.get_local_player_id()
        )
        assert player.is_ready is True

        # Unset ready
        await host_manager.lobby_manager.set_ready_status(False)
        assert player.is_ready is False

    @pytest.mark.asyncio
    async def test_character_selection(self, host_manager):
        """Test character selection in lobby."""
        await host_manager.create_and_host_session("Character Test", max_players=2)

        # Get available characters
        characters = host_manager.lobby_manager.get_available_characters()
        assert len(characters) > 0
        assert "godzilla" in characters

        # Select a character
        success = await host_manager.lobby_manager.select_character("godzilla")
        assert success is True

        # Verify selection
        player = host_manager.session_manager.get_player_info(
            host_manager.get_local_player_id()
        )
        assert player.character_id == "godzilla"

    @pytest.mark.asyncio
    async def test_chat_messaging(self, host_manager):
        """Test chat messaging in lobby."""
        await host_manager.create_and_host_session("Chat Test", max_players=2)

        # Send chat message
        await host_manager.lobby_manager.send_chat_message("Hello, world!")

        # Verify message in history
        history = host_manager.lobby_manager.get_chat_history()
        assert len(history) == 1

        player_id, message, timestamp = history[0]
        assert player_id == host_manager.get_local_player_id()
        assert message == "Hello, world!"
        assert timestamp > 0

    @pytest.mark.asyncio
    async def test_session_start(self, host_manager):
        """Test starting a game session."""
        await host_manager.create_and_host_session("Start Test", max_players=2)

        # Start session
        success = await host_manager.session_manager.start_session()
        assert success is True

        # Verify session state changed
        session = host_manager.session_manager.get_session_info()
        assert session.state == SessionState.IN_GAME

    @pytest.mark.asyncio
    async def test_session_leave(self, host_manager):
        """Test leaving a session."""
        await host_manager.create_and_host_session("Leave Test", max_players=2)

        assert host_manager.is_in_session()

        # Leave session
        await host_manager.session_manager.leave_session()

        # Verify left
        assert not host_manager.is_in_session()
        assert host_manager.session_manager.get_session_info() is None

    @pytest.mark.asyncio
    async def test_state_synchronization(self, host_manager):
        """Test game state synchronization."""
        await host_manager.create_and_host_session("Sync Test", max_players=2)

        # Start session
        await host_manager.session_manager.start_session()

        # Synchronize some test state
        from kaiju_guardians.multiplayer.interfaces import SyncMode

        test_state = {
            "player_positions": {
                host_manager.get_local_player_id(): {"x": 100.0, "y": 200.0}
            },
            "game_time": 45.0,
        }

        # This should not raise errors
        await host_manager.synchronizer.synchronize_state(
            test_state, SyncMode.FULL_STATE
        )

    @pytest.mark.asyncio
    async def test_multiplayer_update_loop(self, host_manager):
        """Test the multiplayer update loop."""
        await host_manager.create_and_host_session("Update Test", max_players=2)

        # Simulate game loop updates
        for _ in range(10):
            await host_manager.update(0.016)  # 60 FPS
            await asyncio.sleep(0.01)

        # Should complete without errors
        assert host_manager.is_in_session()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
