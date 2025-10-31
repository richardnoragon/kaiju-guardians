"""Shim module preserving the legacy game state DI container import path."""

from ..implementations.game_state_container import GameStateContainer

__all__ = ["GameStateContainer"]
