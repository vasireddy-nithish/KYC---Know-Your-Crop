# KYC — Know Your Crop

Enter seven field measurements to rank crops, or describe a container garden to rank suitable plants. The Plant Catalogue shows requirements and safety information. Model Insights explains the trained classifiers. Two public history pages show the latest field and garden predictions saved in MySQL.

## Run locally

Use 64-bit Python 3.14.6. In PowerShell, from the project root:

```powershell
.\setup.bat
.\start.bat
```

The PowerShell equivalents are `.\setup.ps1` and `.\start.ps1`. Open <http://127.0.0.1:8001/>. The supplied models are ready to use. Setup installs the pinned packages and registers the notebook kernel. On Linux, use `bash setup.sh` and `bash start.sh`.

The default configuration serves both models and searches the catalogue using the local data files. To enable shared history, follow the [MySQL setup and migration guide](docs/MYSQL_SETUP.md).

## Demonstrate the workflow

1. Open Field Crops and submit the default conditions. Inspect the ranked crops, training support and local explanation.
2. Open Field Prediction History. Expand the measurements for the newest result. Refreshing this page only reads existing records.
3. Submit the Home Garden form. Inspect the ranked plants, eligibility checks and growing requirements. Open Garden Prediction History to revisit the saved inputs and leading plant.
4. Open Plant Catalogue and search by common or scientific name. Select a plant to inspect the full record.
5. Open Model Insights and switch between the field and garden evaluations. The field score is a classifier estimate. The garden score measures suitability against synthetic training labels.

## Verify and present

```powershell
.\.venv\Scripts\python.exe -m pytest -q
Invoke-RestMethod http://127.0.0.1:8001/health
```

The [API guide](docs/API_DOCUMENTATION.md) includes request examples. Swagger is at <http://127.0.0.1:8001/docs>. Import `KYC.postman_collection.json` into Postman to exercise the same APIs. For a public demonstration, follow the [ngrok instructions](docs/DEPLOYMENT_GUIDE.md).

See the [project inventory](docs/PROJECT_INVENTORY.md), [execution flow](docs/ARCHITECTURE.md), [viva guide](docs/VIVA_GUIDE.md), [model evaluation](docs/MODEL_EVALUATION.md), [implementation report](docs/FINAL_VERIFICATION_REPORT.md) and [final submission inspection](docs/FINAL_SUBMISSION_INSPECTION.md).
