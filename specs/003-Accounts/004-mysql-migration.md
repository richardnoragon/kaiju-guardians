# 🔄 MySQL Migration Guide

**Version:** 1.0  
**Created:** 2025-12-25  
**Status:** Planning

---

## 1. Overview

This document provides a comprehensive guide for migrating the accounts system from JSON file storage to MySQL database. The architecture has been designed from the start to minimize refactoring effort during this transition.

---

## 2. Migration Architecture

### 2.1 Repository Pattern Benefits

The repository pattern isolates data access logic, enabling seamless storage backend replacement:

```
┌─────────────────────────────────────────────────────────────────┐
│                      Service Layer                               │
│  (No changes required - uses interfaces only)                   │
├─────────────────────────────────────────────────────────────────┤
│                   IUserRepository                                │
│                   IRoleRepository                                │
│                   (etc.)                                         │
├─────────────────────────────────────────────────────────────────┤
│     JSON Implementation      │      MySQL Implementation        │
│     (Current)                │      (Migration Target)          │
│  ┌─────────────────────┐    │    ┌─────────────────────┐       │
│  │ JSONUserRepository  │    │    │ MySQLUserRepository │       │
│  │ JSONRoleRepository  │    │    │ MySQLRoleRepository │       │
│  │ (etc.)              │    │    │ (etc.)              │       │
│  └──────────┬──────────┘    │    └──────────┬──────────┘       │
│             │               │               │                   │
│             ▼               │               ▼                   │
│     JSON Files              │         MySQL Database            │
└─────────────────────────────┴───────────────────────────────────┘
```

### 2.2 What Changes

| Layer              | Changes Required                      |
| ------------------ | ------------------------------------- |
| Models             | None - already MySQL-compatible       |
| Interfaces         | None - abstract layer                 |
| JSON Repositories  | None - remain for fallback            |
| MySQL Repositories | **New** - implement interfaces        |
| Factory            | Minor - add MySQL system creation     |
| Services           | None - use interfaces                 |
| UI                 | None - use services                   |
| Configuration      | Minor - add MySQL connection settings |

### 2.3 What Stays the Same

- All data models and their `to_dict()`/`from_dict()` methods
- All JSON schema definitions (used for validation)
- All service layer business logic
- All UI components
- All developer tools
- All admin panels

---

## 3. Database Schema

### 3.1 Complete MySQL Schema

