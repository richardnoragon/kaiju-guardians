# 📚 Accounts System Implementation Plan - Master Index

**Version:** 1.0  
**Created:** 2025-12-25  
**Status:** Planning Complete

---

## 1. Document Overview

This directory contains the complete implementation plan for the Kaiju Guardians Accounts System. The plan covers all three tiers (Basic, Intermediate, Advanced) as defined in the requirements.

### Document Map

```
specs/003-Accounts/
├── README.md                      ← You are here (Master Index)
├── accounts_ouline.md             ← Original requirements document
├── 001-architecture.md            ← System architecture & design patterns
├── 002-data-models.md             ← Data models, JSON schemas, MySQL DDL
├── 003-implementation-sequence.md ← Granular implementation steps
├── 004-mysql-migration.md         ← Migration guide for MySQL transition
└── fleeting_notes.md              ← Issues, decisions, debt tracking
```

---

## 2. Quick Navigation

| Document                                                         | Purpose      | Start Here If...                            |
| ---------------------------------------------------------------- | ------------ | ------------------------------------------- |
| [accounts_ouline.md](accounts_ouline.md)                         | Requirements | You need to understand what to build        |
| [001-architecture.md](001-architecture.md)                       | Design       | You need to understand how it fits together |
| [002-data-models.md](002-data-models.md)                         | Data         | You're implementing models or schemas       |
| [003-implementation-sequence.md](003-implementation-sequence.md) | Tasks        | You're ready to start coding                |
| [004-mysql-migration.md](004-mysql-migration.md)                 | Database     | You're preparing for MySQL migration        |
| [fleeting_notes.md](fleeting_notes.md)                           | Notes        | You encountered an issue or decision        |

---

## 3. Implementation Summary

### 3.1 Scope

| Tier                | Features                                   | Est. Hours    |
| ------------------- | ------------------------------------------ | ------------- |
| **Basic**           | User accounts, profiles, session tracking  | ~6 hours      |
| **Intermediate**    | PIN protection, admin user management      | ~6 hours      |
| **Advanced**        | Sandbox mode, data export, role simulation | ~8 hours      |
| **Achievements**    | Definition, tracking, notifications        | ~4 hours      |
| **Developer Tools** | Debug menu, console, overlays              | ~4 hours      |
| **Admin Tools**     | User management, feature flags, audit log  | ~4 hours      |
| **Total**           |                                            | **~28 hours** |

### 3.2 Technology Stack

| Component       | Technology              |
| --------------- | ----------------------- |
| Language        | Python 3.10+            |
| UI Framework    | pygame-ce + pygame-gui  |
| Initial Storage | JSON + jsonschema       |
| Future Storage  | MySQL 8.0+ (aiomysql)   |
| Testing         | pytest + pytest-asyncio |

### 3.3 Key Design Patterns

- **Repository Pattern** - Abstract data access for JSON/MySQL swap
- **Service Layer** - Business logic separated from data access
- **Factory Pattern** - Dependency injection and system composition
- **Observer Pattern** - Achievement unlock notifications
- **Strategy Pattern** - Pluggable authentication methods

---

## 4. Implementation Phases

### Phase 1: Foundation (~1 hour) ✅ COMPLETED

- Directory structure ✅
- Configuration system ✅
- Base exceptions ✅

> **Completion Note:** Phase 1 completed on 2025-12-25. All foundation components implemented including directory structure (accounts/, models/, repositories/, services/, schemas/), exception classes (AccountError, UserNotFoundError, DuplicateUsernameError, etc.), configuration module (AccountsConfig dataclass), JSON schema files, and schema validator module.

### Phase 2: Data Models (~2 hours)

- All dataclasses with `to_dict()`/`from_dict()`
- JSON schema definitions
- Validation methods

### Phase 3: Repository Layer (~3 hours)

- Repository interfaces
- JSON file implementations
- Base CRUD operations

### Phase 4: Service Layer (~3 hours)

- User service
- Role service
- Session service
- Achievement service

### Phase 5: Developer Tools (~4 hours)

- Debug menu UI
- Console command system
- Debug overlays

### Phase 6: Admin Tools (~4 hours)

- User management panel
- Feature flag management
- Audit log viewer

### Phase 7: UI Screens (~4 hours)

- Account selection screen
- Profile management screen
- Achievement display

### Phase 8: Factory & Integration (~2 hours)

- System factory
- Game loop integration
- Event hooks

### Phase 9: Default Data (~1 hour)

- Default roles and permissions
- Starter achievements
- Feature flags

### Phase 10: Sandbox Mode (~2 hours)

