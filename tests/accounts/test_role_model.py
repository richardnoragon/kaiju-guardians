"""Unit tests for the Role model.

This module tests the Role dataclass and Permission constants
for the accounts system.
"""

from datetime import datetime

from kaiju_guardians.accounts.models.role import Permission, Role


class TestPermissionConstants:
    """Tests for Permission constants."""

    def test_basic_permissions_exist(self):
        """Verify basic player permissions are defined."""
        assert hasattr(Permission, "PLAY_GAME")
        assert hasattr(Permission, "VIEW_ACHIEVEMENTS")
        assert hasattr(Permission, "VIEW_PROGRESS")
        assert hasattr(Permission, "CHANGE_SETTINGS")

    def test_admin_permissions_exist(self):
        """Verify admin permissions are defined."""
        assert hasattr(Permission, "VIEW_ALL_USERS")
        assert hasattr(Permission, "MANAGE_ROLES")
        assert hasattr(Permission, "TOGGLE_FEATURES")
        assert hasattr(Permission, "VIEW_AUDIT_LOG")
        assert hasattr(Permission, "SIMULATE_ROLES")

    def test_developer_permissions_exist(self):
        """Verify developer permissions are defined."""
        assert hasattr(Permission, "ACCESS_DEBUG_MENU")
        assert hasattr(Permission, "ACCESS_CONSOLE")
        assert hasattr(Permission, "OVERRIDE_RESTRICTIONS")
        assert hasattr(Permission, "EDIT_DATABASE")
        assert hasattr(Permission, "GOD_MODE")
        assert hasattr(Permission, "SKIP_LEVELS")
        assert hasattr(Permission, "UNLOCK_ALL")
        assert hasattr(Permission, "VIEW_DEBUG_OVERLAYS")

    def test_permission_values_are_strings(self):
        """Verify permission values are string identifiers."""
        assert isinstance(Permission.PLAY_GAME, str)
        assert isinstance(Permission.MANAGE_ROLES, str)
        assert isinstance(Permission.GOD_MODE, str)


class TestRoleCreation:
    """Tests for Role creation and initialization."""

    def test_create_minimal_role(self):
        """Test creating a role with minimal required fields."""
        role = Role(id="player", name="Player")
        assert role.id == "player"
        assert role.name == "Player"
        assert role.description == ""
        assert role.permissions == []
        assert role.is_system_role is False
        assert role.priority == 0
        assert isinstance(role.created_at, datetime)

    def test_create_full_role(self):
        """Test creating a role with all fields specified."""
        created_time = datetime(2025, 1, 1, 12, 0, 0)
        role = Role(
            id="admin",
            name="Administrator",
            description="Full system access",
            permissions=[Permission.MANAGE_ROLES, Permission.VIEW_ALL_USERS],
            is_system_role=True,
            priority=100,
            created_at=created_time,
        )
        assert role.id == "admin"
        assert role.name == "Administrator"
        assert role.description == "Full system access"
        assert Permission.MANAGE_ROLES in role.permissions
        assert Permission.VIEW_ALL_USERS in role.permissions
        assert role.is_system_role is True
        assert role.priority == 100
        assert role.created_at == created_time

    def test_default_permissions_is_empty_list(self):
        """Test that default permissions is an empty list."""
        role1 = Role(id="role_a", name="Role A")
        role2 = Role(id="role_b", name="Role B")
        # Ensure separate instances have separate lists
        role1.permissions.append(Permission.PLAY_GAME)
        assert Permission.PLAY_GAME in role1.permissions
        assert Permission.PLAY_GAME not in role2.permissions

    def test_created_at_default_is_utcnow(self):
        """Test that created_at defaults to current UTC time."""
        before = datetime.utcnow()
        role = Role(id="test", name="Test")
        after = datetime.utcnow()
        assert before <= role.created_at <= after


