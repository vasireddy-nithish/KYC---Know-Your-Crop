> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# Browser and stakeholder verification

**PASS.** Chrome 158.0.8127.108 ran the complete browser harness using Node.js 26.7.0 and Chrome DevTools Protocol. The application ran on loopback port 8002 against the isolated MySQL schema. All accounts and records used fictional QA data. Screenshots removed account email text and cleared credential inputs before capture.

| Scope | Status | Observed result |
| --- | --- | --- |
| Pages and assets | PASS | Homepage, field crops, home garden, dashboard and Swagger rendered. Current CSS returned 200 and revalidated with 304. Chrome retained the cached stylesheet body. Legacy CSS matched the current asset byte for byte. Favicon loaded. All six JavaScript files passed the syntax check. |
| Farmer workflow | PASS | Registration, session persistence after refresh, personal and field profile CRUD, feedback CRUD, canceled and confirmed deletion, field recommendation and alternatives, local explanation, loading state, invalid temperature and low-support warnings, robustness and sensitivity, bookmarks, history and explicit case sharing. |
| Home gardener workflow | PASS | Registration and login, indoor/balcony/terrace presets, CRUD and reopening stored conditions, private history, bookmarks, plant search and requirements, safety filters, visible validation for pot geometry and recommendation stability. |
| Extension officer workflow | PASS | Authorized role and assigned-case access, field inputs and support warnings, side-by-side cases, advisory note CRUD with refresh, unrelated-officer rejection and access removal after consent withdrawal. |
| Administrator workflow | PASS | Sign-in, account controls and officer role assignment, database health, usage counts, dataset imports, model metadata and refresh. A farmer and a gardener received HTTP 403 at the administrative API. |
| HTTP and JavaScript | PASS | Expected denial and validation responses included 401, 403, 404, 405 and 422. No unexpected local HTTP errors, failed local requests, JavaScript exceptions or `console.error` calls appeared in the final run. |
| Responsive and keyboard behavior | PASS | Four website pages exercised at 320, 768 and 1280 pixels. No page overflow, no visible unlabeled form controls, and the skip link received keyboard focus and moved it to the main content on all 12 page/viewport combinations. |
| Representative contrast | PASS | Body text 13.66:1, muted text 6.25:1, primary button text 6.43:1, error text 7.46:1, warning text 7.42:1 and focus indicator on white 6.50:1. |
| Assistive technology and additional browsers | NOT TESTED | Screen reader and second-engine browser checks remain separate. |

## QA-UI-01 — Stale officer case displayed after switching cases

| Item | Detail |
| --- | --- |
| Severity | Medium |
| Reproduction | Sign in as the assigned officer with two shared cases. Delay the first case request by 700 ms in Chrome, select that case, and immediately select the other case. |
| Expected | The most recently selected case stays on screen and the old advisory-note form is unavailable while a different case loads. |
| Actual before correction | The later selection rendered first. The delayed response then replaced it with the old case and its advisory-note form. A rapid switching check also submitted a disposable note to the still-visible previous case. |
| Root cause | The detail renderer applied whichever request finished last and kept the old form live during fetch. A note save could also refresh a case the officer had since left. |
| Correction | `web/dashboard.js` replaces stale controls with a pending state, applies only the newest selection, and refreshes note changes only for the active case. Sign-out and revocation clear the relevant detail state. |
| Regression | The browser harness reproduces the delayed response, checks that the current form is absent while loading, and asserts that the new case remains visible after the earlier request finishes. The unmodified app failed the assertion. The corrected app passed it and the entire browser suite. |

## Reproduction and evidence

Run from the project root with the dedicated QA database environment and the separate Uvicorn test application already running. Use the disposable server and schema guards in the harness.

```powershell
$env:KYC_QA_BROWSER_PORT = '8002'
$env:KYC_QA_BROWSER_CONFIRM_ISOLATED = '1'
node --check reports/verification/browser-check.mjs
node reports/verification/browser-check.mjs
```

The complete run exited with code 0. Browser harness (retired harness) · [Recorded output](browser-run.txt)

`.\.venv\Scripts\python.exe -m pytest -q tests/test_application.py --basetemp=.qa-run/browser-pytest` also passed all five focused application tests in 3.25 seconds with two dependency warnings.

- [Homepage](screenshots/01-homepage.png)
- [Field stability and training support](screenshots/02-field-stability.png)
- [Garden catalogue](screenshots/03-garden-catalogue.png)
- [Farmer history](screenshots/04-farmer.png)
- [Gardener profile](screenshots/05-gardener.png)
- [Officer case](screenshots/06-officer.png)
- [Administrator monitoring](screenshots/07-administrator.png)
- [Mobile dashboard](screenshots/08-mobile-dashboard.png)
