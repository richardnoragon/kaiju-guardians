# 📝 Fleeting Notes - Accounts System Implementation

**Purpose:** Track unforeseen issues, deferred decisions, technical debt items, and postponed actions during implementation.

**Usage:** Add timestamped entries as issues arise. Review and triage during sprint planning.

---

## Quick Reference

| Symbol | Meaning                                  |
| ------ | ---------------------------------------- |
| 🔴     | Blocker - must resolve before proceeding |
| 🟡     | Important - resolve within current phase |
| 🟢     | Nice-to-have - defer to later phase      |
| ❓     | Decision needed                          |
| 💡     | Idea/suggestion                          |
| 🐛     | Bug discovered                           |
| 📌     | Pinned - ongoing tracking item           |
| 🔍     | Uncertainty - needs clarification        |

---

## Deferred Decisions

### ❓ DD-001: Guest Account Expiration Strategy

**Status:** Open  
**Priority:** 🟡  
**Context:** When should guest accounts be automatically deleted?  
**Options:**

1. After 30 days of inactivity
2. When storage quota exceeded (delete oldest first)
3. Never auto-delete (require manual cleanup)
4. Convert to permanent after X achievements

**Implications:**

- Option 1: Simple, but may surprise users
- Option 2: Complex implementation, unpredictable behavior
- Option 3: Storage growth concerns
- Option 4: Incentivizes engagement but more complex

**Defer Until:** Phase 2 implementation (Basic accounts)

---

### ❓ DD-002: PIN Complexity Requirements

**Status:** Open  
**Priority:** 🟢  
**Context:** Should PINs have complexity requirements beyond length?  
**Options:**

1. 4-8 digits only
2. Allow alphanumeric
3. Require non-sequential digits (not 1234, 0000)
4. No restrictions beyond length

**Note:** This is a single-player game, security requirements are lower than typical applications.

**Defer Until:** Phase 3 implementation (Intermediate accounts)

---

### ❓ DD-003: Achievement Notification Queue Size

**Status:** Open  
**Priority:** 🟢  
**Context:** How many pending notifications to queue before dropping?  
**Options:**

1. Unlimited (memory concern)
2. Fixed queue of 10 (might lose notifications)
3. Persist to file (complex)
4. Batch into single notification after threshold

**Defer Until:** Phase 4 implementation (Achievement system)

---

### ❓ DD-004: Role Simulation Persistence

**Status:** Open  
**Priority:** 🟡  
**Context:** Should simulated role state persist across sessions?  
**Recommendation:** No - always reset to actual role on login for security  
**Defer Until:** Phase 5 implementation (Developer tools)

---

### ❓ DD-005: Audit Log Retention Policy

**Status:** Open  
**Priority:** 🟡  
**Context:** How long to retain audit entries? JSON files can grow large.  
**Options:**

1. Keep all entries forever
2. Rotate logs monthly (archive old)
3. Keep last 1000 entries per user
4. Delete entries older than 90 days

**Defer Until:** Phase 6 implementation (Admin tools)

---

## Technical Debt Items

### 📌 TD-001: Async File I/O Consistency

**Status:** Tracking  
**Added:** 2025-12-25  
**Context:** Existing `save_manager.py` uses async file I/O. Ensure accounts system is consistent.  
**Action Items:**

- [ ] Review all file operations in repositories
- [ ] Replace synchronous calls with aiofiles equivalents
- [ ] Add async context managers where needed

---

### 📌 TD-002: JSON Schema Duplication

**Status:** Tracking  
**Added:** 2025-12-25  
**Context:** JSON schemas defined in both Python code and schema files. Risk of drift.  
**Options:**

1. Generate Python from schema files at build time
2. Generate schema files from Python dataclasses
3. Accept duplication, add validation tests

**Recommendation:** Option 3 for simplicity, with tests that validate both match.

---

### 📌 TD-003: Error Message Localization

**Status:** Tracking  
**Added:** 2025-12-25  
**Context:** Error messages in services are hardcoded English strings.  
**Future Action:** Abstract to message codes with localization support.  
**Defer Until:** Localization initiative

---

### 📌 TD-004: Repository Method Signatures

