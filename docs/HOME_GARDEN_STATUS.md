> Historical garden training and evaluation record. Current API and browser checks are in the [verification report](FINAL_VERIFICATION_REPORT.md).

# Historical local verification report

This report records an earlier standalone home-garden verification snapshot. Its notebook workflow, test count and environment details predate the consolidated notebook and integrated repository updates; do not treat it as the current verification result.

The Windows x64 project environment ran Python 3.14.6. Wheel-only dependency setup and pip check passed. An independent pip resolution ignoring installed packages also found compatible wheels for every dependency. Direct package versions appear below.

## Repairs and deliverables

- Earlier pandas 2.2.3 installation attempts selected a source build. The workspace already had pandas 2.3.3. Pinned the remaining direct dependencies in requirements.txt and aligned README.md with the tested interpreter.
- Root models were missing while a separate notebooks/models folder held old artifacts. Updated kyc_core.py, run_notebooks.py and all six notebooks to initialize root directories and execute against the project kernel. Rebuilt every root artifact from the master CSV.
- The first run exposed an unwritable user IPython history database, unencrypted kernel transport and a Windows event-loop fallback. The runner now uses environment-local history/runtime paths, a Windows selector loop and required CurveZMQ encryption. The final run completed without those diagnostics. A connection reset did not recur.
- Historical implementation record: catalogue validation, soil-pH EDA, training metadata, serialization comparisons, and joint and individual robustness probes were updated. At that time, backend/api.py, backend/index.html and tests/test_project.py were also updated for startup diagnostics, health reporting, browser feedback and regression coverage. The former garden page has since moved to web/garden.html with its script in web/garden.js and styles in web/site.css.
- Created IMPLEMENTATION_PLAN.md, setup.ps1, train.ps1, start.ps1 and this report. Regenerated executed notebooks, derived CSVs, figures, evaluation results and models. The source catalogue remains the input.

## Verification

Preprocessing, EDA, training data, training, explainability and robustness all executed successfully. The five fitted pipelines passed prediction comparisons after serialization. The separate pytest process loaded the five candidate files, recommendation_pipeline.pkl and training_support.pkl. All 12 tests passed. Starlette emitted a deprecation warning for its httpx TestClient integration.

The catalogue has 77 low-confidence records. Training used 450 synthetic profiles and 34,650 pairs with disjoint profile splits. Random forest won on validation average precision (0.99495). Held-out AP was 0.99744, precision 0.79868, recall 1.00000, and F1 0.88807. Ranking metrics cover 35 test profiles with positive teacher labels. Joint perturbations retained the first-ranked plant in 22% of balcony trials and 18% of terrace trials, with no eligible plants in 35% of trials in each scenario. See results/garden_model_comparison.csv, robustness_summary.csv and sensitivity.csv.

Live requests verified the landing page, health, metadata, Swagger HTML, OpenAPI schema, search, plant detail, recommendation and robustness endpoints. Invalid geometry returned HTTP 422. Headless Chrome exercised recommendation, robustness, search, detail and invalid input, and checked horizontal overflow at 390 pixels. No JavaScript exception or console.error occurred during those interactions.

## Limits

Testing used one Windows laptop and an existing virtual environment. A second-machine installation, Postman desktop interaction and a full cross-browser visual audit remain unverified. Synthetic-label performance measures agreement with the rule teacher. Collect independent garden outcomes and validate catalogue thresholds before making real-world performance claims.

## Direct dependencies

```text
# KYC Home Garden V3 - Python 3.14
numpy==2.3.5
pandas==2.3.3
scipy==1.16.3
scikit-learn==1.8.0
matplotlib==3.10.8
seaborn==0.13.2
joblib==1.6.0

# Jupyter
jupyterlab==4.6.6
notebook==7.6.5
ipykernel==7.4.0
nbformat==5.11.1
nbconvert==7.17.2
nbclient==0.11.0
jupyter_client==8.10.0

# Backend
fastapi==0.165.0
uvicorn==0.55.0
pydantic==2.14.4

# Testing
pytest==9.2.0
httpx==0.29.0

```
