# 🏗️ Accounts System Architecture

**Version:** 1.0  
**Created:** 2025-12-25  
**Status:** Planning

---

## 1. Overview

This document defines the architecture for the Kaiju Guardians accounts system, implementing all three levels (Basic, Intermediate, Advanced) with JSON storage designed for MySQL migration.

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Application Layer                              │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐   │
│  │   UI Layer   │  │  Game Logic  │  │   Developer Console      │   │
│  │  - Menus     │  │  - Gameplay  │  │   - Debug Commands       │   │
│  │  - Panels    │  │  - Progress  │  │   - Overlays             │   │
│  └──────┬───────┘  └──────┬───────┘  └───────────┬──────────────┘   │
└─────────┼─────────────────┼──────────────────────┼──────────────────┘
          │                 │                      │
          ▼                 ▼                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                  │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌───────────────────┐  ┌──────────────────┐  │
│  │  AccountService  │  │ PermissionService │  │ AchievementServ  │  │
│  │  - CRUD Users    │  │ - Role Checks     │  │ - Track/Unlock   │  │
│  │  - Auth (PIN)    │  │ - Feature Flags   │  │ - Categories     │  │
│  └────────┬─────────┘  └─────────┬─────────┘  └────────┬─────────┘  │
│           │                      │                      │           │
│  ┌────────┴──────────────────────┴──────────────────────┴────────┐  │
│  │                     SessionManager                             │  │
│  │  - Current User Tracking  - Guest Mode  - Login/Logout         │  │
│  └───────────────────────────┬───────────────────────────────────┘  │
└──────────────────────────────┼──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Repository Layer                                  │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    IAccountRepository                        │    │
│  │  (Interface - allows JSON or SQL implementations)            │    │
│  └──────────────────────────┬──────────────────────────────────┘    │
│                             │                                        │
│  ┌──────────────────────────┴──────────────────────────────────┐    │
│  │                                                              │    │
│  │  ┌─────────────────────┐        ┌─────────────────────────┐ │    │
│  │  │  JSONAccountRepo    │        │   MySQLAccountRepo      │ │    │
│  │  │  (Current)          │        │   (Future Migration)    │ │    │
│  │  └──────────┬──────────┘        └─────────────────────────┘ │    │
│  │             │                                                │    │
│  └─────────────┼────────────────────────────────────────────────┘    │
└────────────────┼────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       Storage Layer                                   │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   JSON File System                           │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │  data/accounts/                                              │    │
│  │  ├── schema_version.json      # Migration tracking           │    │
│  │  ├── users.json               # User accounts                │    │
│  │  ├── roles.json               # Role definitions             │    │
│  │  ├── user_roles.json          # User-Role assignments        │    │
│  │  ├── achievements.json        # Achievement definitions      │    │
│  │  ├── user_achievements.json   # User achievements            │    │
│  │  ├── sessions.json            # Session tracking             │    │
│  │  ├── feature_flags.json       # Feature toggles              │    │
│  │  └── audit_log.json           # Audit trail (Advanced)       │    │
│  └─────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Component Architecture

### 3.1 Directory Structure ✅ COMPLETED

```
src/kaiju_guardians/
├── accounts/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py               # User data model
│   │   ├── role.py               # Role and permission models
│   │   ├── achievement.py        # Achievement models
│   │   ├── session.py            # Session models
│   │   └── audit.py              # Audit log models
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── interfaces.py         # Repository interfaces
│   │   ├── json_repository.py    # JSON file implementation
│   │   └── base_repository.py    # Shared repository logic
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── account_service.py    # Account CRUD operations
│   │   ├── permission_service.py # Role/permission checks
│   │   ├── achievement_service.py# Achievement management
│   │   ├── session_manager.py    # Session/login management
│   │   └── audit_service.py      # Audit logging
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── validators.py         # JSON Schema validators
│   │
│   ├── developer/
│   │   ├── __init__.py
│   │   ├── console.py            # Developer console
│   │   ├── commands.py           # Debug commands
│   │   └── overlays.py           # Debug overlays
│   │
│   ├── admin/
│   │   ├── __init__.py
│   │   └── panel.py              # Admin management panel
│   │
│   └── ui/
│       ├── __init__.py
│       ├── login_screen.py       # Login/account selection
│       ├── account_creation.py   # Account creation screen
│       └── menus.py              # Role-based menus
│
data/
└── accounts/
    ├── schema_version.json
    ├── users.json
    ├── roles.json
    ├── user_roles.json
    ├── achievements.json
    ├── user_achievements.json
    ├── sessions.json
    ├── feature_flags.json
    └── audit_log.json

config/
└── accounts/
    ├── default_roles.json
    ├── default_achievements.json
    └── default_feature_flags.json
```