```sql
-- ============================================
-- Kaiju Guardians Accounts System
-- MySQL Schema v1.0.0
-- ============================================

-- Schema version tracking
CREATE TABLE schema_migrations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    version VARCHAR(20) NOT NULL,
    migration_id VARCHAR(100) NOT NULL UNIQUE,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_version (version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Users table
CREATE TABLE users (
    id CHAR(36) PRIMARY KEY COMMENT 'UUID v4',
    username VARCHAR(32) NOT NULL UNIQUE,
    level INT NOT NULL DEFAULT 1 CHECK (level >= 1 AND level <= 999),
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    pin_hash CHAR(64) NULL COMMENT 'SHA-256 hash',
    pin_salt CHAR(32) NULL,
    profile_data JSON COMMENT 'Additional profile metadata',
    is_guest BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    session_count INT NOT NULL DEFAULT 0 CHECK (session_count >= 0),
    total_playtime_seconds DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (total_playtime_seconds >= 0),

    INDEX idx_username (username),
    INDEX idx_last_login (last_login),
    INDEX idx_created_at (created_at),
    INDEX idx_is_active (is_active),
    INDEX idx_is_guest (is_guest)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Roles table
CREATE TABLE roles (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    is_system_role BOOLEAN NOT NULL DEFAULT FALSE,
    priority INT NOT NULL DEFAULT 0 CHECK (priority >= 0 AND priority <= 1000),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_priority (priority DESC),
    INDEX idx_is_system_role (is_system_role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Role permissions (normalized from JSON array)
CREATE TABLE role_permissions (
    role_id VARCHAR(50) NOT NULL,
    permission VARCHAR(100) NOT NULL,

    PRIMARY KEY (role_id, permission),
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    INDEX idx_permission (permission)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User-Role assignments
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

-- Achievement definitions
CREATE TABLE achievements (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    category ENUM('progression', 'skill', 'hidden', 'social', 'collection') NOT NULL,
    icon VARCHAR(255),
    points INT NOT NULL DEFAULT 10 CHECK (points >= 0 AND points <= 1000),
    unlock_condition JSON,
    is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_category (category),
    INDEX idx_is_active (is_active),
    INDEX idx_is_hidden (is_hidden),
    INDEX idx_points (points)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User achievement unlocks
CREATE TABLE user_achievements (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    achievement_id VARCHAR(100) NOT NULL,
    unlocked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    metadata JSON COMMENT 'Score, time, etc. at unlock',

    UNIQUE KEY uk_user_achievement (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE,

    INDEX idx_user_id (user_id),
    INDEX idx_achievement_id (achievement_id),
    INDEX idx_unlocked_at (unlocked_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sessions
CREATE TABLE sessions (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    duration_seconds DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (duration_seconds >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    metadata JSON,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_id (user_id),
    INDEX idx_is_active (is_active),
    INDEX idx_started_at (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Feature flags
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

-- Audit log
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
    INDEX idx_target_type (target_type),
    INDEX idx_action (action)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Audit log partitioning (optional, for large installations)
-- Uncomment and modify as needed:
-- ALTER TABLE audit_log
-- PARTITION BY RANGE (UNIX_TIMESTAMP(timestamp)) (
--     PARTITION p_2025_q1 VALUES LESS THAN (UNIX_TIMESTAMP('2025-04-01')),
--     PARTITION p_2025_q2 VALUES LESS THAN (UNIX_TIMESTAMP('2025-07-01')),
--     PARTITION p_2025_q3 VALUES LESS THAN (UNIX_TIMESTAMP('2025-10-01')),
--     PARTITION p_2025_q4 VALUES LESS THAN (UNIX_TIMESTAMP('2026-01-01')),
--     PARTITION p_future VALUES LESS THAN MAXVALUE
-- );
```

### 3.2 Default Data Inserts

```sql
-- Insert default roles
INSERT INTO roles (id, name, description, is_system_role, priority) VALUES
('player', 'Player', 'Standard player role with game access', TRUE, 100),
('admin', 'Administrator', 'Administrative role for user management', TRUE, 500),
('developer', 'Developer', 'Full system access for development', TRUE, 1000);

-- Insert player permissions
INSERT INTO role_permissions (role_id, permission) VALUES
('player', 'play_game'),
('player', 'view_achievements'),
('player', 'view_progress'),
('player', 'change_settings');

-- Insert admin permissions (includes player permissions)
INSERT INTO role_permissions (role_id, permission) VALUES
('admin', 'play_game'),
('admin', 'view_achievements'),
('admin', 'view_progress'),
('admin', 'change_settings'),
('admin', 'view_all_users'),
('admin', 'manage_roles'),
('admin', 'toggle_features'),
('admin', 'view_audit_log'),
('admin', 'simulate_roles');

-- Insert developer permissions (all permissions)
INSERT INTO role_permissions (role_id, permission) VALUES
('developer', 'play_game'),
('developer', 'view_achievements'),
('developer', 'view_progress'),
('developer', 'change_settings'),
('developer', 'view_all_users'),
('developer', 'manage_roles'),
('developer', 'toggle_features'),
('developer', 'view_audit_log'),
('developer', 'simulate_roles'),
('developer', 'access_debug_menu'),
('developer', 'access_console'),
('developer', 'override_restrictions'),
('developer', 'edit_database'),
('developer', 'god_mode'),
('developer', 'skip_levels'),
('developer', 'unlock_all'),
('developer', 'view_debug_overlays');

-- Insert default achievements
INSERT INTO achievements (id, name, description, category, icon, points, unlock_condition, is_hidden) VALUES
('first_steps', 'First Steps', 'Complete the tutorial', 'progression', 'achievements/first_steps.png', 10, '{"type": "zone_completed", "value": "tutorial"}', FALSE),
('kaiju_slayer', 'Kaiju Slayer', 'Defeat 100 enemies', 'skill', 'achievements/kaiju_slayer.png', 50, '{"type": "enemy_defeated", "value": 100}', FALSE),
('secret_finder', '???', 'Find the hidden area', 'hidden', 'achievements/secret.png', 100, '{"type": "custom", "value": "secret_area_found"}', TRUE);

-- Insert default feature flags
INSERT INTO feature_flags (id, name, description, enabled, role_override) VALUES
('sandbox_mode', 'Sandbox Mode', 'Enable sandbox testing environment', FALSE, 'developer'),
('debug_overlays', 'Debug Overlays', 'Enable debug information overlays', FALSE, 'developer'),
('new_achievement_system', 'New Achievement System', 'Enable the new achievement tracking', TRUE, NULL);

-- Record initial migration
INSERT INTO schema_migrations (version, migration_id) VALUES
('1.0.0', '001_initial_schema');
```

