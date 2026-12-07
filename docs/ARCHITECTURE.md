# Execution flow

1. `main.py` serves the HTML and local assets. `layout.js` builds the navigation. `conditions.js` builds the form and reads named input values.
2. `field.js` or `garden.js` sends the JSON body through `site.js`. FastAPI validates field ranges, garden geometry and input types before entering the prediction handler.
3. `api/field.py` passes the validated measurements to the selected classifier through `field_crop.analysis.prediction`. It ranks crops and calculates support and local explanations. `api/garden.py` uses the verified catalogue, growing-condition filters, fitted pipeline and support reference in `kyc_core.py`.
4. Each completed handler calls `database.store.save_prediction` once. One transaction inserts the input/result snapshot and ranked rows. SQL errors roll back the transaction. The handler returns the model JSON and a storage-status header.
5. The predictor renders the results and storage status. A separate GET reads up to 50 completed predictions for the selected module. `history.js` renders the public fields with DOM text nodes.
6. Catalogue search and detail read the plant records independently. Model Insights reads metadata and evaluation artifacts. Neither workflow creates prediction records.

## Model loading

Routers load the supplied model artifacts at startup and verify compatibility with the local dataset and feature schema. Training and perturbation experiments run offline. See [evaluation details](MODEL_EVALUATION.md).
