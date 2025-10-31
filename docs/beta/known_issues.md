# UX Beta Known Issues & Workarounds

Last updated: 2025-10-31T18:07Z

## Quick Reference

| ID     | Area                         | Symptom                                                                                               | Workaround / Guidance                                                                                                                              | Telemetry & Logs                                                                                                                         |
| ------ | ---------------------------- | ----------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| KI-001 | Accessibility toggles        | Layering a colorblind filter with high contrast emits a caution warning.                              | Leave both toggles enabled if the player prefers the combination, then capture a high-contrast verification screenshot before closing the session. | `reports/ux/telemetry/test_run_events.log` → `combination_layered` events produced by `AccessibilityConflictResolver`.                   |
| KI-002 | Main menu navigation         | Selecting Story, Arcade, or Tutorial modes shows a placeholder modal instead of loading the activity. | Use ESC/back to return to the main menu. Document attempts in feedback submissions if a real flow is expected.                                     | Modal lifecycle logged as `placeholder_shown`/`placeholder_dismissed` in the UX telemetry event log.                                     |
| KI-003 | Temple of Titans zone polish | Zone still relies on placeholder art, silent ambience, and simple collision bounding boxes.           | Focus on puzzle logic and instrumentation. Capture screenshots for missing art/audio notes and attach them to feedback reports.                    | Manual observation only; reference zone playthrough notes in `docs/zones/temple_of_titans/temple_of_titans_guide.md` when filing issues. |

---

## KI-001 – Layered Accessibility Profiles Log Caution Events

**Scope**: Runtime accessibility toggles (`Settings → Accessibility`).  
**Symptoms**: When a tester enables both high contrast and any non-`OFF` colorblind mode, the conflict resolver records a cautionary warning even though the combination now remains active.  
**Impact**: None functionally; the warning is telemetry-only but should be reviewed during visual QA to ensure contrast ratios still meet expectations.  
**Evidence**: `reports/ux/telemetry/test_run_events.log` entries with `"event": "qa_matrix_suite"` → `"suite": "accessibility_runtime"` followed by resolver events named `combination_layered`.  
**Workaround**: Keep both toggles enabled if the tester prefers the layered configuration. Capture a screenshot after toggling (attach to feedback if visibility is reduced) and note the test timestamp so the caution entry can be cross-referenced.  
**Escalation Criteria**: Open a defect only if readability drops below WCAG AA or if the resolver disables one of the toggles unexpectedly.

---

## KI-002 – Story/Arcade/Tutorial Buttons Show Placeholder Dialogs

**Scope**: Main menu navigation buttons for Story, Arcade, and Tutorial.  
**Symptoms**: Selecting any of the three buttons displays a placeholder modal explaining that the loader is pending. The modal must be dismissed to return to the main menu.  
**Impact**: Blocks testers from entering those modes during this beta drop.  
**Telemetry Hooks**: Look for `placeholder_shown`, `callback_unhandled`, and `placeholder_dismissed` events in `reports/ux/telemetry/test_run_events.log`.  
**Workaround**: Press ESC or click the modal dismiss button to return to the menu. Capture feedback under category `ux_ui` if specific content is expected in the build.  
**Escalation Criteria**: Report only if the placeholder modal fails to appear, cannot be dismissed, or if the event log is missing the modal lifecycle entries.

---

## KI-003 – Temple of Titans Uses Placeholder Presentation

**Scope**: `Temple of Titans` beta zone (first playable environment).  
**Symptoms**: The zone renders colored placeholder geometry, lacks ambient audio, and uses simplified collision primitives. The limitations are documented in `docs/zones/temple_of_titans/temple_of_titans_guide.md` under "Known Issues & Future Improvements."  
**Impact**: Visual fidelity and immersion are reduced, but gameplay logic and puzzle flows remain testable.  
**Workaround**: Concentrate on validating puzzle logic, telemetry captures, and navigation performance. Attach screenshots or notes to feedback submissions if specific assets are missing or misleading.  
**Telemetry Hooks**: No automated alert exists; testers should manually reference timestamps in their reports. The zone manager still emits standard `zone_loaded`/`zone_unloaded` events, which can be correlated with tester notes.  
**Escalation Criteria**: File a regression only if gameplay blockers (e.g., incorrect collision or puzzle states) arise beyond the documented placeholders.
