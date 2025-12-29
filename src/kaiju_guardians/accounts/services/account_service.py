"""Account Service for accounts system.

This module provides the AccountService class for managing user accounts
in the Kaiju Guardians system.

The AccountService handles account creation, retrieval, updates, and deletion,
as well as PIN management and audit logging for all operations.

Features:
    - Account creation with username validation
    - Account retrieval, update, and deletion
    - PIN setting and verification with secure hashing
    - Audit logging for all operations
    - Guest account support
    - Developer account management
    - Bulk operations and statistics

Implementation Notes (2025-12-27):
    - Uses asyncio for async compatibility with repository layer
    - All operations are logged to audit repository
    - PIN hashing uses SHA-256 with random salt
    - Username validation enforces length and character constraints
"""

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from kaiju_guardians.accounts.exceptions import (
    DuplicateUsernameError,
    InvalidPinError,
    UserNotFoundError,
)
from kaiju_guardians.accounts.models import (
    AuditAction,
    AuditEntry,
    AuditEventType,
    User,
)
from kaiju_guardians.accounts.repositories.interfaces import (
    IAuditRepository,
    IUserRepository,
    IUserRoleRepository,
)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


@dataclass
class AccountCreationResult:
    """Result of account creation operation.

    Attributes:
        user: Created user account.
        is_new: Whether this is a newly created account.
        audit_entry_id: ID of the audit entry for this operation.
    """

    user: User
    is_new: bool
    audit_entry_id: Optional[str] = None


@dataclass
class AccountUpdateResult:
    """Result of account update operation.

    Attributes:
        user: Updated user account.
        changes: Dictionary of changed fields (field -> (old_value, new_value)).
        audit_entry_id: ID of the audit entry for this operation.
    """

    user: User
    changes: Dict[str, tuple]
    audit_entry_id: Optional[str] = None


