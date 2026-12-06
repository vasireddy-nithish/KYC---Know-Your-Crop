# KYC | Know Your Crop

KYC is a B.Tech crop-suitability project. One FastAPI application serves field crop recommendations, home garden recommendations, and a MySQL-backed stakeholder dashboard.

## What KYC solves

Growers need a way to shortlist crops and container plants from the conditions they can measure. KYC ranks candidates, explains the results and shows how changes in conditions can affect the rankings.

- **Farmers** enter field measurements, save recommendations and choose which cases to share.
- **Home gardeners** search the 77-plant catalogue and compare plants for indoor, balcony or terrace conditions.
- **Extension officers** review shared cases and write advisory notes.
- **Administrators** review application health and manage account access.

The stack uses Python, FastAPI, Uvicorn, scikit-learn, MySQL, Jupyter, HTML, CSS and vanilla JavaScript.

| Folder | Contents |
| --- | --- |
| api/, database/ | API handlers, MySQL access and migrations |
| web/ | Dashboard, predictors and local frontend assets |
| field_crop/, models/, datasets/ | Field training code, model artifacts and input data |
| notebooks/, results/ | Garden notebooks and evaluation outputs |
| tests/, research_tests/ | App, database and research regression tests |
| docs/, reports/ | Detailed guides, QA evidence and screenshots |

## Start on Windows

Use 64-bit Python 3.14.6. From the project directory, run either pair of commands.

```powershell
.\setup.bat
.\start.bat
```

```powershell
.\setup.ps1
.\start.ps1
```

The batch files invoke Python directly. If local PowerShell policy permits it, `Set-ExecutionPolicy -Scope Process RemoteSigned` applies only to the current PowerShell session. The direct server command after setup uses the project environment.

If the Windows `py` alias is unavailable, use the full path to your installed Python 3.14.6 executable with `-m venv .venv`, then run `setup.bat`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

On macOS, use `bash setup.sh` and `bash start.sh` with Python 3.14.6 available as `python3.14`. Stop the server with Ctrl+C.

## Choose a workflow

| Open on http://127.0.0.1:8001 | Workflow |
| --- | --- |
| `/` | Portal and module status |
| `/field-crops` | Rank crops, inspect training support and local explanations, and run sensitivity trials |
| `/home-garden` | Search the catalogue, rank container plants, and test recommendation stability |
| `/dashboard` | Create an account, manage saved profiles and predictions, and use officer or administrator features |
| `/docs` | Swagger and interactive API requests |
| `/health` | Combined application health |
| `/api/database/health` | MySQL connectivity and reference-data checks |
| `/api/auth/status` | Account service readiness |

The 77-plant catalogue and 2,200 field records are available through the models and CSVs in offline mode. Enable MySQL for persistence, accounts, and dashboard actions. For a fresh setup, copy `.env.example` to `.env` only when no local configuration already exists. See [MySQL setup](docs/MYSQL_SETUP.md).

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

The default tests use offline fixtures. For the three opt-in live MySQL tests, use a disposable schema as described in the [test report](docs/TEST_REPORT.md). Training and notebook reproducibility are documented in [model evaluation](docs/MODEL_EVALUATION.md).

## Review and demo references

| Guide | Contents |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Source layout, execution flow, and prediction storage |
| [Database design](docs/DATABASE_DESIGN.md) | Schema, ER diagram, migration, and integrity |
| [API documentation](docs/API_DOCUMENTATION.md) | Routes, example payloads, authentication, and Postman |
| [Stakeholder workflows](docs/STAKEHOLDER_WORKFLOWS.md) | Farmer, gardener, officer, and administrator demo |
| [Deployment](docs/DEPLOYMENT_GUIDE.md) | Localhost, trusted HTTPS, and authorized ngrok use |
| [Final checklist](docs/FINAL_REVIEW_CHECKLIST.md) | 40-mark rubric and demo sequence |
| [Viva guide](docs/VIVA_GUIDE.md) | Suggested presentation and technical questions |
| [Test report](docs/TEST_REPORT.md) | Executed checks, observed results, and limits |
| [Final verification report](docs/FINAL_VERIFICATION_REPORT.md) | Independent QA, evidence, defects, and readiness verdict |
| [Change log](docs/CHANGELOG.md) | Repairs and file inventory |

## Screenshots

[Overview](reports/ui-redesign/screenshots/01-homepage.png) ? [Field crops](reports/ui-redesign/screenshots/02-field-crop.png) ? [Home garden](reports/ui-redesign/screenshots/03-home-garden.png) ? [Stakeholder dashboard](reports/ui-redesign/screenshots/06-stakeholder-dashboard.png) ? [All seven screenshots](reports/ui-redesign/browser.md)

[UI redesign and viva explanation](docs/UI_REDESIGN_REPORT.md) ? [Project inventory](docs/PROJECT_INVENTORY.md) ? [Cleanup report](PROJECT_CLEANUP_REPORT.md)
