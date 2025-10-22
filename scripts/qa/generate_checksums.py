#!/usr/bin/env python3
"""
Generate checksums manifest for QA artifacts.

Creates SHA256 checksums for all automation outputs to ensure integrity
for governance review.

Usage:
    python scripts/qa/generate_checksums.py \
        --artifacts-dir reports/qa/2025-10-09/final \
        --output reports/qa/2025-10-09/final/checksums.txt
"""

import argparse
import hashlib
import sys
from pathlib import Path
from typing import List


def compute_checksum(file_path: Path) -> str:
    """
    Compute SHA256 checksum for a file.

    Args:
        file_path: Path to file

    Returns:
        Hexadecimal SHA256 hash
    """
    sha256_hash = hashlib.sha256()

    with open(file_path, "rb") as f:
        # Read file in chunks for memory efficiency
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)

    return sha256_hash.hexdigest()


def generate_checksums(artifacts_dir: Path, patterns: List[str]) -> List[tuple]:
    """
    Generate checksums for all artifacts matching patterns.

    Args:
        artifacts_dir: Directory containing artifacts
        patterns: List of glob patterns to match

    Returns:
        List of (filename, checksum) tuples
    """
    checksums = []

    for pattern in patterns:
        for file_path in sorted(artifacts_dir.glob(pattern)):
            if file_path.is_file():
                checksum = compute_checksum(file_path)
                checksums.append((file_path.name, checksum))
                print(f"  ✓ {file_path.name}")

    return checksums


def save_checksums(checksums: List[tuple], output_path: Path) -> None:
    """
    Save checksums to manifest file.

    Args:
        checksums: List of (filename, checksum) tuples
        output_path: Path to output manifest
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        for filename, checksum in checksums:
            f.write(f"{checksum}  {filename}\n")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate checksums manifest for QA artifacts"
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        required=True,
        help="Directory containing QA artifacts",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output path for checksums manifest",
    )
    parser.add_argument(
        "--patterns",
        nargs="+",
        default=["*.json", "*.txt", "*.xml", "*.log"],
        help="Glob patterns for files to checksum",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point for checksum generation."""
    args = parse_args()

    if not args.artifacts_dir.exists():
        print(
            f"Error: Artifacts directory not found: {args.artifacts_dir}",
            file=sys.stderr,
        )
        return 1

    try:
        print(f"\n{'=' * 60}")
        print("Generating Checksums Manifest")
        print(f"{'=' * 60}")
        print(f"Artifacts Directory: {args.artifacts_dir}")
        print(f"Patterns: {', '.join(args.patterns)}")
        print()

        # Generate checksums
        checksums = generate_checksums(args.artifacts_dir, args.patterns)

        if not checksums:
            print("\n⚠ No artifacts found matching patterns", file=sys.stderr)
            return 1

        # Save checksums
        save_checksums(checksums, args.output)

        print(f"\n{'=' * 60}")
        print(f"Checksums: {len(checksums)} files")
        print(f"Manifest: {args.output}")
        print(f"{'=' * 60}\n")
        print("✓ Checksums manifest generated successfully")

        return 0

    except Exception as e:
        print(f"\n✗ Error generating checksums: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
