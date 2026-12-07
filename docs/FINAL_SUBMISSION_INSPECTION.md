# KYC final submission inspection

**Inspection date:** 7 December 2026. **Decision:** Ready for the local academic demonstration and repository review. The code, live predictions, MySQL persistence, public tunnel and submission archive were exercised. Production migration records require an operator read. Git publication and the restart of the already-running demonstration server remain owner actions.

## A. Executive summary

The application served both public recommendation workflows, retrieved separate histories, searched the MySQL-backed catalogue and rendered both Insights views. On a separately initialized loopback MySQL instance, all 51 existing tests passed. Chrome rendered all eight navigation destinations at four widths. The installed Postman CLI ran the collection.

The fresh-install database name differed between the template, fallback and setup guide. The collection omitted six operations, including Garden Insights metadata. Swagger omitted the field compatibility alias and several JSON responses had no declared top-level shape. Those issues were corrected. Duplicate packaging, caches and stale account bytecode were excluded from the delivery. The original serving process and public tunnel remained in place during inspection.

## B. Complete 19-item checklist

| # | Component | Inspection and observed evidence | Status | Issue or resolution |
|---:|---|---|---|---|
| 1 | Overview and banners | Decoded three WebPs and requested each locally and through HTTPS. Metadata supplied 22 crops, 77 plants, seven classifiers and 2,200 samples. Chrome checked four widths, focus styling, sharp foregrounds and sampled contrast. | PASS | Minimum sampled banner text contrast 7.18:1. |
| 2 | Field prediction | Seven named measurements, default/repeat, changed nutrients and rainfall, ranking, probabilities, support, blank/invalid input, ranges and reset. Alias returned the canonical result. | PASS | Default rice at 90%; modified input gave muskmelon with low support. |
| 3 | Home garden | Tested all three locations, defaults, safety and geometry validation, optional pH, invalid types, reset, rank order, plant requirements and zero matches. | PASS | Empty JSON applies documented defaults; a missing request body is distinct. |
| 4 | Plant catalogue | Common name, scientific name, blank query, unknown plant, category filter, SQL/CSV agreement, detail panel and read-only access. | PASS | Dedicated page implements search; garden reuses the detail renderer. |
| 5 | Field history | Verified empty query, public field projection, UTC timestamp, descending time/ID order, SQL/API ID agreement and a 50-row cap with more than 50 genuine isolated submissions. | PASS | Refresh and catalogue reads did not add rows. |
| 6 | Garden history | Same history checks, module/action filter, recommendation and original inputs. Model calls were disabled during the isolated empty-history read. | PASS | Editing/deleting history has no public operation. |
| 7 | Model Insights | Both hash views, metadata and global importance, tables, switch controls, field confusion matrix and narrow layouts. Prior banner comparison also matched desktop Insights screenshots pixel for pixel. | PASS | No prediction banner appeared in either view. |
| 8 | Swagger and navigation | Eight sidebar destinations, live schema, 15 Swagger operations, successful interactive GET /health. Compared final JSON top-level schemas with live responses. | FIXED | Published the existing alias and declared object/array responses. |
| 9 | FastAPI endpoints | Inspected registered paths, tested every public service operation, schema and frontend routes. Regression tests check retired routes and validation. | PASS | Details in D. |
| 10 | MySQL connectivity | Connected to kyc_final, checked actual database name, grants, visible keys, reference values and import hashes. | PARTIAL | Production serving privileges hide migration records and child row counts. Six tables and migrations 1 and 4 verified on an isolated fresh installation. |
| 11 | Automatic storage | Checked valid submissions, exact rank positions, keys and scores, stable counts after reads/invalid input, real commit and rollback on child insert failure. | PASS | Isolated checks observed parent counts 11 → 12 → 13 and 3/10 matching children. |
| 12 | Validation and errors | Tested missing/invalid field values, malformed JSON, invalid garden geometry, unknown plants, DB outage, missing models, unexpected inference exception and missing static file. | PASS | Validation 422, missing resource 404, data outage 503, unexpected inference error 500 without private exception text. |
| 13 | Postman | Compared collection against actual paths. Executed the installed Postman CLI, then independently checked expected HTTP statuses using Python. | FIXED | Added six omitted operations. 17 requests, nine test scripts, nine assertions and zero failures. |
| 14 | Existing ngrok tunnel | Read the existing inspector mapping. HTTPS served health, CSS, all three images, both histories, docs and two real predictions. | PASS | Tunnel targeted localhost:8001. Both POST responses reported saved. |
| 15 | Private configuration | Checked filename inventory, live password reuse, credential patterns and email-like text in shareable sources, notebook JSON, local reports and logs. Reviewed report screenshot contact sheet and archive manifest. | PASS | Strengthened ignore rules for archives and SQL dumps. Local .env retained. Visual inspection does not establish exhaustive pixel-level secret detection. |
| 16 | Cache and distribution cleanup | Removed 27 bytecode files, five pytest cache files and one verified duplicate ZIP. Validated submission archive separately. | FIXED | Kept an older local project ZIP outside the distribution. |
| 17 | Dependencies | Compared all direct pins with installed versions, imported each direct dependency and ran pip check. | PASS | Existing environment is healthy. No clean reinstall attempted. |
| 18 | Setup and documentation | Cross-checked README, installation, database setup/design, API, architecture, deployment, inventory, evaluation and viva guides against actual code. | FIXED | Aligned fresh schema default, indexed the current inspection and distinguished historical evidence. |
| 19 | GitHub readiness | Verified the sanitized archive and ignore rules. Working directory has no .git. Read-only inspection identified a separate clean checkout. | PARTIAL | This download has no branch, tracking history or meaningful git diff. Owner must review and publish from the intended checkout. |

