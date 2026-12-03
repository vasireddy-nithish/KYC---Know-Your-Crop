# KYC — Know Your Crop | Integrated website

One FastAPI application hosts two independent recommendation modules and three HTML pages. The trained models load once at startup, and both modules can accept requests concurrently. No second terminal, separate frontend server, CORS configuration or second ngrok tunnel is required.

## Windows quick start (Python 3.14.6, x64)

Extract the ZIP. Open the extracted **KYC_Integrated** directory in VS Code, then open PowerShell there. Use the included scripts (no activation needed):

```powershell
.\setup.ps1
.\train.ps1
.\start.ps1
```

Setup creates a local `.venv`, installs the Windows-tested garden dependency pins and registers the notebook kernel. Training rebuilds both field-crop serving classifiers, executes all six garden notebooks and runs the integrated tests. Run training on first setup for maximum portability, since the included field artifacts were generated on Python 3.13.5 / Linux and the garden artifacts were generated on Windows Python 3.14.6. Both use scikit-learn 1.8.0. Subsequently, simply run `.\start.ps1` when models and environment are unchanged. Stop the server before training.

If scripts are blocked, check your organization's policy. For your own trusted local scripts, a session-scoped `Set-ExecutionPolicy -Scope Process RemoteSigned` may help (downloaded files may still need to be unblocked after inspection). Alternatively invoke the local interpreter directly after setup:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

## Website

| Page | URL |
|---|---|
| Home / choose module | http://127.0.0.1:8001/ |
| Field crop recommendation | http://127.0.0.1:8001/field-crops |
| Home garden | http://127.0.0.1:8001/home-garden |
| Combined Swagger | http://127.0.0.1:8001/docs |
| Both model health checks | http://127.0.0.1:8001/health |

Keep the server terminal running. Open both module pages in separate tabs if desired. Each page calls its own API on the same origin. `Ctrl+C` stops the server.

## API and Postman

All examples use `http://127.0.0.1:8001` as the base. Send POST bodies as JSON.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Both services loaded |
| GET | `/api/field/health` | Field model health |
| GET | `/api/field/metadata` | Field training metadata |
| POST | `/api/field/predict` | Original field recommendation contract |
| POST | `/predict` | Legacy field endpoint alias |
| GET | `/api/garden/health` | Garden model health |
| GET | `/api/garden/metadata` | Garden metadata |
| GET | `/api/garden/plants?q=tomato` | Search catalogue |
| GET | `/api/garden/plants/tomato` | Plant details |
| POST | `/api/garden/recommend?limit=5` | Rank plants |
| POST | `/api/garden/robustness?trials=100` | Sensitivity testing |

Field example:

```json
{"N":90,"P":42,"K":43,"temperature":20.88,"humidity":82,"ph":6.5,"rainfall":203,"model_name":"naive_bayes"}
```

Use `random_forest` to switch classifiers. Garden example:

```json
{"location":"balcony","sunlight_hours":4,"temperature_c":26,"ph":6.5,"diameter_cm":30,"depth_cm":25,"volume_l":12,"category":"vegetable"}
```

Unspecified garden fields use existing model defaults. See combined Swagger for all fields. The original home-garden endpoints are namespaced under `/api/garden`; use the new URLs for external clients.

## Training and notebooks

- `field_crop/Crop_recommendation.csv`: original 2,200-row, 22-class dataset (unchanged).
- `field_crop/train.py`: trains the two original serving classifiers using the notebook's stratified 80/20 split and original estimator settings; saves locally rebuilt pickles and metadata, compares serialization predictions and exports metrics.
- `field_crop/notebooks/01_train_serving_models.ipynb`: reproducible serving-model notebook. Run it from JupyterLab or use `python -m field_crop.train` in the project environment.
- `field_crop/notebooks/ML_MODELS_original.ipynb`: original research notebook with portable CSV lookup. This is a historical reference, not part of the serving workflow. It includes optional XGBoost experiments that need an additional XGBoost dependency if run. Its old model binaries are deliberately not included because they used an incompatible scikit-learn version and are unnecessary for serving.
- `notebooks/01_...06_...`: original six garden notebooks; unchanged model logic.
- `datasets/`, `models/`, `results/`, `kyc_core.py`: original home-garden dataset, trained pipelines, results and logic.
- `backend/api.py`: original garden API. `backend/index.html` adds navigation and the new API prefix.
- `main.py`: integrated ASGI entry point. `web/`: landing page, field HTML page, field JS, shared CSS.
- `HOME_GARDEN_README.md`, `HOME_GARDEN_STATUS.md`: historical standalone module documentation; commands and URLs there refer to the pre-integration version.

Interactive notebooks: after setup, run `.\.venv\Scripts\python.exe -m jupyterlab`. Select the **Python (KYC Garden)** kernel for either module. To regenerate only field models: `.\.venv\Scripts\python.exe -m field_crop.train`. To regenerate only garden models: `.\.venv\Scripts\python.exe run_notebooks.py`.

## Public demo (optional)

Once the site works locally, use your existing authorized ngrok configuration to expose port 8001. One tunnel serves all three pages and both APIs. For a configured static domain, use your own configured domain option rather than assuming a new tunnel keeps the same URL. This project does not start ngrok or share credentials. The prototype has no authentication or rate limiting, so avoid production use and sensitive inputs.

## Scientific and verification limits

The garden dataset has 77 low-confidence records. Its ML model learns synthetic rule labels; scores are not growth probabilities. The field dataset holdout results do not establish field performance. Neither module is a substitute for local agronomic advice. The original field nutrient measurement scale is undocumented in the uploaded archive, so the UI avoids claiming a conversion. The integration uses a single process with independent model objects and synchronous endpoints that can serve simultaneous requests through FastAPI's thread pool; no guarantee of CPU speedup or fault isolation is made. Both artifacts must load for the combined app to start.

See `INTEGRATION_STATUS.md` for actual verification and limitations. Windows scripts were adapted from the supplied previously tested project but this integrated archive has not been run on a fresh Windows machine. Browser automation was attempted and blocked by the sandbox policy. Load only trusted pickle files; regenerate from supplied source if uncertain.

## MySQL integration (4.1)
See [MYSQL_SETUP.md](MYSQL_SETUP.md) for local MySQL provisioning, seeding, testing and data architecture. With no `.env` configuration, the original CSV-only demonstration remains available.