---

## 4. MySQL Repository Implementation

### 4.1 Base MySQL Repository

```python
# src/kaiju_guardians/accounts/repositories/mysql_base_repository.py
"""Base MySQL repository implementation."""

from abc import ABC
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict, Optional

import aiomysql


class BaseMySQLRepository(ABC):
    """Base class for MySQL repositories."""

    def __init__(self, pool: aiomysql.Pool):
        """
        Initialize repository with connection pool.

        Args:
            pool: aiomysql connection pool
        """
        self._pool = pool

    @asynccontextmanager
    async def _get_connection(self) -> AsyncGenerator[aiomysql.Connection, None]:
        """Get a connection from the pool."""
        async with self._pool.acquire() as conn:
            yield conn

    @asynccontextmanager
    async def _get_cursor(
        self,
        conn: Optional[aiomysql.Connection] = None
    ) -> AsyncGenerator[aiomysql.Cursor, None]:
        """Get a cursor, optionally reusing an existing connection."""
        if conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                yield cursor
        else:
            async with self._get_connection() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cursor:
                    yield cursor

    async def _execute(
        self,
        query: str,
        params: tuple = (),
        conn: Optional[aiomysql.Connection] = None
    ) -> int:
        """Execute a query and return affected rows."""
        async with self._get_cursor(conn) as cursor:
            await cursor.execute(query, params)
            if not conn:
                await cursor.connection.commit()
            return cursor.rowcount

    async def _fetch_one(
        self,
        query: str,
        params: tuple = ()
    ) -> Optional[Dict[str, Any]]:
        """Execute a query and fetch one row."""
        async with self._get_cursor() as cursor:
            await cursor.execute(query, params)
            return await cursor.fetchone()

    async def _fetch_all(
        self,
        query: str,
        params: tuple = ()
    ) -> list[Dict[str, Any]]:
        """Execute a query and fetch all rows."""
        async with self._get_cursor() as cursor:
            await cursor.execute(query, params)
            return await cursor.fetchall()
```

### 4.2 MySQL User Repository

