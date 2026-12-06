# KYC final verification report

Independent QA performed on 6 December 2026 in the supplied Windows workspace. Status meanings are **PASS** for independently verified, **FAIL** for executed and unsuccessful, **BLOCKED** for an unavailable dependency or authorization, **NOT TESTED** for checks never run, and **MANUAL REVIEW** for human assessment.

## 1. Executive summary

**PASS** for local application verification. The final suite passed **68 of 68** tests with isolated live MySQL enabled. Chrome verified all four roles, CRUD, both model tools, and responsive layouts. Newman passed all 42 requests in the exported collection and a separate 23-request role workflow. The existing database and deployed model artifacts were preserved.

**BLOCKED** for unconditional submission or public use with the installed credential. QA found the active MySQL password in the shareable template and removed it. Authorized rotation of the exposed password remains pending. Live ngrok checks are separate and were blocked by the stopped agent.

## 2. Environment

**PASS.** Windows x64, Python 3.14.6, FastAPI 0.165.0, scikit-learn 1.8.0, MySQL 8.0.46, and Connector/Python 9.7.0. `pip check` passed. The initial port 8001 listener exited before the HTTP probe. After confirming the port was free, `start.bat` started the current KYC app. The final listener serves the corrected build at `http://127.0.0.1:8001/` with 36 documented API paths. Both modules, dashboard, Swagger and OpenAPI responded. The workspace had no Git metadata.

## 3. Existing database

**PASS.** Read-only audit confirmed `kyc`, `kyc_app@127.0.0.1`, TLS, 19 InnoDB tables with primary keys, six extra unique constraints, 36 indexes, 14 foreign keys, and zero orphans. All three migration checksums and both dataset fingerprints matched. All 77 complete catalogue records and all 2,200 field rows matched the source data. The seven pre-existing predictions remained three field and four garden records. One owner link, 23 ranking rows, all four role definitions and active admin ID 1 were confirmed. No private record contents were copied into this report. [Database evidence](../reports/verification/database.md)

## 4. Migrations

**PASS.** Fresh setup produced schema 3 on the separate loopback MySQL instance. Another disposable schema started from the original table definitions with one synthetic historic entry. Two migration runs and a repeat initialization retained the complete original test entry and both dataset counts. The existing `kyc` schema was accessed read-only.

## 5. CRUD and immutable history

**PASS.** Personal profiles, field presets, indoor/balcony/terrace presets, field and garden bookmarks, feedback and advisory notes passed create, read, update, and delete in the applicable browser and API workflows. Browser reloads showed persisted state; SQL confirmed writes and deletions. Canceled deletion preserved the record. Cross-account reads, edits and deletions were denied. Bookmark label changes preserved the prediction snapshot, and rewriting the historical input returned 405. [CRUD evidence](../reports/verification/database.md)

## 6. Authentication

**PASS.** Duplicate registration returned 409. Invalid credentials, wrong passwords and unknown accounts received safe 401 responses. Verified salted scrypt hashes, session and CSRF fingerprints, cookie reuse after refresh, expiry, logout and invalidation. The account throttle returned 429 with Retry-After. Signed-in writes without the matching CSRF header returned 403. [Authentication evidence](../reports/verification/database.md)

## 7. Authorization

**PASS.** Guest access to private endpoints returned 401. Public signup rejected the administrator and officer roles. Direct requests with other users' IDs failed. The farmer controlled case sharing, and revocation immediately removed officer access. Administrative role changes invalidated the affected session. [Authorization evidence](../reports/verification/database.md)

## 8. Farmer

**PASS.** Registered and signed in as a disposable farmer, entered seven measurements, viewed three ranked crops and local explanations, executed robustness and one-at-a-time sensitivity, and observed a low-support warning. Verified saved field profile CRUD, bookmark CRUD, private history and explicit sharing. [Farmer screenshot](../reports/verification/screenshots/04-farmer.png)

## 9. Home gardener