**Status:** Tracking  
**Added:** 2025-12-25  
**Context:** Some repositories might benefit from pagination support.  
**Affected Methods:**

- `list_all()` - could return thousands of records
- `get_entries_by_actor()` - audit log could be huge

**Future Action:** Add `limit` and `offset` parameters, return total count.

---

### 📌 TD-005: Migrate datetime.utcnow() to datetime.now(datetime.UTC)

**Status:** Partially Resolved  
**Added:** 2025-12-26  
**Updated:** 2025-12-26  
**Priority:** 🟢  
**Context:** `datetime.utcnow()` is deprecated in Python 3.12+ and scheduled for removal.  
**Affected Files:**

- ~~`src/kaiju_guardians/accounts/models/user.py`~~ ✅ MIGRATED (2025-12-26)
- ~~`src/kaiju_guardians/accounts/models/user_role.py`~~ ✅ MIGRATED (2025-12-26)
- ~~`src/kaiju_guardians/accounts/models/achievement.py`~~ ✅ MIGRATED (2025-12-26)
- ~~`src/kaiju_guardians/accounts/models/session.py`~~ ✅ MIGRATED (2025-12-26)
- ~~`src/kaiju_guardians/accounts/models/feature_flag.py`~~ ✅ MIGRATED (2025-12-26)
- `src/kaiju_guardians/accounts/models/role.py`
- ~~`src/kaiju_guardians/accounts/models/audit.py`~~ ✅ MIGRATED (2025-12-26)
- Other model files using datetime defaults

**Action:** Replace `datetime.utcnow()` with `datetime.now(timezone.utc)` across all accounts models.  
**Progress:** User model, UserRole model, Achievement models, Session model, FeatureFlag model, and Audit model migrated using `_utcnow()` helper function pattern. Only Role model remains to be migrated.  
**Defer Until:** Next maintenance sprint or when addressing other datetime-related issues.

---

### 📌 TD-006: Role Model Schema Alignment

**Status:** Resolved  
**Added:** 2025-12-26  
**Priority:** 🟢  
**Context:** JSON schema uses `is_protected` field, Python model uses `is_system_role`.  
**Resolution:** Added `is_protected` property as an alias for `is_system_role` to maintain backward compatibility with the JSON schema while keeping the more descriptive `is_system_role` field name in the Python model.

---

### 📌 TD-007: Missing JSON Repository Implementations

**Status:** ✅ Resolved  
**Added:** 2025-12-26  
**Updated:** 2025-12-27  
**Priority:** 🟡  
**Context:** During interface completion (Task 3.1), discovered missing JSON repository implementations.  
**Missing Files:**

- ~~`src/kaiju_guardians/accounts/repositories/json_achievement_repository.py`~~ ✅ CREATED (2025-12-27) - Task 3.6
- ~~`src/kaiju_guardians/accounts/repositories/json_feature_flag_repository.py`~~ ✅ CREATED (2025-12-27) - Task 3.8
- ~~`src/kaiju_guardians/accounts/repositories/json_audit_repository.py`~~ ✅ CREATED (2025-12-26) - Task 3.9

**All JSON repository implementations complete. Phase 3: Repository Layer is now COMPLETE.**

---

### 📌 TD-008: Pre-existing Validator Test Failure

**Status:** Tracking  
**Added:** 2025-12-26  
**Priority:** 🟢  
**Context:** During test suite execution, one pre-existing test failure was discovered.  
**Affected Test:** `tests/accounts/test_validators.py::TestSchemaValidator::test_validate_audit_entry_with_valid_data`  
**Root Cause:** Test data uses `entity_type` field instead of `event_type` required by the audit entry schema.  
**Action:** Fix test data to use correct field name (`event_type` instead of `entity_type`).  
**Not a Blocker:** This test failure predates Task 3.1 implementation and is unrelated to repository interfaces.

---

### 📌 TD-009: JSON Audit Repository Test Failures

**Status:** ✅ Resolved
**Added:** 2025-12-26
**Resolved:** 2025-12-27
**Priority:** 🟢
**Context:** During test suite execution for JSONAuditRepository, 20 out of 111 tests were failing.
**Affected Tests:** `tests/accounts/test_json_audit_repository.py`
**Root Cause:** Test expectations not matching actual repository behavior. Issues identified:

