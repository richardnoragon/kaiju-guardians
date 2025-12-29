# Crash Reporter Setup Guide

**Version**: 1.0  
**Created**: 2025-12-23  
**Phase**: 6.1 Beta Build Preparation  
**Author**: Kaiju Guardians Development Team

---

## Overview

This document describes the crash reporting system for Kaiju Guardians and how to configure it for beta testing. The system captures 100% of crashes with full context for debugging.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Game Client                               │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐    ┌─────────────────────────────────┐ │
│  │ CrashReporter       │───▶│ CrashReporterIntegration        │ │
│  │ Integration         │    │ - Game lifecycle hooks          │ │
│  │                     │    │ - Beta tester tracking          │ │
│  └─────────────────────┘    │ - Context collection            │ │
│           │                 └─────────────────────────────────┘ │
│           ▼                                                      │
│  ┌─────────────────────┐                                        │
│  │ EnhancedCrash       │                                        │
│  │ Reporter            │                                        │
│  │ - System info       │                                        │
│  │ - User actions      │                                        │
│  │ - Breadcrumbs       │                                        │
│  │ - Rate limiting     │                                        │
│  └─────────────────────┘                                        │
│           │                                                      │
│     ┌─────┴─────┐                                               │
│     ▼           ▼                                               │
│ ┌─────────┐ ┌─────────────┐                                     │
│ │ Local   │ │ Remote      │                                     │
│ │ Storage │ │ Service     │                                     │
│ │         │ │ (Sentry)    │                                     │
│ └─────────┘ └─────────────┘                                     │
└─────────────────────────────────────────────────────────────────┘
```

## Components

### CrashReporter (Base)

**Location**: `src/kaiju_guardians/core/crash_reporter.py`

Basic crash capture with:

- Stack traces
- User action history
- Local file storage

### EnhancedCrashReporter

**Location**: `src/kaiju_guardians/core/crash_reporter_enhanced.py`

Production features:

- System information collection
- Crash categorization
- Severity levels
- Fingerprinting for grouping
- Rate limiting
- Offline queue with retry
- GDPR/CCPA compliance

### CrashReporterIntegration

**Location**: `src/kaiju_guardians/core/crash_reporter_integration.py`

Game-aware integration:

- Game lifecycle hooks
- Gameplay state capture
- Performance metrics
- Beta tester tracking
- Signal handlers

## Configuration

### Configuration File

**Location**: `config/crash_reporter.json`

```json
{
  "service": "local_only",
  "service_dsn": "",
  "service_environment": "beta",
  "game_version": "0.1.0",
  "build_channel": "beta",
  "build_number": "",
  "build_date": "",
  "collect_system_info": true,
  "collect_user_actions": true,
  "collect_breadcrumbs": true,
  "anonymize_paths": true,
  "max_action_history": 10,
  "max_breadcrumbs": 100,
  "max_reports_per_minute": 5,
  "max_reports_per_session": 50,
  "output_dir": "reports/crashes",
  "enabled": true,
  "beta_tester_id": "",
  "session_id": "",
  "include_gameplay_state": true,
  "include_performance_metrics": true
}
```

### Configuration Options

| Option                    | Type   | Default           | Description                                                           |
| ------------------------- | ------ | ----------------- | --------------------------------------------------------------------- |
| `service`                 | string | `local_only`      | Backend service: `none`, `sentry`, `bugsnag`, `rollbar`, `local_only` |
| `service_dsn`             | string | `""`              | Service connection string                                             |
| `service_environment`     | string | `beta`            | Environment tag                                                       |
| `game_version`            | string | `0.1.0`           | Current game version                                                  |
| `build_channel`           | string | `beta`            | Build channel                                                         |
| `collect_system_info`     | bool   | `true`            | Collect OS/hardware info                                              |
| `collect_user_actions`    | bool   | `true`            | Track user actions                                                    |
| `collect_breadcrumbs`     | bool   | `true`            | Capture event trail                                                   |
| `anonymize_paths`         | bool   | `true`            | Redact file paths                                                     |
| `max_action_history`      | int    | `10`              | Actions to store                                                      |
| `max_breadcrumbs`         | int    | `100`             | Breadcrumbs to store                                                  |
| `max_reports_per_minute`  | int    | `5`               | Rate limit per minute                                                 |
| `max_reports_per_session` | int    | `50`              | Rate limit per session                                                |
| `output_dir`              | string | `reports/crashes` | Local storage path                                                    |
| `enabled`                 | bool   | `true`            | Enable/disable reporting                                              |

## Usage

### Basic Integration

```python
from kaiju_guardians.core.crash_reporter_integration import (
    create_crash_reporter_integration,
    create_beta_crash_reporter,
)

