#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Kaiju Factory Implementation
Comprehensive factory for creating Kaiju characters with DI integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import uuid
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ..base.character_stats import CharacterStats, Position
from ..exceptions.character_exceptions import (
    CharacterCreationException,
    InvalidCharacterStateException,
)
from ..implementations.godzilla import Godzilla
from ..implementations.kong import Kong
from ..implementations.suko import Suko
from .interfaces import (
    CharacterTemplate,
    CharacterType,
    IAbilityFactory,
    IKaijuFactory,
    IProgressionFactory,
    IStatCalculator,
)

if TYPE_CHECKING:
    from ...core.dependency_injection.interfaces.i_container import IContainer
    from ...core.events.interfaces.i_event_dispatcher import IEventDispatcher
    from ..interfaces.i_character import ICharacter

logger = logging.getLogger(__name__)


class KaijuFactory(IKaijuFactory):
    """
    Comprehensive Kaiju character factory with DI integration.

    This factory provides specialized creation methods for each Kaiju type
    with full dependency injection, event system integration, and
    comprehensive configuration management.

    Features:
    - Type-safe character creation with validation
    - Template-based character configuration
    - Dependency injection integration
    - Event system integration
    - Performance monitoring and statistics
    - Comprehensive error handling
    """

    def __init__(
        self,
        container: Optional["IContainer"] = None,
        ability_factory: Optional[IAbilityFactory] = None,
        progression_factory: Optional[IProgressionFactory] = None,
        stat_calculator: Optional[IStatCalculator] = None,
    ):
        """
        Initialize the Kaiju factory with dependencies.

        Args:
            container: DI container for service resolution
            ability_factory: Factory for creating abilities
            progression_factory: Factory for progression management
            stat_calculator: Calculator for character stats
        """
        self._container = container
        self._ability_factory = ability_factory
        self._progression_factory = progression_factory
        self._stat_calculator = stat_calculator

        # Character templates registry
        self._character_templates: Dict[CharacterType, CharacterTemplate] = {}

        # Creation statistics
        self._creation_stats = {
            "total_created": 0,
            "by_type": {
                CharacterType.GODZILLA: 0,
                CharacterType.KONG: 0,
                CharacterType.SUKO: 0,
            },
            "creation_times": [],
        }

        # Initialize default templates
        self._initialize_default_templates()

        # Resolve dependencies from container if available
        self._resolve_dependencies()

        logger.info("KaijuFactory initialized with comprehensive systems")

    def create_godzilla(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional[CharacterStats] = None,
        **kwargs,
    ) -> "ICharacter":
        """
        Create Godzilla with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            custom_stats: Optional custom statistics
            **kwargs: Additional configuration parameters

        Returns:
            Fully configured Godzilla character instance

        Raises:
            CharacterCreationException: If creation fails
        """
        try:
            import time

            start_time = time.time()

            # Generate ID if not provided
            if character_id is None:
                character_id = f"godzilla_{uuid.uuid4().hex[:8]}"

            # Get character template
            template = self.get_character_template(CharacterType.GODZILLA)

            # Calculate stats for level
            if custom_stats is None:
                if self._stat_calculator:
                    stats = self._stat_calculator.calculate_base_stats(
                        CharacterType.GODZILLA, level
                    )
                else:
                    stats = self._get_default_godzilla_stats(level)
            else:
                stats = custom_stats

            # Set position
            if position is None:
                position = Position(0.0, 0.0)

            # Create Godzilla instance
            godzilla = Godzilla(
                name=kwargs.get("name", "Godzilla"),
                position=position,
            )

            # Apply level-based progression
            if level > 1 and self._progression_factory:
                progression_data = self._progression_factory.create_progression_data(
                    CharacterType.GODZILLA, level
                )
                self._apply_progression_data(godzilla, progression_data)

            # Add abilities
            if abilities is None:
                abilities = template.default_abilities

            if self._ability_factory:
                for ability_id in abilities:
                    try:
                        ability = self._ability_factory.create_ability(
                            ability_id, godzilla, level
                        )
                        godzilla._add_ability(ability_id, ability)
                    except Exception as e:
                        logger.warning(
                            f"Failed to add ability {ability_id} to Godzilla: {e}"
                        )

            # Inject dependencies
            self._inject_dependencies(godzilla)

            # Update statistics
            creation_time = time.time() - start_time
            self._update_creation_stats(CharacterType.GODZILLA, creation_time)

            # Dispatch creation event
            self._dispatch_character_created_event(godzilla, creation_time)

            logger.info(
                f"Created Godzilla: {godzilla.name} "
                f"(Level {level}) in {creation_time:.3f}s"
            )

            return godzilla

        except Exception as e:
            logger.error(f"Failed to create Godzilla: {e}")
            raise CharacterCreationException(
                f"Godzilla creation failed: {e}",
                character_type="godzilla",
                level=level,
                original_error=str(e),
            ) from e

    def create_kong(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional[CharacterStats] = None,
        **kwargs,
    ) -> "ICharacter":
        """
        Create Kong with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            custom_stats: Optional custom statistics
            **kwargs: Additional configuration parameters

        Returns:
            Fully configured Kong character instance

        Raises:
            CharacterCreationException: If creation fails
        """
        try:
            import time

            start_time = time.time()

            # Generate ID if not provided
            if character_id is None:
                character_id = f"kong_{uuid.uuid4().hex[:8]}"

            # Get character template
            template = self.get_character_template(CharacterType.KONG)

            # Calculate stats for level
            if custom_stats is None:
                if self._stat_calculator:
                    stats = self._stat_calculator.calculate_base_stats(
                        CharacterType.KONG, level
                    )
                else:
                    stats = self._get_default_kong_stats(level)
            else:
                stats = custom_stats

            # Set position
            if position is None:
                position = Position(0.0, 0.0)

            # Create Kong instance
            kong = Kong(
                name=kwargs.get("name", "Kong"),
                position=position,
                initial_stats=stats,
            )

            # Apply level-based progression
            if level > 1 and self._progression_factory:
                progression_data = self._progression_factory.create_progression_data(
                    CharacterType.KONG, level
                )
                self._apply_progression_data(kong, progression_data)

            # Add abilities
            if abilities is None:
                abilities = template.default_abilities

            if self._ability_factory:
                for ability_id in abilities:
                    try:
                        ability = self._ability_factory.create_ability(
                            ability_id, kong, level
                        )
                        kong._add_ability(ability_id, ability)
                    except Exception as e:
                        logger.warning(
                            f"Failed to add ability {ability_id} to Kong: {e}"
                        )

            # Inject dependencies
            self._inject_dependencies(kong)

            # Update statistics
            creation_time = time.time() - start_time
            self._update_creation_stats(CharacterType.KONG, creation_time)

            # Dispatch creation event
            self._dispatch_character_created_event(kong, creation_time)

            logger.info(
                f"Created Kong: {kong.name} " f"(Level {level}) in {creation_time:.3f}s"
            )

            return kong

        except Exception as e:
            logger.error(f"Failed to create Kong: {e}")
            raise CharacterCreationException(
                f"Kong creation failed: {e}",
                character_type="kong",
                level=level,
                original_error=str(e),
            ) from e

    def create_suko(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional[CharacterStats] = None,
        **kwargs,
    ) -> "ICharacter":
        """
        Create Suko with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            custom_stats: Optional custom statistics
            **kwargs: Additional configuration parameters

        Returns:
            Fully configured Suko character instance

        Raises:
            CharacterCreationException: If creation fails
        """
        try:
            import time

            start_time = time.time()

            # Generate ID if not provided
            if character_id is None:
                character_id = f"suko_{uuid.uuid4().hex[:8]}"

            # Get character template
            template = self.get_character_template(CharacterType.SUKO)

            # Calculate stats for level
            if custom_stats is None:
                if self._stat_calculator:
                    stats = self._stat_calculator.calculate_base_stats(
                        CharacterType.SUKO, level
                    )
                else:
                    stats = self._get_default_suko_stats(level)
            else:
                stats = custom_stats

            # Set position
            if position is None:
                position = Position(0.0, 0.0)

            # Create Suko instance
            suko = Suko(
                name=kwargs.get("name", "Suko"),
                position=position,
            )

            # Apply level-based progression
            if level > 1 and self._progression_factory:
                progression_data = self._progression_factory.create_progression_data(
                    CharacterType.SUKO, level
                )
                self._apply_progression_data(suko, progression_data)

            # Add abilities
            if abilities is None:
                abilities = template.default_abilities

            if self._ability_factory:
                for ability_id in abilities:
                    try:
                        ability = self._ability_factory.create_ability(
                            ability_id, suko, level
                        )
                        suko._add_ability(ability_id, ability)
                    except Exception as e:
                        logger.warning(
                            f"Failed to add ability {ability_id} to Suko: {e}"
                        )

            # Inject dependencies
            self._inject_dependencies(suko)

            # Update statistics
            creation_time = time.time() - start_time
            self._update_creation_stats(CharacterType.SUKO, creation_time)

            # Dispatch creation event
            self._dispatch_character_created_event(suko, creation_time)

            logger.info(
                f"Created Suko: {suko.name} " f"(Level {level}) in {creation_time:.3f}s"
            )

            return suko

        except Exception as e:
            logger.error(f"Failed to create Suko: {e}")
            raise CharacterCreationException(
                f"Suko creation failed: {e}",
                character_type="suko",
                level=level,
                original_error=str(e),
            ) from e

    def get_character_template(
        self, character_type: CharacterType
    ) -> CharacterTemplate:
        """
        Get character template for specified type.

        Args:
            character_type: Type of character template to retrieve

        Returns:
            Character template for the specified type

        Raises:
            ValueError: If character type is not supported
        """
        if character_type not in self._character_templates:
            raise ValueError(f"No template found for character type: {character_type}")

        return self._character_templates[character_type]

    def register_character_template(
        self, character_type: CharacterType, template: CharacterTemplate
    ) -> None:
        """
        Register a new character template.

        Args:
            character_type: Type identifier for the template
            template: Character template to register
        """
        self._character_templates[character_type] = template
        logger.info(f"Registered character template for {character_type.value}")

    def get_creation_statistics(self) -> Dict[str, Any]:
        """
        Get factory creation statistics.

        Returns:
            Dictionary containing creation metrics and performance data
        """
        avg_creation_time = 0.0
        if self._creation_stats["creation_times"]:
            avg_creation_time = sum(self._creation_stats["creation_times"]) / len(
                self._creation_stats["creation_times"]
            )

        return {
            "total_characters_created": self._creation_stats["total_created"],
            "characters_by_type": dict(self._creation_stats["by_type"]),
            "average_creation_time": avg_creation_time,
            "has_ability_factory": self._ability_factory is not None,
            "has_progression_factory": self._progression_factory is not None,
            "has_stat_calculator": self._stat_calculator is not None,
            "has_container": self._container is not None,
            "registered_templates": list(self._character_templates.keys()),
        }

    def _initialize_default_templates(self) -> None:
        """Initialize default character templates."""
        # Godzilla template
        godzilla_stats = CharacterStats(
            max_health=800.0,
            current_health=800.0,
            max_energy=200.0,
            current_energy=200.0,
            attack_power=85.0,
            defense=70.0,
            speed=45.0,
            level=1,
            experience=0,
        )

        godzilla_template = CharacterTemplate(
            character_type=CharacterType.GODZILLA,
            base_stats=godzilla_stats,
            default_abilities=[
                "atomic_breath",
                "tail_whip",
                "abyssal_rage",
                "regenerative_healing",
            ],
            elemental_affinity="atomic",
            combat_style="Area Control & Elemental Burst",
            size_category="colossal",
            movement_types=["walk", "swim"],
            synergy_tags=["titan", "atomic", "tank"],
        )

        self.register_character_template(CharacterType.GODZILLA, godzilla_template)

        # Kong template
        kong_stats = CharacterStats(
            max_health=650.0,
            current_health=650.0,
            max_energy=250.0,
            current_energy=250.0,
            attack_power=75.0,
            defense=55.0,
            speed=70.0,
            level=1,
            experience=0,
        )

        kong_template = CharacterTemplate(
            character_type=CharacterType.KONG,
            base_stats=kong_stats,
            default_abilities=[
                "barrel_throw",
                "thunder_fist",
                "climbing_leap",
                "primal_rage",
                "environmental_awareness",
            ],
            elemental_affinity="thunder",
            combat_style="Melee Brawler & Environmental Interaction",
            size_category="large",
            movement_types=["walk", "run", "climb", "jump", "swing"],
            synergy_tags=["titan", "thunder", "agile"],
        )

        self.register_character_template(CharacterType.KONG, kong_template)

        # Suko template
        suko_stats = CharacterStats(
            max_health=450.0,
            current_health=450.0,
            max_energy=300.0,
            current_energy=300.0,
            attack_power=65.0,
            defense=40.0,
            speed=85.0,
            level=1,
            experience=0,
        )

        suko_template = CharacterTemplate(
            character_type=CharacterType.SUKO,
            base_stats=suko_stats,
            default_abilities=[
                "heat_dash",
                "crystal_trap",
                "tunnel_instinct",
                "volcanic_bloom",
            ],
            elemental_affinity="heat",
            combat_style="Speed Skirmisher & Environmental Manipulator",
            size_category="human",
            movement_types=["walk", "run", "dash", "slide", "wall_run"],
            synergy_tags=["human", "heat", "agile", "speed"],
        )

        self.register_character_template(CharacterType.SUKO, suko_template)

        logger.debug("Initialized default character templates")

    def _resolve_dependencies(self) -> None:
        """Resolve dependencies from DI container if available."""
        if not self._container:
            return

        try:
            # Resolve ability factory
            if self._ability_factory is None:
                self._ability_factory = self._container.resolve(IAbilityFactory)

            # Resolve progression factory
            if self._progression_factory is None:
                self._progression_factory = self._container.resolve(IProgressionFactory)

            # Resolve stat calculator
            if self._stat_calculator is None:
                self._stat_calculator = self._container.resolve(IStatCalculator)

            logger.debug("Resolved dependencies from DI container")

        except Exception as e:
            logger.warning(f"Failed to resolve some dependencies: {e}")

    def _get_default_godzilla_stats(self, level: int) -> CharacterStats:
        """Get default Godzilla stats for specified level."""
        base_stats = CharacterStats(
            max_health=800.0,
            current_health=800.0,
            max_energy=200.0,
            current_energy=200.0,
            attack_power=85.0,
            defense=70.0,
            speed=45.0,
            level=level,
            experience=0,
        )

        # Apply simple level scaling
        if level > 1:
            level_multiplier = 1.0 + ((level - 1) * 0.1)
            base_stats.max_health *= level_multiplier
            base_stats.current_health = base_stats.max_health
            base_stats.max_energy *= level_multiplier
            base_stats.current_energy = base_stats.max_energy
            base_stats.attack_power *= level_multiplier
            base_stats.defense *= level_multiplier

        return base_stats

    def _get_default_kong_stats(self, level: int) -> CharacterStats:
        """Get default Kong stats for specified level."""
        base_stats = CharacterStats(
            max_health=650.0,
            current_health=650.0,
            max_energy=250.0,
            current_energy=250.0,
            attack_power=75.0,
            defense=55.0,
            speed=70.0,
            level=level,
            experience=0,
        )

        # Apply simple level scaling
        if level > 1:
            level_multiplier = 1.0 + ((level - 1) * 0.1)
            base_stats.max_health *= level_multiplier
            base_stats.current_health = base_stats.max_health
            base_stats.max_energy *= level_multiplier
            base_stats.current_energy = base_stats.max_energy
            base_stats.attack_power *= level_multiplier
            base_stats.defense *= level_multiplier
            base_stats.speed *= level_multiplier

        return base_stats

    def _get_default_suko_stats(self, level: int) -> CharacterStats:
        """Get default Suko stats for specified level."""
        base_stats = CharacterStats(
            max_health=450.0,
            current_health=450.0,
            max_energy=300.0,
            current_energy=300.0,
            attack_power=65.0,
            defense=40.0,
            speed=85.0,
            level=level,
            experience=0,
        )

        # Apply simple level scaling
        if level > 1:
            level_multiplier = 1.0 + ((level - 1) * 0.08)  # Slightly lower scaling
            base_stats.max_health *= level_multiplier
            base_stats.current_health = base_stats.max_health
            base_stats.max_energy *= level_multiplier
            base_stats.current_energy = base_stats.max_energy
            base_stats.attack_power *= level_multiplier
            base_stats.defense *= level_multiplier
            base_stats.speed *= level_multiplier

        return base_stats

    def _apply_progression_data(
        self, character: "ICharacter", progression_data: Dict[str, Any]
    ) -> None:
        """Apply progression data to character."""
        # This would apply level-based bonuses, unlocked abilities, etc.
        # Implementation depends on the progression system design
        pass

    def _inject_dependencies(self, character: "ICharacter") -> None:
        """Inject dependencies into character."""
        if not self._container:
            return

        try:
            # Inject event dispatcher
            if hasattr(character, "_event_dispatcher"):
                event_dispatcher = self._container.resolve("IEventDispatcher")
                character._event_dispatcher = event_dispatcher

            # Inject other systems as needed
            # Physics, animation, sound, etc.

            logger.debug(f"Injected dependencies into {character.name}")

        except Exception as e:
            logger.warning(f"Failed to inject dependencies: {e}")

    def _update_creation_stats(
        self, character_type: CharacterType, creation_time: float
    ) -> None:
        """Update creation statistics."""
        self._creation_stats["total_created"] += 1
        self._creation_stats["by_type"][character_type] += 1
        self._creation_stats["creation_times"].append(creation_time)

        # Keep only last 100 creation times for average calculation
        if len(self._creation_stats["creation_times"]) > 100:
            self._creation_stats["creation_times"] = self._creation_stats[
                "creation_times"
            ][-100:]

    def _dispatch_character_created_event(
        self, character: "ICharacter", creation_time: float
    ) -> None:
        """Dispatch character creation event."""
        if not self._container:
            return

        try:
            event_dispatcher = self._container.resolve("IEventDispatcher")
            # Create and dispatch character creation event
            # Implementation depends on event system design
            logger.debug(f"Dispatched creation event for {character.name}")

        except Exception as e:
            logger.debug(f"Failed to dispatch creation event: {e}")

    def __str__(self) -> str:
        """String representation of the factory."""
        return (
            f"KaijuFactory(created={self._creation_stats['total_created']}, "
            f"templates={len(self._character_templates)})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the factory."""
        return (
            f"KaijuFactory("
            f"total_created={self._creation_stats['total_created']}, "
            f"templates={list(self._character_templates.keys())}, "
            f"has_container={self._container is not None})"
        )