The ML integrity work between checklists 14 and 15 is reported in F.

## C. Actual project statistics

| Measure | Result |
|---|---:|
| Local project files after packaging, excluding .venv | 185 |
| Shareable files inside submission ZIP | 182 |
| Uncompressed shareable bytes, including this report | 23105164 |
| Physical source lines | 3,946 |
| Python / JavaScript / HTML / CSS / SQL files | 26 / 9 / 6 / 2 / 2 |
| PowerShell / batch / shell scripts | 3 / 2 / 2 |
| Jupyter notebooks | 11 |
| Dataset CSVs | 6 |
| Serialized ML artifacts (.pkl) | 8 |
| Direct pinned dependencies | 21 |
| Public service operations, including HTML garden compatibility route and POST alias | 15 |
| Active schema tables | 6 on isolated installation; 5 visible to production serving account |

Source lines include blanks, comments, tests and launch scripts. The count excludes notebooks, documentation, binaries and notebook outputs. Six dataset CSVs comprise five under datasets/ (including the observation template) and the field source CSV; results tables are counted separately. The eight serialized artifacts include candidate models, serving pipelines/bundle and a support reference. The local total includes the private .env, the old local ZIP and the finished submission ZIP. The archive excludes all three, environments and caches. The public-operation count excludes page routes, static mounts, favicon, OpenAPI itself and stylesheet compatibility URLs.

## D. API testing report

All rows below were exercised against the isolated API, including an additional pass after the response annotations were applied. The local public demonstration server also served health, metadata, catalogue and histories. “Field default” means N=90, P=42, K=43, temperature=20.88, humidity=82, pH=6.5 and rainfall=203. Methods and paths identify the operations' purposes.