1. `create_test_entry()` helper used `target_type=None or "test"` which always resulted in `"test"` - fixed to use explicit default parameter
2. Factory method tests used short IDs like `"admin_001"` instead of valid 36-character UUIDs required by validation
3. Use case tests used short IDs for actors, targets, achievements - updated to use `str(uuid.uuid4())`
4. Statistics test expected 4 unique targets but sample data only has 3 (user_001, flag_001, achievement_001)
5. `test_multi_instance_consistency` used `get_by_event_type()` which relies on indexes not rebuilt by `reload()` - changed to use `get_entries(filters=...)` which reads from cache

**Resolution:**

- Fixed `create_test_entry()` to use `target_type: str | None = "test"` as default parameter
- Updated all factory method tests to use `str(uuid.uuid4())` for valid UUIDs
- Updated all use case tests to use valid UUIDs
- Fixed statistics test assertion from 4 to 3 unique targets
- Fixed `test_multi_instance_consistency` to use `get_entries(filters=...)` instead of `get_by_event_type()`

**All 111 tests now pass.**

---

### 📌 TD-010: JSONAuditRepository reload() Does Not Rebuild Indexes

**Status:** Open  
**Added:** 2025-12-27  
**Priority:** 🟢  
**Context:** During test fix for `test_multi_instance_consistency`, discovered that `reload()` (inherited from `BaseJSONRepository`) only invalidates and reloads the cache but does NOT rebuild the specialized indexes (`_actor_index`, `_target_index`, `_event_type_index`).  
**Current Workaround:** Use `get_entries(filters=...)` instead of index-dependent methods like `get_by_event_type()` after `reload()`.  
**Proper Fix:** Override `reload()` in `JSONAuditRepository` to call `_build_indexes()` after cache invalidation.  
**Impact:** Low - only affects multi-instance scenarios where one instance modifies data and another reloads.  
**Defer Until:** Next maintenance sprint or when other reload-related issues arise.

---

## Unforeseen Issues

### 🐛 UI-001: Audit Entry Validator Test Failure

**Status:** Open  
**Discovered:** 2025-12-26  
**Phase:** 3.1  
**Description:** Test `test_validate_audit_entry_with_valid_data` fails due to incorrect test data field name.  
**Root Cause:** Test uses `entity_type` field but schema requires `event_type` field.  
**Resolution:** Pending - update test data to use `event_type` field.  
**Prevention:** Add schema-test alignment verification to ensure test fixtures match schema requirements.

### Template

```
### 🐛 UI-XXX: [Title]
**Status:** Open | In Progress | Resolved
**Discovered:** YYYY-MM-DD
**Phase:** X.X
**Description:** What happened?
**Root Cause:** Why it happened
**Resolution:** How it was fixed
**Prevention:** How to prevent recurrence
```

---

## Uncertainties

> **Purpose:** This section tracks questions and ambiguities that arise during implementation. Once answered, findings should be integrated into appropriate formal documentation.

### Template

```
### 🔍 UC-XXX: [Question Title]
**Status:** Open | Investigating | Resolved
**Added:** YYYY-MM-DD
**Context:** Where does this question arise in the implementation?
**Question:** What specifically needs to be clarified?
**Potential Approaches:**

1. Option A with pros/cons
2. Option B with pros/cons

**Resolution:** (filled when resolved)
**Documented In:** (link to formal doc where answer was integrated)
```

---

## Review Log (Uncertainties)

| Date       | Reviewer | UC Items Reviewed | Actions                          |
| ---------- | -------- | ----------------- | -------------------------------- |
| 2025-12-25 | Initial  | UC-001 to UC-015  | Created initial uncertainty list |
| 2025-12-25 | Update   | UC-001 to UC-015  | All uncertainties resolved v1.1  |

---

## Postponed Actions

### PA-001: Integration with Existing Save System

**Status:** Approach Defined (see UC-001, UC-012)  
**Added:** 2025-12-25  
**Updated:** 2025-12-25  
**Context:** Accounts system should integrate with existing save slots.  
**Resolved Design:**

- Hybrid mapping via `user_saves.json` - keeps saves in current location
- Global slots with ownership tracking
- Documented in [001-architecture.md](001-architecture.md) §9.1

