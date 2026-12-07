# Deferred wider-system test failures

Richard confirmed on 2026-10-02 that the milestone covers the **local campaign only**. Account and legacy multiplayer failures are tracked separately and are not acceptance gates for this local-campaign candidate. Those systems must not be advertised as validated by this release work.

These were observed on Linux/Python 3.14 with the dependencies recorded in [dependencies.txt](dependencies.txt). Runs stopped at 15 failures/errors, so the list is not exhaustive. No GitHub issues were created.

## Observed failures

- `FAILED tests/accounts/test_account_service.py::TestCreateAccount::test_create_account_logs_audit`
- `FAILED tests/accounts/test_account_service.py::TestUpdateAccount::test_update_logs_audit`
- `FAILED tests/accounts/test_account_service.py::TestDeleteAccount::test_delete_logs_audit`
- `FAILED tests/accounts/test_audit_model.py::TestAuditEntryValidate::test_validate_invalid_id_length`
- `FAILED tests/accounts/test_audit_model.py::TestAuditEntryValidate::test_validate_invalid_actor_id_length`
- `FAILED tests/accounts/test_audit_model.py::TestAuditEntryValidate::test_validate_invalid_target_id_length`
- `FAILED tests/accounts/test_audit_service.py::TestGetByEventType::test_get_by_event_type_success`
- `FAILED tests/accounts/test_audit_service.py::TestGetStatistics::test_get_statistics_success`
- `FAILED tests/accounts/test_json_audit_repository.py::TestJSONAuditRepositoryIndexes::test_indexes_update_on_log`
- `FAILED tests/accounts/test_json_audit_repository.py::TestJSONAuditRepositoryArchival::test_get_archive_files`
- `FAILED tests/accounts/test_json_audit_repository.py::TestJSONAuditRepositoryArchival::test_get_archive_count`
- `FAILED tests/accounts/test_json_audit_repository.py::TestJSONAuditRepositoryBulkOperations::test_delete_older_than`
- `FAILED tests/accounts/test_json_audit_repository.py::TestJSONAuditRepositoryUseCases::test_multi_instance_consistency`
- `FAILED tests/accounts/test_validators.py::TestSchemaValidator::test_validate_role_with_valid_data`
- `FAILED tests/accounts/test_validators.py::TestSchemaValidator::test_validate_achievement_with_valid_data`
- `FAILED tests/integration/p0/core/events/test_core_events_hybrid_integration__integration__v1.py::HybridEventSystemIntegrationTest::test_websocket_bridge_integration`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_1_player_solo_mode`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_2_player_cooperative`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_3_player_cooperative_max`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_deterministic_seed_behavior`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_performance_scalability[1]`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_performance_scalability[2]`
- `FAILED tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py::TestCooperativeAdapterParity::test_performance_scalability[3]`
- `FAILED tests/integration/p0/core/test_cooperative_drop_in_out_fallback__integration__v1.py::TestCooperativeDropInOutFallback::test_multiple_drop_in_out_cycles`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_create_and_host_session`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_lobby_ready_status`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_character_selection`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_chat_messaging`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_session_start`
- `ERROR tests/integration/p0/multiplayer/test_multiplayer_multiplayer_integration__integration__v1.py::TestMultiplayerIntegration::test_session_leave`

## Follow-up work

- Reconcile account audit model/service/repository behavior with its tests, including identifier validation and archival/index expectations.
- Review role and achievement schema fixture identifiers against current schemas.
- Diagnose legacy cooperative adapter initialization, determinism, scaling, and repeated join/leave behavior.
- Reconcile multiplayer configuration fixtures with the current validator before exercising network sessions.
- Run complete wider-system suites in their intended dependency environment after repairs.

Evidence: [account-heavy run](full_suite.txt), [non-account run](non_account_suite.txt). The script import collision, account-creation result fixture, and six combat failures from the prior report have been resolved; see [follow-up validation](README.md).