| Method | Path | Test input | Expected | HTTP | Observed | Status |
|---|---|---|---|---:|---|---|
| GET | /health | None | Combined health | 200 | Field healthy, garden ok, DB connected | PASS |
| GET | /api/database/health | None | DB mode and reference counts | 200 | mysql, 77 plants, 2,200 samples | PASS |
| GET | /api/field/ | None | Service message | 200 | JSON service message | PASS |
| GET | /api/field/health | None | Loaded field classifier | 200 | random_forest | PASS |
| GET | /api/field/metadata | None | Stored evaluation, classes and features | 200 | Equal to stored metadata, seven importance rows | PASS |
| POST | /api/field/predict | Field default | Validated ranked response | 200 | Rice, 90%, three ranks and supported inputs | PASS |
| POST | /predict | Same field default | Compatibility response | 200 | Same response as canonical endpoint | PASS |
| GET | /api/field/history | None | Latest 50 public field rows at most | 200 | IDs, ordering and UTC timestamps matched SQL | PASS |
| GET | /api/garden/ | None | Compatibility HTML | 200 | Garden document | PASS |
| GET | /api/garden/health | None | Garden catalogue and model status | 200 | 77 plants and random_forest | PASS |
| GET | /api/garden/metadata | None | Stored evaluation plus runtime catalogue data | 200 | All stored fields agreed; 13 global importance entries | PASS |
| GET | /api/garden/plants | q=tomato, q=Mentha, empty, unknown and category filter | Filtered list | 200 | Common/scientific searches matched, unknown returned an empty list | PASS |
| GET | /api/garden/plants/{plant_id} | tomato | Full catalogue row | 200 | Plant requirements and attributes returned | PASS |
| POST | /api/garden/recommend | {}, also limit=5 | Eligible plants in score order | 200 | Default Mint first, ten stored ranks with default limit | PASS |
| GET | /api/garden/history | None | Latest 50 public garden rows at most | 200 | Correct SQL IDs, order and input fields | PASS |

Field validation rejected missing measurements, humidity above 100, invalid types and malformed JSON with 422. Garden rejected invalid geometry and unsupported categories/types. Unknown plant ID returned 404. History DELETE returned 405. Removed account, admin and robustness endpoints are absent from OpenAPI and the removed-route regression checks passed. Both history handlers perform one parameterized read. The deployed garden compatibility route returns HTML. Object/array declarations document JSON envelopes; variable metadata and result dictionaries allow additional keys.

Browser-facing routes inspected include /, /field-crops, /home-garden, /plant-catalogue, /field-history, /garden-history and /docs. Both Insights destinations use predictor URL fragments. Existing tests also cover /openapi.json, /site.css, /favicon.ico and /assets.

## E. Database inspection

The project-root .env supplied the active settings. This process had no KYC_* environment overrides at baseline. The load order merges the process environment over the dotenv values. The CLI reported connected in mysql mode, and SELECT DATABASE() returned kyc_final. The application obtains a new connection for each transaction and sets its time zone to UTC. Production MySQL and the public service remained online.

| Table | Primary key and representative types | Production evidence |
|---|---|---|
| plants | plant_id VARCHAR, ordered catalogue, text indexes and attributes JSON | 77 rows, complete catalogue compared with source |
| field_crop_samples | sample_id unsigned INT, seven DOUBLE measurements and crop_label VARCHAR | 2,200 rows, 22 labels; all measurements agreed to 1e-12 and every label matched |
| dataset_imports | dataset_name VARCHAR, SHA-256 CHAR(64), count and timestamp | Two fingerprints and row counts agreed with sources |
| prediction_history | prediction_id unsigned BIGINT, created_at TIMESTAMP, module/action/model, input and result JSON | 20 rows during initial observation; later read showed 12 field and 11 garden rows on the in-use server |
| recommendation_results | Composite (prediction_id, rank_position); recommendation key and DOUBLE score | Parent FK and composite key visible; serving account has INSERT only |
| schema_migrations | version unsigned INT, SHA-256 and timestamp | Operator-only in production. Isolated initialization installed versions 1 and 4 and repeated successfully |

Field import SHA-256 was `54a5a6e5408668e668667efc50de2fc867c1b875e0431b4f54dd331b0a109a4e`. Garden import SHA-256 was `31b635696529480b68fd9a24268743daef83a8dfb6756870f4622891fa8cf20d`. Production grants were SELECT on the reference and import tables, SELECT and INSERT on prediction_history and INSERT on recommendation_results. No effective schema administration, public update or delete privileges appeared in SHOW GRANTS. No grant changes were made. Counts on an in-use public server can change independently.

