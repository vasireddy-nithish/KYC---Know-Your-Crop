> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# Database, authentication, and ownership verification

## Existing database

PASS. The configured MySQL 8.0.46 database `kyc` authenticated as `kyc_app@127.0.0.1` on port 3306. The connection used TLS. Read-only queries found all 19 expected InnoDB tables, 19 primary keys, six additional unique constraints, 36 indexes, and 14 foreign-key constraints. The connection reported foreign-key checks enabled, and a metadata-driven anti-join over each foreign key found zero orphan rows.

Migration markers 1–3 matched the SHA-256 hashes of the source SQL after line-ending normalization as specified by the migration runner. The `dataset_imports` fingerprints matched the local source CSV bytes. All 2,200 field sample IDs, labels, and seven numeric values matched the CSV, with zero maximum numeric difference. All 77 garden records and their complete attributes matched the catalogue.

| Existing data observed | Count |
| --- | ---: |
| Field predictions | 3 |
| Garden recommendations | 4 |
| Owner-linked prediction entries | 1 |
| Ranked recommendation rows | 23 |
| Active administrator account with ID 1 | 1 |
| User profiles, growing profiles, and bookmarks | 0 each |
| Robustness rows, sensitivity rows, cases, advisory notes, and feedback | 0 each |
| Login sessions | 0 |

All four role definitions existed. The admin ID verification selected a count with a role and active-state predicate. The audit used read-only transactions and read-only HTTP requests for the existing schema. All variable row counts above describe the snapshot taken during the audit.

```text
GET /api/database/health 200 {"status":"connected","mode":"mysql","plants":77,"field_samples":2200}
GET /api/auth/status 200 {"status":"ready"}
GET /api/profile 401 {"detail":"Sign in to use this feature."}
GET /api/admin/overview 401 {"detail":"Sign in to use this feature."}
```

## Dedicated test database

PASS. The workspace tests used a separate MySQL instance on loopback port 33316 and an explicitly verified `kyc_review_test` schema. The suite covered migration idempotence, session expiry, stale cookie rejection, role assignment and revocation, repeated authorization checks, concurrent rate limiting, and rollback when a normalized insert fails after a prediction write. The read-only production snapshot and disposable mutation tests used different connections.

The separate CRUD audit loaded the current API through FastAPI TestClient, registered disposable accounts, and checked changes using parameterized read-only SQL after each API operation.

| Workflow | Independent evidence | Status |
| --- | --- | --- |
| Registration and login | Duplicate registration 409; public administrator and officer role registration 422; unknown account and incorrect password returned the same 401; valid sign-in and cookie reuse succeeded | PASS |
| Sessions | Verified the scrypt hash format and direct DB hash comparison for session and CSRF values. Missing CSRF returned 403. Logout removed the SQL session row. Reuse and expiration returned 401. Eight counted attempts triggered an HTTP 429 with the `Retry-After` header | PASS |
| Personal profile | Create 201, read and refreshed read 200, update 200, delete 204, then read returned an empty profile. SQL verified creation, actual changed display name, and deletion. Blank name rejected 422 | PASS |
| Growing profiles | Field and indoor, balcony, and terrace presets each passed create, read, update, and delete; SQL confirmed the changes. Another account’s reads, updates, and deletes returned 404. Invalid fields returned 422 | PASS |
| Prediction storage | Four successful requests made two accounts’ scoped histories grow from zero to four entries, with 13 ranking rows, two robustness rows, and seven field sensitivity rows | PASS |
| Field and garden bookmarks | Create, read, edit notes, and delete verified against SQL for both modules. Other account denied on all operations. Immutable snapshot remained identical after bookmark edits. Attempts to patch historical inputs returned 405 | PASS |
| Feedback | Create, read, update, and delete verified against SQL. Invalid edits returned 422, and another account’s reads, edits, and deletes returned 404 | PASS |
| Advisory notes and consent | Assigned officer read the field robustness case and wrote, read, updated, and deleted notes. The other officer received 404 and farmer could not write advisory notes. Consent withdrawal immediately returned 404 to the former recipient and cascaded the remaining note | PASS |
| Administration | Non-admin requests were rejected. Authorized role change invalidated the test account’s older session. Admin read aggregate health; role change verified directly in SQL | PASS |

## Confirmed defect and regression

**QA-DB-01 · Low severity · Workspace pagination.** With a signed-in disposable user on MySQL, `GET /api/profiles?offset=18446744073709551616` returned 503 and MySQL reported error 1064. The offset is larger than the MySQL unsigned integer maximum. The shared FastAPI query constraint accepted every nonnegative integer, so invalid pagination reached the SQL layer. The API now validates the MySQL limit in `api/accounts.py`. `tests/test_workspace.py::test_profile_page_offset_matches_mysql_unsigned_range` verifies that the maximum remains valid, the next value returns 422, and the invalid request never calls the workspace query. The real MySQL retest returned 200 at the maximum and 422 above it.

## Commands and safe output

```powershell
.\.venv\Scripts\python.exe -m database status
.\.venv\Scripts\python.exe -m database history-count
# In a shell scoped to the disposable schema and account
$env:KYC_DB_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_workspace.py
Get-Content -LiteralPath .qa-run/db-qa.py -Raw -Encoding utf8 | .\.venv\Scripts\python.exe -u -
```

The last command used disposable local scaffolding. The current automated regression suite retains the relevant API and database assertions. The independent read-only audit used queries of the following form.

```sql
START TRANSACTION READ ONLY;
SELECT VERSION(), DATABASE(), CURRENT_USER(), @@foreign_key_checks;
SHOW STATUS LIKE 'Ssl_cipher';
SELECT version, source_sha256 FROM schema_migrations ORDER BY version;
SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();
SELECT TABLE_NAME, CONSTRAINT_TYPE, COUNT(*)
FROM information_schema.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA=DATABASE()
GROUP BY TABLE_NAME, CONSTRAINT_TYPE;
SELECT dataset_name, source_sha256, row_count FROM dataset_imports;
SELECT module_name, action_name, COUNT(*) FROM prediction_history GROUP BY module_name, action_name;
SELECT COUNT(*) FROM users WHERE user_id=1 AND role_code='administrator' AND active;
ROLLBACK;
```

```text
Targeted workspace tests: 10 passed, 2 dependency deprecation warnings in 12.37s.
Migration checksums: 3 matched.
Referential integrity: 14 foreign keys checked, 0 orphan rows.
Prediction persistence: 0 to 4 owned history rows, 13 ranking rows, 2 robustness rows, 7 sensitivity rows.
```

Browser interaction evidence and the complete suite are recorded in the final verification report.