> **Completion Note:** Directory structure created on 2025-12-25. All core module directories and `__init__.py` files established.

### 3.2 Module Responsibilities

| Module          | Responsibility                                              |
| --------------- | ----------------------------------------------------------- |
| `models/`       | Data classes with validation, serialization, and type hints |
| `repositories/` | Data access layer with interface abstraction                |
| `services/`     | Business logic and operations                               |
| `schemas/`      | JSON Schema definitions and validators                      |
| `developer/`    | Developer-only tools and debug features                     |
| `admin/`        | Admin management functionality                              |
| `ui/`           | Pygame UI screens and menus                                 |

---

## 4. Design Patterns

### 4.1 Repository Pattern

The repository pattern abstracts data access, enabling easy migration from JSON to MySQL.

```python
from abc import ABC, abstractmethod
from typing import List, Optional
from .models import User

class IUserRepository(ABC):
    """Interface for user data access."""

    @abstractmethod
    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Retrieve user by ID."""
        pass

    @abstractmethod
    async def get_by_username(self, username: str) -> Optional[User]:
        """Retrieve user by username."""
        pass

    @abstractmethod
    async def create(self, user: User) -> User:
        """Create new user."""
        pass

    @abstractmethod
    async def update(self, user: User) -> User:
        """Update existing user."""
        pass

    @abstractmethod
    async def delete(self, user_id: str) -> bool:
        """Delete user by ID."""
        pass

    @abstractmethod
    async def list_all(self) -> List[User]:
        """List all users."""
        pass
```

### 4.2 Service Layer Pattern

Services encapsulate business logic and coordinate repository operations.

```python
class AccountService:
    """Handles account-related business logic."""

    def __init__(
        self,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        permission_service: PermissionService
    ):
        self._user_repo = user_repo
        self._role_repo = role_repo
        self._permissions = permission_service

    async def create_account(
        self,
        username: str,
        pin: Optional[str] = None
    ) -> User:
        """Create new account with validation."""
        # Business logic here
        pass
```

### 4.3 Factory Pattern

Factory pattern for creating services with proper dependencies.

```python
class AccountsFactory:
    """Factory for creating account system components."""

    @staticmethod
    def create_json_system(data_path: Path) -> AccountsSystem:
        """Create accounts system with JSON storage."""
        user_repo = JSONUserRepository(data_path / "users.json")
        role_repo = JSONRoleRepository(data_path / "roles.json")
        # ... create other repositories

        permission_service = PermissionService(role_repo)
        account_service = AccountService(user_repo, role_repo, permission_service)

        return AccountsSystem(
            account_service=account_service,
            permission_service=permission_service,
            # ...
        )
```

### 4.4 Observer Pattern (for Achievements)

```python
from typing import Protocol, List

class AchievementObserver(Protocol):
    """Observer for achievement events."""

    def on_achievement_unlocked(self, user_id: str, achievement_id: str) -> None:
        """Called when achievement is unlocked."""
        pass

class AchievementService:
    """Manages achievement tracking and unlocking."""

    def __init__(self):
        self._observers: List[AchievementObserver] = []

    def add_observer(self, observer: AchievementObserver) -> None:
        self._observers.append(observer)

    def _notify_unlock(self, user_id: str, achievement_id: str) -> None:
        for observer in self._observers:
            observer.on_achievement_unlocked(user_id, achievement_id)
```

---

## 5. Security Architecture

### 5.1 Role Hierarchy

> **Design Decision (UC-007):** Permissions use a **Hybrid Inheritance** model - core permissions are inherited through the role hierarchy, while role-specific permissions are added explicitly. This provides the benefits of DRY design while maintaining clarity.

