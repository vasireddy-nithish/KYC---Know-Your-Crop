# Project inventory

| Location | Role |
| --- | --- |
| main.py, api_errors.py | Single FastAPI entry point, browser headers and sanitized errors |
| api/field.py, api/garden.py | Public prediction, model data, catalogue and history routes |
| web/ | HTML pages, shared navigation and accessible tables, predictor and catalogue scripts, local branding and the Insights confusion matrix |
| database/ | Local MySQL configuration, transactions, schema, additive migration and reference-data initialization |
| kyc_core.py, datasets/ | Garden validation, feature engineering, ranking, master catalogue and synthetic training pairs |
| field_crop/ | Seven-feature dataset, training and research modules, notebooks, selected serving bundle and metadata |
| models/ | Fitted garden classifier candidates, selected pipeline, support reference and metadata |
| notebooks/, run_notebooks.py, results/ | Garden research workflow, offline evaluation tables, plots and reproducibility evidence |
| api/archive/ | Historical research notebooks and original evaluation results |
| backend/api.py, field_crop/backend/main.py | Compatibility imports for existing callers |
| tests/, research_tests/ | Application, MySQL, validation, model and artifact checks |
| setup.*, start.*, train.ps1 | Environment setup, server launch and optional offline training |
| docs/, README.md, INSTALLATION.txt | Student guides, setup and implementation record |
| KYC.postman_collection.json, requirements.txt, pytest.ini, .env.example | API examples, pinned environment, test discovery and public configuration template |

The reports/verification and reports/ui-redesign directories contain historical evidence. The reports/hero-screenshots directory contains the photographic banner comparisons. See the [final submission inspection](FINAL_SUBMISSION_INSPECTION.md) for the current results.
