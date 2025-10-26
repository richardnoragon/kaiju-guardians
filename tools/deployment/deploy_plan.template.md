# UX Beta Deployment Plan Template

- **Release Channel:** ux-beta
- **Build Manifest:** tools/build/build_manifest.template.yaml
- **Target Environments:** staging, production (beta subset)
- **Approvals Required:** UX lead, QA lead, LiveOps manager
- **Verification Steps:**
  1. Run `python scripts/validation/validate_all.py`
  2. Execute `python -m pytest tests/integration/ux -k ux_beta`
  3. Upload package to staging CDN and verify telemetry ingestion.
- **Rollback Procedure:** Documented in `docs/technical/deployment/rollback_strategy.md`.
