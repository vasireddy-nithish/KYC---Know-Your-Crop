> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# UI redesign browser verification

The final run passed with exit code 0. Chrome 158.0.8127.108 exercised the redesigned interface against a separate FastAPI process on loopback port 8002 and a disposable MySQL schema on port 33316. All sign-ins, predictions, state changes and negative API checks used that application. The test used synthetic growing profiles and test identities from the reserved `example.invalid` domain. [Recorded output](browser-run.txt)

| Area | Browser observations |
| --- | --- |
| Overview and navigation | The four metadata values were 22 crops, 77 plants, seven classifiers and 2,200 samples. Explore KYC moved to the workspace cards. Grouped sidebar links, active item, breadcrumb and Swagger worked. The ready service badge reported connected MySQL and ready accounts. A browser-only simulation of an unavailable database changed its label. |
| Field crops | The default recommendation returned rice with alternatives and a local explanation. Invalid temperature failed form validation. An unfamiliar temperature displayed training-support warnings. The last submitted measurements remained available for stability after the form was edited. Individual perturbations, eight trials and seed 17 produced retention, overlap and one-at-a-time sensitivity. |
| Home garden | Reopened a terrace profile, inspected ranked plants, requirements and safety evidence, exercised a pot-geometry error and combined safety filters, and ran the 100-trial stability test. An empty catalogue search returned 77 plants. Searching for tomato opened its watering and other requirements. |
| Model insights and stability | The field and garden mode links selected the intended module. Direct entry rendered the correct section. Classifier comparison, permutation bars, the local field confusion matrix image and the garden notebook sensitivity table loaded. |
| Farmer and home gardener | Registered and signed in, refreshed the document, created and edited growing profiles, reopened saved conditions, updated and deleted profile records, reviewed history and managed bookmarks. The farmer created, edited and deleted feedback. Both roles received 403 for administration. |
| Extension officer | Two shared cases could be compared. With the earlier response delayed 700 milliseconds, the last selected case and its notes stayed active. Note creation, editing and deletion worked. The other officer lacked access. Revoking consent removed the assigned officer's case access. |
| Administrator | Changed a test user's role to extension officer and refreshed service, model and import monitoring. Sidebar sign-out cleared the account and returned to the sign-in form. |
| Layout and accessibility | Eight page/view URLs at widths of 320, 768 and 1280 pixels had no document overflow, duplicate IDs or visible unlabeled form controls. Keyboard skip moved focus to main on all 24 combinations. Open, close, Escape and navigation worked in the compact sidebar. |
| Assets and errors | Legacy and current stylesheets matched. Conditional stylesheet revalidation returned 304 and Chrome reused its body. Favicon, icons, illustrations and analytics assets loaded. Chrome recorded zero unexpected local HTTP errors, failed local requests, uncaught exceptions or console errors. The intentionally exercised status codes were 401, 403, 404, 405 and 422. |

The screenshot helper replaces email addresses and generated account names with “Demo account” and clears credential and personal-name fields before capture. The examples show fictional conditions. The desktop screenshots use 1280 × 900 CSS pixels and the mobile overview uses 320 × 900.

| Captures | |
| --- | --- |
| Overview | [Desktop](screenshots/01-homepage.png) · [Mobile](screenshots/07-mobile-layout.png) |
| Growing tools | [Field crop](screenshots/02-field-crop.png) · [Home garden](screenshots/03-home-garden.png) |
| Analytics | [Model Insights](screenshots/04-model-insights.png) · [Stability Analysis](screenshots/05-stability-analysis.png) |
| Account | [Administrator dashboard](screenshots/06-stakeholder-dashboard.png) |

The run used Chrome's emulated viewports on Windows. Physical touch devices, screen readers and other browser engines were outside this verification.

## Repeating the check

The browser harness (retired harness) uses the Chrome DevTools Protocol and the installed desktop Chrome. Each run creates a temporary browser profile and fictional test accounts. The harness requires a separate loopback application and an isolated MySQL test schema. Run it from the project root with the dedicated environment set.

```powershell
node --check reports/ui-redesign/browser-check.mjs
node reports/ui-redesign/browser-check.mjs
```

The script checks that the test schema name ends in `_test`, that the configured database name matches `KYC_DB_LIVE_TEST_NAME`, and that MySQL is on a separate loopback port. The browser port must exceed 8001 and `KYC_QA_BROWSER_CONFIRM_ISOLATED` must equal `1`. The dedicated MySQL user and password come from the test process environment. The script avoids saving account identifiers or credentials in its output.

## Regression fixed during the redesign

“Save from prediction history” initially opened the expected dashboard URL while leaving the history heading below the viewport. At initial navigation, authentication and the signed-in role sections were still loading. The final dashboard waits for the initial role data, verifies the selected fragment and account, then scrolls to the visible section. Chrome reproduced the issue before the correction. The retained check clicks the result link and confirms that the history heading enters the visible viewport.