# For production
reporter = create_crash_reporter_integration(
    game_version="0.1.0",
    build_channel="beta",
    sentry_dsn="https://...",
)

# For beta testing
reporter = create_beta_crash_reporter(
    tester_id="beta_tester_123",
    game_version="0.1.0",
    build_number="20251223.1430",
)

# Initialize
if reporter.initialize():
    print("Crash reporter ready")
```

### Recording User Actions

```python
# Record user actions
reporter.record_action("start_game", metadata={"mode": "single_player"})
reporter.record_action("select_character", metadata={"character": "godzilla"})
reporter.record_action("enter_zone", metadata={"zone": "temple_of_titans"})
```

### Adding Breadcrumbs

```python
# Add breadcrumbs for navigation trail
reporter.add_breadcrumb(
    "Menu opened",
    category="ui",
    level="info",
    data={"menu_name": "settings"}
)

reporter.add_breadcrumb(
    "Combat started",
    category="gameplay",
    level="info",
    data={"enemy_count": 3}
)
```

### Game Lifecycle Hooks

```python
# Integrate with game events
reporter.on_game_start("single_player", ["godzilla"])
reporter.on_zone_enter("temple_of_titans", "level_1")
reporter.on_checkpoint_reached("checkpoint_3")
reporter.on_combat_start(5, ["grunt", "boss"])
reporter.on_settings_changed("volume", 0.5, 0.8)
reporter.on_menu_opened("pause_menu")
```

### Manual Crash Capture

```python
try:
    risky_operation()
except Exception as exc:
    report = reporter.capture_exception(
        exc,
        context={"custom": "data"},
        severity=CrashSeverity.HIGH,
        category=CrashCategory.GAMEPLAY,
    )
    if report:
        print(f"Crash captured: {report.report_id}")
```

### Beta Tester Setup

```python
# Set beta tester information
reporter.set_beta_tester(
    tester_id="beta_123",
    cohort="alpha",
    platform="windows",
)

