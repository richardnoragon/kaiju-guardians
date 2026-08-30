"""Compatibility layer exposing the game state DI container.

This package mirrors the historical module path expected by several
runtime components and tests (``kaiju_guardians.core.state.container``).
It simply re-exports the concrete ``GameStateContainer`` implementation
located under ``core.state.implementations``.
"""

from ..implementations.game_state_container import GameStateContainer

__all__ = ["GameStateContainer"]
