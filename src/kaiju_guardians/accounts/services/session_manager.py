"""Session Manager for accounts system.

This module provides the SessionManager class for managing user login sessions
in the Kaiju Guardians system.

The SessionManager handles user login/logout, session tracking, PIN verification,
guest mode support, and session timeout handling with audit logging.

Features:
    - User login with optional PIN verification
    - Guest mode login
    - Session tracking with timeout handling
    - Current user and session state management
    - Automatic session ending on logout
    - Playtime tracking integration
    - Audit logging for all session events

Implementation Notes (2025-12-27):
    - Uses asyncio for async compatibility with repository layer
    - Integrates with AccountService for PIN verification
    - Session timeout can be configured (0 = no timeout)
    - All operations are logged to audit repository when available
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from kaiju_guardians.accounts.exceptions import (
    InvalidPinError,
    PermissionDeniedError,
    UserNotFoundError,
)
from kaiju_guardians.accounts.models import (
    AuditAction,
    AuditEntry,
    AuditEventType,
    Session,
    User,
)
from kaiju_guardians.accounts.repositories.interfaces import (
    IAuditRepository,
    ISessionRepository,
    IUserRepository,
)
from kaiju_guardians.accounts.services.account_service import AccountService


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class SessionError(Exception):
    """Base exception for session-related errors."""

    pass


class NotLoggedInError(SessionError):
    """Raised when an operation requires an active session but none exists."""

    def __init__(self, message: str = "No user is currently logged in"):
        super().__init__(message)


class AlreadyLoggedInError(SessionError):
    """Raised when attempting to login while another session is active."""

    def __init__(self, user_id: str, message: Optional[str] = None):
        self.user_id = user_id
        super().__init__(message or f"User '{user_id}' is already logged in")


class SessionExpiredError(SessionError):
    """Raised when the current session has expired due to timeout."""

    def __init__(self, session_id: str, message: Optional[str] = None):
        self.session_id = session_id
        super().__init__(message or f"Session '{session_id}' has expired")


class AccountInactiveError(SessionError):
    """Raised when attempting to login to an inactive account."""

    def __init__(self, user_id: str, message: Optional[str] = None):
        self.user_id = user_id
        super().__init__(message or f"Account '{user_id}' is inactive")


@dataclass
class LoginResult:
    """Result of a login operation.

    Attributes:
        user: The logged in user.
        session: The created session.
        is_guest: Whether this is a guest login.
        was_existing_session: Whether an existing session was found and reused.
        audit_entry_id: ID of the audit entry for this operation.
    """

    user: User
    session: Session
    is_guest: bool = False
    was_existing_session: bool = False
    audit_entry_id: Optional[str] = None


@dataclass
class LogoutResult:
    """Result of a logout operation.

    Attributes:
        user_id: ID of the logged out user.
        session_id: ID of the ended session.
        session_duration_seconds: Duration of the session in seconds.
        playtime_added: Whether playtime was added to user's total.
        audit_entry_id: ID of the audit entry for this operation.
    """

    user_id: str
    session_id: str
    session_duration_seconds: float
    playtime_added: bool = False
    audit_entry_id: Optional[str] = None


class SessionManager:
    """Manager for user login sessions.

    The SessionManager provides methods for user login/logout, session tracking,
    PIN verification, and guest mode support. It maintains the current active
    session and user state.

    Attributes:
        _user_repository: Repository for user data.
        _session_repository: Repository for session data.
        _audit_repository: Repository for audit logging (optional).
        _account_service: Service for account operations (optional).
        _session_timeout: Session timeout in seconds (0 = no timeout).
        _current_session: Currently active session.
        _current_user: Currently logged in user.

    Example:
        ```python
        manager = SessionManager(
            user_repository=user_repo,
            session_repository=session_repo,
            audit_repository=audit_repo,
            account_service=account_service,
            session_timeout=3600,  # 1 hour
        )

        # Login with PIN
        result = await manager.login(user_id="user-123", pin="1234")

        # Get current user
        user = manager.get_current_user()

        # Check session validity
        if await manager.is_session_valid():
            # Do something...
            pass

        # Logout
        logout_result = await manager.logout()
        ```
    """

    # Default timeout: 0 = no timeout
    DEFAULT_SESSION_TIMEOUT = 0

    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,
        audit_repository: Optional[IAuditRepository] = None,
        account_service: Optional[AccountService] = None,
        session_timeout: float = DEFAULT_SESSION_TIMEOUT,
    ):
        """Initialize the session manager.

        Args:
            user_repository: Repository for user data.
            session_repository: Repository for session data.
            audit_repository: Repository for audit logging (optional).
            account_service: Service for account operations (optional).
                Required for PIN verification and playtime tracking.
            session_timeout: Session timeout in seconds.
                Set to 0 to disable timeout (default).
        """
        self._user_repository = user_repository
        self._session_repository = session_repository
        self._audit_repository = audit_repository
        self._account_service = account_service
        self._session_timeout = session_timeout
        self._current_session: Optional[Session] = None
        self._current_user: Optional[User] = None

    # =========================================================================
    # Login Methods
    # =========================================================================

    async def login(
        self,
        user_id: Optional[str] = None,
        username: Optional[str] = None,
        pin: Optional[str] = None,
        force: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> LoginResult:
        """Login a user and create a session.

        Authenticates a user (optionally with PIN) and creates a new session.
        If the user has an existing active session and force=True, the existing
        session will be ended before creating a new one.

        Args:
            user_id: User's unique identifier (provide this OR username).
            username: Username to login (provide this OR user_id).
            pin: PIN for verification (required if user has PIN set).
            force: If True, end any existing session before logging in.
            metadata: Additional session metadata.

        Returns:
            LoginResult with the user and session.

        Raises:
            ValueError: If neither user_id nor username is provided.
            UserNotFoundError: If user does not exist.
            AccountInactiveError: If account is inactive.
            AlreadyLoggedInError: If another user is logged in and force=False.
            InvalidPinError: If PIN is required but not provided or incorrect.
        """
        # Validate input
        if user_id is None and username is None:
            raise ValueError("Either user_id or username must be provided")

        # Check for existing session
        if self._current_session is not None and self._current_user is not None:
            if force:
                await self.logout()
            else:
                raise AlreadyLoggedInError(self._current_user.id)

        # Get user
        user: Optional[User] = None
        if user_id:
            user = await self._user_repository.get_by_id(user_id)
        elif username:
            user = await self._user_repository.get_by_username(username)

        if user is None:
            identifier = user_id or username or "unknown"
            raise UserNotFoundError(identifier)

        # Check if account is active
        if not user.is_active:
            raise AccountInactiveError(user.id)

        # Verify PIN if user has one set
        if user.pin_hash is not None:
            if pin is None:
                raise InvalidPinError("PIN is required for this account")
            if self._account_service:
                is_valid = await self._account_service.verify_pin(user.id, pin)
                if not is_valid:
                    raise InvalidPinError("Invalid PIN")
            else:
                # Without account_service, can't verify PIN
                raise InvalidPinError(
                    "Cannot verify PIN: AccountService not configured"
                )

        # Check for and handle existing active session for this user
        was_existing = False
        existing_session = await self._session_repository.get_active_session(user.id)
        if existing_session:
            # End the existing session
            await self._session_repository.end_session(existing_session.id)
            was_existing = True

        # Create new session
        session_metadata = metadata or {}
        session_metadata["login_method"] = "pin" if pin else "direct"

        session = await self._session_repository.create_session(
            user_id=user.id,
            metadata=session_metadata,
        )

        # Update user's last login
        if self._account_service:
            await self._account_service.update_last_login(
                user.id,
                increment_session_count=True,
            )

        # Set current state
        self._current_session = session
        self._current_user = user

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.SESSION_STARTED,
            action=AuditAction.LOGIN,
            actor_id=user.id,
            target_id=session.id,
            target_type="session",
            details={
                "username": user.username,
                "is_guest": user.is_guest,
                "login_method": session_metadata.get("login_method", "direct"),
                "had_existing_session": was_existing,
            },
        )

        return LoginResult(
            user=user,
            session=session,
            is_guest=user.is_guest,
            was_existing_session=was_existing,
            audit_entry_id=audit_entry_id,
        )

    async def login_as_guest(
        self,
        force: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> LoginResult:
        """Login as a guest user.

        Creates a new guest account and logs in with it. If AccountService
        is configured, uses it to create the guest account. Otherwise,
        creates a basic guest user directly.

        Args:
            force: If True, end any existing session before logging in.
            metadata: Additional session metadata.

        Returns:
            LoginResult with the guest user and session.

        Raises:
            AlreadyLoggedInError: If another user is logged in and force=False.
        """
        # Check for existing session
        if self._current_session is not None and self._current_user is not None:
            if force:
                await self.logout()
            else:
                raise AlreadyLoggedInError(self._current_user.id)

        # Create guest user
        if self._account_service:
            result = await self._account_service.create_guest_account()
            guest_user = result.user
        else:
            # Create guest directly
            guest_user = User(
                id=str(uuid.uuid4()),
                username=f"Guest_{uuid.uuid4().hex[:8]}",
                is_guest=True,
                is_active=True,
                created_at=_utcnow(),
                updated_at=_utcnow(),
            )
            guest_user = await self._user_repository.create(guest_user)

        # Create session
        session_metadata = metadata or {}
        session_metadata["login_method"] = "guest"

        session = await self._session_repository.create_session(
            user_id=guest_user.id,
            metadata=session_metadata,
        )

        # Set current state
        self._current_session = session
        self._current_user = guest_user

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.SESSION_STARTED,
            action=AuditAction.LOGIN,
            actor_id=guest_user.id,
            target_id=session.id,
            target_type="session",
            details={
                "username": guest_user.username,
                "is_guest": True,
                "login_method": "guest",
            },
        )

        return LoginResult(
            user=guest_user,
            session=session,
            is_guest=True,
            was_existing_session=False,
            audit_entry_id=audit_entry_id,
        )

    async def login_by_username(
        self,
        username: str,
        pin: Optional[str] = None,
        force: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> LoginResult:
        """Login a user by username.

        Convenience method that wraps login() with username parameter.

        Args:
            username: Username to login.
            pin: PIN for verification (required if user has PIN set).
            force: If True, end any existing session before logging in.
            metadata: Additional session metadata.

        Returns:
            LoginResult with the user and session.
        """
        return await self.login(
            username=username,
            pin=pin,
            force=force,
            metadata=metadata,
        )

    # =========================================================================
    # Logout Methods
    # =========================================================================

    async def logout(
        self,
        add_playtime: bool = True,
    ) -> LogoutResult:
        """Logout the current user and end the session.

        Ends the current session, optionally adds playtime to user's total,
        and clears the current state.

        Args:
            add_playtime: Whether to add session duration to user's total playtime.

        Returns:
            LogoutResult with session duration information.

        Raises:
            NotLoggedInError: If no user is currently logged in.
        """
        if self._current_session is None or self._current_user is None:
            raise NotLoggedInError()

        # Store references before clearing
        session = self._current_session
        user = self._current_user

        # End the session
        ended_session = await self._session_repository.end_session(session.id)
        if ended_session:
            session = ended_session

        # Calculate duration
        duration = session.calculate_duration()

        # Add playtime to user if requested
        playtime_added = False
        if add_playtime and self._account_service:
            await self._account_service.add_playtime(user.id, duration)
            playtime_added = True

        # Clear current state
        self._current_session = None
        self._current_user = None

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.SESSION_ENDED,
            action=AuditAction.LOGOUT,
            actor_id=user.id,
            target_id=session.id,
            target_type="session",
            details={
                "username": user.username,
                "duration_seconds": duration,
                "playtime_added": playtime_added,
            },
        )

        return LogoutResult(
            user_id=user.id,
            session_id=session.id,
            session_duration_seconds=duration,
            playtime_added=playtime_added,
            audit_entry_id=audit_entry_id,
        )

    async def force_logout(
        self,
        user_id: str,
        reason: Optional[str] = None,
    ) -> Optional[LogoutResult]:
        """Force logout a specific user.

        Ends any active session for the specified user. This can be used
        by administrators to end another user's session.

        Args:
            user_id: User ID to force logout.
            reason: Reason for forced logout (for audit logging).

        Returns:
            LogoutResult if user had an active session, None otherwise.
        """
        # Get active session for user
        active_session = await self._session_repository.get_active_session(user_id)
        if active_session is None:
            return None

        # End the session
        ended_session = await self._session_repository.end_session(active_session.id)
        if ended_session:
            active_session = ended_session

        # Calculate duration
        duration = active_session.calculate_duration()

        # Add playtime if account_service available
        playtime_added = False
        if self._account_service:
            try:
                await self._account_service.add_playtime(user_id, duration)
                playtime_added = True
            except UserNotFoundError:
                pass  # User may have been deleted

        # Clear current state if this was the current user
        if self._current_user and self._current_user.id == user_id:
            self._current_session = None
            self._current_user = None

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.SESSION_ENDED,
            action=AuditAction.LOGOUT,
            actor_id=None,  # System-initiated
            target_id=active_session.id,
            target_type="session",
            details={
                "user_id": user_id,
                "forced": True,
                "reason": reason,
                "duration_seconds": duration,
            },
        )

        return LogoutResult(
            user_id=user_id,
            session_id=active_session.id,
            session_duration_seconds=duration,
            playtime_added=playtime_added,
            audit_entry_id=audit_entry_id,
        )

    # =========================================================================
    # Current Session/User Access
    # =========================================================================

    def get_current_user(self) -> Optional[User]:
        """Get the currently logged in user.

        Returns:
            Current user if logged in, None otherwise.
        """
        return self._current_user

    def get_current_session(self) -> Optional[Session]:
        """Get the current active session.

        Returns:
            Current session if logged in, None otherwise.
        """
        return self._current_session

    def require_current_user(self) -> User:
        """Get the currently logged in user, raising error if not logged in.

        Returns:
            Current user.

        Raises:
            NotLoggedInError: If no user is currently logged in.
        """
        if self._current_user is None:
            raise NotLoggedInError()
        return self._current_user

    def require_current_session(self) -> Session:
        """Get the current active session, raising error if not logged in.

        Returns:
            Current session.

        Raises:
            NotLoggedInError: If no session is currently active.
        """
        if self._current_session is None:
            raise NotLoggedInError()
        return self._current_session

    def is_logged_in(self) -> bool:
        """Check if a user is currently logged in.

        Returns:
            True if logged in, False otherwise.
        """
        return self._current_session is not None and self._current_user is not None

    def is_guest(self) -> bool:
        """Check if current user is a guest.

        Returns:
            True if logged in as guest, False otherwise.
        """
        if self._current_user is None:
            return False
        return self._current_user.is_guest

    def is_developer(self) -> bool:
        """Check if current user is a developer.

        Returns:
            True if logged in as developer, False otherwise.
        """
        if self._current_user is None:
            return False
        return self._current_user.is_developer

    # =========================================================================
    # Session Timeout Handling
    # =========================================================================

    async def is_session_valid(self) -> bool:
        """Check if the current session is still valid.

        A session is valid if:
        - A user is logged in
        - The session hasn't exceeded the timeout (if timeout is configured)
        - The session is still marked as active

        Returns:
            True if session is valid, False otherwise.
        """
        if not self.is_logged_in():
            return False

        session = self._current_session
        if session is None:
            return False

        # Check if session is active
        if not session.is_active:
            return False

        # Check timeout if configured
        if self._session_timeout > 0:
            elapsed = session.calculate_duration()
            if elapsed >= self._session_timeout:
                return False

        return True

    async def check_session_timeout(self) -> bool:
        """Check and handle session timeout.

        If the current session has timed out, automatically logs out
        the user and raises SessionExpiredError.

        Returns:
            True if session is still valid, False if expired (after logout).

        Raises:
            NotLoggedInError: If no session is active.
            SessionExpiredError: If session has timed out (after logout).
        """
        if not self.is_logged_in():
            raise NotLoggedInError()

        if await self.is_session_valid():
            return True

        # Session has expired - logout and raise
        session_id = self._current_session.id if self._current_session else "unknown"
        await self.logout(add_playtime=True)
        raise SessionExpiredError(session_id, "Session has timed out")

    async def refresh_session(self) -> Optional[Session]:
        """Refresh the current session.

        This can be used to extend the session timeout by updating
        the session's last activity time. Currently stores the refresh
        time in session metadata.

        Returns:
            Updated session if logged in, None otherwise.
        """
        if not self.is_logged_in() or self._current_session is None:
            return None

        # Update session metadata with last activity time
        self._current_session.metadata["last_activity"] = _utcnow().isoformat()

        return self._current_session

    def get_session_timeout(self) -> float:
        """Get the configured session timeout.

        Returns:
            Session timeout in seconds (0 = no timeout).
        """
        return self._session_timeout

    def set_session_timeout(self, timeout: float) -> None:
        """Set the session timeout.

        Args:
            timeout: Session timeout in seconds (0 = no timeout).

        Raises:
            ValueError: If timeout is negative.
        """
        if timeout < 0:
            raise ValueError("Session timeout cannot be negative")
        self._session_timeout = timeout

    def get_session_duration(self) -> Optional[float]:
        """Get the duration of the current session.

        Returns:
            Session duration in seconds if logged in, None otherwise.
        """
        if self._current_session is None:
            return None
        return self._current_session.calculate_duration()

    def get_time_remaining(self) -> Optional[float]:
        """Get the time remaining before session timeout.

        Returns:
            Time remaining in seconds if logged in and timeout is configured,
            None if no timeout or not logged in.
        """
        if self._current_session is None or self._session_timeout <= 0:
            return None

        elapsed = self._current_session.calculate_duration()
        remaining = self._session_timeout - elapsed
        return max(0, remaining)

    # =========================================================================
    # Session History
    # =========================================================================

    async def get_user_sessions(
        self,
        user_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Session]:
        """Get session history for a user.

        Args:
            user_id: User ID to get sessions for (defaults to current user).
            limit: Maximum number of sessions to return.

        Returns:
            List of sessions for the user.

        Raises:
            NotLoggedInError: If user_id is None and no user is logged in.
        """
        if user_id is None:
            if self._current_user is None:
                raise NotLoggedInError()
            user_id = self._current_user.id

        sessions = await self._session_repository.get_user_sessions(user_id)

        # Sort by started_at descending
        sessions.sort(key=lambda s: s.started_at, reverse=True)

        return sessions[:limit]

    async def get_active_sessions(self) -> List[Session]:
        """Get all currently active sessions.

        This is useful for administrators to see who is currently logged in.

        Returns:
            List of active sessions.
        """
        all_sessions = await self._session_repository.list_all()
        return [s for s in all_sessions if s.is_active]

    async def get_session_count(
        self,
        user_id: Optional[str] = None,
    ) -> int:
        """Get the total number of sessions for a user.

        Args:
            user_id: User ID (defaults to current user).

        Returns:
            Number of sessions.

        Raises:
            NotLoggedInError: If user_id is None and no user is logged in.
        """
        if user_id is None:
            if self._current_user is None:
                raise NotLoggedInError()
            user_id = self._current_user.id

        sessions = await self._session_repository.get_user_sessions(user_id)
        return len(sessions)

    # =========================================================================
    # Statistics
    # =========================================================================

    async def get_session_statistics(
        self,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get session statistics for a user.

        Args:
            user_id: User ID (defaults to current user).

        Returns:
            Dictionary containing:
            - total_sessions: Total number of sessions
            - total_playtime_seconds: Total playtime across all sessions
            - average_session_seconds: Average session duration
            - longest_session_seconds: Longest session duration
            - shortest_session_seconds: Shortest session duration
            - first_session: Timestamp of first session
            - last_session: Timestamp of most recent session

        Raises:
            NotLoggedInError: If user_id is None and no user is logged in.
        """
        if user_id is None:
            if self._current_user is None:
                raise NotLoggedInError()
            user_id = self._current_user.id

        sessions = await self._session_repository.get_user_sessions(user_id)

        if not sessions:
            return {
                "total_sessions": 0,
                "total_playtime_seconds": 0.0,
                "average_session_seconds": 0.0,
                "longest_session_seconds": 0.0,
                "shortest_session_seconds": 0.0,
                "first_session": None,
                "last_session": None,
            }

        # Calculate durations for completed sessions
        durations = []
        for session in sessions:
            if not session.is_active:
                durations.append(session.duration_seconds)
            else:
                durations.append(session.calculate_duration())

        total_playtime = sum(durations)
        avg_duration = total_playtime / len(durations) if durations else 0

        # Sort sessions by started_at
        sorted_sessions = sorted(sessions, key=lambda s: s.started_at)

        return {
            "total_sessions": len(sessions),
            "total_playtime_seconds": total_playtime,
            "average_session_seconds": avg_duration,
            "longest_session_seconds": max(durations) if durations else 0,
            "shortest_session_seconds": min(durations) if durations else 0,
            "first_session": (
                sorted_sessions[0].started_at.isoformat() if sorted_sessions else None
            ),
            "last_session": (
                sorted_sessions[-1].started_at.isoformat() if sorted_sessions else None
            ),
        }

    async def get_global_session_statistics(self) -> Dict[str, Any]:
        """Get global session statistics across all users.

        Returns:
            Dictionary containing:
            - total_sessions: Total number of sessions
            - active_sessions: Number of currently active sessions
            - unique_users: Number of unique users
            - total_playtime_seconds: Total playtime across all sessions
            - average_session_seconds: Average session duration
        """
        all_sessions = await self._session_repository.list_all()

        active_count = sum(1 for s in all_sessions if s.is_active)
        unique_users = len(set(s.user_id for s in all_sessions))

        # Calculate total playtime
        total_playtime = 0.0
        for session in all_sessions:
            if not session.is_active:
                total_playtime += session.duration_seconds
            else:
                total_playtime += session.calculate_duration()

        avg_duration = total_playtime / len(all_sessions) if all_sessions else 0

        return {
            "total_sessions": len(all_sessions),
            "active_sessions": active_count,
            "unique_users": unique_users,
            "total_playtime_seconds": total_playtime,
            "average_session_seconds": avg_duration,
        }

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
    # Context Management
    # =========================================================================

    async def __aenter__(self) -> "SessionManager":
        """Async context manager entry.

        Returns:
            Self for use in async with statements.
        """
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit.

        Automatically logs out when exiting the context if logged in.
        """
        if self.is_logged_in():
            try:
                await self.logout()
            except Exception:
                pass  # Suppress logout errors during cleanup

    def __repr__(self) -> str:
        """Return string representation.

        Returns:
            String representation showing current state.
        """
        user_info = (
            f"user={self._current_user.username}" if self._current_user else "no user"
        )
        session_info = (
            f"session={self._current_session.id[:8]}..."
            if self._current_session
            else "no session"
        )
        return f"SessionManager({user_info}, {session_info})"
