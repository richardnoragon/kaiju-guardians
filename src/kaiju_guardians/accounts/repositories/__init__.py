"""Repositories for the Accounts module.

This package contains repository implementations for data persistence.

The repository layer provides an abstraction over data storage, allowing
the application to work with domain objects while hiding the details of
persistence (JSON files, databases, etc.).

Architecture:
    - Interfaces (ABC): Define the contract for each repository type
    - BaseJSONRepository: Base class for JSON file-based repositories
    - JSON*Repository: Concrete implementations using JSON storage

Example:
    ```python
    from kaiju_guardians.accounts.repositories import (
        JSONUserRepository,
        JSONRoleRepository,
        IUserRepository,
        IRoleRepository,
    )

    # Using concrete implementation
    repo = JSONUserRepository(Path("data/users.json"))
    await repo.ensure_file_exists()
    user = await repo.get_by_id("user-123")

    # Role repository with system role protection
    role_repo = JSONRoleRepository(Path("data/roles.json"))
    await role_repo.ensure_file_exists()
    admin = await role_repo.get_by_name("admin")

    # Dependency injection with interface
    def create_service(user_repo: IUserRepository):
        return UserService(user_repo)
    ```
"""

from .base_repository import (
    BaseJSONRepository,
    DataCorruptionError,
    FileLockError,
    JSONFileLock,
    RepositoryError,
)
from .interfaces import (
    IAchievementRepository,
    IAuditRepository,
    IFeatureFlagRepository,
    IRoleRepository,
    ISessionRepository,
    IUserAchievementRepository,
    IUserRepository,
    IUserRoleRepository,
)
from .json_achievement_repository import (
    AchievementAlreadyUnlockedError,
    DuplicateAchievementNameError,
    JSONAchievementRepository,
    JSONUserAchievementRepository,
)
from .json_audit_repository import (
    AuditArchiveError,
    AuditEntryNotFoundError,
    InvalidAuditEntryError,
    JSONAuditRepository,
)
from .json_feature_flag_repository import (
    DuplicateFeatureFlagNameError,
    FeatureFlagNotFoundError,
    JSONFeatureFlagRepository,
)
from .json_role_repository import DuplicateRoleNameError, JSONRoleRepository
from .json_session_repository import (
    JSONSessionRepository,
    MultipleActiveSessionsError,
    SessionAlreadyEndedError,
    SessionNotFoundError,
)
from .json_user_repository import JSONUserRepository
from .json_user_role_repository import (
    DeveloperRoleProtectedError,
    DuplicateAssignmentError,
    JSONUserRoleRepository,
    RoleAssignmentNotFoundError,
)

__all__ = [
    # Base classes and exceptions
    "BaseJSONRepository",
    "JSONFileLock",
    "RepositoryError",
    "FileLockError",
    "DataCorruptionError",
    # Interfaces
    "IUserRepository",
    "IRoleRepository",
    "IUserRoleRepository",
    "IAchievementRepository",
    "IUserAchievementRepository",
    "ISessionRepository",
    "IFeatureFlagRepository",
    "IAuditRepository",
    # JSON Implementations
    "JSONUserRepository",
    "JSONRoleRepository",
    "JSONUserRoleRepository",
    "JSONAchievementRepository",
    "JSONUserAchievementRepository",
    "JSONSessionRepository",
    "JSONFeatureFlagRepository",
    "JSONAuditRepository",
    # Role Repository Exceptions
    "DuplicateRoleNameError",
    # Achievement Repository Exceptions
    "DuplicateAchievementNameError",
    "AchievementAlreadyUnlockedError",
    # UserRole Repository Exceptions
    "DuplicateAssignmentError",
    "RoleAssignmentNotFoundError",
    "DeveloperRoleProtectedError",
    # Session Repository Exceptions
    "SessionNotFoundError",
    "SessionAlreadyEndedError",
    "MultipleActiveSessionsError",
    # Feature Flag Repository Exceptions
    "DuplicateFeatureFlagNameError",
    "FeatureFlagNotFoundError",
    # Audit Repository Exceptions
    "AuditEntryNotFoundError",
    "InvalidAuditEntryError",
    "AuditArchiveError",
]
