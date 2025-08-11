# 🎮 Character Factory System Usage Guide
## Kaiju Guardians: Earth's Protectors - Developer Guide

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: ✅ Complete Guide  
> **Audience**: Game Developers

---

## 📋 Quick Start

### Basic Setup

```python
from kaiju_guardians.characters.factories import (
    KaijuFactory,
    CharacterBuilder,
    CharacterType
)
from kaiju_guardians.core.dependency_injection import DIContainer

# Initialize DI container and register services
container = DIContainer()
container.register_singleton(IKaijuFactory, KaijuFactory)
container.register_transient(ICharacterBuilder, CharacterBuilder)

# Get factory instances
kaiju_factory = container.resolve(IKaijuFactory)
character_builder = container.resolve(ICharacterBuilder)
```

### Simple Character Creation

```python
# Create Godzilla with default settings
godzilla = kaiju_factory.create_godzilla()

# Create Kong at level 5
kong = kaiju_factory.create_kong(level=5)

# Create Suko with custom position
suko = kaiju_factory.create_suko(
    level=3,
    position=Position(100, 200)
)
```

---

## 🏭 Factory System Components

### 1. KaijuFactory - Character Creation

**Basic Usage**:
```python
# Create characters with different configurations
godzilla = kaiju_factory.create_godzilla(
    character_id="player_godzilla_001",
    level=10,
    position=Position(500, 300),
    abilities=["atomic_breath", "tail_whip", "abyssal_rage"]
)

# Create with custom stats
custom_stats = CharacterStats(
    max_health=1200.0,
    max_energy=250.0,
    attack_power=100.0,
    defense=80.0,
    speed=50.0
)

enhanced_godzilla = kaiju_factory.create_godzilla(
    level=15,
    custom_stats=custom_stats
)
```

**Advanced Configuration**:
```python
# Create character with additional configuration
godzilla = kaiju_factory.create_godzilla(
    level=20,
    abilities=["atomic_breath", "tectonic_roar", "void_breaker"],
    name="Ancient Godzilla",
    elemental_affinity="atomic",
    size_category="colossal"
)

# Get factory statistics
stats = kaiju_factory.get_creation_statistics()
print(f"Characters created: {stats['total_created']}")
print(f"By type: {stats['by_type']}")
```

### 2. CharacterBuilder - Fluent Creation

**Step-by-Step Building**:
```python
# Fluent character creation
character = (character_builder
    .set_character_type(CharacterType.GODZILLA)
    .set_level(12)
    .set_position(Position(300, 150))
    .add_ability("atomic_breath")
    .add_ability("tail_whip")
    .add_ability("regenerative_healing")
    .set_config("elemental_affinity", "atomic")
    .build())

# Reset for next character
character_builder.reset()
```

**Template-Based Building**:
```python
# Apply character template
godzilla_template = CharacterTemplate(
    character_type=CharacterType.GODZILLA,
    base_stats=CharacterStats(max_health=800.0, attack_power=85.0),
    default_abilities=["atomic_breath", "tail_whip"],
    elemental_affinity="atomic",
    combat_style="Area Control"
)

character = (character_builder
    .apply_template(godzilla_template)
    .set_level(8)
    .build())
```

### 3. AbilityFactory - Ability Management

**Creating Abilities**:
```python
ability_factory = container.resolve(IAbilityFactory)

# Create ability for character
atomic_breath = ability_factory.create_ability(
    "atomic_breath",
    owner=godzilla,
    level=5
)

# Create with custom scaling
enhanced_ability = ability_factory.create_ability(
    "tail_whip",
    owner=godzilla,
    level=3,
    custom_scaling={
        "damage": 1.25,
        "cooldown": 0.85,
        "range": 1.1
    }
)
```

**Ability Validation**:
```python
# Check if ability is valid for character type
is_valid = ability_factory.validate_ability_for_character(
    "atomic_breath", CharacterType.GODZILLA
)

# Get available abilities for character type and level
available_abilities = ability_factory.get_abilities_for_character(
    CharacterType.KONG, level=10
)
```

