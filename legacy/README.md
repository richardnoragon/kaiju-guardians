# Legacy Code Archive

This directory contains deprecated code that has been archived for reference purposes.
Files in this directory are no longer actively maintained and should not be used in new code.

## Purpose

The legacy archive serves several purposes:

1. **Historical Reference**: Preserves implementation history for debugging and analysis
2. **Migration Support**: Provides reference for systems still transitioning to newer implementations
3. **Documentation**: Demonstrates evolution of the codebase

## Contents

### UI Components

| Component      | Deprecated Date | Removal Version | Replacement                                |
| -------------- | --------------- | --------------- | ------------------------------------------ |
| `main_menu.py` | 2025-12-24      | 2.0.0           | `MainMenuV2` in `ui/menus/main_menu_v2.py` |

## Usage Warning

⚠️ **Do not import from this directory in production code.**

Code in this directory:

- Does not receive bug fixes
- May have security vulnerabilities
- Is not compatible with newer APIs
- Will be removed in future versions

## Migration Resources

See the `docs/migration/` directory for migration guides:

- [MainMenu to MainMenuV2](../docs/migration/main_menu_v1_to_v2.md)

## Archive Policy

1. Code is moved to this directory after deprecation warnings have been active for at least one release
2. Archives include original tests and documentation where available
3. Archives are removed after 2-3 major versions

## Directory Structure

```
legacy/
├── README.md                 # This file
├── ui/
│   └── menus/
│       ├── main_menu.py     # Deprecated MainMenu implementation
│       └── README.md        # Menu-specific deprecation notes
└── tests/
    └── ui/
        └── menus/
            └── test_main_menu__legacy__v1.py  # Legacy tests
```
