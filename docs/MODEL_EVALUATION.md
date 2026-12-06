# Model evaluation

Reference run on Python 3.14.6 and scikit-learn 1.8.0. The original field and garden source CSVs were preserved.

## Field crops

The field dataset has 2,200 rows, seven features and 22 classes, with 100 rows per class. The audit found zero missing values, invalid labels or measurements, duplicate rows, or duplicate feature vectors. It uses fixed stratified splits of 1,320 training, 440 validation, and 440 test rows. Cross-validation stays inside training. Scaling, where used, fits within each fold. Highest mean training cross-validation macro F1 selects the production model. Validation and test metrics are computed under the same split for every candidate.

| Model | Five-fold CV macro F1 | Validation macro F1 | Test accuracy | Test macro F1 |
| --- | ---: | ---: | ---: | ---: |
| Random Forest | 0.99696 | 0.99090 | 0.99545 | 0.99545 |
| Gaussian Naive Bayes | 0.99620 | 0.99090 | 0.99545 | 0.99544 |
| Gradient Boosting | 0.98325 | 0.99545 | 0.98864 | 0.98862 |
| Decision Tree | 0.98084 | 0.98182 | 0.97955 | 0.97942 |
| Support Vector Machine | 0.97968 | 0.97269 | 0.98636 | 0.98634 |
| Logistic Regression | 0.96897 | 0.97281 | 0.97273 | 0.97246 |
| K-Nearest Neighbours | 0.96033 | 0.95894 | 0.97955 | 0.97928 |

Random Forest led Gaussian Naive Bayes by 0.00077 in mean CV macro F1. Both classified 438 of the 440 holdout rows correctly. The selected model's observed test macro precision was 0.99567 and macro recall 0.99545. Macro and weighted F1 are nearly identical because this holdout has balanced class counts. The small selection gap and benchmark timings depend on the split and machine. See the [comparison CSV](../results/field_crop_model_comparison.csv), [fold metrics](../results/field_crop_cross_validation.csv), and [confusion matrices](../results/field_crop_confusion_matrix.csv).

### Explainability and data coverage

The global report compares the fitted Random Forest's impurity importance and held-out permutation importance for all seven measurements. Humidity, nitrogen, and rainfall had the largest mean permutation drops in macro F1 (0.3230, 0.1997, and 0.1942). Local explanations replace one measurement at a time with its training median. The change in the leading crop's model score is expressed in percentage points, and the replacement's support is checked. Correlation between features can move or redistribute importance. Local and global effects describe model behavior and cannot establish agronomic causation. [Importance CSV](../results/field_crop_feature_importance.csv) · [Local example](../results/field_crop_local_explanations.csv)

The physical bounds reject grossly invalid measurements. Gross input limits depend on the application units and scale. The source has no documented conversion for NPK and no specified rainfall measurement period. Within allowed inputs, training per-feature ranges and the mean standardized Euclidean distance to five training examples flag unfamiliar conditions. The threshold was the 95th percentile of validation distances (0.94985). The distance alone flagged 5.00% of validation records, 4.77% of holdout records, and 78.18% of independently sampled in-range synthetic combinations. The synthetic probe shows sensitivity to unusual combinations, with no external field labels for validation. [Training support diagnostics](../results/field_crop_training_support.csv)

### Measurement perturbations

Seeded uniform noise uses absolute half-widths informed by the training spreads, with configurable limits and truncation to physical bounds. These simulate plausible input changes on the supplied scale. Use simultaneous or individual Monte Carlo sampling and inspect the one-at-a-time sweeps. The displayed retention metrics count the observed fraction of trials. Report the trial count, seed, and widths with each claim.

| 250-trial example | Lead crop | Top-one retained | Top-three set retained | Trials supported |
| --- | --- | ---: | ---: | ---: |
| Typical example | Rice | 93.6% | 42.0% | 100% |
| Boundary example | Maize | 42.4% | 9.6% | 100% |
| Unfamiliar example | Chickpea | 100% | 100% | 0% |

A high retention rate can occur in an unfamiliar part of feature space. Show the support and stability results together. Classifier scores reflect relative model outputs on this reference dataset. Independent seasons, farms, crop outcomes and sensor uncertainty remain unverified. [Robustness results](../results/field_crop_robustness.json) · [Sensitivity CSV](../results/field_crop_sensitivity.csv)

## Home garden

The catalogue has 77 plants with provisional attributes. Each of 450 synthetic garden profiles is paired with all 77 plants. A grouped 270/90/90 split keeps all pairs from the same profile together. Training fits imputation, scaling and classifiers only on training pairs. The synthetic target deliberately comes from rules derived from the same measurement margins. Evaluation measures agreement with those rules on unseen generated profiles using the same catalogue.

Random Forest led by validation average precision (0.99495). Its held-out average precision was 0.99744, balanced accuracy 0.99544, precision 0.79868, recall 1.00000 and F1 0.88807. Ranking metrics include 35 test profiles with positive teacher labels. There are no independently observed growth labels. Garden recommendations combine model ranking with explicit feasibility and household safety rules, and every result remains conditional.

In the executed garden robustness examples, balcony top-one retention was 22% and terrace top-one retention was 18%. Both had 35% no-match trials. These results describe the two scenarios under the notebook perturbation ranges. [Model comparison](../results/garden_model_comparison.csv) · [Garden importance](../results/feature_importance.csv) · [Robustness summary](../results/robustness_summary.csv)
