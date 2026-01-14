# Project Context

## Current Development State

### Completed Work

1. **Task 1.1: Event System Implementation** ✅
   - High-performance event dispatcher (1,000+ LOC)
   - Priority-based event queue (500+ LOC)
   - Full async/sync support with thread safety
   - 70+ unit tests with 95%+ coverage
   - All performance targets exceeded by 15-30%
   - Complete API documentation and integration examples

2. **Project Structure Audit** ✅
   - Comprehensive reorganization from flat to hierarchical structure
   - 66 files properly categorized and migrated
   - Industry-standard Python project organization
   - Automated validation and maintenance scripts

3. **Accounts System** (Currently in progress)
   - Developer console implementation
   - Feature flag service implementation

### Current Focus

The project is currently working on the **Accounts System** implementation, including:
- Developer console functionality
- Feature flag service for feature toggling
- Developer tools and utilities

### Development Environment

- **OS**: Windows 11
- **Python**: 3.10+
- **Code Editor**: VS Code
- **Shell**: PowerShell/Command Prompt

---

## Architecture Overview

### Core Systems

1. **Event System** (Complete)
   - `src/kaiju_guardians/core/events/`
   - Type-safe event interfaces
   - High-performance dispatcher and queue
   - Thread-safe async/sync dispatch

2. **Dependency Injection** (Established)
   - Service container for loose coupling
   - Factory patterns for object creation
   - Interface-based design

3. **Accounts System** (In Progress)
   - Developer console: `src/kaiju_guardians/accounts/developer/console.py`
   - Feature flags: `src/kaiju_guardians/accounts/services/feature_flag_service.py`

### Key Directories

```
src/kaiju_guardians/
├── accounts/           # Accounts and developer tools
├── core/              # Core systems (events, state, lifecycle)
├── characters/        # Character system
├── gameplay/          # Gameplay mechanics
├── ui/                # User interface
└── utils/             # Utility functions

tests/
├── accounts/          # Account system tests
├── unit/              # Unit tests
└── performance/       # Performance benchmarks

docs/
├── design/            # Game design documents
├── technical/         # Technical documentation
└── development/       # Development guides
```

---

## Important Notes

### Code Quality Standards

- **Formatting**: Black with line length 100
- **Linting**: Ruff for fast linting
- **Type Hints**: Full type annotations required
- **Documentation**: Docstrings for all public APIs
- **Testing**: 80%+ coverage for new code

### Git Workflow

- Feature branches for new work
- Pull request reviews required
- Pre-commit hooks enforce standards
- Conventional commits recommended

### Recent Changes

- Accounts system implementation in progress
- Feature flag service being developed
- Developer console being built

---

## References

- **Project Brief**: [projectbrief.md](./projectbrief.md)
- **System Patterns**: [systemPatterns.md](./systemPatterns.md)
- **Progress**: [progress.md](./progress.md)
