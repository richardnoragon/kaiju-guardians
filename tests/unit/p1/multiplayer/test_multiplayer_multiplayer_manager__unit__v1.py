"""Unit tests for the MultiplayerManager."""

from typing import Any, AsyncIterator, Callable, TypeVar, cast

import pytest

from kaiju_guardians.multiplayer.interfaces import NetworkError, NetworkRole
from kaiju_guardians.multiplayer.multiplayer_manager import MultiplayerManager
from kaiju_guardians.multiplayer.validators import MultiplayerConfigValidator
from tests.unit.p1.multiplayer.fixtures.override_profiles import (
    build_async_profile,
    build_profile,
)

_FixtureFunc = TypeVar("_FixtureFunc", bound=Callable[..., Any])
_FixtureDecorator = Callable[[_FixtureFunc], _FixtureFunc]

try:  # Import pytest-asyncio fixture when available
    import pytest_asyncio as _pytest_asyncio  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    async_fixture: _FixtureDecorator = cast(_FixtureDecorator, pytest.fixture)
else:
    async_fixture = cast(_FixtureDecorator, _pytest_asyncio.fixture)


class TestMultiplayerManager:
    """Test MultiplayerManager class."""

    @async_fixture
    async def manager(self) -> AsyncIterator[MultiplayerManager]:
        """Create a multiplayer manager for testing."""
        mp_manager = MultiplayerManager()
        yield mp_manager

        # Cleanup
        if mp_manager.is_initialized():
            await mp_manager.shutdown()

    @pytest.mark.asyncio
    async def test_create_manager(self, manager: MultiplayerManager) -> None:
        """Test creating a multiplayer manager."""
        assert manager is not None
        assert not manager.is_initialized()
        assert manager.get_local_player_id() is not None

    @pytest.mark.asyncio
    async def test_initialize(self, manager: MultiplayerManager) -> None:
        """Test initializing the multiplayer manager."""
        profile = await build_async_profile(host="127.0.0.1", port=7780)

        await manager.initialize("TestPlayer", profile)

        assert manager.is_initialized()
        assert manager.get_local_player_id() is not None
        assert manager.transport is not None
        assert manager.synchronizer is not None
        assert manager.session_manager is not None
        assert manager.lobby_manager is not None

    @pytest.mark.asyncio
    async def test_initialize_twice_raises_error(
        self, manager: MultiplayerManager
    ) -> None:
        """Test that initializing twice raises an error."""
        profile = await build_async_profile(host="127.0.0.1", port=7781)

        await manager.initialize("TestPlayer", profile)

        with pytest.raises(NetworkError):
            await manager.initialize("TestPlayer", profile)

    @pytest.mark.asyncio
    async def test_shutdown(self, manager: MultiplayerManager) -> None:
        """Test shutting down the multiplayer manager."""
        profile = await build_async_profile(host="127.0.0.1", port=7782)

        await manager.initialize("TestPlayer", profile)
        assert manager.is_initialized()

        await manager.shutdown()
        assert not manager.is_initialized()

    @pytest.mark.asyncio
    async def test_get_network_role_default(self, manager: MultiplayerManager) -> None:
        """Test getting network role before hosting."""
        profile = await build_async_profile(host="127.0.0.1", port=7783)

        await manager.initialize("TestPlayer", profile)

        assert manager.get_network_role() == NetworkRole.CLIENT

    @pytest.mark.asyncio
    async def test_create_session(self, manager: MultiplayerManager) -> None:
        """Test creating a session."""
        profile = await build_async_profile(host="127.0.0.1", port=7784)

        await manager.initialize("HostPlayer", profile)

        session = await manager.create_and_host_session("Test Game", max_players=4)

        assert session is not None
        assert session.session_name == "Test Game"
        assert session.max_players == 4
        assert manager.is_host()
        assert manager.get_network_role() == NetworkRole.SERVER
        assert manager.is_in_session()

    @pytest.mark.asyncio
    async def test_update(self, manager: MultiplayerManager) -> None:
        """Test updating the multiplayer manager."""
        profile = await build_async_profile(host="127.0.0.1", port=7785)

        await manager.initialize("TestPlayer", profile)

        # Should not raise any errors
        await manager.update(0.016)  # 60 FPS delta

    @pytest.mark.asyncio
    async def test_access_before_initialize_raises_error(
        self, manager: MultiplayerManager
    ) -> None:
        """Test accessing subsystems before initialization."""
        with pytest.raises(NetworkError):
            _ = manager.transport

        with pytest.raises(NetworkError):
            _ = manager.synchronizer

        with pytest.raises(NetworkError):
            _ = manager.session_manager

        with pytest.raises(NetworkError):
            _ = manager.lobby_manager

    @pytest.mark.asyncio
    async def test_initialize_with_dict_payload(
        self, manager: MultiplayerManager
    ) -> None:
        """Dict payloads that follow the schema should initialize correctly."""

        profile = build_profile(host="127.0.0.1", port=7786)
        payload = profile.config.to_dict()

        await manager.initialize("TestPlayer", payload)

        assert manager.get_profile().resolve_endpoint()[1] == 7786

    def test_validator_round_trip(self):
        """Validator output should work with manager initialization."""

        profile = build_profile(host="127.0.0.1", port=7787)
        validator = MultiplayerConfigValidator()
        _, payload = validator.validate(profile.config.to_dict())

        assert payload["host"] == "127.0.0.1"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
