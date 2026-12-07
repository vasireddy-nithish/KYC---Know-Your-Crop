# Verification results

| Check | Result |
| --- | --- |
| Regression suite with opt-in MySQL | 51 passed, zero failures. Two dependency deprecation warnings. |
| Baseline comparison | Rice for the field example and Mint first for the default garden. Both metadata payloads and the full field result matched exactly. Garden rankings and qualitative fields matched, with numeric differences below 1e-10. |
| MySQL integration | A new loopback instance initialized six tables. Empty histories, seeding, repeated initialization, ranked children, separate public histories, chronological query, rollback and saved counts passed. Reading or refreshing history created zero rows. |
| Migration rehearsal | Repeated migration on a disposable schema with earlier version markers and existing prediction records preserved IDs and results. The user's existing database was outside this test. |
| Chrome + Uvicorn | Both forms submitted successfully at widths of 1280 and 390 pixels. The browser showed saved status, real results in both histories, all eight sidebar links, the mobile menu, both Insights charts and scientific-name catalogue search with plant details. No JavaScript exceptions or console errors occurred in those interactions. |
| Offline and outage | Predictions succeeded in offline mode and under a simulated connection failure. Failed storage returned the warning header. Catalogue drift returned 503. Invalid measurements and garden geometry returned 422. Unknown/private keys in a legacy snapshot were excluded from history. |
| API examples | Executed the requests exported in the Postman collection against FastAPI with MySQL and checked HTTP status. Chrome rendered 14 Swagger operations from the live OpenAPI schema and highlighted API Documentation in the sidebar. |
| Research | Exercised field and garden perturbations offline, checked stored evaluation outputs and ran every cell of the garden evaluation notebook on disposable copies. |
| Launch and tooling | Windows PowerShell and batch launchers served the current OpenAPI schema on port 8001. JavaScript syntax checks and pip check passed. ngrok 3.39.11 accepted the installed configuration. |

## Scope

The Windows environment used the supplied Python 3.14.6 environment. Linux launchers, a clean dependency installation, full retraining, a production database upgrade and a public HTTPS tunnel were outside the executed checks. The browser checks covered KYC pages. Swagger was also exercised in Chrome. The collection checks replayed its requests directly against FastAPI.

## Reproduce

Run `.\.venv\Scripts\python.exe -m pytest -q` from the project root. Enable the live test only against the dedicated schema described in the [MySQL guide](MYSQL_SETUP.md). The default suite skips that single test.
