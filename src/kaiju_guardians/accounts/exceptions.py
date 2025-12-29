"""Account system exceptions."""


class AccountError(Exception):
    """Base exception for account system."""

    pass


class UserNotFoundError(AccountError):
    """Raised when user does not exist."""

    def __init__(self, identifier: str):
        self.identifier = identifier
        super().__init__(f"User not found: {identifier}")


class DuplicateUsernameError(AccountError):
    """Raised when username already exists."""

    pass


class PermissionDeniedError(AccountError):
    """Raised when user lacks required permission."""

    pass


class InvalidPinError(AccountError):
    """Raised when PIN validation fails."""

    pass


class RoleProtectedError(AccountError):
    """Raised when attempting to modify a protected role."""

    pass


class SchemaValidationError(AccountError):
    """Raised when JSON schema validation fails."""

    pass


class AchievementNotFoundError(AccountError):
    """Raised when achievement does not exist."""

    def __init__(self, identifier: str):
        self.identifier = identifier
        super().__init__(f"Achievement not found: {identifier}")


class UserAchievementNotFoundError(AccountError):
    """Raised when user achievement does not exist."""

    def __init__(self, user_id: str, achievement_id: str):
        self.user_id = user_id
        self.achievement_id = achievement_id
        super().__init__(
            f"User achievement not found: user_id={user_id}, achievement_id={achievement_id}"
        )


class AchievementAlreadyUnlockedError(AccountError):
    """Raised when attempting to unlock an already unlocked achievement."""

    def __init__(self, user_id: str, achievement_id: str):
        self.user_id = user_id
        self.achievement_id = achievement_id
        super().__init__(
            f"Achievement already unlocked: user_id={user_id}, achievement_id={achievement_id}"
        )


class AchievementNotUnlockedError(AccountError):
    """Raised when attempting to revoke an achievement that is not unlocked."""

    def __init__(self, user_id: str, achievement_id: str):
        self.user_id = user_id
        self.achievement_id = achievement_id
        super().__init__(
            f"Achievement not unlocked: user_id={user_id}, achievement_id={achievement_id}"
        )


class AuditLogError(AccountError):
    """Raised when audit log operation fails."""

    def __init__(self, message: str):
        super().__init__(f"Audit log error: {message}")


class AuditQueryError(AccountError):
    """Raised when audit query fails."""

    def __init__(self, message: str):
        super().__init__(f"Audit query error: {message}")


class AuditValidationError(AccountError):
    """Raised when audit log validation fails."""

    def __init__(self, message: str):
        super().__init__(f"Audit validation error: {message}")
