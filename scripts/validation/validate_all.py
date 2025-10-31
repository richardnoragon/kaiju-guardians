#!/usr/bin/env python3
"""
Master validation script that runs all validation checks.
"""

import subprocess
import sys
from pathlib import Path


def validate_ux_report_directories() -> bool:
    """Ensure UX report directories exist before running deeper checks."""

    root = Path(__file__).resolve().parents[2]
    required_directories = {
        Path("reports/ux/telemetry"): "Telemetry session exports",
        Path("reports/ux/baselines"): "Baseline metric snapshots",
        Path("reports/ux/uploads"): "Upload-ready payloads and manifests",
    }

    directories_ok = True

    for relative_path, purpose in required_directories.items():
        directory = root / relative_path
        if directory.is_dir():
            print(f"✅ Found {relative_path} ({purpose}).")
        else:
            print(
                "❌ Missing required UX directory: "
                f"{relative_path} ({purpose}). See T009/T010 for remediation."
            )
            directories_ok = False

    if not directories_ok:
        print(
            "⚠️ Provision the UX report directories before continuing. "
            "Run the checklist automation or rerun T009 if needed."
        )

    return directories_ok


def _print_summary(results: dict[str, bool]) -> tuple[int, int]:
    """Render a validation summary and return (passed, total)."""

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
    return passed, total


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

    print("\n🔍 Checking UX report directories...")
    results["UX Report Directories"] = validate_ux_report_directories()

    if not results["UX Report Directories"]:
        _print_summary(results)
        print(
            "\n⚠️ Some validations were skipped because foundational "
            "directories are missing. Resolve the issues above and "
            "rerun validation."
        )
        return False

    for script, description in validations:
        print(f"\n🔍 Running {description} validation...")
        results[description] = run_validation_script(script)

    passed, total = _print_summary(results)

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