**PASS.** Registered and signed in as a disposable gardener and exercised indoor, balcony and terrace profiles. Verified catalogue search, plant requirements, pet and child safety filters, pot validation, recommendations and robustness. Edited and reopened a stored preset, generated a recommendation, and verified private history and bookmarks. [Gardener screenshot](../reports/verification/screenshots/05-gardener.png)

## 10. Extension officer

**PASS.** Administrator assignment enabled the officer dashboard. The officer opened two explicitly shared cases, compared measurements and rankings, inspected unfamiliar-input warnings, and created, edited and deleted notes across refresh. An unrelated officer was denied, and consent withdrawal resulted in 404. A reproduced asynchronous case-switch defect was corrected and retested. [Officer screenshot](../reports/verification/screenshots/06-officer.png)

## 11. Administrator

**PASS.** A disposable administrator signed in, reviewed service and database health, import information, model metadata and aggregate usage, and assigned an officer role. Ordinary users could not open the admin API. The installed administrator account stayed active. [Administrator screenshot](../reports/verification/screenshots/07-administrator.png)

## 12. Field model

**PASS.** The active field notebook reproduced all seven classifiers, the selected model bundle, comparison metrics, confusion matrix and importance reports in an isolated copy. Verified the 22 balanced classes, ordered features, disjoint stratified 1,320/440/440 partitions and training-fold preprocessing. Random Forest won training CV with **0.996964 macro F1** and classified **438/440** holdout examples correctly. The untouched deployment bundle independently reproduced the predictions. Global permutation importance and all seven local median replacements matched. [ML evidence](../reports/verification/ml.md)

## 13. Garden model

**PASS.** Both notebooks reproduced the candidate comparison, feature importance, and robustness. All 450 synthetic profiles stayed within single grouped splits. The deployed model reproduced **0.99743744 held-out average precision** on 6,930 synthetic labels. Catalogue, growing condition margins, safety filters and MySQL persistence passed. Real-world plant growth requires independent outcome data. [ML evidence](../reports/verification/ml.md)

## 14. Robustness and sensitivity

**PASS.** Independently regenerated trial draws, top-one retention, top-three overlap, switching frequencies, score spread and sensitivity endpoints. Verified individual and simultaneous modes. Each table row uses 250 trials and seed 42.

| Scenario | Observed lead crop | Lead retained | Within training support |
| --- | --- | ---: | ---: |
| Familiar and stable | Rice | 234/250 | 250/250 |
| Familiar and unstable | Maize | 106/250 | 250/250 |
| Unfamiliar and stable | Chickpea | 250/250 | 0/250 |
| Unfamiliar and unstable | Cotton | 140/250 | 19/250 |

The unfamiliar examples displayed warnings even with a high retention rate. Both garden reference cases reproduced their observed 22% and 18% top-one retention. MySQL stored robustness summaries and seven field sensitivity rows on the tested run. [ML evidence](../reports/verification/ml.md)

## 15. Invalid and unfamiliar inputs

**PASS.** All 41 invalid field probes returned 422, including negative nutrients and rainfall, out-of-range humidity and pH, extreme temperature or rainfall, missing and invalid types, NaN and infinity. Valid range-outside and multivariate unfamiliar inputs returned rankings with explicit support warnings. Garden boolean numeric values now return 422. [ML evidence](../reports/verification/ml.md)

## 16. Browser

**PASS.** Chrome 158 exercised all pages at 320, 768 and 1280 px. All 12 responsive page checks passed. Keyboard skip links, form labels, status and errors, charts, persistent sessions, favicon, CSS, scripts, and Swagger passed. Current stylesheet returned 200 and 304, and legacy CSS matched its content. The final browser run logged zero unexpected local HTTP failures and JavaScript errors. [Browser log, harness and eight screenshots](../reports/verification/browser.md)

## 17. Automated suite

| Run | Collected | Passed | Failed | Skipped | Expected failures | Execution errors | Duration | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Original default baseline | 60 | 57 | 0 | 3 | 0 | 0 | 6.49 s | PASS |
| Final default | 68 | 65 | 0 | 3 | 0 | 0 | 9.63 s | PASS |
| Final with live MySQL | 68 | 68 | 0 | 0 | 0 | 0 | 21.52 s | PASS |

