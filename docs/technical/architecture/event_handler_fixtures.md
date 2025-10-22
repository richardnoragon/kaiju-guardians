# Event Handler Fixtures – Remediation Doubles

This guide documents the reusable event handler doubles that back the remediation plan. The fixtures replace bespoke test handlers with standardized implementations that satisfy dispatcher contracts and surface metadata to diagnostics tooling.

## Fixture Types

- **`SyncEventHandlerDouble`**: Inherits from `EventHandlerBase` and acknowledges events synchronously. Useful when exercising legacy dispatch paths or verifying metadata collection without the async scheduler.
- **`AsyncEventHandlerDouble`**: Extends the sync double with `handle_async` support and optional artificial delay. Designed for cooperative and telemetry scenarios that require async execution.
- **`EventHandlerMetadata`**: Dataclass encapsulating fixture identifiers, description, domains, tags, and version. Every double exposes metadata through `.metadata` for telemetry and validation scripts.

## Registry & Auto-Wiring

`HandlerDoubleRegistry` centralizes fixture definitions. When `EventDispatcher` is constructed through `EventSystemDIRegistration`, the registry automatically registers the sync and async doubles. Metadata captured during subscription flows through `EventDispatcher.get_handler_metadata()` and appears in dispatcher statistics for telemetry emitters.

```python
from kaiju_guardians.core.events.fixtures import HandlerDoubleRegistry
from kaiju_guardians.core.events.implementations.event_dispatcher import EventDispatcher

registry = HandlerDoubleRegistry()
default_handlers = registry.build_default_handlers()
dispatcher = EventDispatcher(default_handlers=default_handlers)
```

## Recording & Diagnostics

Both doubles support optional event recording. Call `.received_events` to inspect dispatch history and `.clear_events()` to reset state between tests. Metadata is immutable and always includes `fixture_id`, `description`, `domains`, `tags`, and `version` so diagnostics clients can reconcile handler provenance.

## Validation Workflow

`scripts/validation/scan_event_handler_fixtures.py` enforces the contract. The script imports candidate fixtures, instantiates them, and checks for:

- a usable `handler_name`
- an explicit `supports_async` attribute
- metadata provided as a dictionary matching the required keys

Run the command in strict mode to fail on violations:

```bash
python scripts/validation/scan_event_handler_fixtures.py --strict
```

Capture the JSON output under `reports/qa/2025-10-09/final/handler_validation.json` for auditors. Use the script’s `--waiver` switch to acknowledge third-party fixtures; waived entries are still reported but logged separately for the QA remediation checklist.

## Waiver Guidance

When validation reveals a third-party handler that cannot be modified, document the waiver in `reports/qa/2025-10-09/final/handler_validation_waivers.json` and reference the ticket in the remediation checklist. The CLI reads the waiver file and marks matching fixtures as waived while keeping them visible for reviewers.