```
┌─────────────────────────────────────────────────┐
│                   Developer                      │
│  - Immutable, cannot be removed                 │
│  - Full system access (inherits all)            │
│  - Can override all restrictions                │
│  - Role-specific: debug, console, god_mode      │
├─────────────────────────────────────────────────┤
│                     Admin                        │
│  - Can manage users and roles                   │
│  - Can toggle feature flags                     │
│  - Cannot modify developer role                 │
│  - Inherits: Player permissions                 │
│  - Role-specific: manage_roles, view_audit_log  │
├─────────────────────────────────────────────────┤
│                    Player                        │
│  - Default role for new accounts                │
│  - Standard game access                         │
│  - View own achievements/progress               │
│  - Base permissions: play_game, view_progress   │
└─────────────────────────────────────────────────┘
```

> **Design Decision (UC-004):** Developer accounts use **Just-In-Time Creation** - when a username matches the reserved developer list and doesn't exist, the developer account is created on first login. Reserved usernames are blocked for regular account creation.

### 5.2 Permission Model

```python
class Permission(Enum):
    """System permissions."""
    # Player permissions
    PLAY_GAME = "play_game"
    VIEW_ACHIEVEMENTS = "view_achievements"
    VIEW_PROGRESS = "view_progress"

    # Admin permissions
    VIEW_ALL_USERS = "view_all_users"
    MANAGE_ROLES = "manage_roles"
    TOGGLE_FEATURES = "toggle_features"
    VIEW_AUDIT_LOG = "view_audit_log"
    SIMULATE_ROLES = "simulate_roles"

    # Developer permissions
    ACCESS_DEBUG_MENU = "access_debug_menu"
    ACCESS_CONSOLE = "access_console"
    OVERRIDE_RESTRICTIONS = "override_restrictions"
    EDIT_DATABASE = "edit_database"
    GOD_MODE = "god_mode"
    SKIP_LEVELS = "skip_levels"
    UNLOCK_ALL = "unlock_all"
```

### 5.3 PIN Security (Advanced Level)

- **Non-secure household PIN** (4-6 digits)
- **Stored as hash** (SHA-256 with salt)
- **Simple retry on failure** - show "Incorrect PIN", allow immediate retry
- **Optional** - accounts can have no PIN

> **Design Decision (UC-014):** Given this is a local single-player game with low security requirements, PIN entry uses **Simple Retry** - incorrect attempts show a message and allow immediate retry. No lockout or delay mechanisms are implemented.

---

## 6. Feature Flags System

```python
@dataclass
class FeatureFlag:
    """Feature flag definition."""
    id: str
    name: str
    description: str
    enabled: bool
    role_override: Optional[str]  # Role that can override this flag
    created_at: datetime
    modified_at: datetime
    modified_by: str

# Example flags
DEFAULT_FEATURE_FLAGS = {
    "new_achievement_system": FeatureFlag(
        id="new_achievement_system",
        name="New Achievement System",
        description="Enable the new achievement tracking system",
        enabled=False,
        role_override="developer"
    ),
    "sandbox_mode": FeatureFlag(...),
    "debug_overlays": FeatureFlag(...),
}
```

---

## 7. Audit Logging (Advanced Level)

### 7.1 Audit Events

| Event Type             | Description            | Data Captured                  |
| ---------------------- | ---------------------- | ------------------------------ |
| `USER_CREATED`         | New account created    | username, created_by           |
| `USER_DELETED`         | Account deleted        | username, deleted_by           |
| `ROLE_ASSIGNED`        | Role assigned to user  | user, role, assigned_by        |
| `ROLE_REMOVED`         | Role removed from user | user, role, removed_by         |
| `LOGIN`                | User logged in         | username, timestamp            |
| `LOGOUT`               | User logged out        | username, timestamp            |
| `FEATURE_TOGGLED`      | Feature flag changed   | flag_id, new_value, changed_by |
| `ACHIEVEMENT_UNLOCKED` | Achievement unlocked   | user, achievement_id           |
| `DEBUG_COMMAND`        | Debug command executed | command, user                  |

### 7.2 Audit Log Structure

```python
@dataclass
class AuditEntry:
    """Single audit log entry."""
    id: str                    # UUID
    timestamp: datetime        # When event occurred
    event_type: str           # Event type enum value
    actor_id: str             # Who performed the action
    target_id: Optional[str]  # Who/what was affected
    details: Dict[str, Any]   # Event-specific data
    ip_address: Optional[str] # For future network play
```

