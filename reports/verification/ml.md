> Historical evidence from the previous release. See the [current verification report](../../docs/FINAL_VERIFICATION_REPORT.md).

# Independent ML verification

## Reproduction

**PASS.** Executed the notebooks with Python 3.14.6 and scikit-learn 1.8.0 in a scratch copy containing code, notebooks, and the original data files. The copy started without generated models. It reused the installed notebook kernel with an isolated runtime directory. The source CSVs and existing field and garden serving artifacts retained their original SHA-256 digests.

| Notebook | Code cells executed | Duration |
| --- | ---: | ---: |
| `field_crop/notebooks/01_train_serving_models.ipynb` | 6 | 30.87 s |
| `notebooks/garden_training.ipynb` | 9 | 11.43 s |
| `notebooks/garden_evaluation.ipynb` | 7 | 15.48 s |

The field model bundle's SHA-256 matched the installed bundle byte for byte. The comparisons, confusion matrices, global importance, local explanations, support diagnostics, and sensitivity data matched the supplied reports within numeric tolerance. Both robustness JSON reports reproduced exactly. Elapsed model training and inference times were excluded from equality checks.

## Field evaluation

**PASS.** Checked 2,200 records, 22 classes, 100 records per class, seven ordered measurements, no missing values, and no duplicate feature vectors. The stratified partitions contained 1,320 training, 440 validation, and 440 holdout rows with no shared indices. Candidate preprocessing runs within each training fold. Reviewed the selection code to confirm it sorts candidates by training cross-validation macro F1, with validation F1 as the tie-breaker, before computing holdout predictions. A separate prediction from the deployed bundle reproduced the holdout confusion matrix.

| Classifier | Five-fold CV macro F1 | Validation macro F1 | Holdout accuracy | Holdout macro F1 |
| --- | ---: | ---: | ---: | ---: |
| Random Forest | 0.996964 | 0.990903 | 0.995455 | 0.995452 |
| Gaussian Naive Bayes | 0.996198 | 0.990903 | 0.995455 | 0.995443 |
| Gradient Boosting | 0.983255 | 0.995452 | 0.988636 | 0.988622 |
| Decision Tree | 0.980844 | 0.981817 | 0.979545 | 0.979423 |
| SVM | 0.979681 | 0.972686 | 0.986364 | 0.986338 |
| Logistic Regression | 0.968972 | 0.972807 | 0.972727 | 0.972464 |
| K-nearest neighbours | 0.960335 | 0.958939 | 0.979545 | 0.979283 |

The selected Random Forest classified 438 of 440 holdout rows correctly. The serving classes and feature order matched metadata. Recomputed each local rice score by replacing only the indicated input with its training median. All seven score deltas matched within rounding tolerance. The reproduced global permutation results were largest for humidity, nitrogen, and rainfall. These describe the behaviour of the classifier on this dataset. The benchmark has no independent farm-outcome validation. [Field model comparison](../../results/field_crop_model_comparison.csv) · [Confusion matrix](../../results/field_crop_confusion_matrix.csv) · [Feature importance](../../results/field_crop_feature_importance.csv)

## Field sensitivity and training support

**PASS.** Independently replayed the uniform draws, probability rankings, nearest-neighbour distances, and per-feature sweeps. All simulations used the default dataset-derived widths, 250 trials, and seed 42. Verified the top-crop switching distribution, top-three membership and mean overlap, class-probability spread, per-feature endpoints, physical bounds, and retention-based stability labels. A separate single-feature-per-trial run on the rice example retained rice and training support in 250 of 250 trials.

| Simultaneous scenario | Baseline crop | Stability | Top crop retained | Trials with support | Mean top-three overlap |
| --- | --- | --- | ---: | ---: | ---: |
| Familiar rice input | Rice | Stable | 234/250 | 250/250 | 0.800 |
| Familiar validation boundary | Maize | Unstable | 106/250 | 250/250 | 0.615 |
| Unfamiliar in-range input | Chickpea | Stable | 250/250 | 0/250 | 1.000 |
| Independently found unfamiliar in-range input | Cotton | Unstable | 140/250 | 19/250 | 0.940 |