```python
# src/kaiju_guardians/accounts/repositories/mysql_user_repository.py
"""MySQL user repository implementation."""

from datetime import datetime
from typing import List, Optional

import aiomysql

from ..models import User
from .interfaces import IUserRepository
from .mysql_base_repository import BaseMySQLRepository


class MySQLUserRepository(BaseMySQLRepository, IUserRepository):
    """MySQL implementation of user repository."""

    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Retrieve user by ID."""
        row = await self._fetch_one(
            "SELECT * FROM users WHERE id = %s",
            (user_id,)
        )
        return User.from_dict(self._row_to_dict(row)) if row else None

    async def get_by_username(self, username: str) -> Optional[User]:
        """Retrieve user by username."""
        row = await self._fetch_one(
            "SELECT * FROM users WHERE username = %s",
            (username,)
        )
        return User.from_dict(self._row_to_dict(row)) if row else None

    async def create(self, user: User) -> User:
        """Create new user."""
        await self._execute(
            """
            INSERT INTO users (
                id, username, level, last_login, created_at,
                pin_hash, pin_salt, profile_data, is_guest, is_active,
                session_count, total_playtime_seconds
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user.id,
                user.username,
                user.level,
                user.last_login,
                user.created_at,
                user.pin_hash,
                user.pin_salt,
                json.dumps(user.profile_data) if user.profile_data else None,
                user.is_guest,
                user.is_active,
                user.session_count,
                user.total_playtime_seconds,
            )
        )
        return user

    async def update(self, user: User) -> User:
        """Update existing user."""
        await self._execute(
            """
            UPDATE users SET
                username = %s,
                level = %s,
                last_login = %s,
                pin_hash = %s,
                pin_salt = %s,
                profile_data = %s,
                is_guest = %s,
                is_active = %s,
                session_count = %s,
                total_playtime_seconds = %s
            WHERE id = %s
            """,
            (
                user.username,
                user.level,
                user.last_login,
                user.pin_hash,
                user.pin_salt,
                json.dumps(user.profile_data) if user.profile_data else None,
                user.is_guest,
                user.is_active,
                user.session_count,
                user.total_playtime_seconds,
                user.id,
            )
        )
        return user

    async def delete(self, user_id: str) -> bool:
        """Delete user by ID."""
        affected = await self._execute(
            "DELETE FROM users WHERE id = %s",
            (user_id,)
        )
        return affected > 0

    async def list_all(self) -> List[User]:
        """List all users."""
        rows = await self._fetch_all("SELECT * FROM users ORDER BY created_at DESC")
        return [User.from_dict(self._row_to_dict(row)) for row in rows]

    def _row_to_dict(self, row: dict) -> dict:
        """Convert MySQL row to model-compatible dict."""
        if not row:
            return {}

        result = dict(row)

        # Convert datetime to ISO format string
        if result.get('last_login'):
            result['last_login'] = result['last_login'].isoformat()
        if result.get('created_at'):
            result['created_at'] = result['created_at'].isoformat()

        # Parse JSON fields
        if result.get('profile_data'):
            result['profile_data'] = json.loads(result['profile_data'])
        else:
            result['profile_data'] = {}

        return result
```

### 4.3 Connection Pool Factory

```python
# src/kaiju_guardians/accounts/repositories/mysql_pool.py
"""MySQL connection pool management."""

import aiomysql
from typing import Optional


class MySQLPoolManager:
    """Manages MySQL connection pool lifecycle."""

    _pool: Optional[aiomysql.Pool] = None

    @classmethod
    async def create_pool(
        cls,
        host: str = 'localhost',
        port: int = 3306,
        user: str = 'kaiju_app',
        password: str = '',
        db: str = 'kaiju_guardians',
        minsize: int = 1,
        maxsize: int = 10,
        charset: str = 'utf8mb4',
        autocommit: bool = False
    ) -> aiomysql.Pool:
        """Create and return the connection pool."""
        if cls._pool is None:
            cls._pool = await aiomysql.create_pool(
                host=host,
                port=port,
                user=user,
                password=password,
                db=db,
                minsize=minsize,
                maxsize=maxsize,
                charset=charset,
                autocommit=autocommit,
            )
        return cls._pool

    @classmethod
    async def close_pool(cls) -> None:
        """Close the connection pool."""
        if cls._pool:
            cls._pool.close()
            await cls._pool.wait_closed()
            cls._pool = None

    @classmethod
    def get_pool(cls) -> Optional[aiomysql.Pool]:
        """Get the current pool (may be None if not initialized)."""
        return cls._pool
```

---

## 5. Migration Process

### 5.1 Migration Steps

```
Phase 1: Preparation
├── 5.1.1 Install MySQL dependencies
├── 5.1.2 Create MySQL database and user
├── 5.1.3 Run schema creation script
└── 5.1.4 Insert default data

Phase 2: Implementation
├── 5.2.1 Create MySQL repository implementations
├── 5.2.2 Create connection pool manager
├── 5.2.3 Update factory to support MySQL
└── 5.2.4 Add configuration options

Phase 3: Data Migration
├── 5.3.1 Create migration script
├── 5.3.2 Run migration with validation
└── 5.3.3 Verify data integrity

Phase 4: Cutover
├── 5.4.1 Update configuration to use MySQL
├── 5.4.2 Test all functionality
└── 5.4.3 Remove JSON fallback (optional)
```

### 5.2 Data Migration Script

