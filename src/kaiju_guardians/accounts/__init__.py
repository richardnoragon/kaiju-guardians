"""
Accounts module for Kaiju Guardians.

This module provides user account management functionality including:
- User registration and authentication
- Profile management
- Account settings and preferences
- Guardian consent management for minors
"""

__version__ = "0.1.0"

# Export exceptions
from .exceptions import (
    AccountError,
    DuplicateUsernameError,
    InvalidPinError,
    PermissionDeniedError,
    RoleProtectedError,
    SchemaValidationError,
    UserNotFoundError,
)

__all__ = [
    "AccountError",
    "UserNotFoundError",
    "DuplicateUsernameError",
    "PermissionDeniedError",
    "InvalidPinError",
    "RoleProtectedError",
    "SchemaValidationError",
]