The normalized ranked rows have one parent and one position per recommendation. JSON snapshots retain the original inference context. The normalized field score divides the percentage by 100. The isolated comparison checked keys, positions and scores to 1e-12 for every ranked child. A child that exceeded its column length produced a real MySQL insertion failure, an unavailable storage result, and zero committed parent-count change. Tests also verified commit/rollback and cursor/connection cleanup. A no-match recommendation produces a completed snapshot with zero matches. Empty-history SQL was exercised with a connection-local empty table. More than 50 actual isolated submissions per module exercised the maximum retrieval size. Two genuine demo submissions were saved through the existing public tunnel; their history was preserved.

The supplied test schema name was kyc_public_test. Its other PowerShell session's environment was unavailable to this process. The inspection used that schema name in a separately initialized MySQL 8.0.46 instance bound to 127.0.0.1:33987, with generated private credentials. The isolated instance was shut down. Existing database files, backups and the production service were preserved.

## F. Machine learning verification

Compared raw SHA-256 digests against the previous download KYC---Know-Your-Crop-main.zip. All eight serialized artifacts, six dataset CSVs, 11 notebooks, two model metadata files and 32 evaluation outputs matched. Both serving models loaded under scikit-learn 1.8.0. The research test loaded all five garden candidates, checked finite probabilities and compared the selected candidate with the serving pipeline. Each notebook passed nbformat validation. A legacy cell-ID warning remains; the notebooks were validated without execution or rewriting.

Field inference verified model/version/dataset hashes, class order and fitted feature order. The default top-three percentages were 90, 10 and 0 across repeated predictions. Lowering N to 10 and rainfall to 30 gave muskmelon at 26% and low training support. The field random forest's stored held-out accuracy is 0.99545 and macro F1 is 0.99545. The labelled reference samples do not establish farm yield, seasonal generalization or independently observed success.

The garden model takes location, direct-sun hours, temperature, optional pH, pot diameter/depth/volume, available area, watering-check interval, month, category, indirect light, drainage, support, pet safety and child safety. The frontend and Pydantic model supply defaults. An optional query limit controls returned ranks. Stored balcony and terrace research baselines were reproduced exactly: spinach/coriander/radish and brinjal/tomato/chilli. The default API case returned Mint; the tested indoor case returned zero matches. The selected random forest achieved stored held-out average precision 0.99744 and F1 0.88807 on synthetic suitability labels. The 450 generated garden profiles are paired with the same 77 catalogue plants. The labels derive from suitability rules, and practical growing outcomes still need independent observation. Field and garden perturbation tests ran offline. Training and research outputs were preserved.

## G. Browser testing

Headless Chrome 158 exercised nine views at widths of 320, 390, 768 and 1440 CSS pixels. These included the two history views and both Insights tabs. The successful run found zero page-level horizontal overflow, JavaScript exceptions, console errors or HTTP responses of 400 or greater. Desktop and mobile submissions returned rice and plant cards; history tables loaded, scientific-name search opened plant details, charts rendered and the confusion matrix decoded. The mobile menu transferred focus to its close control. The overview focus-within state, responsive layout, standalone button and eight navigation destinations were checked. Browser automation exercised routes and core controls; screen-reader and second-engine testing were outside the inspection.

All three local photographs decoded as WebP. Their layers computed to blur(3px); headings computed to no filter. A screenshot-based contrast check compared text colour with background pixels across 65 rendered text rectangles at four widths. The lowest observed ratio was 7.18:1. Swagger rendered 15 operations and its interactive health request returned the live JSON result with HTTP 200.

Screenshots from this inspection: [desktop Field Insights](../reports/submission-inspection/fieldInsights-1440.png) and [mobile garden submission](../reports/submission-inspection/garden-390.png). [Banner comparisons](../reports/hero-screenshots/) preserve earlier before-and-after screenshots. Both photographic comparison and submission-inspection screenshots use demo data.