The chickpea run emitted low-support guidance despite 100% top-crop retention. The second unfamiliar case came from a seed-1042 combination of independently sampled training feature values. To reproduce it, send `POST /api/field/robustness?trials=250&seed=42` with the following payload.

```json
{"N":110,"P":20,"K":17,"temperature":27.30901814,"humidity":92.39651663,"ph":7.127064207,"rainfall":108.82891709999998}
```

The API returned 422 for 41 invalid requests spanning negative nutrients, invalid pH, temperature extremes, negative or excessive rainfall, out-of-range humidity, missing or null values, invalid scalar types, raw overflow, NaN, and infinity. The valid 400 mm rainfall probe returned 200 with a univariate low-support warning. Individually in-range unfamiliar examples received a separate multivariate warning. [Field robustness inputs and results](../../results/field_crop_robustness.json)

## Garden evaluation

**PASS.** Checked 77 unique catalogue records and a case-insensitive tomato search. Inspected the sunlight, temperature, pH, water-check and container margins of returned candidates. The indoor, balcony and terrace samples yielded 16, 8, and 26 conditional recommendations respectively. The indoor pet safety filter returned plants with a verified catalogue non-toxicity label. The child safety filter returned zero matches and supplied the unavailable-verification reason. A scenario at 0 °C and pH 0 flagged all 12 conditional matches as outside synthetic training support. MySQL-backed retrieval and persistence are covered by the main verification report.

The reproduced garden split grouped all 77 rows of each of 450 synthetic profiles in one split (270 training, 90 validation, 90 test). Independently recalculated held-out average precision from the installed pipeline on 6,930 held-out synthetic labels. The result was **0.99743744**. The comparison and feature importance reproduced. The reported average precision measures agreement with generated rule labels. Observed cultivation performance remains unvalidated.

Two separate API invocations per notebook robustness case reproduced the reported outputs. Balcony top-candidate retention was 22% and terrace retention was 18%. Both had a 35% no-match rate in the 100 valid trials. [Model comparison](../../results/garden_model_comparison.csv) · [Feature importance](../../results/feature_importance.csv) · [Robustness results](../../results/robustness_results.json)

## Confirmed defects and regression checks

| ID | Severity | Reproduction and expected behaviour | Root cause and correction |
| --- | --- | --- | --- |
| ML-QA-01 | Medium | Submit `{"temperature_c":true}` or `{"month":true}` to garden recommendation or robustness. All four before-fix cases returned 200. The type is invalid for a numeric measurement and should return 422. | Pydantic coerced boolean values to numbers. A field-level validator in `kyc_core.py` now rejects boolean measurements. Added endpoint regressions in `tests/test_project.py`. |
| ML-QA-02 | Low | Submit an arbitrary unsupported key in the field robustness `perturbations` object. The response echoed the submitted key. The API should name the invalid object without returning the caller's submitted value. | The key was interpolated into a validation error after nested parsing. Validation in `api/field.py` now checks names before nested parsing and returns the supported choices without reflecting the key. Added coverage in `tests/test_field_research.py`. |

The five new regression cases failed before correction. The affected suite passed afterward with 35 passed, zero failures, and two dependency deprecation warnings. The independent API replay also passed after the fixes.

```powershell
.\.venv\Scripts\python.exe .venv\qa_ml_reproduce.py
.\.venv\Scripts\python.exe .venv\qa_ml_api.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_project.py tests/test_field_research.py research_tests/test_garden_candidate_artifacts.py
```

The first two commands were scratch harnesses for isolated notebook replay and offline HTTP/model cross-checks. To reproduce notebook outputs manually, execute the three notebooks in the listed order in a copy of the project with a configured project kernel.

