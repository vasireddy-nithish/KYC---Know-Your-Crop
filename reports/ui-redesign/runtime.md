> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# Runtime verification for the UI redesign

The installed FastAPI application stayed on `127.0.0.1:8001`. Reads of the existing `kyc` database used a read-only transaction. Mutating tests used a separate MySQL 8.0.46 process bound to `127.0.0.1:33316`, with randomly generated disposable credentials.

## Python and API results

| Check | Result |
| --- | --- |
| Dependency compatibility | `python -m pip check` reported no broken requirements. |
| Final full suite with isolated MySQL enabled | 68 passed, zero skips and two dependency deprecation warnings in 17.97 s. All three opt-in MySQL tests ran. |
| Exported Postman collection | Newman 6.2.3 ran 42 requests and 48 assertions with zero failures in 8.260 s. |
| Additional stakeholder collection | An in-memory Newman collection ran 23 requests and 30 assertions with zero failures in 5.986 s. |

The full suite covered field and garden predictions, validation, robustness, MySQL writes and rollback, owner-scoped history and four-role workflows. The only test warnings came from the OpenTelemetry import in FastAPI and the Starlette TestClient HTTP client.

Newman used the checked-in [Postman collection](../../KYC.postman_collection.json) and its existing scripts. Only the in-memory base URL and disposable sign-in values changed for the run. The extra run checked administrator monitoring and role changes, a seeded seven-feature field sensitivity result, farmer consent, officer note creation, editing and deletion, and denial of access after withdrawal.

Chrome used the app on port 8002 and the schema `kyc_redesign_browser_test`. Newman used an app on port 8022. Newman and pytest used `kyc_redesign_suite_test`. The launcher checked the connected schema, server port and MySQL user before starting fixture writes. Local database connection information, cookies and test passwords are excluded from this report.

## Existing application and database

The overview, field predictor, garden predictor, dashboard, Swagger and platform health endpoints all returned HTTP 200 on port 8001. `GET /api/auth/status` returned `ready`. `GET /api/database/health` returned `connected` with 77 plants and 2,200 field samples.

The four HTML responses and 16 local frontend assets matched their on-disk bytes. The Swagger route served successfully and OpenAPI exposed all 36 documented paths. The metadata endpoints supplied the four overview statistics of 22 crops, 77 plants, seven classifiers and 2,200 field samples.

Two additional local Uvicorn instances exercised the header's failure states in installed headless Chrome. With MySQL disabled, `/health` returned 200 with a disabled database and the visible badge read **Database disabled**. With MySQL authentication rejected by the disposable instance, `/health` returned 503 and the badge read **Status unavailable**.

| Existing data | Observed |
| --- | ---: |
| Garden plants | 77 |
| Field dataset samples | 2,200 |
| Field and garden prediction history entries | 3 field, 4 garden |
| Ranked recommendation rows | 23 |
| Owner-linked predictions | 1 |
| Migration markers | 3 |
| Active administrator matching ID 1 | 1 |

Two read-only snapshots covered the beginning and end of regression testing. For the plant catalogue, field samples, prediction history, ranked results, prediction owners and schema migrations, a SHA-256 comparison of every ordered row matched across the snapshots. The active administrator ID 1 matched the role and active-state check both times. Only aggregate results appear here.

After the final Chrome run, the temporary listeners on ports 8002, 8022, 8023, 8024 and 33316 were closed. The disposable test schemas, credentials, Chrome failure-state profiles and Newman installation were removed with their scratch directory. The original application on port 8001 and MySQL service on port 3306 retained their existing process IDs.