## H. Automated test results

| Run | Passed | Failed | Skipped | Blocked |
|---|---:|---:|---:|---:|
| Default suite with live opt-in disabled | 50 | 0 | 1 | 0 |
| Full suite with isolated MySQL, repeated after code corrections | 51 | 0 | 0 | 0 |
| Postman collection, final expanded collection | 17 requests | 0 | 0 | 0 |

The default skip is the explicitly opt-in real-MySQL test. Fixtures set database mode off for ordinary tests. The live fixture requires an explicitly named disposable schema ending in _test. Two dependency deprecation warnings appeared (FastAPI telemetry and Starlette TestClient). The installed CLI also emitted a Node localStorage warning. The first attempt to load test environment variables by dot-sourcing a temporary PowerShell file was blocked by local script execution policy and ran only the default suite. Setting the variables directly enabled the successful live runs. The first bundled Postman CLI launch lacked its library path; supplying its installed library directory enabled the successful run.

Commands used from the project directory included:

```powershell
.\.venv\Scripts\python.exe -m database status
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
# For the full run, in the isolated test shell:
$env:KYC_DB_LIVE_TEST = '1'
$env:KYC_DB_LIVE_TEST_NAME = 'kyc_public_test'
.\.venv\Scripts\python.exe -m pytest -q
$cli = "$env:LOCALAPPDATA/Postman/app-12.39.4/resources/data/postman-cli"
$env:POSTMAN_CLI_BUNDLED_ROOT = "$cli/lib"
$env:NODE_PATH = "$cli/lib/node_modules"
node "$cli/postman.bundled.js" collection run KYC.postman_collection.json --env-var "base_url=http://127.0.0.1:8766"
```

Python 3.14.6 imported all 21 pinned packages at their specified versions; pip check reported no broken requirements. Python ast.parse covered every .py file and node --check covered all nine JS files. Additional HTTP/SQL assertions used httpx, FastAPI TestClient and the project's connector. Chrome used DevTools Protocol with the isolated application running via python -m uvicorn main:app --port 8766 --host 127.0.0.1. Existing port 8001 and inspector port 4040 were identified first. The app on 8001 matched every flat web asset byte for byte before the documentation fixes. The existing launch script was inspected; running a second copy on its occupied port would conflict. A fresh install on a second machine was not performed.

## I. Security and cleanup

The serving account requires local MySQL and a non-root password. Public history exposes an allowlist of prediction inputs, timestamp, ID, recommendation and score. The private configuration returned 404 through the website. Matching the active password and recognizable secret patterns against the shareable files found no hits. A second text scan checked assignments and email patterns in documentation, notebook JSON, source, fixtures and logs. No private SQL dump was included. The historical screenshots received a visual contact-sheet review; this has less coverage than native-resolution OCR. No committed .env was found in the inspected local checkout history; the current download has no Git history of its own. These checks do not attest to every historical remote Git object.

Git ignore checks covered .env, .venv, bytecode, arbitrary SQL dumps and ZIPs. The template and the two required schema SQL files remain distributable. The working .env and .venv were retained. The root research_tests.zip was a much wider older project snapshot with caches. It was retained locally and excluded from the new archive. The duplicate reports/hero-screenshots.zip was removed only after member comparison. Historical reports and research artifacts retain their original content. The final ZIP was reopened, CRC-tested and compared member-by-member with the inventory, including all images and models.

## J. File-level changes