- Isolated environment
- Reset functionality
- Test scenarios

### Phase 11: Testing (~2 hours)

- Unit tests
- Integration tests
- Regression suite

---

## 5. File Structure (Target)

```
src/kaiju_guardians/accounts/
├── __init__.py
├── config.py                     # Configuration dataclass
├── factory.py                    # System factory
├── exceptions.py                 # Custom exceptions
│
├── models/
│   ├── __init__.py
│   ├── user.py                   # User dataclass
│   ├── role.py                   # Role & UserRole dataclasses
│   ├── achievement.py            # Achievement dataclasses
│   ├── session.py                # Session dataclass
│   ├── feature_flag.py           # FeatureFlag dataclass
│   └── audit.py                  # AuditEntry dataclass
│
├── repositories/
│   ├── __init__.py
│   ├── interfaces.py             # Repository interfaces
│   ├── json_user_repository.py
│   ├── json_role_repository.py
│   └── ... (more JSON repos)
│
├── services/
│   ├── __init__.py
│   ├── user_service.py
│   ├── role_service.py
│   ├── session_service.py
│   ├── achievement_service.py
│   ├── feature_flag_service.py
│   └── audit_service.py
│
├── ui/
│   ├── __init__.py
│   ├── account_selection.py
│   ├── profile_screen.py
│   ├── achievement_panel.py
│   ├── debug_menu.py
│   ├── console.py
│   └── admin_panel.py
│
└── schemas/
    ├── user.schema.json
    ├── role.schema.json
    ├── achievement.schema.json
    └── ... (more schemas)
```

---

## 6. Getting Started

### For Developers Starting Implementation

1. **Read** [001-architecture.md](001-architecture.md) to understand the design
2. **Reference** [002-data-models.md](002-data-models.md) for model specifications
3. **Follow** [003-implementation-sequence.md](003-implementation-sequence.md) step-by-step
4. **Log** issues and decisions in [fleeting_notes.md](fleeting_notes.md)

### For Code Reviewers

1. Verify implementation matches [002-data-models.md](002-data-models.md) schemas
2. Check patterns align with [001-architecture.md](001-architecture.md)
3. Ensure tests cover [003-implementation-sequence.md](003-implementation-sequence.md) outputs

### For Future MySQL Migration

1. Review [004-mysql-migration.md](004-mysql-migration.md) before starting
2. Create MySQL implementations of repository interfaces
3. Update factory to support MySQL backend
4. Run migration script with validation

---

## 7. Cross-Reference Matrix

| Concept             | Architecture | Models   | Implementation | Migration |
| ------------------- | ------------ | -------- | -------------- | --------- |
| User accounts       | §3.1         | §2.1     | Phase 2.1-2.2  | §3.1      |
| Roles & permissions | §3.2         | §2.2-2.3 | Phase 2.3-2.4  | §3.1      |
| Achievements        | §3.3         | §2.4-2.5 | Phase 4.1-4.4  | §3.1      |
| Sessions            | §3.4         | §2.6     | Phase 4.5-4.6  | §3.1      |
| Feature flags       | §3.5         | §2.7     | Phase 6.4      | §3.1      |
| Audit logging       | §3.6         | §2.8     | Phase 6.5      | §3.1      |
| Repository pattern  | §2.2         | -        | Phase 3.1-3.6  | §4.1-4.2  |
| Service layer       | §2.3         | -        | Phase 4.1-4.8  | -         |
| JSON storage        | §4.1         | §3.\*    | Phase 3.\*     | §5.\*     |
| MySQL storage       | §4.2         | §4.\*    | Future         | §3-6      |

---

## 8. Change Log

| Version | Date       | Changes                                                                                                                            |
| ------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| 1.0     | 2025-12-25 | Initial planning documents created                                                                                                 |
| 1.1     | 2025-12-25 | Resolved uncertainties UC-001 through UC-015; updated architecture, data models, and implementation sequence with design decisions |

---

## 9. Related Documentation

### Project-Level

- [assets/00 PROJECT_OVERVIEW.md](../../assets/00%20PROJECT_OVERVIEW.md) - Game overview
- [assets/00 Testing Implementation Guidelines.md](../../assets/00%20Testing%20Implementation%20Guidlines.md) - Testing standards

### Technical References

- [src/kaiju_guardians/save_system/](../../src/kaiju_guardians/save_system/) - Existing save system patterns
- [config/](../../config/) - Configuration file examples

---

_This implementation plan was generated to provide a comprehensive roadmap for building the Kaiju Guardians Accounts System with JSON storage designed for seamless MySQL migration._
