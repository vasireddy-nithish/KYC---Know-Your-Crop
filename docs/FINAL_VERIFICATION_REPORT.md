# KYC implementation report

## Seven approved changes

| Change | Implementation | Verification |
| --- | --- | --- |
| 1. Public access | Removed account routing, session dependencies, password and cookie operations, the dashboard and private CRUD. The shared header now checks model/database health. Fresh schema installation omits account tables. | Home and forms open directly. Removed account and admin routes return 404. Existing database deletion was outside this migration. |
| 2. Common histories | Both prediction handlers call one transactional writer. Two module-specific GET endpoints serve separate history pages. They return the latest 50 records with public input fields, UTC time, leading recommendation and score. | Real MySQL returned rice and Mint in their respective histories. Reading history left counts unchanged. Empty, rollback, offline, privacy and failure paths were checked. |
| 3. Plant Catalogue | Moved the search form to /plant-catalogue. A shared plant-detail renderer serves both catalogue results and garden recommendations. The original search API, catalogue data and algorithm continue to supply the results. | Browser search for Mentha returned a selectable record with requirements. Common-name lookup, missing plant and database drift were also tested. |
| 4. Retire deployed Stability Analysis | Removed its navigation, forms, request schemas, routes, result renderers and database writes. Kept offline perturbation, support and evaluation code. | Removed endpoints return 404. Both offline perturbation tests and the full garden evaluation notebook ran successfully. |
| 5. Preserve Model Insights | Kept the field and garden metadata endpoints, charts, model comparison tables, descriptions and confusion matrix. Both views retain their original URLs. | Both metadata payloads matched baseline exactly. Chrome rendered each view, its chart and model selector at desktop and mobile widths. |
| 6. Correct model controls | Inspection found the model-labelled links inside the shared predictor documents, intended for switching between Insights views. They now enter the DOM only when Insights is selected and are removed on return to prediction. They retain their original labels and destinations within Insights. | Chrome found no model-switch navigation on either predictor and found it on both Insights views. |
| 7. Improve Overview | Revised the introductory copy, hero spacing and colour, statistics cards and feature links. The overview includes catalogue search, model evaluation and both histories. All counts are read from model metadata. | Chrome loaded 2,200 samples from the API and checked both viewport sizes. The metadata contains 22 field crops, 77 plants and 7 field classifiers. Existing illustrations were reused. The Swagger destination now shares the sidebar and breadcrumb. |

## Code simplification and removed functions

| Before | After | Reason |
| --- | --- | --- |
| save_prediction checked schema versions, locked a prediction author and session, and branched for robustness, sensitivity and ranked results. | One transaction inserts the snapshot, collects the module's ranked rows in an explicit loop and commits once. | Students can trace exactly which rows one submission creates. |
| Field submit dispatched either prediction or perturbation requests using a supplied rendering callback. Garden run accepted a robustness flag controlling its URL, output panel and renderer. | predictField and recommendPlants each read one form, call one prediction endpoint and render one result. | The function names now describe the operation performed by the button. |
| The garden handler called recommend inside annotate_support. | The handler computes ranked_plants and then passes it to annotate_support. | Both model steps can be inspected independently. |
| The form reader mapped each input to a pair, then constructed an object from the pairs. | A loop reads each checkbox, select or numeric measurement into a named field. | Blank pH and boolean options are explicit. |
| Layout fetched identity, profile and account readiness. Predictions also looked up saved profiles. | Navigation is built from the public destination list. One platform health request sets the status badge. | No identity is required to use the application. |

Removed functions include loadAccount, setAccount, signOut, csrfToken, loadProfile, resultActions, renderRobustness, loadSensitivityExamples, lock_prediction_author and the retired stability endpoint handlers. The process-wide error counter served the former administrator overview. Sanitized database and validation responses remain. All 21 direct packages retain runtime, research, notebook or test roles. Authentication used existing Python functionality, so removing it required zero package removals.

### Example from the garden handler

Before:

```python
result = annotate_support(garden, df, PIPELINE, recommend(garden, df, PIPELINE, limit), SUPPORT)
```

After:

```python
ranked_plants = recommend(garden, df, PIPELINE, limit)
result = annotate_support(garden, df, PIPELINE, ranked_plants, SUPPORT)
```

## API and database

Added GET /api/field/history and GET /api/garden/history. The [API reference](API_DOCUMENTATION.md) lists every retained route and its purpose, including the legacy /predict alias. The removed route paths below include all their former methods:

- `/api/admin/overview`
- `/api/admin/users`
- `/api/admin/users/{user_id}`
- `/api/auth/login`
- `/api/auth/logout`
- `/api/auth/me`
- `/api/auth/register`
- `/api/auth/status`
- `/api/cases`
- `/api/cases/{case_id}`
- `/api/cases/{case_id}/notes`
- `/api/cases/{case_id}/notes/{note_id}`
- `/api/feedback`
- `/api/feedback/{feedback_id}`
- `/api/field/robustness`
- `/api/garden/robustness`
- `/api/history`
- `/api/history/{prediction_id}`
- `/api/officers`
- `/api/profile`
- `/api/profiles`
- `/api/profiles/{profile_id}`
- `/api/saved-predictions`
- `/api/saved-predictions/{saved_id}`

The active tables are dataset_imports, plants, field_crop_samples, prediction_history, recommendation_results and schema_migrations. Input and result snapshots have independent prediction IDs. Each normalized ranked row references its parent. Old private ownership, session and analysis tables are excluded from initialization. Migration performs additive DDL and preserves existing rows and foreign keys. Only the two completed prediction actions are read by public history. The [database design](DATABASE_DESIGN.md) gives the relationships. The [MySQL guide](MYSQL_SETUP.md) contains setup grants, backup, rehearsal, migration, validation and serving commands.

