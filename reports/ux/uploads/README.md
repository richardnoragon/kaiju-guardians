# UX Upload Artifacts

Use this directory for payloads prepared for external delivery (analytics, portal updates, compliance reports).

- Accepted formats: `.json`, `.jsonl`, `.zip`, and checksum manifests (`SHA256SUMS`).
- Typical producers: telemetry batch uploader, feedback sync client, COPPA evidence exporter.
- Workflow: Files move from here to cloud storage after nightly CI; leave a `submitted_at` entry in accompanying manifest files.
- Privacy: Ensure guardian consent artifacts remain hashed and follow retention guidelines detailed in `docs/technical/privacy/coppa_compliance.md`.
