# 📋 Event Schema and Validation Implementation
## Kaiju Guardians: Earth's Protectors - Type-Safe Event System with Versioning

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Complete Implementation Specification  
> **Priority**: Critical - Event System Component

---

## 📋 Table of Contents

- [📋 Event Schema and Validation Implementation](#-event-schema-and-validation-implementation)
  - [Kaiju Guardians: Earth's Protectors - Type-Safe Event System with Versioning](#kaiju-guardians-earths-protectors---type-safe-event-system-with-versioning)
  - [📋 Table of Contents](#-table-of-contents)
  - [🏗️ Schema Architecture](#️-schema-architecture)
    - [Core Schema Framework](#core-schema-framework)
- [Game-Specific Event Schemas](#game-specific-event-schemas)
- [Schema Registry and Management](#schema-registry-and-management)
- [Schema Validation Service](#schema-validation-service)

---

## 🏗️ Schema Architecture

### Core Schema Framework

```python
"""
Event Schema and Validation System - Type-safe events with versioning support
Provides comprehensive validation, versioning, and backward compatibility
"""

import json
import jsonschema
from typing import Dict, List, Optional, Any, Type, Union, get_type_hints
from dataclasses import dataclass, field, fields
from abc import ABC, abstractmethod
from enum import Enum
import time
import logging
from pathlib import Path
import yaml
import re
from collections import defaultdict
import hashlib

class SchemaVersion:
    """Semantic versioning for event schemas"""
    
    def __init__(self, major: int, minor: int, patch: int):
        self.major = major
        self.minor = minor
        self.patch = patch
    
    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"
    
    def __eq__(self, other) -> bool:
        return (self.major, self.minor, self.patch) == (other.major, other.minor, other.patch)
    
    def __lt__(self, other) -> bool:
        return (self.major, self.minor, self.patch) < (other.major, other.minor, other.patch)
    
    def __le__(self, other) -> bool:
        return self < other or self == other
    
    def is_compatible(self, other: 'SchemaVersion') -> bool:
        """Check if versions are backward compatible"""
        return self.major == other.major and self >= other
    
    @classmethod
    def parse(cls, version_string: str) -> 'SchemaVersion':
        """Parse version string like '1.2.3'"""
        parts = version_string.split('.')
        if len(parts) != 3:
            raise ValueError(f"Invalid version format: {version_string}")
        
        return cls(int(parts[0]), int(parts[1]), int(parts[2]))

class ValidationSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

@dataclass
class ValidationResult:
    """Result of event validation"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: List[str] = field(default_factory=list)
    schema_version: Optional[SchemaVersion] = None
    validation_time_ms: float = 0.0
    
    def add_issue(self, severity: ValidationSeverity, message: str) -> None:
        """Add validation issue"""
        if severity == ValidationSeverity.ERROR:
            self.errors.append(message)
            self.is_valid = False
        elif severity == ValidationSeverity.WARNING:
            self.warnings.append(message)
        else:
            self.info.append(message)

@dataclass
class EventSchemaMetadata:
    """Metadata for event schemas"""
    schema_id: str
    version: SchemaVersion
    event_type: str
    description: str
    created_at: float = field(default_factory=time.time)
    deprecated: bool = False
    deprecation_message: Optional[str] = None
    migration_guide: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    examples: List[Dict[str, Any]] = field(default_factory=list)

class IEventSchema(ABC):
    """Interface for event schemas"""
    
    @property
    @abstractmethod
    def schema_id(self) -> str:
        """Unique schema identifier"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> SchemaVersion:
        """Schema version"""
        pass
    
    @property
    @abstractmethod
    def event_type(self) -> str:
        """Event type this schema validates"""
        pass
    
    @abstractmethod
    def validate(self, event_data: Dict[str, Any]) -> ValidationResult:
        """Validate event data against schema"""
        pass
    
    @abstractmethod
    def get_json_schema(self) -> Dict[str, Any]:
        """Get JSON Schema representation"""
        pass
    
    @abstractmethod
    def migrate_from_version(self, old_data: Dict[str, Any], 
                           old_version: SchemaVersion) -> Dict[str, Any]:
        """Migrate data from older schema version"""
        pass

class BaseEventSchema(IEventSchema):
    """Base implementation of event schema with common functionality"""
    
    def __init__(self, metadata: EventSchemaMetadata):
        self.metadata = metadata
        self._json_schema_cache: Optional[Dict[str, Any]] = None
        self._validator_cache: Optional[jsonschema.Draft7Validator] = None
        self.logger = logging.getLogger(f"{__name__}.{metadata.schema_id}")
    
    @property
    def schema_id(self) -> str:
        return self.metadata.schema_id
    
    @property
    def version(self) -> SchemaVersion:
        return self.metadata.version
    
    @property
    def event_type(self) -> str:
        return self.metadata.event_type
    
    def validate(self, event_data: Dict[str, Any]) -> ValidationResult:
        """Validate event data with comprehensive checking"""
        start_time = time.perf_counter()
        result = ValidationResult(is_valid=True, schema_version=self.version)
        
        try:
            # Basic structure validation
            self._validate_basic_structure(event_data, result)
            
            # JSON Schema validation
            if result.is_valid:
                self._validate_json_schema(event_data, result)
            
            # Custom validation rules
            if result.is_valid:
                self._validate_custom_rules(event_data, result)
            
            # Business logic validation
            if result.is_valid:
                self._validate_business_rules(event_data, result)
            
        except Exception as e:
            result.add_issue(ValidationSeverity.ERROR, f"Validation error: {e}")
        
        result.validation_time_ms = (time.perf_counter() - start_time) * 1000
        return result
    
    def get_json_schema(self) -> Dict[str, Any]:
        """Get cached JSON schema"""
        if self._json_schema_cache is None:
            self._json_schema_cache = self._build_json_schema()
        return self._json_schema_cache
    
    def migrate_from_version(self, old_data: Dict[str, Any], 
                           old_version: SchemaVersion) -> Dict[str, Any]:
        """Default migration - override for custom migration logic"""
        if old_version == self.version:
            return old_data
        
        # Apply migration rules
        migrated_data = old_data.copy()
        
        # Apply version-specific migrations
        for migration in self._get_migration_chain(old_version, self.version):
            migrated_data = migration(migrated_data)
        
        return migrated_data
    
    # Abstract methods for subclasses
    
    @abstractmethod
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema definition"""
        pass
    
    def _validate_custom_rules(self, event_data: Dict[str, Any], 
                             result: ValidationResult) -> None:
        """Override for custom validation rules"""
        pass
    
    def _validate_business_rules(self, event_data: Dict[str, Any], 
                               result: ValidationResult) -> None:
        """Override for business logic validation"""
        pass
    
    def _get_migration_chain(self, from_version: SchemaVersion, 
                           to_version: SchemaVersion) -> List[Callable]:
        """Get chain of migration functions"""
        return []
    
    # Private implementation
    
    def _validate_basic_structure(self, event_data: Dict[str, Any], 
                                result: ValidationResult) -> None:
        """Validate basic event structure"""
        required_fields = ['id', 'event_type', 'timestamp', 'data']
        
        for field in required_fields:
            if field not in event_data:
                result.add_issue(ValidationSeverity.ERROR, f"Missing required field: {field}")
        
        # Validate event type matches
        if event_data.get('event_type') != self.event_type:
            result.add_issue(
                ValidationSeverity.ERROR, 
                f"Event type mismatch: expected {self.event_type}, got {event_data.get('event_type')}"
            )
    
    def _validate_json_schema(self, event_data: Dict[str, Any], 
                            result: ValidationResult) -> None:
        """Validate against JSON schema"""
        try:
            if self._validator_cache is None:
                schema = self.get_json_schema()
                self._validator_cache = jsonschema.Draft7Validator(schema)
            
            errors = list(self._validator_cache.iter_errors(event_data))
            for error in errors:
                result.add_issue(ValidationSeverity.ERROR, f"Schema validation: {error.message}")
                
        except Exception as e:
            result.add_issue(ValidationSeverity.ERROR, f"JSON schema validation failed: {e}")

# Game-Specific Event Schemas

class CharacterEventSchema(BaseEventSchema):
    """Schema for character-related events"""
    
    def __init__(self, version: SchemaVersion = SchemaVersion(1, 0, 0)):
        metadata = EventSchemaMetadata(
            schema_id="character_event",
            version=version,
            event_type="character_event",
            description="Schema for character system events",
            tags=["character", "game", "action"]
        )
        super().__init__(metadata)
    
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema for character events"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "id": {"type": "string", "pattern": "^[a-f0-9-]+$"},
                "event_type": {"type": "string", "const": "character_event"},
                "timestamp": {"type": "number", "minimum": 0},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL", "LOW"]},
                "source": {"type": "string"},
                "target": {"type": "string"},
                "correlation_id": {"type": ["string", "null"]},
                "data": {
                    "type": "object",
                    "properties": {
                        "character_id": {"type": "string", "minLength": 1},
                        "character_type": {"type": "string", "enum": ["godzilla", "kong", "suko"]},
                        "action": {"type": "string", "enum": ["move", "ability", "level_up", "health_change"]},
                        "position": {
                            "type": "object",
                            "properties": {
                                "x": {"type": "number"},
                                "y": {"type": "number"}
                            },
                            "required": ["x", "y"]
                        },
                        "health": {"type": "number", "minimum": 0, "maximum": 100},
                        "level": {"type": "integer", "minimum": 1, "maximum": 100},
                        "ability_id": {"type": "string"},
                        "damage": {"type": "number", "minimum": 0}
                    },
                    "required": ["character_id", "character_type", "action"]
                }
            },
            "required": ["id", "event_type", "timestamp", "data"]
        }
    
    def _validate_custom_rules(self, event_data: Dict[str, Any], 
                             result: ValidationResult) -> None:
        """Custom validation for character events"""
        data = event_data.get('data', {})
        action = data.get('action')
        
        # Action-specific validation
        if action == 'move' and 'position' not in data:
            result.add_issue(ValidationSeverity.ERROR, "Move action requires position data")
        
        if action == 'ability' and 'ability_id' not in data:
            result.add_issue(ValidationSeverity.ERROR, "Ability action requires ability_id")
        
        if action == 'health_change' and 'health' not in data:
            result.add_issue(ValidationSeverity.ERROR, "Health change requires health value")
        
        # Character type validation
        character_type = data.get('character_type')
        if character_type == 'godzilla':
            valid_abilities = ['atomic_breath', 'tectonic_roar', 'radiation_pulse', 'void_breaker']
        elif character_type == 'kong':
            valid_abilities = ['thunder_slam', 'titan_grapple', 'trial_echo', 'echo_surge']
        elif character_type == 'suko':
            valid_abilities = ['heat_dash', 'crystal_trap', 'tunnel_instinct', 'volcanic_bloom']
        else:
            return
        
        ability_id = data.get('ability_id')
        if ability_id and ability_id not in valid_abilities:
            result.add_issue(
                ValidationSeverity.WARNING, 
                f"Unknown ability {ability_id} for character type {character_type}"
            )

class PuzzleEventSchema(BaseEventSchema):
    """Schema for puzzle-related events"""
    
    def __init__(self, version: SchemaVersion = SchemaVersion(1, 0, 0)):
        metadata = EventSchemaMetadata(
            schema_id="puzzle_event",
            version=version,
            event_type="puzzle_event",
            description="Schema for puzzle system events",
            tags=["puzzle", "game", "interaction"]
        )
        super().__init__(metadata)
    
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema for puzzle events"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "id": {"type": "string", "pattern": "^[a-f0-9-]+$"},
                "event_type": {"type": "string", "const": "puzzle_event"},
                "timestamp": {"type": "number", "minimum": 0},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL", "LOW"]},
                "source": {"type": "string"},
                "target": {"type": "string"},
                "correlation_id": {"type": ["string", "null"]},
                "data": {
                    "type": "object",
                    "properties": {
                        "puzzle_id": {"type": "string", "minLength": 1},
                        "puzzle_type": {
                            "type": "string", 
                            "enum": ["gravity_collapse", "temporal_distortion", "light_singularity", 
                                   "void_unleashed", "celestial_harmony"]
                        },
                        "action": {
                            "type": "string", 
                            "enum": ["created", "started", "element_interaction", "completed", "failed", "validated"]
                        },
                        "difficulty": {"type": "string", "enum": ["easy", "medium", "hard", "expert"]},
                        "completion_time": {"type": "number", "minimum": 0},
                        "score": {"type": "integer", "minimum": 0},
                        "perfect_solution": {"type": "boolean"},
                        "element_id": {"type": "string"},
                        "grid_position": {
                            "type": "object",
                            "properties": {
                                "row": {"type": "integer", "minimum": 0},
                                "col": {"type": "integer", "minimum": 0}
                            },
                            "required": ["row", "col"]
                        },
                        "validation_result": {
                            "type": "object",
                            "properties": {
                                "is_valid": {"type": "boolean"},
                                "issues": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["is_valid"]
                        }
                    },
                    "required": ["puzzle_id", "puzzle_type", "action"]
                }
            },
            "required": ["id", "event_type", "timestamp", "data"]
        }
    
    def _validate_custom_rules(self, event_data: Dict[str, Any], 
                             result: ValidationResult) -> None:
        """Custom validation for puzzle events"""
        data = event_data.get('data', {})
        action = data.get('action')
        
        # Action-specific validation
        if action == 'completed' and 'completion_time' not in data:
            result.add_issue(ValidationSeverity.WARNING, "Completed puzzle should include completion_time")
        
        if action == 'element_interaction' and 'element_id' not in data:
            result.add_issue(ValidationSeverity.ERROR, "Element interaction requires element_id")
        
        if action == 'validated' and 'validation_result' not in data:
            result.add_issue(ValidationSeverity.ERROR, "Validation action requires validation_result")

class CombatEventSchema(BaseEventSchema):
    """Schema for combat-related events"""
    
    def __init__(self, version: SchemaVersion = SchemaVersion(1, 0, 0)):
        metadata = EventSchemaMetadata(
            schema_id="combat_event",
            version=version,
            event_type="combat_event",
            description="Schema for combat system events",
            tags=["combat", "game", "battle"]
        )
        super().__init__(metadata)
    
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema for combat events"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "id": {"type": "string", "pattern": "^[a-f0-9-]+$"},
                "event_type": {"type": "string", "const": "combat_event"},
                "timestamp": {"type": "number", "minimum": 0},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL", "LOW"]},
                "source": {"type": "string"},
                "target": {"type": "string"},
                "correlation_id": {"type": ["string", "null"]},
                "data": {
                    "type": "object",
                    "properties": {
                        "battle_id": {"type": "string", "minLength": 1},
                        "action": {
                            "type": "string",
                            "enum": ["battle_start", "attack", "defend", "ability_use", "damage_dealt", 
                                   "enemy_spawn", "enemy_defeat", "battle_end"]
                        },
                        "attacker_id": {"type": "string"},
                        "target_id": {"type": "string"},
                        "damage": {"type": "number", "minimum": 0},
                        "enemy_type": {
                            "type": "string",
                            "enum": ["crystal_beast", "tunnel_crawler", "signal_phantom", 
                                   "ash_stalker", "rift_sovereign"]
                        },
                        "ability_id": {"type": "string"},
                        "battle_result": {"type": "string", "enum": ["victory", "defeat", "draw"]},
                        "experience_gained": {"type": "integer", "minimum": 0}
                    },
                    "required": ["battle_id", "action"]
                }
            },
            "required": ["id", "event_type", "timestamp", "data"]
        }

class UIEventSchema(BaseEventSchema):
    """Schema for UI-related events"""
    
    def __init__(self, version: SchemaVersion = SchemaVersion(1, 0, 0)):
        metadata = EventSchemaMetadata(
            schema_id="ui_event",
            version=version,
            event_type="ui_event",
            description="Schema for UI system events",
            tags=["ui", "interface", "user"]
        )
        super().__init__(metadata)
    
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema for UI events"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "id": {"type": "string", "pattern": "^[a-f0-9-]+$"},
                "event_type": {"type": "string", "const": "ui_event"},
                "timestamp": {"type": "number", "minimum": 0},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL", "LOW"]},
                "source": {"type": "string"},
                "target": {"type": "string"},
                "correlation_id": {"type": ["string", "null"]},
                "data": {
                    "type": "object",
                    "properties": {
                        "component_id": {"type": "string", "minLength": 1},
                        "action": {
                            "type": "string",
                            "enum": ["click", "hover", "focus", "blur", "change", "submit", 
                                   "navigation", "dialog_open", "dialog_close"]
                        },
                        "component_type": {
                            "type": "string",
                            "enum": ["button", "menu", "dialog", "panel", "input", "dropdown"]
                        },
                        "value": {"type": ["string", "number", "boolean", "null"]},
                        "coordinates": {
                            "type": "object",
                            "properties": {
                                "x": {"type": "number"},
                                "y": {"type": "number"}
                            },
                            "required": ["x", "y"]
                        },
                        "navigation_target": {"type": "string"}
                    },
                    "required": ["component_id", "action", "component_type"]
                }
            },
            "required": ["id", "event_type", "timestamp", "data"]
        }

class SystemEventSchema(BaseEventSchema):
    """Schema for system-level events"""
    
    def __init__(self, version: SchemaVersion = SchemaVersion(1, 0, 0)):
        metadata = EventSchemaMetadata(
            schema_id="system_event",
            version=version,
            event_type="system_event",
            description="Schema for system-level events",
            tags=["system", "infrastructure", "monitoring"]
        )
        super().__init__(metadata)
    
    def _build_json_schema(self) -> Dict[str, Any]:
        """Build JSON schema for system events"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "id": {"type": "string", "pattern": "^[a-f0-9-]+$"},
                "event_type": {"type": "string", "const": "system_event"},
                "timestamp": {"type": "number", "minimum": 0},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL", "LOW"]},
                "source": {"type": "string"},
                "target": {"type": "string"},
                "correlation_id": {"type": ["string", "null"]},
                "data": {
                    "type": "object",
                    "properties": {
                        "system_component": {"type": "string", "minLength": 1},
                        "action": {
                            "type": "string",
                            "enum": ["startup", "shutdown", "error", "warning", "info", 
                                   "performance_alert", "configuration_change", "health_check"]
                        },
                        "severity": {"type": "string", "enum": ["critical", "high", "medium", "low", "info"]},
                        "message": {"type": "string"},
                        "error_code": {"type": "string"},
                        "stack_trace": {"type": "string"},
                        "performance_metrics": {
                            "type": "object",
                            "properties": {
                                "cpu_usage": {"type": "number", "minimum": 0, "maximum": 100},
                                "memory_usage": {"type": "number", "minimum": 0},
                                "response_time_ms": {"type": "number", "minimum": 0}
                            }
                        },
                        "configuration": {"type": "object"}
                    },
                    "required": ["system_component", "action"]
                }
            },
            "required": ["id", "event_type", "timestamp", "data"]
        }

# Schema Registry and Management

class EventSchemaRegistry:
    """Registry for managing event schemas with versioning"""
    
    def __init__(self):
        self._schemas: Dict[str, Dict[str, IEventSchema]] = defaultdict(dict)  # event_type -> version -> schema
        self._latest_versions: Dict[str, SchemaVersion] = {}
        self._migration_rules: Dict[str, List[Callable]] = defaultdict(list)
        self.logger = logging.getLogger(__name__)
    
    def register_schema(self, schema: IEventSchema) -> None:
        """Register an event schema"""
        event_type = schema.event_type
        version_str = str(schema.version)
        
        self._schemas[event_type][version_str] = schema
        
        # Update latest version
        if event_type not in self._latest_versions or schema.version > self._latest_versions[event_type]:
            self._latest_versions[event_type] = schema.version
        
        self.logger.info(f"Registered schema {schema.schema_id} v{version_str} for {event_type}")
    
    def get_schema(self, event_type: str, version: SchemaVersion = None) -> Optional[IEventSchema]:
        """Get schema for event type and version"""
        if event_type not in self._schemas:
            return None
        
        if version is None:
            version = self._latest_versions.get(event_type)
            if version is None:
                return None
        
        version_str = str(version)
        return self._schemas[event_type].get(version_str)
    
    def get_latest_schema(self, event_type: str) -> Optional[IEventSchema]:
        """Get latest schema for event type"""
        return self.get_schema(event_type)
    
    def validate_event(self, event_data: Dict[str, Any], 
                      schema_version: SchemaVersion = None) -> ValidationResult:
        """Validate event data"""
        event_type = event_data.get('event_type')
        if not event_type:
            result = ValidationResult(is_valid=False)
            result.add_issue(ValidationSeverity.ERROR, "Missing event_type field")
            return result
        
        schema = self.get_schema(event_type, schema_version)
        if not schema:
            result = ValidationResult(is_valid=False)
            result.add_issue(ValidationSeverity.ERROR, f"No schema found for {event_type}")
            return result
        
        return schema.validate(event_data)
    
    def migrate_event(self, event_data: Dict[str, Any], 
                     target_version: SchemaVersion = None) -> Dict[str, Any]:
        """Migrate event data to target version"""
        event_type = event_data.get('event_type')
        if not event_type:
            raise ValueError("Missing event_type field")
        
        # Determine current version from event metadata
        current_version_str = event_data.get('metadata', {}).get('schema_version', '1.0.0')
        current_version = SchemaVersion.parse(current_version_str)
        
        # Use latest version if no target specified
        if target_version is None:
            target_version = self._latest_versions.get(event_type)
            if target_version is None:
                raise ValueError(f"No schema versions found for {event_type}")
        
        # No migration needed if versions match
        if current_version == target_version:
            return event_data
        
        # Get target schema
        target_schema = self.get_schema(event_type, target_version)
        if not target_schema:
            raise ValueError(f"Target schema not found: {event_type} v{target_version}")
        
        # Perform migration
        migrated_data = target_schema.migrate_from_version(event_data, current_version)
        
        # Update metadata
        if 'metadata' not in migrated_data:
            migrated_data['metadata'] = {}
        migrated_data['metadata']['schema_version'] = str(target_version)
        migrated_data['metadata']['migrated_from'] = str(current_version)
        migrated_data['metadata']['migration_timestamp'] = time.time()
        
        return migrated_data
    
    def list_schemas(self) -> Dict[str, List[Dict[str, Any]]]:
        """List all registered schemas"""
        result = {}
        
        for event_type, versions in self._schemas.items():
            result[event_type] = []
            for version_str, schema in versions.items():
                result[event_type].append({
                    'version': version_str,
                    'schema_id': schema.schema_id,
                    'is_latest': version_str == str(self._latest_versions.get(event_type)),
                    'deprecated': getattr(schema.metadata, 'deprecated', False)
                })
        
        return result
    
    def get_compatibility_matrix(self) -> Dict[str, Dict[str, bool]]:
        """Get version compatibility matrix"""
        matrix = {}
        
        for event_type, versions in self._schemas.items():
            matrix[event_type] = {}
            version_list = sorted([SchemaVersion.parse(v) for v in versions.keys()])
            
            for v1 in version_list:
                for v2 in version_list:
                    matrix[event_type][f"{v1} -> {v2}"] = v1.is_compatible(v2)
        
        return matrix

# Schema Validation Service

class EventValidationService:
    """Service for validating events with caching and performance optimization"""
    
    def __init__(self, schema_registry: EventSchemaRegistry):
        self.schema_registry = schema_registry
        self._validation_cache: Dict[str, ValidationResult] = {}
        self._cache_max_size = 1000
        self._cache_ttl = 300  # 5 minutes
        self._validation_stats = {
            'total_validations': 0,
            'cache_hits': 0,
            'validation_errors': 0,
            'avg_validation_time_ms': 0.0
        }
        self.logger = logging.getLogger(__name__)
    
    def validate_event(