### 4. ProgressionFactory - Character Advancement

**Level Progression**:
```python
progression_factory = container.resolve(IProgressionFactory)

# Get progression data for character
progression_data = progression_factory.create_progression_data(
    CharacterType.GODZILLA, level=15
)

print(f"Unlocked abilities: {progression_data['unlocked_abilities']}")
print(f"Level bonuses: {progression_data['level_bonuses']}")
print(f"Experience required: {progression_data['experience_required']}")
```

**Stat Scaling**:
```python
# Calculate scaled stats for level
base_stats = CharacterStats(max_health=800.0, attack_power=85.0)
scaled_stats = progression_factory.calculate_level_stats(
    CharacterType.GODZILLA, base_stats, level=20
)

print(f"Level 20 health: {scaled_stats.max_health}")
print(f"Level 20 attack: {scaled_stats.attack_power}")
```

### 5. SynergyFactory - Team Bonuses

**Team Synergy Calculation**:
```python
synergy_factory = container.resolve(ISynergyFactory)

# Calculate team synergy
team_characters = [godzilla, kong, suko]
team_synergy = synergy_factory.calculate_team_synergy(team_characters)

print(f"Team bonuses: {team_synergy}")
# Output: {'titan_resonance': 0.15, 'kaiju_dominance': 0.30, ...}
```

**Individual Character Synergy**:
```python
# Get synergy bonus for specific character
individual_bonus = synergy_factory.get_synergy_bonus(
    godzilla, [kong, suko]
)

# Check available synergies
available_synergies = synergy_factory.get_available_synergies([
    CharacterType.GODZILLA, CharacterType.KONG
])
```

### 6. StatCalculator - Stat Management

**Base Stat Calculation**:
```python
stat_calculator = container.resolve(IStatCalculator)

# Calculate base stats for character type and level
base_stats = stat_calculator.calculate_base_stats(
    CharacterType.KONG, level=15
)

# Apply synergy bonuses
synergy_bonuses = {"attack_power": 0.15, "speed": 0.10}
enhanced_stats = stat_calculator.apply_synergy_bonuses(
    base_stats, synergy_bonuses
)
```

**Effective Stats with Modifiers**:
```python
# Calculate effective stats with temporary modifiers
temporary_modifiers = {
    "attack_power_multiplier": 1.2,
    "speed_multiplier": 1.15
}

effective_stats = stat_calculator.calculate_effective_stats(
    character, temporary_modifiers
)
```

### 7. EquipmentManager - Equipment System

**Equipment Management**:
```python
equipment_manager = container.resolve(IEquipmentManager)

# Equip items to character
equipment_manager.equip_item(
    godzilla, "abyssal_plating_mk1", "armor_plating"
)
equipment_manager.equip_item(
    godzilla, "oceanic_core", "core_enhancement"
)

# Get equipment bonuses
bonuses = equipment_manager.get_equipment_bonuses(godzilla)
print(f"Equipment bonuses: {bonuses}")
# Output: {'defense': 15.0, 'max_health': 50.0, 'max_energy': 30.0}
```

**Equipment Validation**:
```python
# Check if item can be equipped
can_equip = equipment_manager.validate_equipment(
    CharacterType.GODZILLA, "ridge_gauntlets", "armor_plating"
)

# Get available slots for character type
available_slots = equipment_manager.get_available_slots(
    CharacterType.KONG
)
```

### 8. AbilityComposer - Advanced Abilities

**Complex Ability Composition**:
```python
ability_composer = container.resolve(IAbilityComposer)

# Create complex ability with multiple effects
enhanced_atomic_breath = ability_composer.compose_ability(
    base_template=atomic_breath_template,
    effects=[
        {
            "type": "damage_over_time",
            "parameters": {"duration": 5.0, "damage_per_second": 20.0}
        },
        {
            "type": "area_damage",
            "parameters": {"radius": 4.0, "damage_multiplier": 0.8}
        },
        {
            "type": "critical_strike",
            "parameters": {"chance": 0.25, "multiplier": 2.0}
        }
    ],
    conditions=[
        {
            "type": "health_threshold",
            "parameters": {"threshold": 0.5, "below": True}
        }
    ]
)
```

