#!/usr/bin/env python3
"""
Checksum Utilities
Utility functions for checksum calculation and validation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import hashlib
import hmac
import time
from typing import Union, Optional


class ChecksumUtils:
    """Utility class for checksum operations."""

    @staticmethod
    def calculate_md5(data: Union[bytes, str]) -> str:
        """
        Calculate MD5 checksum.

        Args:
            data: Data to calculate checksum for

        Returns:
            MD5 checksum as hex string
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        return hashlib.md5(data).hexdigest()

    @staticmethod
    def calculate_sha256(data: Union[bytes, str]) -> str:
        """
        Calculate SHA256 checksum.

        Args:
            data: Data to calculate checksum for

        Returns:
            SHA256 checksum as hex string
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def calculate_sha1(data: Union[bytes, str]) -> str:
        """
        Calculate SHA1 checksum.

        Args:
            data: Data to calculate checksum for

        Returns:
            SHA1 checksum as hex string
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        return hashlib.sha1(data).hexdigest()

    @staticmethod
    def calculate_hmac_sha256(data: Union[bytes, str], key: Union[bytes, str]) -> str:
        """
        Calculate HMAC-SHA256.

        Args:
            data: Data to calculate HMAC for
            key: Secret key

        Returns:
            HMAC-SHA256 as hex string
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        if isinstance(key, str):
            key = key.encode("utf-8")
        return hmac.new(key, data, hashlib.sha256).hexdigest()

    @staticmethod
    def verify_checksum(
        data: Union[bytes, str], expected_checksum: str, algorithm: str = "sha256"
    ) -> bool:
        """
        Verify data against expected checksum.

        Args:
            data: Data to verify
            expected_checksum: Expected checksum value
            algorithm: Checksum algorithm ('md5', 'sha1', 'sha256')

        Returns:
            True if checksum matches, False otherwise
        """
        if algorithm.lower() == "md5":
            actual_checksum = ChecksumUtils.calculate_md5(data)
        elif algorithm.lower() == "sha1":
            actual_checksum = ChecksumUtils.calculate_sha1(data)
        elif algorithm.lower() == "sha256":
            actual_checksum = ChecksumUtils.calculate_sha256(data)
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")

        return actual_checksum.lower() == expected_checksum.lower()

    @staticmethod
    def generate_state_checksum(state_data: dict, salt: Optional[str] = None) -> str:
        """
        Generate a checksum for state data.

        Args:
            state_data: State data dictionary
            salt: Optional salt for checksum

        Returns:
            State checksum as hex string
        """
        # Convert state data to a consistent string representation
        import json

        state_str = json.dumps(state_data, sort_keys=True, separators=(",", ":"))

        if salt:
            state_str = f"{salt}{state_str}"

        return ChecksumUtils.calculate_sha256(state_str)

    @staticmethod
    def create_timestamped_checksum(data: Union[bytes, str]) -> str:
        """
        Create a checksum that includes timestamp.

        Args:
            data: Data to calculate checksum for

        Returns:
            Timestamped checksum
        """
        timestamp = str(int(time.time()))
        if isinstance(data, str):
            data = data.encode("utf-8")

        combined_data = timestamp.encode("utf-8") + data
        checksum = ChecksumUtils.calculate_sha256(combined_data)

        return f"{timestamp}:{checksum}"

    @staticmethod
    def verify_timestamped_checksum(
        data: Union[bytes, str],
        timestamped_checksum: str,
        max_age_seconds: Optional[int] = None,
    ) -> bool:
        """
        Verify a timestamped checksum.

        Args:
            data: Data to verify
            timestamped_checksum: Timestamped checksum to verify against
            max_age_seconds: Maximum age in seconds (None for no limit)

        Returns:
            True if checksum is valid and not too old, False otherwise
        """
        try:
            timestamp_str, checksum = timestamped_checksum.split(":", 1)
            timestamp = int(timestamp_str)

            # Check age if specified
            if max_age_seconds is not None:
                current_time = int(time.time())
                if current_time - timestamp > max_age_seconds:
                    return False

            # Verify checksum
            if isinstance(data, str):
                data = data.encode("utf-8")

            combined_data = timestamp_str.encode("utf-8") + data
            expected_checksum = ChecksumUtils.calculate_sha256(combined_data)

            return checksum.lower() == expected_checksum.lower()

        except (ValueError, IndexError):
            return False
