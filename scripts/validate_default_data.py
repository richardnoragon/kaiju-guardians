"""Validate default data files can be loaded by repositories."""

import asyncio
import json
import os
import shutil
import tempfile
from pathlib import Path


async def validate_default_data():
    """Validate all default data files."""
    data_dir = Path("data/accounts")

    print("=== Validating Default Data Files ===\n")

    # Check all required files exist
    required_files = [
        "schema_version.json",
        "users.json",
        "roles.json",
        "user_roles.json",
        "achievements.json",
        "user_achievements.json",
        "sessions.json",
        "feature_flags.json",
        "audit_log.json",
    ]

    print("1. Checking file existence:")
    for filename in required_files:
        filepath = data_dir / filename
        exists = filepath.exists()
        status = "✓" if exists else "✗"
        print(f"   {status} {filename}")
        if not exists:
            print(f"      ERROR: File not found!")
            return False

    print("\n2. Validating JSON syntax:")
    for filename in required_files:
        filepath = data_dir / filename
        try:
            with open(filepath) as f:
                data = json.load(f)
            print(f"   ✓ {filename} - valid JSON")
        except json.JSONDecodeError as e:
            print(f"   ✗ {filename} - INVALID: {e}")
            return False

    print("\n3. Loading with repositories:")

    # Create temp copy to avoid modifying original
    tmp_dir = tempfile.mkdtemp()
    tmp_accounts = os.path.join(tmp_dir, "accounts")
    shutil.copytree(data_dir, tmp_accounts)

    try:
        from kaiju_guardians.accounts.repositories import (
            JSONAchievementRepository,
            JSONFeatureFlagRepository,
            JSONRoleRepository,
        )

        # Test roles
        role_repo = JSONRoleRepository(os.path.join(tmp_accounts, "roles.json"))
        roles = await role_repo.list_all()
        print(f"   ✓ Roles loaded: {len(roles)}")
        for r in roles:
            print(
                f"      - {r.id}: {r.name} (priority {r.priority}, {len(r.permissions)} permissions)"
            )

        # Test feature flags
        flag_repo = JSONFeatureFlagRepository(
            os.path.join(tmp_accounts, "feature_flags.json")
        )
        flags = await flag_repo.list_all()
        enabled = [f for f in flags if f.is_enabled]
        disabled = [f for f in flags if not f.is_enabled]
        print(f"   ✓ Feature flags loaded: {len(flags)}")
        print(f"      - Enabled: {len(enabled)}")
        print(f"      - Disabled: {len(disabled)}")

        # Test achievements
        ach_repo = JSONAchievementRepository(
            os.path.join(tmp_accounts, "achievements.json")
        )
        achs = await ach_repo.list_all()
        cats = {}
        for a in achs:
            cat = a.category.value if hasattr(a.category, "value") else str(a.category)
            cats[cat] = cats.get(cat, 0) + 1
        print(f"   ✓ Achievements loaded: {len(achs)}")
        print(f"      By category: {cats}")

    except Exception as e:
        print(f"   ✗ Repository error: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        shutil.rmtree(tmp_dir)

    print("\n=== All validations passed! ===")
    return True


if __name__ == "__main__":
    import sys

    success = asyncio.run(validate_default_data())
    sys.exit(0 if success else 1)