```python
# scripts/migrate_json_to_mysql.py
"""Migrate JSON data to MySQL database."""

import asyncio
import json
from pathlib import Path
from datetime import datetime

import aiomysql

from kaiju_guardians.accounts.config import AccountsConfig
from kaiju_guardians.accounts.models import (
    User, Role, UserRole, AchievementDefinition,
    UserAchievement, Session, FeatureFlag, AuditEntry
)


async def migrate_users(pool: aiomysql.Pool, data_path: Path) -> int:
    """Migrate users from JSON to MySQL."""
    users_file = data_path / "users.json"
    if not users_file.exists():
        print("No users.json found, skipping...")
        return 0

    with open(users_file) as f:
        users_data = json.load(f)

    migrated = 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            for user_id, user_dict in users_data.items():
                user = User.from_dict(user_dict)

                await cursor.execute(
                    """
                    INSERT INTO users (
                        id, username, level, last_login, created_at,
                        pin_hash, pin_salt, profile_data, is_guest, is_active,
                        session_count, total_playtime_seconds
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE username = username
                    """,
                    (
                        user.id,
                        user.username,
                        user.level,
                        user.last_login,
                        user.created_at,
                        user.pin_hash,
                        user.pin_salt,
                        json.dumps(user.profile_data) if user.profile_data else None,
                        user.is_guest,
                        user.is_active,
                        user.session_count,
                        user.total_playtime_seconds,
                    )
                )
                migrated += 1

            await conn.commit()

    print(f"Migrated {migrated} users")
    return migrated


async def migrate_user_roles(pool: aiomysql.Pool, data_path: Path) -> int:
    """Migrate user-role assignments from JSON to MySQL."""
    user_roles_file = data_path / "user_roles.json"
    if not user_roles_file.exists():
        print("No user_roles.json found, skipping...")
        return 0

    with open(user_roles_file) as f:
        user_roles_data = json.load(f)

    migrated = 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            for ur_dict in user_roles_data:
                ur = UserRole.from_dict(ur_dict)

                await cursor.execute(
                    """
                    INSERT INTO user_roles (user_id, role_id, assigned_at, assigned_by)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE assigned_at = assigned_at
                    """,
                    (ur.user_id, ur.role_id, ur.assigned_at, ur.assigned_by)
                )
                migrated += 1

            await conn.commit()

    print(f"Migrated {migrated} user-role assignments")
    return migrated


async def migrate_user_achievements(pool: aiomysql.Pool, data_path: Path) -> int:
    """Migrate user achievements from JSON to MySQL."""
    ua_file = data_path / "user_achievements.json"
    if not ua_file.exists():
        print("No user_achievements.json found, skipping...")
        return 0

    with open(ua_file) as f:
        ua_data = json.load(f)

    migrated = 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            for ua_dict in ua_data:
                ua = UserAchievement.from_dict(ua_dict)

                await cursor.execute(
                    """
                    INSERT INTO user_achievements (id, user_id, achievement_id, unlocked_at, metadata)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE unlocked_at = unlocked_at
                    """,
                    (
                        ua.id,
                        ua.user_id,
                        ua.achievement_id,
                        ua.unlocked_at,
                        json.dumps(ua.metadata) if ua.metadata else None
                    )
                )
                migrated += 1

            await conn.commit()

    print(f"Migrated {migrated} user achievements")
    return migrated


async def migrate_sessions(pool: aiomysql.Pool, data_path: Path) -> int:
    """Migrate sessions from JSON to MySQL."""
    sessions_file = data_path / "sessions.json"
    if not sessions_file.exists():
        print("No sessions.json found, skipping...")
        return 0

    with open(sessions_file) as f:
        sessions_data = json.load(f)

    migrated = 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            for session_dict in sessions_data:
                session = Session.from_dict(session_dict)

                await cursor.execute(
                    """
                    INSERT INTO sessions (
                        id, user_id, started_at, ended_at,
                        duration_seconds, is_active, metadata
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE started_at = started_at
                    """,
                    (
                        session.id,
                        session.user_id,
                        session.started_at,
                        session.ended_at,
                        session.duration_seconds,
                        session.is_active,
                        json.dumps(session.metadata) if session.metadata else None
                    )
                )
                migrated += 1

            await conn.commit()

    print(f"Migrated {migrated} sessions")
    return migrated


async def migrate_audit_log(pool: aiomysql.Pool, data_path: Path) -> int:
    """Migrate audit log from JSON to MySQL."""
    audit_file = data_path / "audit_log.json"
    if not audit_file.exists():
        print("No audit_log.json found, skipping...")
        return 0

    with open(audit_file) as f:
        audit_data = json.load(f)

    migrated = 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            for entry_dict in audit_data:
                entry = AuditEntry.from_dict(entry_dict)

                await cursor.execute(
                    """
                    INSERT INTO audit_log (
                        id, timestamp, event_type, actor_id, target_id,
                        target_type, action, details, old_value, new_value
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE timestamp = timestamp
                    """,
                    (
                        entry.id,
                        entry.timestamp,
                        entry.event_type,
                        entry.actor_id,
                        entry.target_id,
                        entry.target_type,
                        entry.action,
                        json.dumps(entry.details) if entry.details else None,
                        json.dumps(entry.old_value) if entry.old_value else None,
                        json.dumps(entry.new_value) if entry.new_value else None
                    )
                )
                migrated += 1

            await conn.commit()

    print(f"Migrated {migrated} audit entries")
    return migrated


async def run_migration(
    host: str = 'localhost',
    port: int = 3306,
    user: str = 'kaiju_app',
    password: str = '',
    db: str = 'kaiju_guardians',
    data_path: str = 'data/accounts'
) -> dict:
    """Run the complete migration."""
    print(f"Starting migration from {data_path} to MySQL...")

    pool = await aiomysql.create_pool(
        host=host,
        port=port,
        user=user,
        password=password,
        db=db,
        charset='utf8mb4',
        autocommit=False
    )

    try:
        data_path = Path(data_path)

        results = {
            'users': await migrate_users(pool, data_path),
            'user_roles': await migrate_user_roles(pool, data_path),
            'user_achievements': await migrate_user_achievements(pool, data_path),
            'sessions': await migrate_sessions(pool, data_path),
            'audit_log': await migrate_audit_log(pool, data_path),
        }

        # Record migration
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(
                    """
                    INSERT INTO schema_migrations (version, migration_id)
                    VALUES (%s, %s)
                    """,
                    ('1.0.0', f'json_migration_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}')
                )
                await conn.commit()

        print("\nMigration complete!")
        print(f"Results: {results}")
        return results

    finally:
        pool.close()
        await pool.wait_closed()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Migrate JSON data to MySQL')
    parser.add_argument('--host', default='localhost')
    parser.add_argument('--port', type=int, default=3306)
    parser.add_argument('--user', default='kaiju_app')
    parser.add_argument('--password', default='')
    parser.add_argument('--db', default='kaiju_guardians')
    parser.add_argument('--data-path', default='data/accounts')

    args = parser.parse_args()

    asyncio.run(run_migration(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        db=args.db,
        data_path=args.data_path
    ))
```

