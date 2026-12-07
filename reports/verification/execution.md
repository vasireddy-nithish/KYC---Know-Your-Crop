> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# Execution, collection, and portability evidence

## Running application and baseline

**PASS.** The listener seen at the start exited before the first HTTP request, which returned Windows connection refusal 10061. After confirming that port 8001 was free, `.\start.bat` launched Uvicorn on the working configuration. The local MySQL service remained available. The production-facing HTTP checks used GET requests.

```text
Uvicorn running on http://127.0.0.1:8001
GET /, /field-crops, /home-garden, /dashboard, /docs, /openapi.json -> 200
OpenAPI KYC | Know Your Crop 4.2.0, 36 documented paths
GET /api/auth/status -> 200 {"status":"ready"}
GET /api/database/health -> 200 {"status":"connected","mode":"mysql","plants":77,"field_samples":2200}
GET /assets/site.css with its ETag -> 304
Python 3.14.6
pip check -> No broken requirements found.
Baseline pytest -> 57 passed, 3 skipped, 2 warnings (6.49 s)
```

## Postman / Newman

**PASS.** Installed Newman 6.2.3 in the disposable QA directory, with package lifecycle scripts disabled. Used its Node API against the isolated Uvicorn listener and database. The runner provided one disposable identity at runtime and printed request names, status codes, and aggregate counts. The exported collection's password and CSRF token fields were empty.

| Run | Requests | Assertions | Failures | Time |
| --- | ---: | ---: | ---: | ---: |
| Original exported collection | 42 | 42 | 17 | 8.399 s |
| Corrected exported collection | 42 | 48 | 0 | 7.995 s |
| Additional in-memory administrator and officer flow | 23 | 30 | 0 | 11.032 s |

The original sign-in returned 200 while subsequent writes returned 403 because the collection read the CSRF token from the response cookie object. It now reads from the Postman cookie jar with `pm.cookies.get`. Added a cookie assertion and checks that detail requests return the expected record ID. The extra run assigned an officer, exercised admin role restrictions and monitoring, ran field robustness and seven sensitivity results, shared one case, created/edited/deleted an advisory note, and verified 404 after consent withdrawal.

```powershell
npm.cmd install --ignore-scripts --no-audit --no-fund --prefix .qa-run/newman newman
node .qa-run/newman-check.cjs
node .qa-run/newman-roles.cjs
```

The two Node files were disposable runners. Postman Desktop execution is **NOT TESTED**. For another Newman run, configure an isolated server and supply test identities from a private environment with the cookie jar enabled. The [checked-in collection](../../KYC.postman_collection.json) retains its 42 public and signed-in requests.

## Clean Windows installation

**PASS.** Created a scratch project copy without `.env` or the existing virtual environment. The Windows Store `py` alias could not start under the default sandbox. It reported Python 3.14.6 when checked outside the sandbox. Created a separate environment with the installed Python, then executed `setup.bat` in the copy. Wheel-only resolution and installation succeeded, `pip check` had no conflicts, and the Jupyter kernel was registered in the copy.

```powershell
.\.venv\Scripts\python.exe -m venv .qa-run\portable\.venv
Set-Location .qa-run\portable
.\setup.bat
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8021
```

The fresh application reported MySQL and accounts disabled, served the dashboard, and returned HTTP 200 for rice and garden predictions. Enabling MySQL with blank credentials returned `503 invalid_credentials`. The missing-connector regression passed in the main pytest suite. `start.bat` launched the current app on port 8001. The downloaded `start.ps1` parsed successfully, but the host rejected the unsigned file under RemoteSigned. The batch launcher restored the local app without an execution-policy change. A physical teammate machine and macOS were **NOT TESTED**.

The two inspected Downloads archives excluded private `.env` files. The older portable archive lacked a template. The integration archive contained a template that differed from the active credential. The QA copy included the corrected empty-password template.

## ngrok

**BLOCKED** for a live public smoke test. The installed agent reported `3.39.11-msix-stable` and `ngrok config check` exited 0. The Store app's version 3 config contained an agent token, with zero named tunnels or explicit endpoints. The audit found no ngrok agent process or local listener on port 4040. Public HTTPS, assets, and login and cookie delivery are therefore unverified. The existing token and domain configuration were preserved. The API's HTTPS cookie and cross-origin rules passed local tests.

To restore the account's assigned development URL, use the existing ngrok configuration in a second terminal.

```powershell
ngrok http 8001 --inspect=false
```

If the previous demo used an explicitly configured domain, supply that exact existing HTTPS URL with `--url`. No new public endpoint was started during QA. [Deployment guide](../../docs/DEPLOYMENT_GUIDE.md)