---

## 🎯 Common Usage Patterns

### Pattern 1: Complete Character Setup

```python
def create_player_character(character_type: CharacterType, level: int) -> ICharacter:
    """Create a fully configured player character."""
    
    # Get required services
    kaiju_factory = container.resolve(IKaijuFactory)
    progression_factory = container.resolve(IProgressionFactory)
    equipment_manager = container.resolve(IEquipmentManager)
    
    # Create character based on type
    if character_type == CharacterType.GODZILLA:
        character = kaiju_factory.create_godzilla(level=level)
    elif character_type == CharacterType.KONG:
        character = kaiju_factory.create_kong(level=level)
    elif character_type == CharacterType.SUKO:
        character = kaiju_factory.create_suko(level=level)
    
    # Apply progression bonuses
    progression_data = progression_factory.create_progression_data(
        character_type, level
    )
    
    # Equip default items based on character type
    if character_type == CharacterType.GODZILLA:
        equipment_manager.equip_item(character, "abyssal_plating_mk1", "armor_plating")
        equipment_manager.equip_item(character, "oceanic_core", "core_enhancement")
    
    return character
```

### Pattern 2: Team Creation with Synergy

```python
def create_balanced_team(levels: List[int]) -> List[ICharacter]:
    """Create a balanced team with optimal synergy."""
    
    character_types = [CharacterType.GODZILLA, CharacterType.KONG, CharacterType.SUKO]
    team = []
    
    # Create each character
    for char_type, level in zip(character_types, levels):
        character = create_player_character(char_type, level)
        team.append(character)
    
    # Calculate and apply team synergy
    synergy_factory = container.resolve(ISynergyFactory)
    team_synergy = synergy_factory.calculate_team_synergy(team)
    
    # Apply synergy bonuses to each character
    stat_calculator = container.resolve(IStatCalculator)
    for character in team:
        enhanced_stats = stat_calculator.apply_synergy_bonuses(
            character.stats, team_synergy
        )
        # Apply enhanced stats to character (implementation specific)
    
    return team
```

### Pattern 3: Dynamic Ability Enhancement

```python
def enhance_character_abilities(character: ICharacter, enhancement_level: int):
    """Dynamically enhance character abilities based on progression."""
    
    ability_composer = container.resolve(IAbilityComposer)
    
    for ability_name, ability in character.abilities.items():
        # Add effects based on enhancement level
        if enhancement_level >= 5:
            ability_composer.add_effect(
                ability, "critical_strike", {"chance": 0.1}
            )
        
        if enhancement_level >= 10:
            ability_composer.add_effect(
                ability, "damage_over_time", {"duration": 3.0}
            )
        
        if enhancement_level >= 15:
            ability_composer.add_effect(
                ability, "area_damage", {"radius": 2.0}
            )
```

### Pattern 4: Equipment Optimization

```python
def optimize_character_equipment(character: ICharacter, focus: str):
    """Optimize character equipment based on focus (damage, defense, speed)."""
    
    equipment_manager = container.resolve(IEquipmentManager)
    character_type = CharacterType.GODZILLA  # Get from character
    
    # Get available slots
    available_slots = equipment_manager.get_available_slots(character_type)
    
    # Equipment recommendations based on focus
    equipment_sets = {
        "damage": {
            "armor_plating": "enhanced_plating_mk2",
            "core_enhancement": "power_core_mk3",
            "tail_augmentation": "damage_amplifier"
        },
        "defense": {
            "armor_plating": "fortress_plating_mk3",
            "core_enhancement": "shield_core_mk2",
            "tail_augmentation": "defensive_spikes"
        },
        "speed": {
            "armor_plating": "lightweight_plating",
            "core_enhancement": "agility_core",
            "tail_augmentation": "mobility_enhancer"
        }
    }
    
    # Equip recommended items
    if focus in equipment_sets:
        for slot, item_id in equipment_sets[focus].items():
            if slot in available_slots:
                equipment_manager.equip_item(character, item_id, slot)
```