---

## 6. Configuration Updates

### 6.1 Updated Configuration Class

```python
# Addition to src/kaiju_guardians/accounts/config.py

from enum import Enum
from typing import Optional


class StorageBackend(Enum):
    """Storage backend options."""
    JSON = "json"
    MYSQL = "mysql"


@dataclass
class MySQLConfig:
    """MySQL connection configuration."""
    host: str = "localhost"
    port: int = 3306
    user: str = "kaiju_app"
    password: str = ""
    database: str = "kaiju_guardians"
    pool_minsize: int = 1
    pool_maxsize: int = 10
    charset: str = "utf8mb4"


@dataclass
class AccountsConfig:
    """Configuration for accounts system."""
    # Existing fields...

    # Storage backend
    storage_backend: StorageBackend = StorageBackend.JSON

    # MySQL configuration (only used if storage_backend is MYSQL)
    mysql: MySQLConfig = field(default_factory=MySQLConfig)
```

### 6.2 Updated Factory

```python
# Addition to src/kaiju_guardians/accounts/factory.py

class AccountsFactory:
    """Factory for creating account system components."""

    @staticmethod
    async def create_system(config: AccountsConfig) -> AccountsSystem:
        """Create accounts system based on configuration."""
        if config.storage_backend == StorageBackend.MYSQL:
            return await AccountsFactory.create_mysql_system(config)
        else:
            return AccountsFactory.create_json_system(config)

    @staticmethod
    def create_json_system(config: AccountsConfig) -> AccountsSystem:
        """Create accounts system with JSON storage."""
        # Existing implementation
        pass

    @staticmethod
    async def create_mysql_system(config: AccountsConfig) -> AccountsSystem:
        """Create accounts system with MySQL storage."""
        from .repositories.mysql_pool import MySQLPoolManager
        from .repositories import (
            MySQLUserRepository,
            MySQLRoleRepository,
            MySQLUserRoleRepository,
            MySQLAchievementRepository,
            MySQLUserAchievementRepository,
            MySQLSessionRepository,
            MySQLFeatureFlagRepository,
            MySQLAuditRepository,
        )

        # Create connection pool
        pool = await MySQLPoolManager.create_pool(
            host=config.mysql.host,
            port=config.mysql.port,
            user=config.mysql.user,
            password=config.mysql.password,
            db=config.mysql.database,
            minsize=config.mysql.pool_minsize,
            maxsize=config.mysql.pool_maxsize,
            charset=config.mysql.charset,
        )

        # Create repositories
        user_repo = MySQLUserRepository(pool)
        role_repo = MySQLRoleRepository(pool)
        user_role_repo = MySQLUserRoleRepository(pool)
        achievement_repo = MySQLAchievementRepository(pool)
        user_achievement_repo = MySQLUserAchievementRepository(pool)
        session_repo = MySQLSessionRepository(pool)
        feature_flag_repo = MySQLFeatureFlagRepository(pool)
        audit_repo = MySQLAuditRepository(pool)

        # Create services (same as JSON system)
        # ...

        return AccountsSystem(
            # ... same parameters as JSON system
        )
```

