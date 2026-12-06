# KYC UI redesign and viva guide

## What changed on screen

The approved KYC dashboard drawing was located in Downloads as `donload.jpg.jpeg`. Its contents are SVG. The overview follows its forest-green left rail, breadcrumb and status header, pale welcome panel, four statistics, two illustrated workspaces and three quick links. The page draws each element with local assets and HTML, so links, text selection and keyboard navigation work normally.

| Screen | Previous interface | Redesigned interface |
| --- | --- | --- |
| Overview | Horizontal navigation, introductory text and two entry cards | Grouped sidebar, account area, live status and statistics, welcome card and direct links to the tools and analytics |
| Field crops | Form, results, research and robustness in a vertical sequence | Nutrient and environmental groups beside the results on desktop. Three ranked crops, model scores, local explanation and support warnings come from the prediction. |
| Home garden | Form, results, model details and catalogue on one long page | Grouped conditions, preferences and safety controls alongside plant cards. The catalogue supports search and plant detail. |
| Model Insights | Evaluation details below each predictor | Two model links open the relevant classifier comparison, feature importance, sample information and limitations. The field view includes the held-out confusion matrix. |
| Stability Analysis | Experiments mixed into the predictor page | Each module has an analysis view with its existing inputs, settings and results. The field view includes sensitivity and support. The garden view distinguishes the current simulation from sensitivity examples recorded in the notebook. |
| My Workspace | Role dashboard with a separate top menu | Shared account rail, role-specific headings, section links, consistent forms, tables and buttons. Profile, history, bookmarks, consent, feedback, notes and administration retain their existing workflows. |

## How the pages work

**HTML.** Each of the four HTML documents has a skip link, an `aside` for the sidebar, a `header` for the breadcrumb and health status, and a focusable `main` for the page. A `nav` groups related links. The overview uses a `section` for each group of cards and an `article` for an individual workspace or statistic. Decorative images use empty alternative text because the adjacent headings already name the destination. The confusion matrix has descriptive alternative text and opens at full size.

Predictor inputs use their original names and labels. A `fieldset` collects related controls and its `legend` names the group. Plain links switch between the models and open named views. The `data-show` attribute lists the views in which a section belongs. JavaScript sets the built-in `hidden` property to switch sections. A native `details` element opens a comparison table or a longer explanation when its `summary` is activated. Status regions announce async updates. Column headings and table captions remain available to assistive technology.

**CSS.** Shared custom properties define the colours once. The desktop sidebar has a fixed position and the body reserves its width. Flexbox places items along one axis, for example an icon beside its label. Grid creates equal columns for statistics, growing workspaces and predictor panels. A minimum track width of zero allows panels to shrink while wide tables scroll inside their own wrapper. Rounded borders separate cards. The local SVG files describe simple outlines and filled shapes, and the icon sheet lets different links reuse one file.

Media queries change layout at specific viewport widths. At 900 px and narrower the header offers a menu button. The smaller layouts stack the predictor panels, form controls and workspace cards. Focus outlines show the position of the keyboard cursor. The active link carries `aria-current`. The mobile menu button updates `aria-expanded`, and the page behind an open menu is temporarily `inert`, which excludes it from keyboard interaction. Escape closes the menu and returns focus to the opener.

**Navigation.** Workspace groups Overview, Field Crops and Home Garden. Analytics groups Model Insights and Stability Analysis. Account leads to My Workspace and Developers leads to Swagger at `/docs`. From the garden, the analytics links open the garden view. The other entry points default to field analytics. Both analytics screens provide a link to the other model. The fragment after `#` selects a view inside the document. The server continues serving the original routes.

## JavaScript walkthrough

| Function | What to explain in the viva |
| --- | --- |
| `icon`, `buildLayout` | Select a drawing from the local icon sheet and build the same sidebar and header in each document from four small lists of links. Dynamic account names use text content. |
| `updateNavigation` | Read the route and current fragment, mark the matching link, and update the breadcrumb. A loaded profile keeps its query string while switching views in the same module. |
| `toggleSidebar` | Set the menu's open class, accessibility state and keyboard focus. The open, close, Escape and screen-size listeners call the same function. |
| `setAccount`, `loadAccount`, `signOut` in layout.js | Show the guest or authenticated account and role, fetch a supplied display name, and use the existing logout request. The dashboard feeds its already-loaded account into the sidebar as login, logout or the profile changes. |
| `loadSystemStatus` | Read platform, database and model health, then check account readiness. The badge reports the observed state, including failure and disabled states. |
| `loadFieldStatistics`, `loadGardenStatistics` | Read each module's metadata independently. The field count is the number of class names, classifier count is the number of metric rows, sample count comes from the dataset row count, and the garden count comes from the catalogue. Errors appear alongside the statistics. |
| `groupConditions` | Move each existing labeled field into the appropriate group. The same input object keeps its value, validation and listeners. |
| `enablePredictorViews`, `showView`, `resetConditions` | Listen for fragment changes and reset clicks. Show the corresponding sections, set the title, and restore defaults on request. Switching between a module's predictor and analytics keeps the form in memory. |
| `resultActions`, `restoreSubmittedConditions` | The analysis link remembers the inputs used for that particular result. Clicking it restores those values before opening stability. A signed-in user can also go to prediction history to save the result. |
| `modelFacts`, `renderMetadata`, `renderGardenMetadata` | Format API metadata into labeled values, tables and bars. Permutation importance reports a change in the evaluation metric after a feature is shuffled. |
| `loadSensitivityExamples` | On first opening the garden examples, read the small local CSV generated by the notebook and show its reference profiles and rankings in a table. |

A direct link to prediction history can arrive before the signed-in dashboard has loaded. The updated `showWorkspace` waits for the initial sections to finish populating, checks the current user and fragment again, then scrolls the requested section into view.