| Files | Reason |
|---|---|
| .env.example, database/store.py | Align sample and fallback database names with the fresh-install guide. Explicit local settings take precedence. |
| main.py | Include the compatibility alias with its existing field response model; document JSON health response types. |
| api/field.py, api/garden.py | Declare object/list return types for existing JSON responses so the OpenAPI explorer shows their top-level shape. |
| KYC.postman_collection.json | Add six omitted public operations. |
| .gitignore | Ignore local ZIPs and private SQL files; allow project schema and migration SQL. |
| README.md, docs/PROJECT_INVENTORY.md | Link current inspection and identify historical screenshot sets. |
| docs/FINAL_SUBMISSION_INSPECTION.md | New inspection record. |
| reports/submission-inspection/fieldInsights-1440.png, reports/submission-inspection/garden-390.png | New Chrome screenshots. |
| KYC-submission.zip | New verified distribution, excluded from Git staging. |
| Files listed below | Removed reproducible caches and a byte-identical duplicate screenshot bundle. |

Removed paths, relative to the project root:

```text
.pytest_cache/.gitignore
.pytest_cache/CACHEDIR.TAG
.pytest_cache/README.md
.pytest_cache/v/cache/lastfailed
.pytest_cache/v/cache/nodeids
__pycache__/api_errors.cpython-314.pyc
__pycache__/kyc_core.cpython-314.pyc
__pycache__/main.cpython-314.pyc
api/__pycache__/accounts.cpython-314.pyc
api/__pycache__/field.cpython-314.pyc
api/__pycache__/garden.cpython-314.pyc
api/__pycache__/__init__.cpython-314.pyc
backend/__pycache__/api.cpython-314.pyc
database/__pycache__/accounts.cpython-314.pyc
database/__pycache__/migrate.cpython-314.pyc
database/__pycache__/store.cpython-314.pyc
database/__pycache__/workspace.cpython-314.pyc
database/__pycache__/__init__.cpython-314.pyc
database/__pycache__/__main__.cpython-314.pyc
field_crop/__pycache__/analysis.cpython-314.pyc
field_crop/__pycache__/config.cpython-314.pyc
field_crop/__pycache__/train.cpython-314.pyc
field_crop/__pycache__/__init__.cpython-314.pyc
field_crop/backend/__pycache__/main.cpython-314.pyc
field_crop/backend/__pycache__/__init__.cpython-314.pyc
research_tests/__pycache__/test_garden_candidate_artifacts.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/conftest.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/test_application.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/test_database.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/test_field_research.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/test_integration.cpython-314-pytest-9.2.0.pyc
tests/__pycache__/test_project.cpython-314-pytest-9.2.0.pyc
reports/hero-screenshots.zip
```

No ML artifact, training dataset, notebook, evaluation output or SQL schema changed. The machine-readable OpenAPI description changed. Public paths, request fields, prediction payloads, ranking, storage behavior and response values were preserved in the tested workflows.

## K. Academic readiness

| Criterion | Marks available | Evidence to demonstrate | Limitation or preparation |
|---|---:|---|---|
| Presentation | 5 | Show the two distinct project objectives, architecture, stack and live workflow using README and viva guide. | Prepare a short narrative and clearly state the source of each model's labels. |
| Code execution | 20 | Trace each form through JSON validation, inference, support, ranked output, transaction and history. Show an invalid input and the passing tests. | Rehearse with MySQL enabled and the final source running. |
| Database design | 5 | Show keys, FK, ordered children, import fingerprints, UTC snapshots, rollback and limited serving grants. | Public history provides Create and Read. Show the read-only operator queries in M; a CRUD teaching exercise belongs in an isolated database. |
| Stakeholder usage | 5 | Farmer compares ranked field crops and uncertainty; gardener checks feasibility, plant requirements and conditional results. Both can read public histories and model information. | Actual adoption and observed yield improvements were not measured. |
| Project innovation | 5 | Integrated two different recommendation workflows, training-support diagnostics, local explanations, safety/space filters, searchable catalogue and offline stability research. | Explain the practical decision each diagnostic supports and where its evidence ends. |

The working integration goes beyond a single input-and-prediction form: it includes durable parent/child transactions, shared module-specific histories, model comparisons, held-out evaluation, search and safeguards for atypical inputs. These are concrete demonstrations relevant to the rubric's five-mark deduction. The evaluator awards the marks.

## L. Final execution instructions

