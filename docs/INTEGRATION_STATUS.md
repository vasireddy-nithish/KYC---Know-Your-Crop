# Integration status

The independent 6 December 2026 verification exercised the current integrated FastAPI app, both model pipelines, MySQL, and the stakeholder dashboard. Local port 8001 serves the corrected build. [Final verification report](FINAL_VERIFICATION_REPORT.md)

| Area | Verified status |
| --- | --- |
| Existing database | MySQL 8.0.46 and schema 3. 77 plants, 2,200 field samples, seven history records, and active administrator ID 1. |
| Account readiness | `/api/auth/status` reports `ready`. The installed database needs no further migration for this release. |
| Field and garden | Models, compatibility routes, seeded analyses, explainability and support warnings verified. |
| Dedicated QA database | All three live MySQL tests, rollback, migration idempotence, CRUD and role isolation verified. |
| Website and clients | Chrome and Newman passed. Public ngrok testing awaits the existing tunnel. |
| Sharing readiness | The template was sanitized after an exposed database credential was found. Authorized rotation remains pending. |

The existing schema was read-only throughout QA. The original source datasets, serving model artifacts and private configuration matched their baseline digests. See [the test report](TEST_REPORT.md) for counts and [the verification report](FINAL_VERIFICATION_REPORT.md) for the defect ledger and evidence.