class TestRoleHasPermission:
    """Tests for the has_permission method."""

    def test_has_permission_returns_true_when_present(self):
        """Test has_permission returns True for existing permission."""
        role = Role(
            id="player",
            name="Player",
            permissions=[Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
        )
        assert role.has_permission(Permission.PLAY_GAME) is True
        assert role.has_permission(Permission.VIEW_ACHIEVEMENTS) is True

    def test_has_permission_returns_false_when_absent(self):
        """Test has_permission returns False for missing permission."""
        role = Role(
            id="player",
            name="Player",
            permissions=[Permission.PLAY_GAME],
        )
        assert role.has_permission(Permission.MANAGE_ROLES) is False
        assert role.has_permission(Permission.GOD_MODE) is False

    def test_has_permission_with_empty_permissions(self):
        """Test has_permission with no permissions assigned."""
        role = Role(id="guest", name="Guest", permissions=[])
        assert role.has_permission(Permission.PLAY_GAME) is False

    def test_has_permission_with_string_value(self):
        """Test has_permission with direct string value."""
        role = Role(id="player", name="Player", permissions=["play_game"])
        assert role.has_permission("play_game") is True
        assert role.has_permission("unknown") is False


class TestRoleToDict:
    """Tests for the to_dict method."""

    def test_to_dict_contains_all_fields(self):
        """Test to_dict includes all role fields."""
        created_time = datetime(2025, 6, 15, 10, 30, 0)
        role = Role(
            id="admin",
            name="Administrator",
            description="Admin role",
            permissions=[Permission.MANAGE_ROLES],
            is_system_role=True,
            priority=100,
            created_at=created_time,
        )
        data = role.to_dict()
        assert data["id"] == "admin"
        assert data["name"] == "Administrator"
        assert data["description"] == "Admin role"
        assert data["permissions"] == [Permission.MANAGE_ROLES]
        assert data["is_system_role"] is True
        assert data["priority"] == 100
        assert data["created_at"] == "2025-06-15T10:30:00"

    def test_to_dict_datetime_is_iso_format(self):
        """Test that datetime is serialized as ISO format string."""
        role = Role(id="test", name="Test")
        data = role.to_dict()
        # Verify it's a valid ISO format string
        datetime.fromisoformat(data["created_at"])

    def test_to_dict_is_json_serializable(self):
        """Test that to_dict output is JSON serializable."""
        import json

        role = Role(
            id="player",
            name="Player",
            permissions=[Permission.PLAY_GAME, Permission.VIEW_PROGRESS],
        )
        data = role.to_dict()
        # Should not raise
        json_str = json.dumps(data)
        assert isinstance(json_str, str)


class TestRoleFromDict:
    """Tests for the from_dict classmethod."""

    def test_from_dict_with_all_fields(self):
        """Test creating a Role from a complete dictionary."""
        data = {
            "id": "guardian",
            "name": "Guardian",
            "description": "Protected role",
            "permissions": [Permission.PLAY_GAME, Permission.VIEW_ALL_USERS],
            "is_system_role": True,
            "priority": 50,
            "created_at": "2025-03-20T08:00:00",
        }
        role = Role.from_dict(data)
        assert role.id == "guardian"
        assert role.name == "Guardian"
        assert role.description == "Protected role"
        assert role.permissions == [Permission.PLAY_GAME, Permission.VIEW_ALL_USERS]
        assert role.is_system_role is True
        assert role.priority == 50
        assert role.created_at == datetime(2025, 3, 20, 8, 0, 0)

    def test_from_dict_with_minimal_fields(self):
        """Test creating a Role with only required fields."""
        data = {
            "id": "player",
            "name": "Player",
        }
        role = Role.from_dict(data)
        assert role.id == "player"
        assert role.name == "Player"
        assert role.description == ""
        assert role.permissions == []
        assert role.is_system_role is False
        assert role.priority == 0
        assert isinstance(role.created_at, datetime)

    def test_from_dict_handles_missing_optional_fields(self):
        """Test that from_dict handles missing optional fields gracefully."""
        data = {"id": "test", "name": "Test Role"}
        role = Role.from_dict(data)
        assert role.description == ""
        assert role.permissions == []
        assert role.is_system_role is False
        assert role.priority == 0

    def test_from_dict_roundtrip(self):
        """Test that to_dict and from_dict are inverse operations."""
        original = Role(
            id="admin",
            name="Administrator",
            description="Full access",
            permissions=[Permission.MANAGE_ROLES, Permission.TOGGLE_FEATURES],
            is_system_role=True,
            priority=100,
            created_at=datetime(2025, 1, 1, 0, 0, 0),
        )
        data = original.to_dict()
        restored = Role.from_dict(data)
        assert restored.id == original.id
        assert restored.name == original.name
        assert restored.description == original.description
        assert restored.permissions == original.permissions
        assert restored.is_system_role == original.is_system_role
        assert restored.priority == original.priority
        assert restored.created_at == original.created_at


class TestRoleValidate:
    """Tests for the validate method."""

    def test_validate_valid_role(self):
        """Test validation passes for a valid role."""
        role = Role(
            id="player",
            name="Player",
            priority=50,
        )
        assert role.validate() is True

    def test_validate_valid_role_with_underscore(self):
        """Test validation passes for role ID with underscores."""
        role = Role(id="super_admin", name="Super Admin")
        assert role.validate() is True

    def test_validate_fails_empty_id(self):
        """Test validation fails for empty ID."""
        role = Role(id="", name="Empty ID")
        assert role.validate() is False

    def test_validate_fails_uppercase_id(self):
        """Test validation fails for uppercase ID."""
        role = Role(id="Player", name="Player")
        assert role.validate() is False

    def test_validate_fails_id_with_spaces(self):
        """Test validation fails for ID with spaces."""
        role = Role(id="player role", name="Player Role")
        assert role.validate() is False

    def test_validate_fails_id_with_special_chars(self):
        """Test validation fails for ID with special characters."""
        role = Role(id="player@role", name="Player")
        assert role.validate() is False

    def test_validate_fails_id_too_long(self):
        """Test validation fails for ID exceeding 50 characters."""
        role = Role(id="a" * 51, name="Long ID")
        assert role.validate() is False

    def test_validate_fails_negative_priority(self):
        """Test validation fails for negative priority."""
        role = Role(id="player", name="Player", priority=-1)
        assert role.validate() is False

    def test_validate_fails_priority_too_high(self):
        """Test validation fails for priority exceeding 1000."""
        role = Role(id="player", name="Player", priority=1001)
        assert role.validate() is False

    def test_validate_priority_boundary_values(self):
        """Test validation at priority boundary values."""
        role_min = Role(id="min_priority", name="Min", priority=0)
        role_max = Role(id="max_priority", name="Max", priority=1000)
        assert role_min.validate() is True
        assert role_max.validate() is True


class TestRoleIsProtected:
    """Tests for the is_protected property."""

    def test_is_protected_reflects_is_system_role(self):
        """Test that is_protected returns same value as is_system_role."""
        role_protected = Role(id="admin", name="Admin", is_system_role=True)
        role_not_protected = Role(id="guest", name="Guest", is_system_role=False)
        assert role_protected.is_protected is True
        assert role_not_protected.is_protected is False


class TestRoleEquality:
    """Tests for Role equality and hashing."""

    def test_equal_roles_same_id(self):
        """Test that roles with same ID are equal."""
        role1 = Role(id="player", name="Player", priority=10)
        role2 = Role(id="player", name="Different Name", priority=20)
        assert role1 == role2

    def test_unequal_roles_different_id(self):
        """Test that roles with different IDs are not equal."""
        role1 = Role(id="player", name="Player")
        role2 = Role(id="admin", name="Player")
        assert role1 != role2

    def test_not_equal_to_non_role(self):
        """Test that Role is not equal to non-Role objects."""
        role = Role(id="player", name="Player")
        assert role != "player"
        assert role != {"id": "player", "name": "Player"}
        assert role != None  # noqa: E711

    def test_hash_same_for_equal_roles(self):
        """Test that equal roles have same hash."""
        role1 = Role(id="player", name="Player")
        role2 = Role(id="player", name="Different")
        assert hash(role1) == hash(role2)

    def test_hash_different_for_unequal_roles(self):
        """Test that unequal roles have different hashes (usually)."""
        role1 = Role(id="player", name="Player")
        role2 = Role(id="admin", name="Admin")
        # Not guaranteed but highly likely
        assert hash(role1) != hash(role2)

    def test_roles_can_be_used_in_set(self):
        """Test that roles can be used in sets."""
        role1 = Role(id="player", name="Player")
        role2 = Role(id="player", name="Different Name")
        role3 = Role(id="admin", name="Admin")
        roles = {role1, role2, role3}
        # role1 and role2 are equal, so set should have 2 items
        assert len(roles) == 2

    def test_roles_can_be_used_as_dict_keys(self):
        """Test that roles can be used as dictionary keys."""
        role = Role(id="player", name="Player")
        lookup = {role: "test value"}
        same_role = Role(id="player", name="Different")
        assert lookup[same_role] == "test value"


class TestPredefinedRoles:
    """Tests for common predefined role configurations."""

    def test_player_role_configuration(self):
        """Test typical player role setup."""
        player = Role(
            id="player",
            name="Player",
            description="Standard player account",
            permissions=[
                Permission.PLAY_GAME,
                Permission.VIEW_ACHIEVEMENTS,
                Permission.VIEW_PROGRESS,
                Permission.CHANGE_SETTINGS,
            ],
            is_system_role=True,
            priority=10,
        )
        assert player.validate() is True
        assert player.has_permission(Permission.PLAY_GAME)
        assert not player.has_permission(Permission.MANAGE_ROLES)

    def test_admin_role_configuration(self):
        """Test typical admin role setup."""
        admin = Role(
            id="admin",
            name="Administrator",
            description="Administrative access",
            permissions=[
                Permission.PLAY_GAME,
                Permission.VIEW_ACHIEVEMENTS,
                Permission.VIEW_ALL_USERS,
                Permission.MANAGE_ROLES,
                Permission.TOGGLE_FEATURES,
                Permission.VIEW_AUDIT_LOG,
            ],
            is_system_role=True,
            priority=100,
        )
        assert admin.validate() is True
        assert admin.has_permission(Permission.MANAGE_ROLES)
        assert admin.has_permission(Permission.VIEW_ALL_USERS)

    def test_guardian_role_configuration(self):
        """Test typical guardian (moderator) role setup."""
        guardian = Role(
            id="guardian",
            name="Guardian",
            description="Trusted player with additional privileges",
            permissions=[
                Permission.PLAY_GAME,
                Permission.VIEW_ACHIEVEMENTS,
                Permission.VIEW_PROGRESS,
                Permission.VIEW_ALL_USERS,
                Permission.SIMULATE_ROLES,
            ],
            is_system_role=True,
            priority=50,
        )
        assert guardian.validate() is True
        assert guardian.is_protected is True
        assert guardian.has_permission(Permission.VIEW_ALL_USERS)
        assert not guardian.has_permission(Permission.MANAGE_ROLES)