# Link to feedback
reporter.set_feedback_correlation_id("feedback_session_456")
```

## Crash Report Format

### Report Structure

```json
{
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "occurred_at": "2025-12-23T14:30:00Z",
  "exception_type": "ValueError",
  "message": "Invalid game state",
  "stack_trace": "Traceback (most recent call last):\n...",
  "user_actions": [
    {"action": "select_character", "metadata": {"character": "godzilla"}, "timestamp": "..."}
  ],
  "context": {
    "gameplay": {
      "current_zone": "temple_of_titans",
      "player_characters": ["godzilla"],
      "difficulty_level": "normal"
    },
    "performance": {
      "fps_current": 58.2,
      "memory_usage_mb": 256.4
    }
  },
  "system_info": {
    "os_name": "Windows",
    "os_version": "10.0.19041",
    "python_version": "3.11.0",
    "pygame_version": "2.5.0",
    "display_resolution": "1920x1080",
    "available_memory_mb": 8192
  },
  "severity": "high",
  "category": "gameplay",
  "fingerprint": "abc123def456",
  "breadcrumbs": [...],
  "tags": {
    "beta_tester_id": "beta_123",
    "build_number": "20251223.1430"
  }
}
```

### Severity Levels

| Level      | Description              | Examples                         |
| ---------- | ------------------------ | -------------------------------- |
| `critical` | Game-breaking, data loss | Memory overflow, save corruption |
| `high`     | Major feature broken     | Combat broken, can't progress    |
| `medium`   | Feature partially broken | UI glitch, audio issue           |
| `low`      | Minor issue              | Visual glitch                    |
| `info`     | Informational only       | Debug messages                   |

### Categories

| Category     | Description                |
| ------------ | -------------------------- |
| `rendering`  | Graphics/display issues    |
| `audio`      | Sound/music problems       |
| `input`      | Controller/keyboard issues |
| `networking` | Connection problems        |
| `save_load`  | Save/load failures         |
| `gameplay`   | Game logic errors          |
| `ui`         | User interface bugs        |
| `memory`     | Memory issues              |
| `startup`    | Initialization failures    |
| `shutdown`   | Exit problems              |

## Privacy & Compliance

### Data Collected

✅ **Collected (Anonymized)**:

- Exception type and message
- Stack trace (paths anonymized)
- System info (OS, RAM, GPU)
- Game state (zone, character)
- User actions (action names only)
- Session duration

❌ **NOT Collected**:

- Personal identity information
- Real usernames
- File contents
- IP addresses (not logged)
- Keystrokes or passwords

### Anonymization

All file paths are automatically anonymized:

```
# Before
C:\Users\JohnDoe\kaiju-guardians\src\game.py

# After
[REDACTED]\kaiju-guardians\src\game.py
```

### Rate Limiting

Prevents spam/abuse:

- 5 reports per minute maximum
- 50 reports per session maximum
- Automatic backoff on failures

### User Control

Users can opt out via settings:

```json
{
  "enabled": false
}
```

## Remote Service Setup

### Sentry.io

1. Create Sentry account at https://sentry.io
2. Create new project (Python)
3. Copy DSN from project settings
4. Update configuration:

```json
{
  "service": "sentry",
  "service_dsn": "https://abc123@o123456.ingest.sentry.io/123456",
  "service_environment": "beta"
}
```

### BugSnag

1. Create BugSnag account
2. Create new project
3. Get API key
4. Update configuration:

```json
{
  "service": "bugsnag",
  "service_dsn": "your-api-key-here"
}
```

### Rollbar

1. Create Rollbar account
2. Create new project
3. Get access token
4. Update configuration:

```json
{
  "service": "rollbar",
  "service_dsn": "your-access-token"
}
```

## Monitoring & Analytics

### Get Statistics

```python
stats = reporter.get_statistics()
print(f"Crashes this session: {stats['crash_count']}")
print(f"Session duration: {stats['session_duration']}s")
print(f"By severity: {stats['by_severity']}")
print(f"By category: {stats['by_category']}")
```

### Event History

```python
events = reporter.get_event_history()
for event in events:
    print(f"{event['timestamp']}: {event['name']}")
```

## Troubleshooting

### Reports Not Generating

1. Check `enabled: true` in config
2. Verify write permissions for `reports/crashes/`
3. Check rate limits not exceeded
4. Review logs for errors

### Remote Upload Failing

1. Verify DSN is correct
2. Check network connectivity
3. Reports queue locally for retry
4. Check service status page

### Performance Impact

The crash reporter is designed for minimal impact:

- Async write operations
- Rate limiting prevents spam
- Lazy initialization of optional features

## Testing

### Trigger Test Crash

```python
# In development only
reporter.capture_message(
    "Test crash report",
    severity=CrashSeverity.INFO,
    category=CrashCategory.UNKNOWN,
)
```

### Verify Report

Check `reports/crashes/` for generated JSON file with all expected fields.

---

## Support

For issues with crash reporting:

- GitHub: https://github.com/richardnoragon/kaiju-guardians/issues
- Tag issues with `crash-reporter`

---

_Last Updated: 2025-12-23_