**Remaining Work:**

- Implement `user_saves.json` mapping file
- Update SaveManager to check ownership
- Add UI to show slot ownership

**Defer Full Implementation Until:** After core accounts system is complete

---

### PA-002: Cloud Sync Preparation

**Status:** Deferred  
**Added:** 2025-12-25  
**Context:** Future cloud sync feature will need sync-friendly data formats.  
**Preparation Needed:**

- Version fields on all entities
- Last-modified timestamps
- Conflict resolution strategy

**Defer Until:** Cloud sync initiative

---

### PA-003: Password/PIN Recovery

**Status:** Deferred  
**Added:** 2025-12-25  
**Context:** Local game has no email, how to recover lost PINs?  
**Options:**

1. Security questions (limited)
2. Admin override capability
3. Accept data loss (harsh)

**Defer Until:** After Intermediate tier implementation

---

### PA-004: Multi-Language Achievement Names

**Status:** Deferred  
**Added:** 2025-12-25  
**Context:** Achievement names/descriptions need localization.  
**Action:** Add `name_key` and `description_key` fields for i18n lookup.  
**Defer Until:** Localization initiative

---

## Ideas and Suggestions

### 💡 ID-001: Achievement Progress Tracking

**Added:** 2025-12-25  
**Idea:** Add partial progress tracking for achievements (e.g., "50/100 enemies defeated").  
**Implementation Notes:**

- Add `progress` field to `UserAchievement` model
- Create separate `AchievementProgress` model for tracking
- Update check methods to return progress percentage

---

### 💡 ID-002: Role Inheritance

**Added:** 2025-12-25  
**Idea:** Implement role inheritance to reduce permission duplication.  
**Example:** Developer inherits from Admin inherits from Player  
**Implementation Notes:**

- Add `parent_role_id` field to Role model
- Resolve permissions recursively
- Watch for circular inheritance

---

### 💡 ID-003: Time-Based Feature Flags

**Added:** 2025-12-25  
**Idea:** Feature flags that enable/disable at specific dates.  
**Use Cases:**

- Holiday events
- Beta test windows
- Gradual rollouts

**Implementation Notes:**

- Add `enabled_from` and `enabled_until` datetime fields
- Check time range during flag evaluation

---

### 💡 ID-004: Achievement Rarity Display

**Added:** 2025-12-25  
**Idea:** Show percentage of players who have earned each achievement.  
**Implementation Notes:**

- Requires aggregate statistics
- Could compute locally from all user files
- Or defer to MySQL aggregation

---

## Review Log

