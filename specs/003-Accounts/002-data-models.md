# 📊 Data Models & JSON Schemas

**Version:** 1.0  
**Created:** 2025-12-25  
**Status:** Planning

---

## 1. Overview

This document defines all data models for the accounts system with:

- Python dataclass definitions
- JSON Schema specifications with validation rules
- MySQL table mappings for future migration
- Relationship definitions and indexing strategies

---

## 2. Schema Version Tracking

### 2.1 Schema Version JSON

**File:** `data/accounts/schema_version.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "version": {
      "type": "string",
      "pattern": "^\\d+\\.\\d+\\.\\d+$",
      "description": "Semantic version of the schema"
    },
    "migrated_at": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp of last migration"
    },
    "migrations_applied": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "List of applied migration IDs"
    }
  },
  "required": ["version", "migrated_at", "migrations_applied"]
}
```

**Example:**

```json
{
  "version": "1.0.0",
  "migrated_at": "2025-12-25T10:00:00Z",
  "migrations_applied": ["001_initial", "002_add_achievements"]
}
```

**MySQL Mapping:**

```sql
CREATE TABLE schema_migrations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    version VARCHAR(20) NOT NULL,
    migration_id VARCHAR(100) NOT NULL UNIQUE,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_version (version)
);
```

---

## 3. User Model

> **Design Decision (UC-006):** Guest accounts are **Session-Only** - guest data exists only during the play session with no persistence. When a guest session ends, all progress is lost. This provides clean separation between guest and registered accounts.

### 3.1 Python Model

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid


@dataclass
class User:
    """User account model."""

    # Primary key - UUID string for MySQL compatibility
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Core fields (Basic level)
    username: str = ""
    level: int = 1

    # Extended fields (Intermediate level)
    last_login: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    # Advanced fields
    pin_hash: Optional[str] = None  # SHA-256 hash with salt
    pin_salt: Optional[str] = None  # Random salt for PIN
    profile_data: Dict[str, Any] = field(default_factory=dict)
    is_guest: bool = False
    is_active: bool = True

    # Statistics (Advanced level)
    session_count: int = 0
    total_playtime_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "id": self.id,
            "username": self.username,
            "level": self.level,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "created_at": self.created_at.isoformat(),
            "pin_hash": self.pin_hash,
            "pin_salt": self.pin_salt,
            "profile_data": self.profile_data,
            "is_guest": self.is_guest,
            "is_active": self.is_active,
            "session_count": self.session_count,
            "total_playtime_seconds": self.total_playtime_seconds,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """Create User from dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            username=data.get("username", ""),
            level=data.get("level", 1),
            last_login=datetime.fromisoformat(data["last_login"]) if data.get("last_login") else None,
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow(),
            pin_hash=data.get("pin_hash"),
            pin_salt=data.get("pin_salt"),
            profile_data=data.get("profile_data", {}),
            is_guest=data.get("is_guest", False),
            is_active=data.get("is_active", True),
            session_count=data.get("session_count", 0),
            total_playtime_seconds=data.get("total_playtime_seconds", 0.0),
        )

    def validate(self) -> bool:
        """Validate user data."""
        return (
            len(self.id) == 36 and  # UUID length
            3 <= len(self.username) <= 32 and
            self.level >= 1 and
            self.session_count >= 0 and
            self.total_playtime_seconds >= 0.0
        )
```

### 3.2 JSON Schema ✅ COMPLETED

**File:** `config/accounts/schemas/user.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/user.json",
  "title": "User",
  "description": "User account schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique user identifier (UUID v4)"
    },
    "username": {
      "type": "string",
      "minLength": 3,
      "maxLength": 32,
      "pattern": "^[a-zA-Z0-9_-]+$",
      "description": "Unique username (alphanumeric, underscore, hyphen)"
    },
    "level": {
      "type": "integer",
      "minimum": 1,
      "maximum": 999,
      "default": 1,
      "description": "Player level"
    },
    "last_login": {
      "type": ["string", "null"],
      "format": "date-time",
      "description": "ISO 8601 timestamp of last login"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp of account creation"
    },
    "pin_hash": {
      "type": ["string", "null"],
      "minLength": 64,
      "maxLength": 64,
      "description": "SHA-256 hash of PIN with salt"
    },
    "pin_salt": {
      "type": ["string", "null"],
      "minLength": 32,
      "maxLength": 32,
      "description": "Random salt for PIN hashing"
    },
    "profile_data": {
      "type": "object",
      "description": "Additional profile metadata",
      "additionalProperties": true
    },
    "is_guest": {
      "type": "boolean",
      "default": false,
      "description": "Whether this is a guest account"
    },
    "is_active": {
      "type": "boolean",
      "default": true,
      "description": "Whether account is active"
    },
    "session_count": {
      "type": "integer",
      "minimum": 0,
      "default": 0,
      "description": "Total number of sessions"
    },
    "total_playtime_seconds": {
      "type": "number",
      "minimum": 0,
      "default": 0,
      "description": "Total playtime in seconds"
    }
  },
  "required": ["id", "username", "level", "created_at"],
  "additionalProperties": false
}
```

### 3.3 Users Collection Schema

**File:** `data/accounts/users.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Users Collection",
  "description": "Collection of user accounts",
  "type": "object",
  "patternProperties": {
    "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$": {
      "$ref": "user.schema.json"
    }
  },
  "additionalProperties": false
}
```

**Example:**

```json
{
  "550e8400-e29b-41d4-a716-446655440001": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "username": "player_one",
    "level": 15,
    "last_login": "2025-12-25T08:30:00Z",
    "created_at": "2025-10-01T12:00:00Z",
    "pin_hash": null,
    "pin_salt": null,
    "profile_data": {
      "avatar": "godzilla",
      "preferred_difficulty": "normal"
    },
    "is_guest": false,
    "is_active": true,
    "session_count": 42,
    "total_playtime_seconds": 86400.5
  }
}
```

### 3.4 MySQL Table Definition

```sql
CREATE TABLE users (
    id CHAR(36) PRIMARY KEY,
    username VARCHAR(32) NOT NULL UNIQUE,
    level INT NOT NULL DEFAULT 1 CHECK (level >= 1),
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    pin_hash CHAR(64) NULL,
    pin_salt CHAR(32) NULL,
    profile_data JSON,
    is_guest BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    session_count INT NOT NULL DEFAULT 0 CHECK (session_count >= 0),
    total_playtime_seconds DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (total_playtime_seconds >= 0),

    INDEX idx_username (username),
    INDEX idx_last_login (last_login),
    INDEX idx_created_at (created_at),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 4. Role Model

> **Design Decision (UC-007):** Permissions use **Hybrid Inheritance** - core permissions are inherited through the role hierarchy, while role-specific permissions are explicitly listed. The `parent_role_id` field (optional) enables inheritance resolution.

### 4.1 Python Model

```python
@dataclass
class Role:
    """Role definition model."""

    id: str  # 'player', 'admin', 'developer'
    name: str
    description: str
    permissions: List[str] = field(default_factory=list)
    is_system_role: bool = False  # Cannot be deleted if True
    priority: int = 0  # Higher = more authority
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "permissions": self.permissions,
            "is_system_role": self.is_system_role,
            "priority": self.priority,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Role":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            permissions=data.get("permissions", []),
            is_system_role=data.get("is_system_role", False),
            priority=data.get("priority", 0),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow(),
        )
```

### 4.2 JSON Schema

**File:** `config/accounts/schemas/role.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/role.json",
  "title": "Role",
  "description": "Role definition schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "minLength": 1,
      "maxLength": 50,
      "pattern": "^[a-z_]+$",
      "description": "Unique role identifier (lowercase, underscore)"
    },
    "name": {
      "type": "string",
      "minLength": 1,
      "maxLength": 100,
      "description": "Display name for the role"
    },
    "description": {
      "type": "string",
      "maxLength": 500,
      "description": "Role description"
    },
    "permissions": {
      "type": "array",
      "items": {
        "type": "string",
        "pattern": "^[a-z_]+$"
      },
      "uniqueItems": true,
      "description": "List of permission identifiers"
    },
    "is_system_role": {
      "type": "boolean",
      "default": false,
      "description": "If true, role cannot be deleted"
    },
    "priority": {
      "type": "integer",
      "minimum": 0,
      "maximum": 1000,
      "default": 0,
      "description": "Role priority (higher = more authority)"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp of role creation"
    }
  },
  "required": ["id", "name", "permissions"],
  "additionalProperties": false
}
```

### 4.3 Roles Collection

**File:** `data/accounts/roles.json`

```json
{
  "player": {
    "id": "player",
    "name": "Player",
    "description": "Standard player role with game access",
    "permissions": [
      "play_game",
      "view_achievements",
      "view_progress",
      "change_settings"
    ],
    "is_system_role": true,
    "priority": 100,
    "created_at": "2025-12-25T00:00:00Z"
  },
  "admin": {
    "id": "admin",
    "name": "Administrator",
    "description": "Administrative role for user management",
    "permissions": [
      "play_game",
      "view_achievements",
      "view_progress",
      "change_settings",
      "view_all_users",
      "manage_roles",
      "toggle_features",
      "view_audit_log",
      "simulate_roles"
    ],
    "is_system_role": true,
    "priority": 500,
    "created_at": "2025-12-25T00:00:00Z"
  },
  "developer": {
    "id": "developer",
    "name": "Developer",
    "description": "Full system access for development",
    "permissions": [
      "play_game",
      "view_achievements",
      "view_progress",
      "change_settings",
      "view_all_users",
      "manage_roles",
      "toggle_features",
      "view_audit_log",
      "simulate_roles",
      "access_debug_menu",
      "access_console",
      "override_restrictions",
      "edit_database",
      "god_mode",
      "skip_levels",
      "unlock_all",
      "view_debug_overlays"
    ],
    "is_system_role": true,
    "priority": 1000,
    "created_at": "2025-12-25T00:00:00Z"
  }
}
```

### 4.4 MySQL Table Definition

```sql
CREATE TABLE roles (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    is_system_role BOOLEAN NOT NULL DEFAULT FALSE,
    priority INT NOT NULL DEFAULT 0 CHECK (priority >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_priority (priority DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE role_permissions (
    role_id VARCHAR(50) NOT NULL,
    permission VARCHAR(100) NOT NULL,

    PRIMARY KEY (role_id, permission),
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    INDEX idx_permission (permission)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 5. User-Role Assignment (Join Table)

### 5.1 Python Model

```python
@dataclass
class UserRole:
    """User-Role assignment model."""

    user_id: str
    role_id: str
    assigned_at: datetime = field(default_factory=datetime.utcnow)
    assigned_by: Optional[str] = None  # User ID who assigned

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "role_id": self.role_id,
            "assigned_at": self.assigned_at.isoformat(),
            "assigned_by": self.assigned_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserRole":
        return cls(
            user_id=data["user_id"],
            role_id=data["role_id"],
            assigned_at=datetime.fromisoformat(data["assigned_at"]) if data.get("assigned_at") else datetime.utcnow(),
            assigned_by=data.get("assigned_by"),
        )
```

### 5.2 JSON Schema

**File:** `config/accounts/schemas/user_role.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/user_role.json",
  "title": "UserRole",
  "description": "User-Role assignment schema",
  "type": "object",
  "properties": {
    "user_id": {
      "type": "string",
      "format": "uuid",
      "description": "Reference to user ID"
    },
    "role_id": {
      "type": "string",
      "minLength": 1,
      "maxLength": 50,
      "description": "Reference to role ID"
    },
    "assigned_at": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp of assignment"
    },
    "assigned_by": {
      "type": ["string", "null"],
      "format": "uuid",
      "description": "User ID who assigned this role"
    }
  },
  "required": ["user_id", "role_id", "assigned_at"],
  "additionalProperties": false
}
```

### 5.3 User Roles Collection

**File:** `data/accounts/user_roles.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "User Roles Collection",
  "type": "array",
  "items": {
    "$ref": "user_role.schema.json"
  }
}
```

**Example:**

```json
[
  {
    "user_id": "550e8400-e29b-41d4-a716-446655440001",
    "role_id": "player",
    "assigned_at": "2025-10-01T12:00:00Z",
    "assigned_by": null
  },
  {
    "user_id": "550e8400-e29b-41d4-a716-446655440002",
    "role_id": "developer",
    "assigned_at": "2025-10-01T12:00:00Z",
    "assigned_by": null
  }
]
```

### 5.4 MySQL Table Definition

```sql
CREATE TABLE user_roles (
    user_id CHAR(36) NOT NULL,
    role_id VARCHAR(50) NOT NULL,
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    assigned_by CHAR(36) NULL,

    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL,

    INDEX idx_role_id (role_id),
    INDEX idx_assigned_at (assigned_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 6. Achievement Model

### 6.1 Achievement Definition Model

```python
@dataclass
class AchievementDefinition:
    """Achievement definition model."""

    id: str
    name: str
    description: str
    category: str  # 'progression', 'skill', 'hidden', 'social'
    icon: str = ""  # Asset path
    points: int = 10
    unlock_condition: Dict[str, Any] = field(default_factory=dict)
    is_hidden: bool = False
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "icon": self.icon,
            "points": self.points,
            "unlock_condition": self.unlock_condition,
            "is_hidden": self.is_hidden,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AchievementDefinition":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            category=data.get("category", "progression"),
            icon=data.get("icon", ""),
            points=data.get("points", 10),
            unlock_condition=data.get("unlock_condition", {}),
            is_hidden=data.get("is_hidden", False),
            is_active=data.get("is_active", True),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow(),
        )
```

### 6.2 User Achievement Model

```python
@dataclass
class UserAchievement:
    """User achievement unlock record."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    achievement_id: str = ""
    unlocked_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)  # Score, time, etc.

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "achievement_id": self.achievement_id,
            "unlocked_at": self.unlocked_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserAchievement":
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            user_id=data["user_id"],
            achievement_id=data["achievement_id"],
            unlocked_at=datetime.fromisoformat(data["unlocked_at"]) if data.get("unlocked_at") else datetime.utcnow(),
            metadata=data.get("metadata", {}),
        )
