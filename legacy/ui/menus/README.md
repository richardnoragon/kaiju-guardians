# Legacy UI Menus Archive

This directory is reserved for archived menu implementations that have been deprecated.

## Planned Archives

### MainMenu (main_menu.py)

**Status**: Deprecated (2025-12-24), awaiting archive  
**Replacement**: `MainMenuV2` in `src/kaiju_guardians/ui/menus/main_menu_v2.py`  
**Archive Date**: Scheduled for 2.0.0 release

The original `MainMenu` class will be moved here once:

1. All production code has migrated to `MainMenuV2`
2. At least one full release cycle has passed with deprecation warnings
3. Telemetry confirms zero usage of the deprecated class

### Migration Timeline

| Phase          | Status         | Description                        |
| -------------- | -------------- | ---------------------------------- |
| 1. Deprecation | ✅ Complete    | Warnings added, docs created       |
| 2. Migration   | 🔄 In Progress | Update consumers to MainMenuV2     |
| 3. Monitoring  | ⏳ Pending     | Monitor telemetry for legacy usage |
| 4. Archive     | ⏳ Pending     | Move MainMenu to legacy/           |
| 5. Removal     | ⏳ Pending     | Remove from codebase in 2.0.0      |

## Files to Archive

When the migration is complete, these files will be archived:

```
src/kaiju_guardians/ui/menus/main_menu.py
→ legacy/ui/menus/main_menu.py

tests/unit/ui/menus/test_main_menu__unit__v1.py
→ legacy/tests/ui/menus/test_main_menu__legacy__v1.py
```

## Archive Criteria

Before archiving, verify:

- [ ] Zero deprecation warning occurrences in production logs
- [ ] All internal code migrated to MainMenuV2
- [ ] No external dependencies on MainMenu
- [ ] Documentation updated to remove MainMenu references
- [ ] At least 30 days since last MainMenu instantiation in telemetry
