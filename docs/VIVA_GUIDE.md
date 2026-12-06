# Viva guide

## Suggested presentation

| Slide | Talk track |
| --- | --- |
| 1. Problem and objectives | Explain soil and weather suitability and what can change when a measurement moves. |
| 2. Data and limitations | Show 2,200 labellled field records, 22 classes, and the distinct 77-plant knowledge base. |
| 3. System architecture | Trace browser, FastAPI router, model and MySQL. |
| 4. Field methodology | Explain grouped terminology carefully. The field split is stratified; the garden split is grouped by profile. Show training CV and the holdout table. |
| 5. Explainability and support | Present the permutation plot, a local score change and an unfamiliar combination. |
| 6. Robustness | Compare a supported stable example, a supported unstable example, and a high-retention low-support example. |
| 7. Data and stakeholders | Show the ER diagram, profile CRUD, immutable history and authorized case sharing. |
| 8. Demo and evidence | Run the sequence in the checklist and summarize the observed software and scientific limits. |

## Common questions

**Why did Random Forest ship for field prediction?** It had the highest mean training cross-validation macro F1. Naive Bayes was close. The test set assesses all candidates on a common holdout and did not drive selection.

**How is data leakage controlled?** Field splits are stratified and scaler fitting stays inside the training partition or fold. Garden splits group all candidate pairs for one generated profile, and preprocessing fits on training pairs. Garden target labels are deterministic rule outputs by design.

**What happens at 1000 °C or close to an unfamiliar climate?** Grossly invalid measurements fail request validation. Valid unusual measurements can still return scores with a low-support warning based on training bounds and nearest-neighbour distance.

**What does importance measure?** Permutation importance estimates the change in held-out model performance when a feature is shuffled. Local field explanations use one-at-a-time median replacements and display model-score changes for the current leading crop.

**What does 94% retention mean?** The same top crop was returned in roughly 94 of every 100 simulated trials under the chosen distribution and limits. Retention measures the model under those changes. Independent observations would be needed to estimate cultivation outcomes.

**Why use MySQL for both raw output and related tables?** JSON snapshots preserve the request and complete model output. Normalized tables enforce account ownership and let the service query common results and permissions.

**How are sessions protected?** Passwords use salted scrypt. MySQL stores hashed session and CSRF secrets. Cookies carry opaque session identifiers, expire, and are revoked on logout. Protected writes verify a CSRF token and server-side authorization.

**How would the project improve with more evidence?** Validate against independent field sites and seasons, collect garden outcomes with the supplied empty template, quantify sensor errors, and have crop and garden thresholds reviewed by qualified specialists.
