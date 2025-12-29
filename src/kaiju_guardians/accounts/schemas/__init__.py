"""
Schema definitions for the Accounts module.

This package contains:
- JSON schema validators for data validation
- Pydantic schemas for request/response validation
- Data serialization/deserialization
- API contract definitions
"""

from .validators import SchemaValidator

__all__ = [
    "SchemaValidator",
]