Three default skips require explicit isolated MySQL opt-in. Two dependency deprecation warnings appeared, from OpenTelemetry and the Starlette TestClient integration. Eight new pytest cases cover confirmed validation and credential-template defects. A separate Chrome regression covers the officer race.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
# Separate shell scoped to loopback MySQL port 33316 and the disposable schema
$env:KYC_DB_NAME = 'kyc_legacy_test'
$env:KYC_DB_LIVE_TEST_NAME = 'kyc_legacy_test'
$env:KYC_DB_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.qa-run/pytest-verified-live
```

## 18. Live MySQL

**PASS.** All three opt-in tests passed on the isolated instance. The independent SQL-backed CRUD run observed four new owned history rows, 13 ranked results, two robustness records and seven field sensitivity records. A forced insert failure rolled back the transaction and left no partial record. Registration, session, rollback, and concurrent throttle assertions ran against disposable data. Final read-only recheck preserved the seven installed history records and administrator ID 1. [Database evidence](../reports/verification/database.md)

## 19. Postman collection

**PASS** via Newman 6.2.3. The initial actual Newman run exposed 17 failing assertions after successful login. The corrected export passed 42 requests and 48 assertions. A separate 23-request role run passed 30 assertions for officer consent and advisory notes, admin operations, role boundaries, and field sensitivity. The checked-in export contained no password or active session token. Postman Desktop was **NOT TESTED**. [Newman evidence](../reports/verification/execution.md)

## 20. Public deployment

**BLOCKED.** ngrok 3.39.11 was installed and its configuration check passed. The agent was stopped, port 4040 was closed, and the config had no explicit endpoint or named tunnel. Public HTTPS, homepage, assets and cookie delivery could not be exercised. The existing domain and token were preserved. To restore the assigned development domain, use `ngrok http 8001 --inspect=false`. For an explicit domain, add `--url` with the exact existing HTTPS URL. [Deployment evidence](../reports/verification/execution.md)

## 21. Portability

**PASS** for a clean Windows environment on the same machine. Downloaded pinned wheels into a new environment and ran setup, dependency checks, notebook kernel setup, and both inference endpoints in offline mode. Verified missing credentials return `503 invalid_credentials`. `start.bat` and direct Python startup passed. Windows rejected the downloaded unsigned PowerShell launcher under RemoteSigned on this host, so that launch is **BLOCKED**; its syntax check passed. The Windows policy and working virtual environment were preserved. A different physical machine and macOS are **NOT TESTED**. [Portability evidence](../reports/verification/execution.md)

## 22. Security findings

- **PASS** for local role, ownership, session, CSRF, throttle, rollback and safe-error regressions.
- **BLOCKED** for closing the exposed-password incident. The active password had been placed in `.env.example`, and the initial file-inspection output showed it. The template was cleared and retested. Treat that password and any earlier template copies as exposed. An authorized administrator must rotate it and update the private configuration before sharing or publicly exposing the project. This QA preserved the existing `.env` and account credentials.
- **MANUAL REVIEW** for host-level MySQL reachability. The original MySQL service listened on all local interfaces during QA. Firewall reachability from other devices was not measured. The app uses its loopback connection and the ngrok command in this report forwards the application port.

## 23. Confirmed defects

| ID | Severity | Reproduction and expected behaviour | Corrective files and verified result |
| --- | --- | --- | --- |
| QA-SEC-01 | High | Read the shareable environment example. Its password matched the live setting. A shared template must leave that field empty. | Cleared `.env.example` and added the invariant test in `tests/test_application.py`. A shareable-file scan found zero remaining plaintext matches. Active rotation remains blocked. |
| QA-SEC-02 | Low | Send an extra caller-chosen input key to account login. The HTTP 422 response reflected the key in its location. Error metadata should omit caller-provided names. | `api_errors.py` removes the extra-field location leaf. The new application test verified the same 422 with a safe body location. |
| QA-CLIENT-01 | Medium | Run the 42-request export through Newman. Sign-in returned 200, then subsequent writes failed CSRF; detail requests could fall back to a list. | `KYC.postman_collection.json` reads the proper cookie jar and checks resolved IDs. Newman passed all 48 assertions afterward. |
| QA-DB-01 | Low | Request a workspace page offset above MySQL's maximum. It previously reached SQL and returned 503. The API should reject it as invalid input. | Bounded offsets in `api/accounts.py`. New workspace regression passed and live MySQL returned 422 above the maximum. |
| ML-QA-01 | Medium | Send boolean temperature or month to either garden write endpoint. Pydantic coerced them and returned 200. Numeric measurements require numbers. | Added a pre-validation check in `kyc_core.py`. Four garden regression cases return 422. |
| ML-QA-02 | Low | Send an unsupported field perturbation key. Validation echoed the caller-provided key. The response should describe the supported inputs. | `api/field.py` rejects unsupported keys before nested parsing. The field regression verified a safe 422. |
| QA-UI-01 | Medium | Delay case A in Chrome and select case B. The older response replaced case B and left the wrong note form active. The selected case must control the editor. | `web/dashboard.js` guards request order and removes the previous form during loading. Chrome reproduced the failure and passed the delayed-response regression after correction. |

## 24. Files changed and evidence

- The configuration and client changes are in `.env.example`, `.gitignore`, and `KYC.postman_collection.json`.
- The application changes are in `api_errors.py`, `api/accounts.py`, `api/field.py`, `kyc_core.py`, and `web/dashboard.js`.
- The regression changes are in `tests/test_application.py`, `tests/test_field_research.py`, `tests/test_project.py`, and `tests/test_workspace.py`.
- The updated guides are `README.md`, `MYSQL_SETUP.md`, `INTEGRATION_STATUS.md`, `TEST_REPORT.md`, `FINAL_REVIEW_CHECKLIST.md`, and this report.
- Separate files record the [browser](../reports/verification/browser.md), [database](../reports/verification/database.md), [ML](../reports/verification/ml.md), and [execution](../reports/verification/execution.md) checks. The browser evidence links the runnable harness, its log and all redacted screenshots.

## 25. Official 40-mark rubric

| Criterion | Potential marks | Verified evidence | Human assessment |
| --- | ---: | --- | --- |
| Presentation | 5 | Problem statement, architecture, methods, stack, slide outline and demo sequence are documented. | MANUAL REVIEW for slide quality, clarity, delivery and demonstration readiness. |
| Code execution | 20 | Integrated site and modules ran. Reproduced training, error handling and the full test suite. Source paths and execution flow are in the architecture guide. | MANUAL REVIEW for individual source explanation and execution-flow understanding. |
| Database design | 5 | MySQL schema, normalized ownership and case relationships, referential integrity, CRUD, and transactional persistence verified. | Evaluator assesses design and explanation. |
| Stakeholder usage | 5 | All four verified role workflows and representative browser accessibility checks have evidence. | MANUAL REVIEW for broader user usability and real-world applicability. |
| Innovation | 5 | Verified global and local explanation, sensitivity, stability, support warnings, and scoped officer collaboration. | MANUAL REVIEW for novelty, impact, and future scalability. |

The official form lists a possible five-mark deduction for a basic input-and-prediction-only project. The demo shows the additional functionality. Marks are determined by the evaluators. [Architecture](ARCHITECTURE.md) · [Rubric checklist](FINAL_REVIEW_CHECKLIST.md) · [Viva guide](VIVA_GUIDE.md)

## 26. Remaining limitations

- Authorized password rotation and verification of the installed configuration are required before distribution or public use.
- The public endpoint, Postman Desktop, second browser engine, screen reader, macOS and a physical teammate installation were unverified.
- Field holdout performance is measured on the supplied dataset. Garden accuracy measures synthetic-rule agreement. Independent farming and cultivation outcomes are unavailable.

## 27. Readiness verdict

**PASS** for the local technical demonstration following the documented commands. **BLOCKED** for unconditional submission readiness until authorized credential rotation closes the high-severity finding. Public deployment and presentation delivery have separate statuses. The corrected local server is available at `http://127.0.0.1:8001/`.
