# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`  
**Created**: [DATE]  
**Status**: Draft  
**Input**: User description: "$ARGUMENTS"

## User Scenarios & Testing _(mandatory)_

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - [Brief Title] (Priority: P1)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level. Highlight how the story preserves cooperative parity across 1–3 players.]

**Independent Test**: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]." Include deterministic seed/config toggles that make the test repeatable.]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level, referencing cooperative or solo fallback behaviors.]

**Independent Test**: [Describe how this can be tested independently, including any baseline telemetry artifacts that must be updated.]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level, noting any architecture integrations or performance impacts.]

**Independent Test**: [Describe how this can be tested independently, including instrumentation hooks or reports that confirm success.]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- How does the feature behave when players drop in/out mid-session or when only one hero is available?
- What happens when deterministic seeds/config toggles are missing or invalid?
- How does the system handle performance budget overruns or accessibility violations?

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"] while preserving cooperative parity for 1–3 players.
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"] and expose deterministic configuration/seed controls for QA.
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"] with DI-registered services and documented event contracts.
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"] and capture/update baseline telemetry under `reports/`.
- **FR-005**: System MUST [behavior, e.g., "log all security events"] while staying within the 60 FPS / 200 ms budgets unless explicit waivers are logged.

_Example of marking unclear requirements:_

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Key Entities _(include if feature involves data)_

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Players complete the cooperative scenario in under 5 minutes"]
- **SC-002**: [Measurable metric, e.g., "Feature maintains ≥ 60 FPS with ≤ 18 ms P95 frame time"]
- **SC-003**: [User satisfaction metric, e.g., "90% of players successfully complete the primary co-op task on first attempt"]
- **SC-004**: [Business/telemetry metric, e.g., "Baseline telemetry for this feature remains within ±5% of the recorded report"]