---

## 8. Sandbox Mode (Advanced Level)

```
┌─────────────────────────────────────────────────┐
│                 Normal Mode                      │
│  data/accounts/*.json (persistent)              │
└─────────────────────────────────────────────────┘
                      │
                      ▼ [Toggle Sandbox]
┌─────────────────────────────────────────────────┐
│                 Sandbox Mode                     │
│  data/accounts/sandbox/*.json (temporary)       │
│  - Copied from production on entry              │
│  - Deleted on exit                              │
│  - No impact on real data                       │
└─────────────────────────────────────────────────┘
```

---

## 9. Integration Points

### 9.1 Existing Systems Integration

| System            | Integration Point      | Description                                                                           |
| ----------------- | ---------------------- | ------------------------------------------------------------------------------------- |
| `SaveManager`     | `user_saves.json`      | Hybrid mapping - saves remain in current location, mapping table links saves to users |
| `GameApplication` | `app.accounts.session` | Context pattern - session manager accessed via application context                    |
| `UI System`       | Role-based menus       | Show/hide based on permissions                                                        |
| `Telemetry`       | User tracking          | Optional analytics per user                                                           |

> **Design Decision (UC-001, UC-012):** Save files remain in their current location. A `user_saves.json` mapping table maintains the relationship between users and save slots. The system uses 3 global save slots with ownership tracking (each slot shows which account owns it).

### 9.2 Session Manager Access Pattern

> **Design Decision (UC-002):** The `SessionManager` uses the **Context Pattern** - it is stored in the game application context and accessed via `app.accounts.session`. This provides scoped access, enables testability, and requires access to the app object.

```python
# Access current user from any component with app reference
current_user = app.accounts.session.get_current_user()

# UI elements access session via the manager screen
class AccountManagerScreen:
    def __init__(self, app: GameApplication):
        self._session = app.accounts.session
```

### 9.3 Event Bus Integration

> **Design Decision (UC-003):** Achievement checks use **Event Bus Integration** - game code emits events, and the achievement service subscribes to check unlock conditions. This decouples game code from the accounts system.

```python
# Account events that other systems can subscribe to
class AccountEvents:
    USER_LOGGED_IN = "account:user_logged_in"
    USER_LOGGED_OUT = "account:user_logged_out"
    ACHIEVEMENT_UNLOCKED = "account:achievement_unlocked"
    LEVEL_UP = "account:level_up"
    ROLE_CHANGED = "account:role_changed"

# Game events that achievement service subscribes to
class GameEvents:
    ZONE_COMPLETED = "game:zone_completed"
    ENEMY_DEFEATED = "game:enemy_defeated"
    TIME_PLAYED_MILESTONE = "game:time_played_milestone"
```

---

## 10. Error Handling

### 10.1 Exception Hierarchy

```python
class AccountError(Exception):
    """Base exception for account system."""
    pass

class UserNotFoundError(AccountError):
    """User does not exist."""
    pass

class DuplicateUsernameError(AccountError):
    """Username already taken."""
    pass

class PermissionDeniedError(AccountError):
    """User lacks required permission."""
    pass

class InvalidPinError(AccountError):
    """PIN validation failed."""
    pass

class RoleProtectedError(AccountError):
    """Cannot modify protected role (developer)."""
    pass

class SchemaValidationError(AccountError):
    """JSON schema validation failed."""
    pass
```

### 10.2 Error Recovery

> **Design Decision (UC-005):** All file operations use **Single-Threaded Access** through a single async queue. This provides a simple concurrency model and eliminates race conditions.

| Scenario        | Recovery Strategy             |
| --------------- | ----------------------------- |
| Corrupted JSON  | Load from backup, notify user |
| Missing file    | Create with defaults          |
| Schema mismatch | Run migration                 |
| Queue overflow  | Log warning, retry operation  |

---

## 11. Configuration

### 11.1 System Configuration

