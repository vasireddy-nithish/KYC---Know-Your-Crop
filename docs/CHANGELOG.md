# Change log

## KYC 4.2 | Final review implementation

### Bugs reproduced and corrected

| Finding | Correction |
| --- | --- |
| The HTML used the correct `/assets/site.css` path. The stylesheet contained only garden-scoped rules, and older `/site.css` requests still returned 404. | Restored shared layout, form, focus and mobile styles. Added compatible GET and HEAD routes for the old stylesheet and favicon. |
| No favicon asset or route existed. | Added one icon at the conventional browser path and linked it from each page. |
| Downloaded PowerShell scripts could be blocked. The previous batch wrappers invoked a bypass. | Batch launchers now invoke the local Python environment directly. The documentation covers the direct command and a process-scoped Windows option. |
| Garden notebooks required a literal `.venv` path, conflicting with the documented macOS environment. | Accepted both supported project environments and reran the grouped training and evaluation workflows. |
| The field training entry point only evaluated Random Forest; large, unphysical values reached inference. | Compared seven classifiers, selected by training CV, rejected grossly invalid values, and flagged valid unfamiliar measurements by training ranges and nearest-neighbour distance. |
| Field predictions lacked explainability, stability measurement and data coverage evidence. | Added global and local explanations, seeded sensitivity analysis, report artifacts, and browser charts. |
| Database initialization replaced reference tables even in a populated database; the example configuration was absent. | Added additive versioned migrations, empty-only imports, explicit dataset drift handling, and `.env.example`. |
| Prediction history was anonymous, and the app lacked authenticated CRUD and stakeholder roles. | Added salted scrypt, cookie and CSRF controls, MySQL-backed throttling, ownership checks, saved profiles, private history, feedback, consent-based cases and administrator controls. |
| Invalid request responses could echo submitted values. | Added centralized validation redaction, diagnostics with safe codes, and aggregate server-error counts. |
| Live tests could use the normal database configuration. | Require opt-in plus a dedicated test schema name. Verified rollback and migrations on a separate MySQL instance. |

### Source file inventory

**Created**

- Configuration and clients: `.env.example`, `KYC.postman_collection.json`.
- Workspace: `api/accounts.py`, `database/accounts.py`, `database/workspace.py`, `database/migrate.py`, `database/migrations/002_workspace.sql`, `database/migrations/003_sensitivity.sql`.
- Field research: `field_crop/config.py`, `field_crop/analysis.py`, `field_crop/reporting.py`, `field_crop/backend/models/serving_bundle.pkl`.
- Website: `web/conditions.js`, `web/dashboard.html`, `web/dashboard.js`, `web/favicon.ico`, `web/home.js`, `web/site.js`.
- Tests: `tests/test_application.py`, `tests/test_field_research.py`, `tests/test_workspace.py`.
- Documentation: `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `MODEL_EVALUATION.md`, `STAKEHOLDER_WORKFLOWS.md`, `TEST_REPORT.md`, `DEPLOYMENT_GUIDE.md`, `FINAL_REVIEW_CHECKLIST.md`, `VIVA_GUIDE.md`, `CHANGELOG.md`.
- Field reports under `results/`: `field_crop_class_distribution.csv`, `field_crop_confusion_matrix.csv`, `field_crop_confusion_matrix.png`, `field_crop_cross_validation.csv`, `field_crop_data_quality.csv`, `field_crop_eda.png`, `field_crop_feature_correlations.csv`, `field_crop_feature_importance.csv`, `field_crop_feature_importance.png`, `field_crop_feature_summary.csv`, `field_crop_local_explanation.png`, `field_crop_local_explanations.csv`, `field_crop_model_comparison.png`, `field_crop_robustness.json`, `field_crop_robustness.png`, `field_crop_sensitivity.csv`, `field_crop_training_support.csv`, `field_crop_training_support.png`.

**Modified**

- Entry points and configuration: `.gitignore`, `main.py`, `api_errors.py`, `requirements.txt`, `pytest.ini`, `setup.bat`, `setup.ps1`, `setup.sh`, `start.bat`, `start.ps1`, `start.sh`, `train.ps1`.
- API, database and training: `api/field.py`, `api/garden.py`, `database/__main__.py`, `database/store.py`, `field_crop/train.py`, `field_crop/backend/main.py`, `field_crop/backend/models/metadata.json`, `field_crop/notebooks/01_train_serving_models.ipynb`, `notebooks/garden_training.ipynb`, `notebooks/garden_evaluation.ipynb`.
- Website and tests: `web/index.html`, `web/field.html`, `web/field.js`, `web/garden.html`, `web/garden.js`, `web/site.css`, `tests/test_database.py`, `tests/test_integration.py`.
- Documentation: `README.md`, `MYSQL_SETUP.md`, `INTEGRATION_STATUS.md`, `INSTALLATION.txt`, `HOME_GARDEN_README.md`.
- Re-executed report: `results/field_crop_model_comparison.csv`.
- Garden workflow output refreshed: `models/metadata.json`, `models/{decision_tree,gradient_boosting,knn,logistic_regression,random_forest,recommendation_pipeline,training_support}.pkl`, and `datasets/{plants_clean,garden_profiles,training_data}.csv`.
- Refreshed garden result files under `results/`: `category_counts.png`, `data_quality.csv`, `feature_importance.csv`, `feature_importance.png`, `garden_model_comparison.csv`, `model_comparison.png`, `robustness.png`, `robustness_results.json`, `robustness_summary.csv`, `sensitivity.csv`, `soil_ph.png`, and `temperature_distribution.png`.

The two source dataset files and the local `.env` retained their original SHA-256 digests. The checkout had no `.git` directory. Source control history and staged changes could not be inspected.