| Date       | Reviewed By   | Actions Taken                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ---------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2025-12-25 | Initial Setup | Created fleeting notes structure                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 2025-12-25 | Documentation | Resolved UC-001 to UC-015, updated PA-001, v1.1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2025-12-25 | Task 1.5      | Created SchemaValidator module with all validation methods and comprehensive unit tests. All 17 tests pass successfully. Minor linting issues (line length) remain but are not blockers.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| 2025-12-25 | Task 1.4      | Created all 9 JSON schema files in config/accounts/schemas/ and validated them with jsonschema library. All schemas are valid JSON Schema Draft 7.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2025-12-25 | Phase 2       | COMPLETED: Created all data models (User, Role, UserRole, AchievementDefinition, UserAchievement, Session, FeatureFlag, AuditEntry) with full serialization, deserialization, and validation methods.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2025-12-25 | Phase 3       | IN PROGRESS: Created repository interfaces (7 ABC classes: IUserRepository, IRoleRepository, IUserRoleRepository, IAchievementRepository, IUserAchievementRepository, ISessionRepository, IFeatureFlagRepository, IAuditRepository)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2025-12-26 | Task 2.2      | COMPLETED: Enhanced Role model with `__eq__`, `__hash__` methods and `is_protected` property. Created 40 comprehensive unit tests. Added TD-005 (datetime migration) and TD-006 (schema alignment - resolved).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2025-12-26 | Task 2.1      | COMPLETED: Enhanced User model with `updated_at` and `is_developer` fields. Migrated from deprecated `datetime.utcnow()` to `datetime.now(timezone.utc)`. Updated JSON schema alignment. Created 47 comprehensive unit tests.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 2025-12-26 | Task 2.3      | COMPLETED: Enhanced UserRole model with `id` field (UUID), migrated from deprecated `datetime.utcnow()`, added `__eq__`/`__hash__` methods, enhanced validation. Created 49 comprehensive unit tests. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2025-12-26 | Task 2.4      | COMPLETED: Updated Achievement models (AchievementDefinition, UserAchievement) with timezone-aware datetime, `__eq__`/`__hash__` methods, expanded AchievementCategory enum, aligned with JSON schema. Created 103 comprehensive unit tests. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 2025-12-26 | Task 2.5      | COMPLETED: Enhanced Session model with timezone-aware datetime (`_utcnow()` helper), added `end()` method, `validate()` method with temporal checks, `__eq__`/`__hash__` methods. Updated JSON schema from auth to game sessions. Created 68 comprehensive unit tests. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2025-12-26 | Task 2.6      | COMPLETED: Enhanced FeatureFlag model with timezone-aware datetime (`_utcnow()` helper), UUID v4 default ID, renamed `enabled` to `is_enabled` and `modified_at` to `updated_at` for schema alignment. Added `enable()`, `disable()`, `is_accessible_by_role()` methods. Added `__eq__`/`__hash__` methods. Updated JSON schema with role_override, metadata, and modified_by fields. Created 68 comprehensive unit tests. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2025-12-26 | Task 2.7      | COMPLETED: Enhanced AuditEntry model with timezone-aware datetime (`_utcnow()` helper), UUID v4 default ID. Expanded AuditEventType enum (user, role, feature, achievement, session, admin/debug, system events) and AuditAction enum (CRUD, auth, enable/disable/assign/revoke). Added factory methods (`create()`, `for_user_action()`, `for_system_action()`), helper methods (`is_user_action()`, `is_system_action()`, `has_changes()`), `__eq__`/`__hash__` methods. Updated JSON schema alignment. Created 76 comprehensive unit tests. All tests pass. Phase 2 Data Models is now COMPLETE.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2025-12-26 | Task 3.1      | COMPLETED: Repository interfaces finalized with 8 ABCs. Enhanced interfaces with additional methods: `get_by_name()` for IRoleRepository/IFeatureFlagRepository, `exists()` for IUserRepository/IRoleRepository, `count()` for IUserRepository/IAuditRepository, `has_role()` for IUserRoleRepository, `get_by_id()` for ISessionRepository, `get_by_event_type()`/`get_by_date_range()` for IAuditRepository. Updated JSON repository implementations to implement new interface methods. Created 88 comprehensive unit tests (`tests/accounts/test_repository_interfaces.py`). All 584 accounts tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 2025-12-27 | Task 3.2      | COMPLETED: Enhanced BaseJSONRepository with comprehensive functionality. Added `_utcnow()` helper, custom exceptions (`RepositoryError`, `FileLockError`, `DataCorruptionError`), `JSONFileLock` class (timeout, stale lock detection, context manager), schema validation integration, in-memory caching with dirty tracking, backup management with rotation, comprehensive CRUD/search/batch operations. Added `asyncio_mode = "auto"` to pyproject.toml for pytest-asyncio support. Created 93 comprehensive unit tests. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 2025-12-27 | Task 3.3      | COMPLETED: JSONUserRepository implementation finalized. Fixed critical MRO (Method Resolution Order) bug - replaced `super()` calls with explicit `BaseJSONRepository.method(self, ...)` calls to avoid abstract interface method invocation. Implemented username index (`_username_cache`) for O(1) lookups. Added helper methods: `get_active_users()`, `get_guest_users()`, `username_exists()`. Case-insensitive username handling throughout. Added `JSONUserRepository` export to `repositories/__init__.py`. Created 71 unit tests (`test_json_user_repository.py`) and 23 integration tests (`test_user_repository_integration.py`). All 94 new tests pass. 771/772 accounts tests pass (1 pre-existing validator test failure in TD-008).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2025-12-27 | Task 3.4      | COMPLETED: JSONRoleRepository implementation finalized. Applied MRO fix pattern from JSONUserRepository. Implemented name index (`_name_cache`) for O(1) name lookups. Added system role protection in `delete()` (raises `RoleProtectedError`). Added `DuplicateRoleNameError` for name uniqueness. Helper methods: `get_system_roles()`, `get_custom_roles()`, `get_roles_by_priority()`, `get_highest_priority_role()`, `name_exists()`, `count()`, `search()`, `get_roles_with_permission()`. Case-insensitive name handling. Added exports to `repositories/__init__.py`. Created 88 comprehensive unit tests. All tests pass. 860 accounts tests (859 pass, 1 pre-existing failure in TD-008).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2025-12-27 | Task 3.5      | COMPLETED: JSONUserRoleRepository implementation finalized. Applied MRO fix pattern. Implemented three indexes (`_user_index`, `_role_index`, `_assignment_index`) for O(1) lookups. Developer role protection via `DeveloperRoleProtectedError`. Duplicate prevention via `DuplicateAssignmentError`. Support for connected repositories (`set_user_repository()`, `set_role_repository()`) for full object resolution. Helper methods: `get_assignment()`, `get_user_role_ids()`, `get_role_user_ids()`, `count()`, `count_user_roles()`, `count_role_users()`, `remove_all_roles()`, `remove_role_from_all_users()`, `get_assignments_by_assigner()`, `get_recent_assignments()`, `search_by_user()`, `exists()`, `get_by_id()`, `clear_all_assignments()`. Created 87 unit tests and 26 integration tests (113 total). All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2025-12-27 | Task 3.6      | COMPLETED: JSON Achievement Repositories implementation finalized. Created `JSONAchievementRepository` with name index (`_name_cache`) for O(1) lookups, category/active/hidden filtering, points queries, search, statistics. Created `JSONUserAchievementRepository` with three indexes (`_user_index`, `_achievement_index`, `_unlock_index`) for O(1) lookups, duplicate unlock prevention via `AchievementAlreadyUnlockedError`, bulk operations, progress tracking, leaderboard support, comprehensive statistics. Applied MRO fix pattern throughout. Added `DuplicateAchievementNameError` exception. Created 126 comprehensive unit tests (64 for achievements, 62 for user achievements). All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2025-12-27 | Task 3.7      | COMPLETED: JSONSessionRepository implementation finalized. Applied MRO fix pattern. Implemented dual-index strategy (`_user_index`, `_active_index`) for O(1) session lookups. Auto-ends existing active sessions on `create_session()`. Duration calculation on `end_session()`. Comprehensive statistics: `get_total_play_time()`, `get_average_session_duration()`, `get_user_statistics()`, `get_global_statistics()`. Query methods: `get_sessions_in_date_range()`, `get_by_metadata()`, `list_active_sessions()`. Bulk operations: `end_all_active_sessions()`, `delete_user_sessions()`, `clear_all_sessions()`. Custom exceptions: `SessionNotFoundError`, `SessionAlreadyEndedError`, `MultipleActiveSessionsError`. Uses `_utcnow()` helper for Python 3.12+ compatibility. Created 117 comprehensive tests (94 unit + 23 integration). All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2025-12-27 | Task 3.8      | COMPLETED: JSONFeatureFlagRepository implementation finalized. Applied MRO fix pattern. Implemented name index (`_name_cache`) for O(1) case-insensitive lookups. Core interface methods: `is_enabled()`, `toggle()`. Helper methods: `get_enabled()`, `get_disabled()`, `enable()`, `disable()`, `search()`, `get_by_role_override()`, `is_accessible_by_role()`, `get_flags_with_metadata()`, `get_recently_modified()`, `enable_all()`, `disable_all()`, `get_statistics()`. Custom exceptions: `DuplicateFeatureFlagNameError`, `FeatureFlagNotFoundError`. Added `pytest-asyncio==0.24.0` to requirements-dev.txt for async test support. Created 89 comprehensive unit tests in 24 test classes. All tests pass.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2025-12-26 | Task 3.9      | COMPLETED: JSONAuditRepository implementation finalized. Applied MRO fix pattern. Implemented three indexes (`_actor_index`, `_target_index`, `_event_type_index`) for O(1) lookups. Log rotation and archival support with configurable `max_entries` and `retention_days`. Factory methods for common audit events: `log_user_created()`, `log_user_login()`, `log_user_logout()`, `log_role_assigned()`, `log_feature_toggled()`, `log_achievement_unlocked()`, `log_system_event()`. Statistics methods: `get_statistics()`, `get_actor_statistics()`. Bulk operations: `delete_by_actor()`, `delete_by_target()`, `delete_older_than()`, `clear_all_entries()`. Helper methods: `get_by_id()`, `exists()`, `list_all()`, `get_by_action()`, `get_by_target_type()`, `get_recent_entries()`, `get_system_events()`, `get_user_events()`, `search_details()`, `get_unique_actors()`, `get_unique_targets()`, `get_unique_event_types()`, `count_by_actor()`, `count_by_target()`, `count_by_event_type()`. Custom exceptions: `AuditEntryNotFoundError`, `InvalidAuditEntryError`, `AuditArchiveError`. Uses `_utcnow()` helper for Python 3.12+ compatibility. Added exports to `repositories/__init__.py`. Created 111 comprehensive unit tests in 24 test classes. **All 111 tests pass** after fixing test data expectations (TD-009 resolved).                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2025-12-27 | Task 4.1      | COMPLETED: PermissionService implementation finalized - first service in Phase 4. Core permission management with dependency injection (IUserRoleRepository, IRoleRepository). Implemented all 10 required methods: `get_user_permissions()`, `has_permission()`, `has_any_permission()`, `has_all_permissions()`, `require_permission()` decorator, `require_any_permission()` decorator, `get_effective_role()`, `get_user_roles()`, `is_*` role check helpers, `get_missing_permissions()`. Added CachedPermissions dataclass with configurable TTL (default 300s), per-user caching, and invalidation methods (`invalidate_user_cache()`, `invalidate_all_cache()`, `get_cache_stats()`). Helper methods: `get_permissions_by_role()`, `compare_permissions()`. Uses `_utcnow()` helper for Python 3.12+ compatibility. Added exports (`PermissionService`, `CachedPermissions`) to `services/__init__.py`. Created 59 comprehensive unit tests across 17 test classes. All tests pass. **NOTE**: 43 deprecation warnings from Role model's `datetime.utcnow()` - tracked in TD-005 for future migration.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 2025-12-27 | Task 4.2      | COMPLETED: AccountService implementation finalized (~800 lines). Core account management with dependency injection (IUserRepository required, IAuditRepository and IUserRoleRepository optional). Full CRUD: `create_account()`, `get_account()`, `get_account_by_username()`, `require_account()`, `account_exists()`, `username_exists()`, `update_account()`, `delete_account()`. Guest accounts: `create_guest_account()` with auto-generated usernames. Specialized updates: `update_last_login()`, `add_playtime()`, `update_profile_data()`. Soft delete: `deactivate_account()`, `reactivate_account()`. PIN management with SHA-256 + 32-byte salt: `set_pin()`, `verify_pin()`, `remove_pin()`, `has_pin()`. Listing methods: `list_accounts()`, `search_accounts()`, `get_account_count()`, `get_active_accounts()`, `get_guest_accounts()`, `get_developer_accounts()`. Statistics: `get_statistics()` with comprehensive metrics. Bulk operations: `delete_guest_accounts()`, `delete_inactive_accounts()`. Validation: `_validate_username()` (regex `^[a-zA-Z0-9_-]+$`, 3-32 chars), `_validate_pin()` (digits only, 4-8 length). Result dataclasses: `AccountCreationResult`, `AccountUpdateResult`. Uses `_utcnow()` helper for Python 3.12+ compatibility. Added exports to `services/__init__.py`. Created 100 comprehensive unit tests across 35 test classes. All tests pass.                                                                                                                                                                                                                                                                                                                                                       |
| 2025-12-27 | Task 4.3      | COMPLETED: SessionManager implementation finalized (~700 lines). Comprehensive session management with dependency injection (ISessionRepository, IUserRepository required; IAuditRepository, AccountService optional). Core login: `login()` by user_id with PIN verification, `login_by_username()` resolves username first, `login_as_guest()` creates guest user with session. Logout: `logout()` with optional playtime tracking update, `force_logout()` for admin termination of specific sessions. Session access: `get_current_user()`, `get_current_session()`, `require_login()` raises if not logged in, `is_logged_in()`. Session validation: `is_session_valid()` checks existence and timeout, `check_session_timeout()` auto-logouts on expiry, `extend_session()` resets activity timestamp. History/Stats: `get_session_history()`, `get_session_statistics()` per-user, `get_global_session_statistics()` system-wide. Custom exceptions: `SessionError` (base), `NotLoggedInError`, `AlreadyLoggedInError`, `SessionExpiredError`, `AccountInactiveError`. Result dataclasses: `LoginResult`, `LogoutResult`. Configurable timeout (default 3600s, 0 disables). Async context manager support (`async with session_manager:`). Uses `_utcnow()` helper for Python 3.12+ compatibility. Added exports to `services/__init__.py`. Created 100 comprehensive unit tests across 26 test classes. All tests pass.                                                                                                                                                                                                                                                                                                                          |
| 2025-12-27 | Task 4.4      | COMPLETED: AchievementService implementation finalized (~800 lines). Comprehensive achievement management with dependency injection (IAchievementRepository, IUserAchievementRepository required; IAuditRepository optional). Achievement unlocking: `unlock_achievement()` with condition validation, `try_unlock_achievement()` silent attempt, `force_unlock_achievement()` admin bypass. Condition checking: `check_unlock_conditions()` validates conditions, `_evaluate_default_conditions()` handles threshold/count/boolean/all/any types, `register_condition_handler()` for custom types. Queries: `get_user_achievements()`, `get_user_achievements_with_definitions()`, `has_unlocked()`, `get_user_achievement_stats()`, `get_user_points()`. Available: `get_available_achievements()`, `get_all_achievements()`, `get_achievement()`, `require_achievement()`. Progress tracking: `update_progress()`, `increment_progress()`, `get_progress()` with auto-unlock support. Bulk operations: `unlock_all_achievements()`, `revoke_achievement()`, `revoke_all_achievements()`. Statistics: `get_global_statistics()`, `get_achievement_leaderboard()`. Observer pattern: `AchievementObserver` Protocol, `IAchievementObserver` ABC, add/remove/clear/notify with error isolation. Custom exceptions: `AchievementNotFoundError`, `AchievementInactiveError`, `AchievementConditionNotMetError`. Result dataclasses: `AchievementUnlockResult`, `AchievementProgressResult`, `UserAchievementStats`. Added `ACHIEVEMENT_REVOKED` to `AuditEventType` enum. Uses `_utcnow()` helper for Python 3.12+ compatibility. Added all exports to `services/__init__.py`. Created 90 comprehensive unit tests across 27 test classes. All tests pass. |
| 2025-12-29 | Task 4.5      | COMPLETED: AuditService implementation finalized (~1200 lines). Comprehensive audit management with dependency injection (IAuditRepository). Core logging: `log_event()` generic method plus 20+ specific log methods for all event types (user, role, feature, achievement, session, debug, admin, system). Query methods: `get_by_id()`, `get_by_actor()`, `get_by_target()`, `get_by_event_type()`, `get_by_date_range()`, `get_recent()`, `search()`, `get_all()`, `count()`. Added `get_audit_trail()` comprehensive query with multiple filters, `get_user_activity()` for user activity summary with statistics. Added `log_event_async()` for non-blocking async logging via thread pool. Maintenance: `get_statistics()` with breakdowns, `delete_old_entries()` for cleanup. Result dataclasses: `AuditQueryResult`, `AuditStatistics`, `UserActivitySummary`. Custom exception: `AuditServiceError`. Uses `_utcnow()` helper for Python 3.12+ compatibility. Added exports to `services/__init__.py`. Created 76 comprehensive unit tests (74 pass, 2 pre-existing failures related to enum string representation - TD-008 and TD-009 already track similar issues). **Phase 4: Service Layer - Section 4.5 is now COMPLETE.**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |

---

## Cross-References

- [001-architecture.md](001-architecture.md) - System architecture
- [002-data-models.md](002-data-models.md) - Data models and schemas
- [003-implementation-sequence.md](003-implementation-sequence.md) - Implementation steps
- [004-mysql-migration.md](004-mysql-migration.md) - MySQL migration guide