---

## 🔧 Configuration Examples

### Factory Configuration

```python
# Configure factory system
factory_config = {
    "character_templates": {
        "godzilla": {
            "base_stats": {
                "max_health": 800.0,
                "max_energy": 200.0,
                "attack_power": 85.0,
                "defense": 70.0,
                "speed": 45.0
            },
            "default_abilities": [
                "atomic_breath",
                "tail_whip",
                "regenerative_healing"
            ],
            "elemental_affinity": "atomic",
            "combat_style": "Area Control & Elemental Burst"
        }
    },
    "ability_templates": {
        "atomic_breath": {
            "base_damage": 120.0,
            "base_cooldown": 8.0,
            "base_energy_cost": 40.0,
            "scaling_factors": {
                "damage": 1.2,
                "cooldown": 0.95
            }
        }
    },
    "progression_curves": {
        "godzilla": {
            "health_scaling": {"type": "exponential", "base": 1.08},
            "attack_scaling": {"type": "exponential", "base": 1.05},
            "experience_curve": [0, 100, 250, 450, 700, 1000]
        }
    }
}
```

### DI Container Setup

```python
def setup_character_factory_system(container: DIContainer):
    """Complete setup of character factory system."""
    
    # Register core interfaces
    container.register_singleton(IKaijuFactory, KaijuFactory)
    container.register_singleton(IAbilityFactory, AbilityFactory)
    container.register_singleton(IProgressionFactory, ProgressionFactory)
    container.register_singleton(ISynergyFactory, SynergyFactory)
    container.register_singleton(IStatCalculator, StatCalculator)
    container.register_singleton(IEquipmentManager, EquipmentManager)
    container.register_singleton(IAbilityComposer, AbilityComposer)
    
    # Register builder as transient (new instance each time)
    container.register_transient(ICharacterBuilder, CharacterBuilder)
    
    # Configure factory dependencies
    container.configure_factory_dependencies()
    
    # Initialize factory system
    initialize_factory_templates(container)
```

---

## 🚨 Error Handling

### Common Error Scenarios

```python
try:
    # Character creation with validation
    character = kaiju_factory.create_godzilla(level=5)
except CharacterCreationException as e:
    logger.error(f"Character creation failed: {e}")
    # Handle creation failure
except InvalidCharacterStateException as e:
    logger.error(f"Invalid character state: {e}")
    # Handle state validation failure

try:
    # Ability creation with validation
    ability = ability_factory.create_ability("atomic_breath", character)
except AbilityException as e:
    logger.error(f"Ability creation failed: {e}")
    # Handle ability creation failure

try:
    # Equipment validation
    success = equipment_manager.equip_item(character, "invalid_item", "slot")
    if not success:
        logger.warning("Equipment operation failed")
except ValueError as e:
    logger.error(f"Equipment validation failed: {e}")
```

### Graceful Degradation

```python
def create_character_with_fallback(character_type: CharacterType, level: int) -> ICharacter:
    """Create character with fallback options."""
    
    try:
        # Try primary creation method
        return create_player_character(character_type, level)
    except CharacterCreationException:
        # Fallback to basic creation
        logger.warning("Using fallback character creation")
        kaiju_factory = container.resolve(IKaijuFactory)
        return kaiju_factory.create_godzilla(level=1)  # Safe default
```

---

## 📊 Performance Optimization

### Caching Strategies

```python
# Cache frequently used templates
template_cache = {}

def get_cached_template(character_type: CharacterType) -> CharacterTemplate:
    """Get character template with caching."""
    if character_type not in template_cache:
        kaiju_factory = container.resolve(IKaijuFactory)
        template_cache[character_type] = kaiju_factory.get_character_template(character_type)
    return template_cache[character_type]
```

### Batch Operations

