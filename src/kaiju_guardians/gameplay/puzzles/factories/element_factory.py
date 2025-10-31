"""Element Factory for creating puzzle elements.

This module creates individual puzzle elements that compose puzzles.
"""

from typing import Any, Dict, Type

from kaiju_guardians.gameplay.puzzles.interfaces import IPuzzleElement


class ElementFactory:
    """Factory for creating puzzle elements."""

    def __init__(self) -> None:
        """Initialize the element factory."""
        self._element_types: Dict[str, Type[IPuzzleElement]] = {}
        self._register_element_types()

    def _register_element_types(self) -> None:
        """Register available element types."""
        from kaiju_guardians.gameplay.puzzles.elements import (
            grid_cell,
            mirror_element,
            prism_element,
        )

        self._element_types["grid_cell"] = grid_cell.GridCell
        self._element_types["mirror"] = mirror_element.MirrorElement
        self._element_types["prism"] = prism_element.PrismElement

    def create_element(
        self, element_type: str, config: Dict[str, Any]
    ) -> IPuzzleElement:
        """Create a puzzle element.

        Args:
            element_type: Type of element to create
            config: Element configuration

        Returns:
            New element instance

        Raises:
            ValueError: If element type is not supported
        """
        if element_type not in self._element_types:
            raise ValueError(f"Unsupported element type: {element_type}")

        element_class = self._element_types[element_type]
        element = element_class()
        element.initialize(config)
        return element

    def get_supported_types(self) -> list[str]:
        """Get list of supported element types.

        Returns:
            List of element type names
        """
        return list(self._element_types.keys())
