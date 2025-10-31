# COPPA Compliance – Guardian Consent Policies

## Overview

This document records the policies and operational procedures that keep the
Kaiju Guardians beta program compliant with COPPA regulations. The focus areas
cover age-gate enforcement, guardian consent verification, evidence retention,
revocation handling, and audit readiness.

## Age-Gate and Enrollment

- Birth year is collected at beta sign-up. Records mapped to the `under_13` age
  band are automatically routed to the guardian verification pipeline before
  account activation.
- Enrollment remains in `pending_consent` until a guardian completes the
  verification challenge. Gameplay, telemetry export, and feedback submission
  are blocked for testers without active consent.
- Testers in the `13_15` age band are monitored for optional guardian consent
  requirements driven by regional policies; the enrollment service supports
  manual escalation when needed.

## Guardian Verification Workflow

- Guardian invitations can be sent via email (default) or SMS. Each request
  contains a unique token and expires after seven days unless renewed.
- Approved responses write hashed artifacts to
  `reports/ux/uploads/coppa/guardian_consents/` and log the UTC timestamp of
  receipt.
- Evidence payloads hash guardian identity, contact, signature payloads, and
  challenge responses with SHA-256; metadata string fields are also hashed to
  avoid storing raw PII.
- Integration tests ensure hashed payload expectations and UTC timestamps remain
  stable (`python -m pytest tests/unit/p0/beta/test_beta_enrollment_service__unit__v1.py -q` and `python -m pytest tests/integration/beta/test_consent_pipeline__integration__v1.py -q`).

## Retention Policy

- Approved guardian consent artifacts are retained for **five years** from the
  most recent approval timestamp or until the tester permanently withdraws,
  whichever comes first.
- When a tester transitions to the `16_plus` age band during the beta, the
  artifact is kept until the end of the current beta cycle (maximum 12 months)
  before being purged.
- Consent artifacts are stored solely on project-controlled storage under the
  `reports/ux/uploads/coppa/guardian_consents/` hierarchy and are excluded from
  build packages and synced repositories.

## Revocation and Expiry

- Guardians may submit revocation requests through the beta portal or via the
  support contact listed in onboarding materials. Revocation immediately:
  - Marks the tester as `withdrawn`.
  - Expires the active consent snapshot.
  - Moves artifacts into a quarantine state pending deletion.
- Expired or revoked artifacts are deleted within **72 hours** of revocation.
  Log entries recording deletion operations are stored in
  `reports/ux/uploads/coppa/deletion_logs/`.
- Consent automatically expires every 12 months. Renewals follow the same
  verification process and write a new artifact alongside an audit trail.

## Audit Procedures

- Quarterly audits sample at least 10% of active under-13 testers to confirm
  that:
  - Evidence artifacts exist and match the retention policy.
  - Enrollment states are consistent between gameplay services and the beta
    portal.
  - Deletion logs are complete for recently revoked testers.
- Audit results are compiled into `reports/ux/audits/coppa_quarterly_YYYYMM.csv`
  and reviewed by the compliance lead.
- Incident reports for missing artifacts or stale consent statuses must be
  filed within two business days and tracked in the task backlog.

## Responsibilities

- **Compliance Lead**: Oversees policy adherence, approves revocation requests,
  and signs off on audit reports.
- **Backend/Tools Team**: Maintains the verification service, storage
  locations, and automated deletion jobs.
- **Support Team**: Handles guardian communications, verifies identity for
  revocation requests, and escalates anomalies.

## References

- `specs/002-ux-beta-readiness/spec.md` FR-009 – COPPA-Grade Guardian Consent.
- `specs/002-ux-beta-readiness/data-model.md` – `BetaTesterRecord` schema.
- `specs/002-ux-beta-readiness/plan.md` – Consent Flow Update status log.