```

### 6.3 Achievement JSON Schema

**File:** `config/accounts/schemas/achievement.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/achievement.json",
  "title": "Achievement Definition",
  "description": "Achievement definition schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "minLength": 1,
      "maxLength": 100,
      "pattern": "^[a-z0-9_]+$",
      "description": "Unique achievement identifier"
    },
    "name": {
      "type": "string",
      "minLength": 1,
      "maxLength": 100,
      "description": "Display name"
    },
    "description": {
      "type": "string",
      "maxLength": 500,
      "description": "Achievement description"
    },
    "category": {
      "type": "string",
      "enum": ["progression", "skill", "hidden", "social", "collection"],
      "description": "Achievement category"
    },
    "icon": {
      "type": "string",
      "maxLength": 255,
      "description": "Asset path for icon"
    },
    "points": {
      "type": "integer",
      "minimum": 0,
      "maximum": 1000,
      "default": 10,
      "description": "Achievement points value"
    },
    "unlock_condition": {
      "type": "object",
      "description": "Conditions for unlocking",
      "properties": {
        "type": {
          "type": "string",
          "enum": [
            "level_reached",
            "zone_completed",
            "enemy_defeated",
            "time_played",
            "custom"
          ]
        },
        "value": {
          "type": ["integer", "string", "object"]
        }
      }
    },
    "is_hidden": {
      "type": "boolean",
      "default": false,
      "description": "Hidden until unlocked"
    },
    "is_active": {
      "type": "boolean",
      "default": true,
      "description": "Whether achievement is active"
    },
    "created_at": {
      "type": "string",
      "format": "date-time"
    }
  },
  "required": ["id", "name", "category"],
  "additionalProperties": false
}
```

### 6.4 User Achievement JSON Schema

**File:** `config/accounts/schemas/user_achievement.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/user_achievement.json",
  "title": "User Achievement",
  "description": "User achievement unlock record schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique record identifier"
    },
    "user_id": {
      "type": "string",
      "format": "uuid",
      "description": "Reference to user"
    },
    "achievement_id": {
      "type": "string",
      "description": "Reference to achievement definition"
    },
    "unlocked_at": {
      "type": "string",
      "format": "date-time",
      "description": "When achievement was unlocked"
    },
    "metadata": {
      "type": "object",
      "description": "Additional unlock data (score, time, etc.)",
      "additionalProperties": true
    }
  },
  "required": ["id", "user_id", "achievement_id", "unlocked_at"],
  "additionalProperties": false
}
```

### 6.5 Achievements Collection

**File:** `data/accounts/achievements.json`

```json
{
  "first_steps": {
    "id": "first_steps",
    "name": "First Steps",
    "description": "Complete the tutorial",
    "category": "progression",
    "icon": "achievements/first_steps.png",
    "points": 10,
    "unlock_condition": {
      "type": "zone_completed",
      "value": "tutorial"
    },
    "is_hidden": false,
    "is_active": true,
    "created_at": "2025-12-25T00:00:00Z"
  },
  "kaiju_slayer": {
    "id": "kaiju_slayer",
    "name": "Kaiju Slayer",
    "description": "Defeat 100 enemies",
    "category": "skill",
    "icon": "achievements/kaiju_slayer.png",
    "points": 50,
    "unlock_condition": {
      "type": "enemy_defeated",
      "value": 100
    },
    "is_hidden": false,
    "is_active": true,
    "created_at": "2025-12-25T00:00:00Z"
  },
  "secret_finder": {
    "id": "secret_finder",
    "name": "???",
    "description": "Find the hidden area",
    "category": "hidden",
    "icon": "achievements/secret.png",
    "points": 100,
    "unlock_condition": {
      "type": "custom",
      "value": "secret_area_found"
    },
    "is_hidden": true,
    "is_active": true,
    "created_at": "2025-12-25T00:00:00Z"
  }
}
```

### 6.6 MySQL Table Definitions

```sql
CREATE TABLE achievements (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    category ENUM('progression', 'skill', 'hidden', 'social', 'collection') NOT NULL,
    icon VARCHAR(255),
    points INT NOT NULL DEFAULT 10 CHECK (points >= 0),
    unlock_condition JSON,
    is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_category (category),
    INDEX idx_is_active (is_active),
    INDEX idx_points (points)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE user_achievements (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    achievement_id VARCHAR(100) NOT NULL,
    unlocked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    metadata JSON,

    UNIQUE KEY uk_user_achievement (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE,

    INDEX idx_user_id (user_id),
    INDEX idx_achievement_id (achievement_id),
    INDEX idx_unlocked_at (unlocked_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 7. Session Model

### 7.1 Python Model

```python
@dataclass
class Session:
    """User session model."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    started_at: datetime = field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_seconds": self.duration_seconds,
            "is_active": self.is_active,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            user_id=data["user_id"],
            started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else datetime.utcnow(),
            ended_at=datetime.fromisoformat(data["ended_at"]) if data.get("ended_at") else None,
            duration_seconds=data.get("duration_seconds", 0.0),
            is_active=data.get("is_active", True),
            metadata=data.get("metadata", {}),
        )
```

### 7.2 Session JSON Schema

**File:** `config/accounts/schemas/session.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/session.json",
  "title": "Session",
  "description": "User session schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid"
    },
    "user_id": {
      "type": "string",
      "format": "uuid"
    },
    "started_at": {
      "type": "string",
      "format": "date-time"
    },
    "ended_at": {
      "type": ["string", "null"],
      "format": "date-time"
    },
    "duration_seconds": {
      "type": "number",
      "minimum": 0
    },
    "is_active": {
      "type": "boolean"
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "required": ["id", "user_id", "started_at", "is_active"],
  "additionalProperties": false
}
```

### 7.3 MySQL Table Definition

```sql
CREATE TABLE sessions (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    duration_seconds DECIMAL(12, 2) NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    metadata JSON,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_id (user_id),
    INDEX idx_is_active (is_active),
    INDEX idx_started_at (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 8. Feature Flags Model

> **Design Decision (UC-013):** Feature flag values use **Time-Based Caching** - flags are cached for N seconds and refreshed periodically. This balances performance with the ability for admin changes to take effect within a reasonable time window.

### 8.1 Python Model

```python
@dataclass
class FeatureFlag:
    """Feature flag model."""

    id: str
    name: str
    description: str = ""
    enabled: bool = False
    role_override: Optional[str] = None  # Role that can always access
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    modified_at: datetime = field(default_factory=datetime.utcnow)
    modified_by: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled,
            "role_override": self.role_override,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
            "modified_by": self.modified_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureFlag":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            enabled=data.get("enabled", False),
            role_override=data.get("role_override"),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow(),
            modified_at=datetime.fromisoformat(data["modified_at"]) if data.get("modified_at") else datetime.utcnow(),
            modified_by=data.get("modified_by"),
        )
```

### 8.2 Feature Flag JSON Schema

**File:** `config/accounts/schemas/feature_flag.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/feature_flag.json",
  "title": "Feature Flag",
  "description": "Feature flag schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "minLength": 1,
      "maxLength": 100,
      "pattern": "^[a-z0-9_]+$"
    },
    "name": {
      "type": "string",
      "minLength": 1,
      "maxLength": 100
    },
    "description": {
      "type": "string",
      "maxLength": 500
    },
    "enabled": {
      "type": "boolean",
      "default": false
    },
    "role_override": {
      "type": ["string", "null"],
      "description": "Role that can bypass this flag"
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    },
    "created_at": {
      "type": "string",
      "format": "date-time"
    },
    "modified_at": {
      "type": "string",
      "format": "date-time"
    },
    "modified_by": {
      "type": ["string", "null"],
      "format": "uuid"
    }
  },
  "required": ["id", "name", "enabled"],
  "additionalProperties": false
}
```

### 8.3 MySQL Table Definition

```sql
CREATE TABLE feature_flags (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    role_override VARCHAR(50) NULL,
    metadata JSON,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modified_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    modified_by CHAR(36) NULL,

    FOREIGN KEY (role_override) REFERENCES roles(id) ON DELETE SET NULL,
    FOREIGN KEY (modified_by) REFERENCES users(id) ON DELETE SET NULL,

    INDEX idx_enabled (enabled)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 9. Audit Log Model

> **Design Decision (UC-009):** Audit log storage will **Defer to MySQL** for scalability. During the JSON phase, audit log growth is accepted. Upon MySQL migration, table partitioning will be used to manage large volumes of audit data efficiently.

### 9.1 Python Model

```python
@dataclass
class AuditEntry:
    """Audit log entry model."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_type: str = ""
    actor_id: Optional[str] = None  # Who performed action
    target_id: Optional[str] = None  # What was affected
    target_type: Optional[str] = None  # 'user', 'role', 'feature_flag', etc.
    action: str = ""  # 'create', 'update', 'delete'
    details: Dict[str, Any] = field(default_factory=dict)
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type,
            "actor_id": self.actor_id,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "action": self.action,
            "details": self.details,
            "old_value": self.old_value,
            "new_value": self.new_value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEntry":
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.utcnow(),
            event_type=data.get("event_type", ""),
            actor_id=data.get("actor_id"),
            target_id=data.get("target_id"),
            target_type=data.get("target_type"),
            action=data.get("action", ""),
            details=data.get("details", {}),
            old_value=data.get("old_value"),
            new_value=data.get("new_value"),
        )
```

### 9.2 Audit Log JSON Schema

**File:** `config/accounts/schemas/audit_entry.schema.json`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://kaiju-guardians.local/schemas/audit_entry.json",
  "title": "Audit Entry",
  "description": "Audit log entry schema",
  "type": "object",
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    },
    "event_type": {
      "type": "string",
      "enum": [
        "USER_CREATED",
        "USER_UPDATED",
        "USER_DELETED",
        "USER_LOGIN",
        "USER_LOGOUT",
        "ROLE_ASSIGNED",
        "ROLE_REMOVED",
        "FEATURE_TOGGLED",
        "ACHIEVEMENT_UNLOCKED",
        "DEBUG_COMMAND",
        "ADMIN_ACTION"
      ]
    },
    "actor_id": {
      "type": ["string", "null"],
      "format": "uuid",
      "description": "User who performed the action"
    },
    "target_id": {
      "type": ["string", "null"],
      "description": "ID of affected entity"
    },
    "target_type": {
      "type": ["string", "null"],
      "enum": ["user", "role", "achievement", "feature_flag", "session", null]
    },
    "action": {
      "type": "string",
      "enum": [
        "create",
        "read",
        "update",
        "delete",
        "login",
        "logout",
        "execute"
      ]
    },
    "details": {
      "type": "object",
      "additionalProperties": true
    },
    "old_value": {
      "type": ["object", "null"],
      "description": "Previous state (for updates)"
    },
    "new_value": {
      "type": ["object", "null"],
      "description": "New state (for updates)"
    }
  },
  "required": ["id", "timestamp", "event_type", "action"],
  "additionalProperties": false
}
```

### 9.3 MySQL Table Definition

```sql
CREATE TABLE audit_log (
    id CHAR(36) PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    event_type ENUM(
        'USER_CREATED', 'USER_UPDATED', 'USER_DELETED',
        'USER_LOGIN', 'USER_LOGOUT',
        'ROLE_ASSIGNED', 'ROLE_REMOVED',
        'FEATURE_TOGGLED', 'ACHIEVEMENT_UNLOCKED',
        'DEBUG_COMMAND', 'ADMIN_ACTION'
    ) NOT NULL,
    actor_id CHAR(36) NULL,
    target_id VARCHAR(100) NULL,
    target_type ENUM('user', 'role', 'achievement', 'feature_flag', 'session') NULL,
    action ENUM('create', 'read', 'update', 'delete', 'login', 'logout', 'execute') NOT NULL,
    details JSON,
    old_value JSON,
    new_value JSON,

    INDEX idx_timestamp (timestamp),
    INDEX idx_event_type (event_type),
    INDEX idx_actor_id (actor_id),
    INDEX idx_target_id (target_id),
    INDEX idx_target_type (target_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Partitioning for large audit logs (optional)
-- ALTER TABLE audit_log PARTITION BY RANGE (UNIX_TIMESTAMP(timestamp)) (
--     PARTITION p_2025_q1 VALUES LESS THAN (UNIX_TIMESTAMP('2025-04-01')),
--     PARTITION p_2025_q2 VALUES LESS THAN (UNIX_TIMESTAMP('2025-07-01')),
--     PARTITION p_2025_q3 VALUES LESS THAN (UNIX_TIMESTAMP('2025-10-01')),
--     PARTITION p_2025_q4 VALUES LESS THAN (UNIX_TIMESTAMP('2026-01-01')),
--     PARTITION p_future VALUES LESS THAN MAXVALUE
-- );
```

---

## 10. Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐
│     users       │       │     roles       │
├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │
│ username        │       │ name            │
│ level           │       │ description     │
│ last_login      │       │ is_system_role  │
│ created_at      │       │ priority        │
│ pin_hash        │       └────────┬────────┘
│ pin_salt        │                │
│ profile_data    │                │
│ is_guest        │                │
│ is_active       │    ┌───────────┴───────────┐
│ session_count   │    │                       │
│ total_playtime  │    │     role_permissions  │
└────────┬────────┘    │   ├───────────────────┤
         │             │   │ role_id (PK,FK)   │
         │             │   │ permission (PK)   │
         │             │   └───────────────────┘
         │             │
         └─────────────┼───────────────┐
                       │               │
              ┌────────┴────────┐      │
              │   user_roles    │      │
              ├─────────────────┤      │
              │ user_id (PK,FK) │      │
              │ role_id (PK,FK) │      │
              │ assigned_at     │      │
              │ assigned_by(FK) │      │
              └─────────────────┘      │
                                       │
┌─────────────────┐                    │
│  achievements   │                    │
├─────────────────┤                    │
│ id (PK)         │                    │
│ name            │                    │
│ description     │                    │
│ category        │                    │
│ icon            │                    │
│ points          │                    │
│ unlock_condition│                    │
│ is_hidden       │                    │
│ is_active       │                    │
└────────┬────────┘                    │
         │                             │
         │      ┌──────────────────────┘
         │      │
    ┌────┴──────┴────┐
    │user_achievements│
    ├─────────────────┤
    │ id (PK)         │
    │ user_id (FK)    │
    │ achievement_id  │
    │ unlocked_at     │
    │ metadata        │
    └─────────────────┘

┌─────────────────┐        ┌─────────────────┐
│    sessions     │        │  feature_flags  │
├─────────────────┤        ├─────────────────┤
│ id (PK)         │        │ id (PK)         │
│ user_id (FK)    │        │ name            │
│ started_at      │        │ description     │
│ ended_at        │        │ enabled         │
│ duration_seconds│        │ role_override   │
│ is_active       │        │ metadata        │
│ metadata        │        │ created_at      │
└─────────────────┘        │ modified_at     │
                           │ modified_by(FK) │
                           └─────────────────┘

┌─────────────────┐
│   audit_log     │
├─────────────────┤
│ id (PK)         │
│ timestamp       │
│ event_type      │
│ actor_id (FK)   │
│ target_id       │
│ target_type     │
│ action          │
│ details         │
│ old_value       │
│ new_value       │
└─────────────────┘
```

---

## 11. Complete JSON File Structure

### 11.1 Default Data Files

```
data/accounts/
├── schema_version.json     # {"version": "1.0.0", ...}
├── users.json              # {"uuid": {user}, ...}
├── roles.json              # {"role_id": {role}, ...}
├── user_roles.json         # [{user_role}, ...]
├── achievements.json       # {"achievement_id": {achievement}, ...}
├── user_achievements.json  # [{user_achievement}, ...]
├── sessions.json           # [{session}, ...]
├── feature_flags.json      # {"flag_id": {flag}, ...}
├── audit_log.json          # [{audit_entry}, ...]
└── sandbox/                # Sandbox mode copies (Advanced)
    └── (mirrors above structure)
```

### 11.2 Configuration Files

```
config/accounts/
├── schemas/
│   ├── user.schema.json
│   ├── role.schema.json
│   ├── user_role.schema.json
│   ├── achievement.schema.json
│   ├── user_achievement.schema.json
│   ├── session.schema.json
│   ├── feature_flag.schema.json
│   └── audit_entry.schema.json
├── default_roles.json
├── default_achievements.json
└── default_feature_flags.json
```

---

## 12. Validation Rules Summary

| Field                      | Validation                                   |
| -------------------------- | -------------------------------------------- |
| `user.id`                  | UUID v4 format (36 chars)                    |
| `user.username`            | 3-32 chars, alphanumeric + `_-`              |
| `user.level`               | Integer 1-999                                |
| `user.pin_hash`            | 64 chars (SHA-256) or null                   |
| `role.id`                  | Lowercase + underscore, 1-50 chars           |
| `role.priority`            | Integer 0-1000                               |
| `achievement.id`           | Lowercase + underscore + digits, 1-100 chars |
| `achievement.points`       | Integer 0-1000                               |
| `session.duration_seconds` | Non-negative decimal                         |
| `feature_flag.id`          | Lowercase + underscore + digits, 1-100 chars |
| `audit_entry.event_type`   | Predefined enum values                       |

---

## 13. Migration Compatibility Notes

1. **UUID Primary Keys**: All IDs use UUID format compatible with MySQL CHAR(36)
2. **Timestamps**: ISO 8601 format maps directly to MySQL TIMESTAMP
3. **JSON Fields**: MySQL 5.7+ native JSON type support
4. **Boolean Fields**: JSON boolean → MySQL BOOLEAN (TINYINT)
5. **Decimal Fields**: JSON number → MySQL DECIMAL for precision
6. **Array Fields**: Separate join tables in MySQL (normalized design)
7. **Enum Fields**: JSON string enum → MySQL ENUM type

---

## Related Documents

- [001-architecture.md](001-architecture.md) - System architecture
- [003-implementation-sequence.md](003-implementation-sequence.md) - Implementation steps
- [004-mysql-migration.md](004-mysql-migration.md) - MySQL migration guide