The skip-link listener focuses main without overwriting an analytics fragment. Returning to a cached document reloads session-dependent UI. Existing request helpers in `site.js` send same-origin JSON and attach the CSRF header to signed-in writes. Submit handlers display loading feedback, then render the API result or error. The field and garden tools still call their respective prediction and robustness endpoints. The field form sends the same seven measurements, perturbations, trial count and seed. The garden simulation uses its original 100-trial request. All account operations continue to use the existing permission-checked endpoints. The officer detail view still checks that the response belongs to the newest case request.

**Interpreting results.** A field score ranks crops according to the fitted classifier. Garden suitability reflects synthetic training labels and applicable growing or safety constraints. Retention measures how often a simulated change preserves a choice. Training support separately describes coverage by the reference data. The empty result panels stay visible until the user submits conditions. No new prediction, metric, score or status is inferred by the layout.

## File inventory

| Change | Files |
| --- | --- |
| Edited page markup | `web/index.html`, `web/field.html`, `web/garden.html`, `web/dashboard.html` |
| Edited styles and page logic | `web/site.css`, `web/home.js`, `web/conditions.js`, `web/field.js`, `web/garden.js`, `web/dashboard.js` |
| Added shared layout and predictor styling | `web/layout.js`, `web/predictors.css` |
| Added local artwork | `web/icons.svg`, `web/welcome-sprig.svg`, `web/field-illustration.svg`, `web/garden-illustration.svg` |
| Added public copies of evaluation outputs | `web/field_crop_confusion_matrix.png` from `results/field_crop_confusion_matrix.png`; `web/garden_sensitivity.csv` from `results/sensitivity.csv`. Both copies matched the originals byte for byte. |
| Edited test and documentation | `tests/test_integration.py` checks the approved welcome heading in place of the former homepage headline. `TEST_REPORT.md` records the redesign run. |
| Added report and evidence | This report; the frontend archive and inventory, browser harness, browser results, runtime results and seven screenshots under `reports/ui-redesign/`. |

The server on port 8001 serves all new files through its existing static mount. The redesign required zero presentation routes, schema changes, account changes on the installed database, model retraining or dependencies. A frontend-only checkpoint captures the 12 original files and an inventory records the former element IDs, requests and events. The ZIP is in the private cleanup backup. [Inventory](../reports/ui-redesign/frontend-before-inventory.txt)

## Verification

| Run | Observed result |
| --- | --- |
| Default suite before edits | 65 passed, three isolated-MySQL tests skipped, two dependency warnings, 10.82 s |
| Default suite after edits | 65 passed, three isolated-MySQL tests skipped, two dependency warnings, 9.21 s |
| Full suite against separate MySQL | 68 passed including all three live tests, zero skips, two dependency warnings, 17.97 s |
| Dependency and static checks | pip check passed. Node checked all seven application scripts. Parsing all four HTML files found unique IDs and existing local asset references. All four SVGs parsed. |
| Existing Newman collection | 42 requests, 48 assertions, zero failures |
| Supplemental stakeholder API run | 23 requests, 30 assertions, zero failures |
| Installed app on port 8001 | Four HTML pages, 16 local frontend assets, Swagger, health and account readiness checked. API description still contains 36 paths. |

Before-and-after read-only snapshots matched all six checked table hashes and administrator presence. Database reads confirmed 77 plants, 2,200 field samples, the active administrator with ID 1, three field and four garden history entries, 23 ranking rows and one owner link. Separate local instances also verified the status badge with disabled MySQL and an unavailable service. The live tests, Newman writes and browser sign-ins used a disposable MySQL instance. [Runtime evidence](../reports/ui-redesign/runtime.md)
## Browser verification and screenshots

Desktop Chrome ran the existing four-role regression harness adapted to the new navigation and result panels. The run exercised registration, sign-in, session persistence on refresh, logout, profile CRUD, saved recommendations, immutable history, catalogue search, both prediction tools and stability requests. It checked risk warnings, classifier tables, permutation bars, the administrative controls, consent withdrawal and the officer case-switch race. It also exercised all seven sidebar destinations, direct analytics links, module switching, keyboard skip and mobile menu controls. Eight page/view URLs at three widths yielded **24 responsive checks**. Chrome reported zero unexpected local HTTP failures, failed local requests, JavaScript exceptions or console errors. [Browser evidence](../reports/ui-redesign/browser.md) · [Reproducible browser checks](../reports/ui-redesign/browser-check.mjs)

| Overview and predictors | Analytics and account views |
| --- | --- |
| [Overview dashboard](../reports/ui-redesign/screenshots/01-homepage.png) | [Model Insights](../reports/ui-redesign/screenshots/04-model-insights.png) |
| [Field crop prediction](../reports/ui-redesign/screenshots/02-field-crop.png) | [Stability Analysis](../reports/ui-redesign/screenshots/05-stability-analysis.png) |
| [Home garden recommendations](../reports/ui-redesign/screenshots/03-home-garden.png) | [Administrator dashboard](../reports/ui-redesign/screenshots/06-stakeholder-dashboard.png) |
| [Mobile overview](../reports/ui-redesign/screenshots/07-mobile-layout.png) | |

Screenshots use guest or disposable test sessions. The capture routine conceals identifiers and clears credential inputs before taking each image.

## Review boundaries

The verification covered local Chrome, the installed application and disposable MySQL. A public ngrok tunnel, other browsers and physical mobile devices were outside this run. All frontend links and fetches remain same-origin and compatible with the existing deployment paths. Credential rotation from the earlier verification remains pending and requires the database owner's authorization. The redesign used the installed credentials as configured and left the shareable password template empty. [Earlier verification](FINAL_VERIFICATION_REPORT.md)