---

## 7. Testing Strategy

### 7.1 Repository Interface Tests

Create tests that run against both JSON and MySQL implementations:

```python
# tests/accounts/test_repository_interface.py
"""Tests that verify both JSON and MySQL repositories implement the interface correctly."""

import pytest
from abc import ABC

from kaiju_guardians.accounts.repositories import IUserRepository
from kaiju_guardians.accounts.models import User


class BaseUserRepositoryTest(ABC):
    """Base test class for user repository implementations."""

    @pytest.fixture
    def repo(self) -> IUserRepository:
        """Override in subclass to provide repository instance."""
        raise NotImplementedError

    @pytest.mark.asyncio
    async def test_create_and_get_user(self, repo: IUserRepository):
        """Test creating and retrieving a user."""
        user = User(username="testuser", level=1)
        created = await repo.create(user)

        retrieved = await repo.get_by_id(created.id)
        assert retrieved is not None
        assert retrieved.username == "testuser"

    @pytest.mark.asyncio
    async def test_get_by_username(self, repo: IUserRepository):
        """Test retrieving user by username."""
        user = User(username="uniqueuser", level=5)
        await repo.create(user)

        retrieved = await repo.get_by_username("uniqueuser")
        assert retrieved is not None
        assert retrieved.level == 5

    # ... more interface tests


class TestJSONUserRepository(BaseUserRepositoryTest):
    """Tests for JSON user repository."""

    @pytest.fixture
    def repo(self, tmp_path) -> IUserRepository:
        from kaiju_guardians.accounts.repositories import JSONUserRepository
        return JSONUserRepository(tmp_path / "users.json")


class TestMySQLUserRepository(BaseUserRepositoryTest):
    """Tests for MySQL user repository."""

    @pytest.fixture
    async def repo(self, mysql_pool) -> IUserRepository:
        from kaiju_guardians.accounts.repositories import MySQLUserRepository
        return MySQLUserRepository(mysql_pool)
```

### 7.2 Migration Verification Tests