## Execution and evaluation

Follow the [README](../README.md) to install dependencies and start the server. The [architecture guide](ARCHITECTURE.md) traces the form, JSON request, Pydantic validation, fitted model, transaction, response and public history read. Catalogue searches read plant requirements. Insights requests read evaluation metadata. Neither issues a prediction. The [API guide](API_DOCUMENTATION.md) gives PowerShell examples and the [deployment guide](DEPLOYMENT_GUIDE.md) gives the ngrok command.

The [test record](TEST_REPORT.md) gives the executed checks and limits. All 51 tests passed with the live MySQL test enabled. An initial run against the earlier suite still expected sessions, the dashboard and deployed robustness routes. Those tests were replaced with removed-route assertions, offline research checks and public-history coverage. Dedicated browser checks then exercised actual submissions and catalogue details. The garden baseline comparison used a 1e-10 numeric tolerance for existing floating-point variation. There was no retraining or change to the model artifacts.

## File-level changes

### Added

- `web/docs.html` — Shared navigation shell for the interactive API documentation.
- `web/docs.js` — Starts Swagger using the live OpenAPI schema and explains how to access the schema when the CDN is unavailable.

- `database/migrations/004_public_history.sql` — Creates the ranked child table on fresh and earlier schemas.
- `web/catalogue.html` — Dedicated search and plant-detail page.
- `web/catalogue.js` — Shares the requirement renderer with garden recommendations and handles catalogue searches.
- `web/history.html` — One responsive history layout for the two separate public destinations.
- `web/history.js` — Fetches the selected history and renders public conditions, times, scores and results.

### Modified

- `.env.example`
- `INSTALLATION.txt`
- `KYC.postman_collection.json`
- `README.md`
- `api/field.py`
- `api/garden.py`
- `api_errors.py`
- `backend/api.py`
- `database/__main__.py`
- `database/migrate.py`
- `database/store.py`
- `docs/API_DOCUMENTATION.md`
- `docs/ARCHITECTURE.md`
- `docs/DATABASE_DESIGN.md`
- `docs/DEPLOYMENT_GUIDE.md`
- `docs/FINAL_VERIFICATION_REPORT.md`
- `docs/HOME_GARDEN_README.md`
- `docs/HOME_GARDEN_STATUS.md`
- `docs/MYSQL_SETUP.md`
- `docs/PROJECT_INVENTORY.md`
- `docs/TEST_REPORT.md`
- `docs/VIVA_GUIDE.md`
- `main.py`
- `reports/ui-redesign/browser.md`
- `reports/ui-redesign/runtime.md`
- `reports/verification/browser.md`
- `reports/verification/database.md`
- `reports/verification/execution.md`
- `reports/verification/ml.md`
- `start.bat`
- `start.ps1`
- `tests/test_application.py`
- `tests/test_database.py`
- `tests/test_field_research.py`
- `tests/test_integration.py`
- `tests/test_project.py`
- `web/conditions.js`
- `web/field.html`
- `web/field.js`
- `web/garden.html`
- `web/garden.js`
- `web/icons.svg`
- `web/index.html`
- `web/layout.js`
- `web/predictors.css`
- `web/site.css`
- `web/site.js`

### Deleted

- `PROJECT_CLEANUP_REPORT.md` — Previous release cleanup summary, superseded by this report.
- `api/accounts.py` — Retired account, session, workspace and administrative HTTP handlers.
- `database/accounts.py` — Retired password, role and session database operations.
- `database/migrations/002_workspace.sql` — Account schema creation is obsolete. Migration 004 retains the ranked-result table.
- `database/migrations/003_sensitivity.sql` — The retired deployed analysis no longer writes sensitivity children.
- `database/workspace.py` — Retired account-owned profiles, notes, cases and saved records.
- `docs/CHANGELOG.md` — Superseded by the current implementation report and student guides.
- `docs/FINAL_REVIEW_CHECKLIST.md` — Superseded by the current implementation report and student guides.
- `docs/IMPLEMENTATION_PLAN.md` — Superseded by the current implementation report and student guides.
- `docs/INTEGRATION_STATUS.md` — Superseded by the current implementation report and student guides.
- `docs/STAKEHOLDER_WORKFLOWS.md` — Superseded by the current implementation report and student guides.
- `docs/UI_REDESIGN_REPORT.md` — Superseded by the current implementation report and student guides.
- `reports/ui-redesign/browser-check.mjs` — Previous-release browser harness required removed account and analysis workflows. Its historical results and screenshots remain archived.
- `reports/verification/browser-check.mjs` — Previous-release browser harness required removed account and analysis workflows. Its historical results and screenshots remain archived.
- `tests/test_workspace.py` — Account lifecycle and private workspace tests covered retired routes.
- `web/dashboard.html` — Retired account page and its forms.
- `web/dashboard.js` — Retired session, profile, case and administration interactions.
- `web/garden_sensitivity.csv` — Former public analysis panel used this copy. Notebook results remain in results/.

## Project statistics

| Measure | Before | After |
| --- | ---: | ---: |
| Project files | 175 | 164 |
| Source lines | 8,011 | 3,905 |
| Pinned direct dependencies | 21 | 21 |

The inventory compares the supplied directory with the delivered directory using file hashes. The download contains no Git metadata. Counts exclude the virtual environment, caches, notebook checkpoints and private .env. Source lines include blanks and comments in Python, JavaScript, HTML, CSS, SQL, PowerShell, batch and shell scripts, including tests. Notebook JSON, model files and documentation count as files only. Research artifacts and historical screenshots retain their original hashes.