```python
def create_multiple_characters(character_configs: List[Dict]) -> List[ICharacter]:
    """Create multiple characters efficiently."""
    
    characters = []
    kaiju_factory = container.resolve(IKaijuFactory)
    
    # Group by character type for efficiency
    configs_by_type = {}
    for config in character_configs:
        char_type = config["type"]
        if char_type not in configs_by_type:
            configs_by_type[char_type] = []
        configs_by_type[char_type].append(config)
    
    # Create characters by type
    for char_type, configs in configs_by_type.items():
        for config in configs:
            if char_type == CharacterType.GODZILLA:
                character = kaiju_factory.create_godzilla(**config)
            # ... other types
            characters.append(character)
    
    return characters
```

---

## 🧪 Testing Examples

### Unit Testing

```python
import pytest
from unittest.mock import Mock

class TestCharacterFactory:
    def setup_method(self):
        self.container = DIContainer()
        setup_character_factory_system(self.container)
        self.kaiju_factory = self.container.resolve(IKaijuFactory)
    
    def test_create_godzilla_basic(self):
        """Test basic Godzilla creation."""
        godzilla = self.kaiju_factory.create_godzilla()
        
        assert godzilla.name == "Godzilla"
        assert godzilla.stats.level == 1
        assert len(godzilla.abilities) > 0
    
    def test_create_godzilla_custom_level(self):
        """Test Godzilla creation with custom level."""
        godzilla = self.kaiju_factory.create_godzilla(level=10)
        
        assert godzilla.stats.level == 10
        assert godzilla.stats.max_health > 800.0  # Scaled stats
    
    def test_character_builder_fluent_api(self):
        """Test character builder fluent API."""
        builder = self.container.resolve(ICharacterBuilder)
        
        character = (builder
            .set_character_type(CharacterType.GODZILLA)
            .set_level(5)
            .add_ability("atomic_breath")
            .build())
        
        assert character.stats.level == 5
        assert "atomic_breath" in character.abilities
```

### Integration Testing

```python
class TestFactoryIntegration:
    def test_complete_character_creation_flow(self):
        """Test complete character creation with all systems."""
        container = DIContainer()
        setup_character_factory_system(container)
        
        # Create character
        character = create_player_character(CharacterType.GODZILLA, level=10)
        
        # Verify integration
        assert character.stats.level == 10
        assert len(character.abilities) > 0
        
        # Test equipment system
        equipment_manager = container.resolve(IEquipmentManager)
        success = equipment_manager.equip_item(
            character, "abyssal_plating_mk1", "armor_plating"
        )
        assert success
        
        # Test synergy system
        team = [character]
        synergy_factory = container.resolve(ISynergyFactory)
        synergy = synergy_factory.calculate_team_synergy(team)
        assert isinstance(synergy, dict)
```

---

## 📚 Best Practices

### 1. Factory Usage

- **Use DI Container**: Always resolve factories through the DI container
- **Cache Templates**: Cache frequently used character and ability templates
- **Validate Early**: Validate parameters before expensive operations
- **Handle Errors**: Implement proper error handling and fallback strategies

### 2. Performance

- **Batch Operations**: Group similar operations for better performance
- **Lazy Loading**: Load expensive resources only when needed
- **Memory Management**: Properly dispose of unused character instances
- **Monitor Metrics**: Track factory performance and optimize bottlenecks

### 3. Configuration

- **Environment-Specific**: Use different configurations for development/production
- **Validation**: Validate configuration files at startup
- **Hot Reloading**: Support configuration changes without restart
- **Documentation**: Document all configuration options and their effects

### 4. Testing

- **Unit Tests**: Test each factory component in isolation
- **Integration Tests**: Test factory system interactions
- **Performance Tests**: Verify performance targets are met
- **Error Tests**: Test error handling and edge cases

---

## 🔗 Related Documentation

- [`Character Factory System Architecture`](../../technical/architecture/character_factory_system_architecture.md)
- [`Character Factory API Reference`](../../technical/api/character_factory_api_reference.md)
- [`Dependency Injection Guide`](../../technical/architecture/di_usage_guide.md)
- [`Character System Design`](../../design/characters/character_abilities_progression.md)

---

*Character Factory Usage Guide completed on 2025-08-11 | Next update: As needed*