From a fresh extraction, use setup.bat, then follow the [fresh MySQL setup and serving grants](MYSQL_SETUP.md). Enter passwords locally. Existing installations retain their .env. Start from a normal PowerShell session using:

```powershell
.\.venv\Scripts\python.exe -m database status
.\start.ps1
# On a system with a restrictive PowerShell script policy, use .\start.bat.
```

In a second terminal:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
$base = 'http://127.0.0.1:8001'
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/api/garden/plants?q=Mentha"
Invoke-RestMethod "$base/api/field/history"
Invoke-RestMethod "$base/api/garden/history"
```

Use the [API examples](API_DOCUMENTATION.md) for real POST requests; completing a prediction with MySQL enabled appends history. For a full isolated-suite run, use the [live regression setup](MYSQL_SETUP.md) in the separate test-configured PowerShell session.

The existing tunnel was already forwarding to localhost:8001. Check the mapping with the first command below. If it is stopped and you authorize reopening it under the same assigned URL, run the second command.

```powershell
(Invoke-RestMethod http://127.0.0.1:4040/api/tunnels).tunnels | Select-Object public_url,config
ngrok http 8001 --url https://managing-timing-cavity.ngrok-free.dev --inspect=false
```

**GitHub review.** The inspected download has no .git. A separate clean checkout at ..\KYC_GitHub was on integrated-website with origin pointing to NandoNithish/KYC. Its tree predates the current application. Review in a new worktree so older tracked content and unrelated changes are visible before any retirement. From this inspected project folder, after approval:

```powershell
$bundle = (Resolve-Path .\KYC-submission.zip).Path
$repo = (Resolve-Path ..\KYC_GitHub).Path
git -C $repo status --short --branch
git -C $repo remote -v
git -C $repo fetch origin
git -C $repo branch -a
# Confirm integrated-website is the intended base before continuing.
$review = Join-Path (Split-Path $repo) 'KYC-submission-review'
git -C $repo worktree add -b submission-review $review integrated-website
Expand-Archive -LiteralPath $bundle -DestinationPath $review -Force
git -C $review status --short
git -C $review diff --stat
git -C $review diff --check
```

An overlay preserves old tracked files. Use the following comparison to identify old paths absent from the verified bundle. Review each one before removing any retired project content. Preserve unrelated repository files and account for any new upstream commits before publishing.

```powershell
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($bundle)
$included = @($zip.Entries | ForEach-Object FullName)
$zip.Dispose()
git -C $review ls-files | Where-Object { $_ -notin $included }
# Once the differences and any intended retirements have been reviewed:
git -C $review add -A
git -C $review diff --cached --stat
git -C $review diff --cached --check
git -C $review ls-files -- .env .venv '*.pyc' '*.zip' '*.sql'
# Only the project schema/migration SQL should be listed above.
git -C $review commit -m "Prepare verified KYC academic submission"
git -C $review push -u origin submission-review
```

Open a pull request against the approved base branch. The inspection made no commit, branch, remote or push changes.

## M. Remaining manual actions

1. At a convenient time, restart the existing port-8001 process from the inspected source so the public Swagger page also shows the updated alias and response types. The isolated server verified the final schema; the in-use demonstration server was left running.
2. For a complete production database attestation, use a local read-authorized operator in kyc_final and run the following. The application serving user intentionally cannot read migration records or count ranked-result rows. There is no need to expand its grants.

```sql
SELECT DATABASE();
SHOW TABLES;
SELECT version, source_sha256, applied_at FROM schema_migrations ORDER BY version;
SELECT COUNT(*) AS ranked_results FROM recommendation_results;
SELECT COUNT(*) AS orphan_results
FROM recommendation_results r LEFT JOIN prediction_history h
ON r.prediction_id = h.prediction_id WHERE h.prediction_id IS NULL;
```

3. Confirm the target GitHub branch and review the independent checkout against the verified bundle before publishing. A fresh installation on another machine requires that machine's local MySQL credentials.