class AccountService:
    """Service for managing user accounts.

    The AccountService provides methods for creating, retrieving, updating,
    and deleting user accounts. It also handles PIN management with secure
    hashing and maintains audit logs for all operations.

    Attributes:
        _user_repository: Repository for user data.
        _audit_repository: Repository for audit logging (optional).
        _user_role_repository: Repository for user-role assignments (optional).
        _min_username_length: Minimum username length (default: 3).
        _max_username_length: Maximum username length (default: 32).
        _min_pin_length: Minimum PIN length (default: 4).
        _max_pin_length: Maximum PIN length (default: 8).

    Example:
        ```python
        service = AccountService(
            user_repository=user_repo,
            audit_repository=audit_repo,
            user_role_repository=user_role_repo,
        )

        # Create an account
        result = await service.create_account(username="player1")

        # Set a PIN
        await service.set_pin(result.user.id, "1234")

        # Verify PIN
        is_valid = await service.verify_pin(result.user.id, "1234")

        # Update account
        updated = await service.update_account(
            result.user.id,
            level=5,
            profile_data={"avatar": "kaiju_01"}
        )
        ```
    """

    # Username constraints
    DEFAULT_MIN_USERNAME_LENGTH = 3
    DEFAULT_MAX_USERNAME_LENGTH = 32
    USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")

    # PIN constraints
    DEFAULT_MIN_PIN_LENGTH = 4
    DEFAULT_MAX_PIN_LENGTH = 8
    PIN_PATTERN = re.compile(r"^\d+$")

    # Salt length for PIN hashing
    SALT_LENGTH = 32

    def __init__(
        self,
        user_repository: IUserRepository,
        audit_repository: Optional[IAuditRepository] = None,
        user_role_repository: Optional[IUserRoleRepository] = None,
        min_username_length: int = DEFAULT_MIN_USERNAME_LENGTH,
        max_username_length: int = DEFAULT_MAX_USERNAME_LENGTH,
        min_pin_length: int = DEFAULT_MIN_PIN_LENGTH,
        max_pin_length: int = DEFAULT_MAX_PIN_LENGTH,
    ):
        """Initialize the account service.

        Args:
            user_repository: Repository for user data.
            audit_repository: Repository for audit logging (optional).
            user_role_repository: Repository for user-role assignments (optional).
            min_username_length: Minimum username length.
            max_username_length: Maximum username length.
            min_pin_length: Minimum PIN length.
            max_pin_length: Maximum PIN length.
        """
        self._user_repository = user_repository
        self._audit_repository = audit_repository
        self._user_role_repository = user_role_repository
        self._min_username_length = min_username_length
        self._max_username_length = max_username_length
        self._min_pin_length = min_pin_length
        self._max_pin_length = max_pin_length

    # =========================================================================
    # Account Creation
    # =========================================================================

    async def create_account(
        self,
        username: str,
        is_guest: bool = False,
        is_developer: bool = False,
        profile_data: Optional[Dict[str, Any]] = None,
        actor_id: Optional[str] = None,
    ) -> AccountCreationResult:
        """Create a new user account.

        Args:
            username: Username for the account.
            is_guest: Whether this is a guest account.
            is_developer: Whether this is a developer account.
            profile_data: Additional profile metadata.
            actor_id: ID of user performing the action (for audit).

        Returns:
            AccountCreationResult with the created user.

        Raises:
            ValueError: If username is invalid.
            DuplicateUsernameError: If username already exists.
        """
        # Validate username
        self._validate_username(username)

        # Check for duplicate username
        existing = await self._user_repository.get_by_username(username)
        if existing:
            raise DuplicateUsernameError(f"Username '{username}' is already taken")

        # Create user
        user = User(
            username=username,
            is_guest=is_guest,
            is_developer=is_developer,
            profile_data=profile_data or {},
            created_at=_utcnow(),
            updated_at=_utcnow(),
        )

        # Save to repository
        created_user = await self._user_repository.create(user)

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=actor_id,
            target_id=created_user.id,
            target_type="user",
            details={
                "username": username,
                "is_guest": is_guest,
                "is_developer": is_developer,
            },
            new_value=created_user.to_dict(),
        )

        return AccountCreationResult(
            user=created_user,
            is_new=True,
            audit_entry_id=audit_entry_id,
        )

    async def create_guest_account(
        self,
        username: Optional[str] = None,
        actor_id: Optional[str] = None,
    ) -> AccountCreationResult:
        """Create a guest account.

        Guest accounts have limited functionality and may be automatically
        deleted after a period of inactivity.

        Args:
            username: Optional username (auto-generated if not provided).
            actor_id: ID of user performing the action (for audit).

        Returns:
            AccountCreationResult with the created guest account.
        """
        if username is None:
            username = f"Guest_{uuid.uuid4().hex[:8]}"

        return await self.create_account(
            username=username,
            is_guest=True,
            actor_id=actor_id,
        )

    # =========================================================================
    # Account Retrieval
    # =========================================================================

    async def get_account(self, user_id: str) -> Optional[User]:
        """Get an account by ID.

        Args:
            user_id: User's unique identifier.

        Returns:
            User if found, None otherwise.
        """
        return await self._user_repository.get_by_id(user_id)

    async def get_account_by_username(self, username: str) -> Optional[User]:
        """Get an account by username.

        Args:
            username: Username to search for.

        Returns:
            User if found, None otherwise.
        """
        return await self._user_repository.get_by_username(username)

    async def require_account(self, user_id: str) -> User:
        """Get an account by ID, raising error if not found.

        Args:
            user_id: User's unique identifier.

        Returns:
            User if found.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        user = await self.get_account(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    async def account_exists(self, user_id: str) -> bool:
        """Check if an account exists.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if account exists, False otherwise.
        """
        return await self._user_repository.exists(user_id)

    async def username_exists(self, username: str) -> bool:
        """Check if a username is already taken.

        Args:
            username: Username to check.

        Returns:
            True if username exists, False otherwise.
        """
        existing = await self._user_repository.get_by_username(username)
        return existing is not None

    # =========================================================================
    # Account Update
    # =========================================================================

    async def update_account(
        self,
        user_id: str,
        username: Optional[str] = None,
        level: Optional[int] = None,
        profile_data: Optional[Dict[str, Any]] = None,
        is_active: Optional[bool] = None,
        is_developer: Optional[bool] = None,
        actor_id: Optional[str] = None,
    ) -> AccountUpdateResult:
        """Update an existing account.

        Args:
            user_id: User's unique identifier.
            username: New username (optional).
            level: New level (optional).
            profile_data: New profile data (optional, replaces existing).
            is_active: New active status (optional).
            is_developer: New developer status (optional).
            actor_id: ID of user performing the action (for audit).

        Returns:
            AccountUpdateResult with the updated user and changes.

        Raises:
            UserNotFoundError: If user does not exist.
            ValueError: If username is invalid.
            DuplicateUsernameError: If new username already exists.
        """
        # Get existing user
        user = await self.require_account(user_id)
        old_data = user.to_dict()
        changes: Dict[str, tuple] = {}

        # Update username if provided
        if username is not None and username != user.username:
            self._validate_username(username)
            existing = await self._user_repository.get_by_username(username)
            if existing:
                raise DuplicateUsernameError(f"Username '{username}' is already taken")
            changes["username"] = (user.username, username)
            user.username = username

        # Update level if provided
        if level is not None and level != user.level:
            if level < 1 or level > 999:
                raise ValueError("Level must be between 1 and 999")
            changes["level"] = (user.level, level)
            user.level = level

        # Update profile_data if provided
        if profile_data is not None:
            changes["profile_data"] = (user.profile_data, profile_data)
            user.profile_data = profile_data

        # Update is_active if provided
        if is_active is not None and is_active != user.is_active:
            changes["is_active"] = (user.is_active, is_active)
            user.is_active = is_active

        # Update is_developer if provided
        if is_developer is not None and is_developer != user.is_developer:
            changes["is_developer"] = (user.is_developer, is_developer)
            user.is_developer = is_developer

        # Update timestamp
        user.updated_at = _utcnow()

        # Save changes
        if changes:
            updated_user = await self._user_repository.update(user)
            if updated_user is None:
                raise UserNotFoundError(user_id)

            # Log audit event
            audit_entry_id = await self._log_audit_event(
                event_type=AuditEventType.USER_UPDATED,
                action=AuditAction.UPDATE,
                actor_id=actor_id,
                target_id=user_id,
                target_type="user",
                details={"changes": list(changes.keys())},
                old_value=old_data,
                new_value=updated_user.to_dict(),
            )

            return AccountUpdateResult(
                user=updated_user,
                changes=changes,
                audit_entry_id=audit_entry_id,
            )

        # No changes made
        return AccountUpdateResult(
            user=user,
            changes={},
            audit_entry_id=None,
        )

    async def update_last_login(
        self,
        user_id: str,
        increment_session_count: bool = True,
    ) -> User:
        """Update the last login timestamp for a user.

        Args:
            user_id: User's unique identifier.
            increment_session_count: Whether to increment session count.

        Returns:
            Updated user.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        user = await self.require_account(user_id)
        user.last_login = _utcnow()
        user.updated_at = _utcnow()
        if increment_session_count:
            user.session_count += 1

        updated_user = await self._user_repository.update(user)
        if updated_user is None:
            raise UserNotFoundError(user_id)

        return updated_user

    async def add_playtime(self, user_id: str, seconds: float) -> User:
        """Add playtime to a user's total.

        Args:
            user_id: User's unique identifier.
            seconds: Playtime in seconds to add.

        Returns:
            Updated user.

        Raises:
            UserNotFoundError: If user does not exist.
            ValueError: If seconds is negative.
        """
        if seconds < 0:
            raise ValueError("Playtime cannot be negative")

        user = await self.require_account(user_id)
        user.total_playtime_seconds += seconds
        user.updated_at = _utcnow()

        updated_user = await self._user_repository.update(user)
        if updated_user is None:
            raise UserNotFoundError(user_id)

        return updated_user

    async def update_profile_data(
        self,
        user_id: str,
        key: str,
        value: Any,
        actor_id: Optional[str] = None,
    ) -> User:
        """Update a single key in user's profile data.

        This merges the new key/value into existing profile data
        rather than replacing the entire profile_data dictionary.

        Args:
            user_id: User's unique identifier.
            key: Profile data key to update.
            value: New value for the key.
            actor_id: ID of user performing the action (for audit).

        Returns:
            Updated user.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        user = await self.require_account(user_id)
        old_value = user.profile_data.get(key)
        user.profile_data[key] = value
        user.updated_at = _utcnow()

        updated_user = await self._user_repository.update(user)
        if updated_user is None:
            raise UserNotFoundError(user_id)

        # Log audit event if value changed
        if old_value != value:
            await self._log_audit_event(
                event_type=AuditEventType.USER_UPDATED,
                action=AuditAction.UPDATE,
                actor_id=actor_id,
                target_id=user_id,
                target_type="user",
                details={
                    "field": "profile_data",
                    "key": key,
                },
                old_value={"profile_data": {key: old_value}},
                new_value={"profile_data": {key: value}},
            )

        return updated_user

    # =========================================================================
    # Account Deletion
    # =========================================================================

    async def delete_account(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> bool:
        """Delete an account.

        This permanently deletes the user account and all associated data.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            True if deleted, False if not found.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        # Get user for audit logging
        user = await self.get_account(user_id)
        if user is None:
            return False

        old_data = user.to_dict()

        # Delete user-role assignments if repository is available
        if self._user_role_repository is not None:
            try:
                await self._user_role_repository.remove_role(user_id, "player")
            except Exception:
                pass  # Role may not exist

        # Delete user
        deleted = await self._user_repository.delete(user_id)

        if deleted:
            # Log audit event
            await self._log_audit_event(
                event_type=AuditEventType.USER_DELETED,
                action=AuditAction.DELETE,
                actor_id=actor_id,
                target_id=user_id,
                target_type="user",
                details={"username": user.username},
                old_value=old_data,
            )

        return deleted

    async def deactivate_account(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> User:
        """Deactivate an account (soft delete).

        Deactivated accounts cannot log in but data is preserved.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            Updated user with is_active=False.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        result = await self.update_account(
            user_id=user_id,
            is_active=False,
            actor_id=actor_id,
        )
        return result.user

    async def reactivate_account(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> User:
        """Reactivate a deactivated account.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            Updated user with is_active=True.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        result = await self.update_account(
            user_id=user_id,
            is_active=True,
            actor_id=actor_id,
        )
        return result.user

    # =========================================================================
    # PIN Management
    # =========================================================================

    async def set_pin(
        self,
        user_id: str,
        pin: str,
        actor_id: Optional[str] = None,
    ) -> bool:
        """Set or update a user's PIN.

        Args:
            user_id: User's unique identifier.
            pin: PIN to set (digits only).
            actor_id: ID of user performing the action (for audit).

        Returns:
            True if PIN was set successfully.

        Raises:
            UserNotFoundError: If user does not exist.
            InvalidPinError: If PIN is invalid.
        """
        # Validate PIN
        self._validate_pin(pin)

        # Get user
        user = await self.require_account(user_id)

        # Generate salt and hash
        salt = os.urandom(self.SALT_LENGTH).hex()
        pin_hash = self._hash_pin(pin, salt)

        # Update user
        had_pin = user.pin_hash is not None
        user.pin_hash = pin_hash
        user.pin_salt = salt
        user.updated_at = _utcnow()

        updated_user = await self._user_repository.update(user)
        if updated_user is None:
            raise UserNotFoundError(user_id)

        # Log audit event
        await self._log_audit_event(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details={
                "field": "pin",
                "action": "changed" if had_pin else "set",
            },
        )

        return True

    async def verify_pin(self, user_id: str, pin: str) -> bool:
        """Verify a user's PIN.

        Args:
            user_id: User's unique identifier.
            pin: PIN to verify.

        Returns:
            True if PIN is correct, False otherwise.

        Raises:
            UserNotFoundError: If user does not exist.
            InvalidPinError: If user has no PIN set.
        """
        user = await self.require_account(user_id)

        if user.pin_hash is None or user.pin_salt is None:
            raise InvalidPinError("User has no PIN set")

        # Hash provided PIN and compare
        pin_hash = self._hash_pin(pin, user.pin_salt)
        return pin_hash == user.pin_hash

    async def remove_pin(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> bool:
        """Remove a user's PIN.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            True if PIN was removed, False if no PIN was set.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        user = await self.require_account(user_id)

        if user.pin_hash is None:
            return False

        user.pin_hash = None
        user.pin_salt = None
        user.updated_at = _utcnow()

        updated_user = await self._user_repository.update(user)
        if updated_user is None:
            raise UserNotFoundError(user_id)

        # Log audit event
        await self._log_audit_event(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details={"field": "pin", "action": "removed"},
        )

        return True

    async def has_pin(self, user_id: str) -> bool:
        """Check if a user has a PIN set.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user has a PIN, False otherwise.

        Raises:
            UserNotFoundError: If user does not exist.
        """
        user = await self.require_account(user_id)
        return user.pin_hash is not None

    # =========================================================================
    # Listing and Search
    # =========================================================================

    async def list_accounts(
        self,
        include_guests: bool = True,
        include_inactive: bool = True,
    ) -> List[User]:
        """List all accounts.

        Args:
            include_guests: Whether to include guest accounts.
            include_inactive: Whether to include inactive accounts.

        Returns:
            List of users matching the criteria.
        """
        all_users = await self._user_repository.list_all()

        filtered = all_users
        if not include_guests:
            filtered = [u for u in filtered if not u.is_guest]
        if not include_inactive:
            filtered = [u for u in filtered if u.is_active]

        return filtered

    async def search_accounts(self, query: str) -> List[User]:
        """Search accounts by username.

        Args:
            query: Search query.

        Returns:
            List of users matching the query.
        """
        return await self._user_repository.search(query)

    async def get_account_count(
        self,
        include_guests: bool = True,
        include_inactive: bool = True,
    ) -> int:
        """Get total number of accounts.

        Args:
            include_guests: Whether to include guest accounts.
            include_inactive: Whether to include inactive accounts.

        Returns:
            Total account count.
        """
        if include_guests and include_inactive:
            return await self._user_repository.count()

        accounts = await self.list_accounts(
            include_guests=include_guests,
            include_inactive=include_inactive,
        )
        return len(accounts)

    async def get_active_accounts(self) -> List[User]:
        """Get all active (non-guest) accounts.

        Returns:
            List of active, non-guest users.
        """
        return await self.list_accounts(
            include_guests=False,
            include_inactive=False,
        )

    async def get_guest_accounts(self) -> List[User]:
        """Get all guest accounts.

        Returns:
            List of guest users.
        """
        all_users = await self._user_repository.list_all()
        return [u for u in all_users if u.is_guest]

    async def get_developer_accounts(self) -> List[User]:
        """Get all developer accounts.

        Returns:
            List of developer users.
        """
        all_users = await self._user_repository.list_all()
        return [u for u in all_users if u.is_developer]

    # =========================================================================
    # Statistics
    # =========================================================================

    async def get_statistics(self) -> Dict[str, Any]:
        """Get account statistics.

        Returns:
            Dictionary containing:
            - total_accounts: Total number of accounts
            - active_accounts: Number of active accounts
            - guest_accounts: Number of guest accounts
            - developer_accounts: Number of developer accounts
            - accounts_with_pin: Number of accounts with PIN set
            - total_playtime_hours: Total playtime across all accounts
            - average_level: Average account level
        """
        all_users = await self._user_repository.list_all()

        total = len(all_users)
        active = sum(1 for u in all_users if u.is_active and not u.is_guest)
        guests = sum(1 for u in all_users if u.is_guest)
        developers = sum(1 for u in all_users if u.is_developer)
        with_pin = sum(1 for u in all_users if u.pin_hash is not None)
        total_playtime = sum(u.total_playtime_seconds for u in all_users)
        avg_level = sum(u.level for u in all_users) / total if total > 0 else 0

        return {
            "total_accounts": total,
            "active_accounts": active,
            "guest_accounts": guests,
            "developer_accounts": developers,
            "accounts_with_pin": with_pin,
            "total_playtime_hours": total_playtime / 3600,
            "average_level": round(avg_level, 2),
        }

    # =========================================================================
    # Validation Helpers
    # =========================================================================

    def _validate_username(self, username: str) -> None:
        """Validate a username.

        Args:
            username: Username to validate.

        Raises:
            ValueError: If username is invalid.
        """
        if not username:
            raise ValueError("Username cannot be empty")

        if len(username) < self._min_username_length:
            raise ValueError(
                f"Username must be at least {self._min_username_length} characters"
            )

        if len(username) > self._max_username_length:
            raise ValueError(
                f"Username must be at most {self._max_username_length} characters"
            )

        if not self.USERNAME_PATTERN.match(username):
            raise ValueError(
                "Username can only contain letters, numbers, underscores, and hyphens"
            )

    def _validate_pin(self, pin: str) -> None:
        """Validate a PIN.

        Args:
            pin: PIN to validate.

        Raises:
            InvalidPinError: If PIN is invalid.
        """
        if not pin:
            raise InvalidPinError("PIN cannot be empty")

        if not self.PIN_PATTERN.match(pin):
            raise InvalidPinError("PIN must contain only digits")

        if len(pin) < self._min_pin_length:
            raise InvalidPinError(f"PIN must be at least {self._min_pin_length} digits")

        if len(pin) > self._max_pin_length:
            raise InvalidPinError(f"PIN must be at most {self._max_pin_length} digits")

    def _hash_pin(self, pin: str, salt: str) -> str:
        """Hash a PIN with salt using SHA-256.

        Args:
            pin: PIN to hash.
            salt: Salt to use.

        Returns:
            Hex-encoded hash.
        """
        combined = f"{salt}{pin}".encode("utf-8")
        return hashlib.sha256(combined).hexdigest()

    # =========================================================================
    # Audit Logging
    # =========================================================================

    async def _log_audit_event(
        self,
        event_type: str,
        action: str,
        actor_id: Optional[str],
        target_id: Optional[str],
        target_type: str,
        details: Optional[Dict[str, Any]] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Log an audit event.

        Args:
            event_type: Type of event.
            action: Action performed.
            actor_id: ID of user who performed the action.
            target_id: ID of affected entity.
            target_type: Type of affected entity.
            details: Additional event details.
            old_value: Previous state (for updates).
            new_value: New state (for updates).

        Returns:
            Audit entry ID if logged, None if audit repository not available.
        """
        if self._audit_repository is None:
            return None

        entry = AuditEntry.create(
            event_type=event_type,
            action=action,
            actor_id=actor_id,
            target_id=target_id,
            target_type=target_type,
            details=details,
            old_value=old_value,
            new_value=new_value,
        )

        logged_entry = await self._audit_repository.log_event(entry)
        return logged_entry.id

    # =========================================================================
    # Bulk Operations
    # =========================================================================

    async def delete_guest_accounts(
        self,
        actor_id: Optional[str] = None,
    ) -> int:
        """Delete all guest accounts.

        Args:
            actor_id: ID of user performing the action (for audit).

        Returns:
            Number of guest accounts deleted.
        """
        guests = await self.get_guest_accounts()
        deleted_count = 0

        for guest in guests:
            if await self.delete_account(guest.id, actor_id=actor_id):
                deleted_count += 1

        return deleted_count

    async def delete_inactive_accounts(
        self,
        actor_id: Optional[str] = None,
    ) -> int:
        """Delete all inactive accounts.

        Args:
            actor_id: ID of user performing the action (for audit).

        Returns:
            Number of inactive accounts deleted.
        """
        all_users = await self._user_repository.list_all()
        inactive = [u for u in all_users if not u.is_active]
        deleted_count = 0

        for user in inactive:
            if await self.delete_account(user.id, actor_id=actor_id):
                deleted_count += 1

        return deleted_count