```python
@dataclass
class AccountsConfig:
    """Configuration for accounts system."""
    data_directory: Path = Path("data/accounts")
    config_directory: Path = Path("config/accounts")

    # Basic settings
    max_username_length: int = 32
    min_username_length: int = 3

    # Intermediate settings
    enable_roles: bool = True
    enable_achievements: bool = True

    # Advanced settings
    enable_pin: bool = True
    pin_min_length: int = 4
    pin_max_length: int = 6
    pin_max_attempts: int = 5
    enable_guest_mode: bool = True
    enable_audit_log: bool = True
    enable_sandbox: bool = True
    audit_log_max_entries: int = 10000

    # Developer settings
    developer_console_key: str = "F12"
    developer_accounts: List[str] = field(
        default_factory=lambda: ["developer", "dev"]
    )
```

---

## 12. Testing Strategy

### 12.1 Test Categories

| Category          | Coverage                                |
| ----------------- | --------------------------------------- |
| Unit Tests        | Models, validators, individual services |
| Integration Tests | Repository + Service interactions       |
| UI Tests          | Screen navigation, menu visibility      |
| Permission Tests  | Role-based access verification          |
| Migration Tests   | Schema upgrade paths                    |

### 12.2 Test Data

```
tests/
└── accounts/
    ├── fixtures/
    │   ├── users_basic.json
    │   ├── users_intermediate.json
    │   └── users_advanced.json
    ├── test_models.py
    ├── test_repositories.py
    ├── test_services.py
    └── test_permissions.py
```

---

## 13. Performance Considerations

### 13.1 JSON Performance

| Operation        | Strategy                           |
| ---------------- | ---------------------------------- |
| User lookup      | In-memory cache after initial load |
| Write operations | Batch writes, async I/O            |
| Large audit logs | Rotation (archive old entries)     |

### 13.2 Memory Management

```python
class CachedRepository:
    """Repository with in-memory caching."""

    def __init__(self, json_path: Path, cache_ttl: int = 300):
        self._path = json_path
        self._cache: Optional[Dict] = None
        self._cache_time: float = 0
        self._cache_ttl = cache_ttl

    def _is_cache_valid(self) -> bool:
        return (
            self._cache is not None and
            time.time() - self._cache_time < self._cache_ttl
        )
```

---

## 14. Future MySQL Migration Hooks

### 14.1 Repository Interface Compliance

All repositories implement the same interface, allowing drop-in replacement:

```python
# JSON Implementation (current)
class JSONUserRepository(IUserRepository):
    async def get_by_id(self, user_id: str) -> Optional[User]:
        data = await self._load_json()
        return User.from_dict(data.get(user_id))

# MySQL Implementation (future)
class MySQLUserRepository(IUserRepository):
    async def get_by_id(self, user_id: str) -> Optional[User]:
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM users WHERE id = $1", user_id
            )
            return User.from_row(row) if row else None
```

### 14.2 Transaction Support

```python
class IUnitOfWork(ABC):
    """Unit of work pattern for transaction support."""

    @abstractmethod
    async def commit(self) -> None:
        pass

    @abstractmethod
    async def rollback(self) -> None:
        pass

# JSON: commit writes all pending changes to files
# MySQL: commit executes SQL transaction
```

---

## Appendix A: Technology Stack

> **Design Decision (UC-015):** Async operations use **Coroutine Integration** with pygame-ce's built-in async support or integrate directly with the game loop. This provides a native feel for async operations within the synchronous pygame main loop.

| Component       | Technology             | Notes                                |
| --------------- | ---------------------- | ------------------------------------ |
| Language        | Python 3.10+           | Type hints, dataclasses              |
| UI Framework    | Pygame CE + pygame-gui | Existing project stack               |
| JSON Validation | jsonschema             | Schema validation                    |
| Async I/O       | asyncio + aiofiles     | Coroutine integration with game loop |
| Testing         | pytest                 | Existing project stack               |
| Hashing         | hashlib (SHA-256)      | PIN storage                          |
| UUID            | uuid4                  | Entity IDs                           |

---

## Appendix B: Related Documents

- [002-data-models.md](002-data-models.md) - Data models and JSON schemas
- [003-implementation-sequence.md](003-implementation-sequence.md) - Step-by-step implementation
- [004-mysql-migration.md](004-mysql-migration.md) - MySQL migration guide
- [fleeting_notes.md](fleeting_notes.md) - Planning notes and deferred items
