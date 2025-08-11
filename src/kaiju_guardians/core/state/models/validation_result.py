#!/usr/bin/env python3
"""
Validation Result Models
Data structures for validation results and error reporting.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class ValidationSeverity(Enum):
    """Severity levels for validation issues."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ValidationIssue:
    """Individual validation issue."""

    severity: ValidationSeverity
    message: str
    field_path: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        """String representation of the validation issue."""
        severity_str = self.severity.value.upper()
        if self.field_path:
            return f"[{severity_str}] {self.field_path}: {self.message}"
        return f"[{severity_str}] {self.message}"


@dataclass
class ValidationResult:
    """Result of validation operations."""

    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    validation_time_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def errors(self) -> List[str]:
        """Get error messages."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]
        ]

    @property
    def warnings(self) -> List[str]:
        """Get warning messages."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity == ValidationSeverity.WARNING
        ]

    @property
    def critical_errors(self) -> List[str]:
        """Get critical error messages."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity == ValidationSeverity.CRITICAL
        ]

    @property
    def info_messages(self) -> List[str]:
        """Get info messages."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity == ValidationSeverity.INFO
        ]

    @property
    def has_errors(self) -> bool:
        """Check if there are any errors or critical errors."""
        return any(
            issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]
            for issue in self.issues
        )

    @property
    def has_warnings(self) -> bool:
        """Check if there are any warnings."""
        return any(
            issue.severity == ValidationSeverity.WARNING for issue in self.issues
        )

    @property
    def has_critical_errors(self) -> bool:
        """Check if there are any critical errors."""
        return any(
            issue.severity == ValidationSeverity.CRITICAL for issue in self.issues
        )

    def add_error(
        self,
        message: str,
        field_path: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        """Add an error to the validation result."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                message=message,
                field_path=field_path,
                error_code=error_code,
            )
        )
        self.is_valid = False

    def add_warning(self, message: str, field_path: Optional[str] = None) -> None:
        """Add a warning to the validation result."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                message=message,
                field_path=field_path,
            )
        )

    def add_critical(
        self,
        message: str,
        field_path: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        """Add a critical error to the validation result."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                message=message,
                field_path=field_path,
                error_code=error_code,
            )
        )
        self.is_valid = False

    def add_info(self, message: str, field_path: Optional[str] = None) -> None:
        """Add an info message to the validation result."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.INFO, message=message, field_path=field_path
            )
        )

    def add_issue(self, issue: ValidationIssue) -> None:
        """Add a validation issue to the result."""
        self.issues.append(issue)
        if issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]:
            self.is_valid = False

    def merge(self, other: "ValidationResult") -> None:
        """Merge another validation result into this one."""
        self.issues.extend(other.issues)
        if not other.is_valid:
            self.is_valid = False

        # Merge metadata
        for key, value in other.metadata.items():
            if key not in self.metadata:
                self.metadata[key] = value

    def get_issues_by_severity(
        self, severity: ValidationSeverity
    ) -> List[ValidationIssue]:
        """Get all issues of a specific severity."""
        return [issue for issue in self.issues if issue.severity == severity]

    def get_issues_by_field(self, field_path: str) -> List[ValidationIssue]:
        """Get all issues for a specific field path."""
        return [issue for issue in self.issues if issue.field_path == field_path]

    def clear_issues(self, severity: Optional[ValidationSeverity] = None) -> None:
        """Clear issues, optionally filtered by severity."""
        if severity is None:
            self.issues.clear()
            self.is_valid = True
        else:
            self.issues = [issue for issue in self.issues if issue.severity != severity]
            # Recalculate validity
            self.is_valid = not self.has_errors

    def to_dict(self) -> Dict[str, Any]:
        """Convert validation result to dictionary."""
        return {
            "is_valid": self.is_valid,
            "validation_time_ms": self.validation_time_ms,
            "issues": [
                {
                    "severity": issue.severity.value,
                    "message": issue.message,
                    "field_path": issue.field_path,
                    "error_code": issue.error_code,
                    "metadata": issue.metadata,
                }
                for issue in self.issues
            ],
            "metadata": self.metadata,
            "summary": {
                "total_issues": len(self.issues),
                "errors": len(self.errors),
                "warnings": len(self.warnings),
                "critical_errors": len(self.critical_errors),
                "info_messages": len(self.info_messages),
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ValidationResult":
        """Create validation result from dictionary."""
        result = cls(
            is_valid=data.get("is_valid", True),
            validation_time_ms=data.get("validation_time_ms", 0.0),
            metadata=data.get("metadata", {}),
        )

        for issue_data in data.get("issues", []):
            issue = ValidationIssue(
                severity=ValidationSeverity(issue_data["severity"]),
                message=issue_data["message"],
                field_path=issue_data.get("field_path"),
                error_code=issue_data.get("error_code"),
                metadata=issue_data.get("metadata", {}),
            )
            result.add_issue(issue)

        return result

    def __str__(self) -> str:
        """String representation of the validation result."""
        if self.is_valid:
            return f"ValidationResult(VALID, {len(self.issues)} issues)"
        else:
            error_count = len(self.errors)
            critical_count = len(self.critical_errors)
            return f"ValidationResult(INVALID, {error_count} errors, {critical_count} critical)"

    def __bool__(self) -> bool:
        """Boolean representation - True if valid."""
        return self.is_valid


def create_success_result(validation_time_ms: float = 0.0) -> ValidationResult:
    """Create a successful validation result."""
    return ValidationResult(is_valid=True, validation_time_ms=validation_time_ms)


def create_error_result(
    message: str,
    field_path: Optional[str] = None,
    error_code: Optional[str] = None,
    validation_time_ms: float = 0.0,
) -> ValidationResult:
    """Create a validation result with an error."""
    result = ValidationResult(is_valid=False, validation_time_ms=validation_time_ms)
    result.add_error(message, field_path, error_code)
    return result


def create_critical_result(
    message: str,
    field_path: Optional[str] = None,
    error_code: Optional[str] = None,
    validation_time_ms: float = 0.0,
) -> ValidationResult:
    """Create a validation result with a critical error."""
    result = ValidationResult(is_valid=False, validation_time_ms=validation_time_ms)
    result.add_critical(message, field_path, error_code)
    return result
