#!/usr/bin/env python3
"""
Master validation script that runs all validation checks.
"""

import subprocess
import sys
from pathlib import Path


def run_validation_script(script_name: str) -> bool:
    """Run a validation script and return success status."""
    script_path = Path(__file__).parent / script_name

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)], capture_output=True, text=True
        )

        print(result.stdout)
        if result.stderr:
            print(result.stderr)

        return result.returncode == 0
    except Exception as e:
        print(f"❌ Failed to run {script_name}: {e}")
        return False


def main() -> bool:
    """Run all validation checks."""
    print("🚀 COMPREHENSIVE PROJECT VALIDATION")
    print("=" * 60)

    validations = [
        ("check_structure.py", "Project Structure"),
        ("check_assets.py", "Asset Organization"),
    ]

    results = {}

    for script, description in validations:
        print(f"\n🔍 Running {description} validation...")
        results[description] = run_validation_script(script)

    # Print summary
    print("\n" + "=" * 60)
    print("📊 VALIDATION SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for description, outcome in results.items():
        status = "✅ PASS" if outcome else "❌ FAIL"
        print(f"{description:.<40} {status}")
        if outcome:
            passed += 1

    print(f"\nResults: {passed}/{total} validations passed")

    final_success = passed == total

    if final_success:
        print("🎉 All branch validations passed. Project structure is ready.")
        print("\n🔁 Running multiplayer configuration validation CLI...")
        cli_success = run_validation_script("validate_multiplayer_config.py")
        if cli_success:
            print("✅ Multiplayer configuration CLI completed successfully.")
        else:
            print("❌ Multiplayer configuration CLI failed; see details above.")
        final_success = final_success and cli_success
    else:
        print("⚠️ Some validations failed. Please review and fix issues.")

    return final_success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