```python
# tests/accounts/test_migration.py
"""Tests for JSON to MySQL migration."""

import pytest
import json
from pathlib import Path

from scripts.migrate_json_to_mysql import run_migration


@pytest.mark.asyncio
async def test_migration_preserves_user_data(
    tmp_path: Path,
    mysql_pool,
    sample_users_json
):
    """Verify user data is correctly migrated."""
    # Write sample JSON
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(sample_users_json))

    # Run migration
    await run_migration(data_path=str(tmp_path))

    # Verify in MySQL
    async with mysql_pool.acquire() as conn:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT COUNT(*) as count FROM users")
            result = await cursor.fetchone()
            assert result['count'] == len(sample_users_json)


@pytest.mark.asyncio
async def test_migration_is_idempotent(tmp_path: Path, mysql_pool, sample_users_json):
    """Verify running migration twice doesn't duplicate data."""
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(sample_users_json))

    # Run migration twice
    await run_migration(data_path=str(tmp_path))
    await run_migration(data_path=str(tmp_path))

    # Verify no duplicates
    async with mysql_pool.acquire() as conn:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT COUNT(*) as count FROM users")
            result = await cursor.fetchone()
            assert result['count'] == len(sample_users_json)
```

---

## 8. Rollback Plan

### 8.1 Export MySQL to JSON

```python
# scripts/export_mysql_to_json.py
"""Export MySQL data back to JSON format."""

async def export_users_to_json(pool, output_path: Path):
    """Export users table to JSON."""
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            await cursor.execute("SELECT * FROM users")
            rows = await cursor.fetchall()

    users_dict = {}
    for row in rows:
        user_dict = dict(row)
        # Convert datetime to ISO format
        if user_dict.get('last_login'):
            user_dict['last_login'] = user_dict['last_login'].isoformat()
        if user_dict.get('created_at'):
            user_dict['created_at'] = user_dict['created_at'].isoformat()
        # Parse JSON fields
        if user_dict.get('profile_data'):
            user_dict['profile_data'] = json.loads(user_dict['profile_data'])

        users_dict[user_dict['id']] = user_dict

    output_file = output_path / "users.json"
    with open(output_file, 'w') as f:
        json.dump(users_dict, f, indent=2)

    print(f"Exported {len(users_dict)} users to {output_file}")
```

### 8.2 Configuration Rollback

To rollback to JSON:

1. Change `storage_backend` to `StorageBackend.JSON` in configuration
2. Run export script to capture any new MySQL data
3. Restart application

---

## 9. Performance Considerations

### 9.1 Indexing Strategy

| Table               | Index           | Purpose               |
| ------------------- | --------------- | --------------------- |
| `users`             | `idx_username`  | Fast username lookup  |
| `users`             | `idx_is_active` | Filter active users   |
| `user_roles`        | `idx_role_id`   | Find users with role  |
| `user_achievements` | `idx_user_id`   | User achievement list |
| `audit_log`         | `idx_timestamp` | Time-range queries    |
| `audit_log`         | `idx_actor_id`  | User activity lookup  |

### 9.2 Query Optimization

```sql
-- Use covering indexes where possible
-- Example: Get user with roles in single query
SELECT u.*, GROUP_CONCAT(ur.role_id) as roles
FROM users u
LEFT JOIN user_roles ur ON u.id = ur.user_id
WHERE u.id = ?
GROUP BY u.id;

-- Paginated audit log
SELECT * FROM audit_log
WHERE timestamp > ?
ORDER BY timestamp DESC
LIMIT 50;
```

### 9.3 Connection Pool Sizing

| Usage Pattern     | Pool Min | Pool Max |
| ----------------- | -------- | -------- |
| Single player     | 1        | 5        |
| Local multiplayer | 2        | 10       |
| Dedicated server  | 5        | 50       |

---

## 10. Dependencies

### 10.1 New Python Packages

Add to `requirements.txt`:

```
aiomysql>=0.2.0
PyMySQL>=1.1.0
```

### 10.2 MySQL Server Requirements

- MySQL 8.0+ or MariaDB 10.5+
- UTF8MB4 charset support
- JSON column type support

---

## Related Documents

- [001-architecture.md](001-architecture.md) - System architecture
- [002-data-models.md](002-data-models.md) - Data models and schemas
- [003-implementation-sequence.md](003-implementation-sequence.md) - Implementation steps
- [fleeting_notes.md](fleeting_notes.md) - Planning notes and deferred items
