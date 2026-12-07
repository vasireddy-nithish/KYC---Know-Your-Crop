# Four-person viva walkthrough

| Demonstrator | Trace in the code | Explain during the demo |
| --- | --- | --- |
| Field prediction | field.js → api/field.py → field_crop/analysis.py | Enter N, P, K, temperature, humidity, soil pH and rainfall. Interpret the top three probabilities, support check and local explanation. |
| Garden and catalogue | garden.js → api/garden.py → kyc_core.py | Compare plant eligibility and model suitability. Search a scientific name on the catalogue page and inspect pot and light requirements. |
| Database | database/store.py → schema.sql and migration 004 | Trace a successful insert, its ranked children and the commit. Show the new ID in shared history. Explain rollback and the disabled-database message. |
| Evaluation and interface | web/layout.js, Model Insights views, metadata and notebooks | Compare the classifiers and feature importance. Use notebook perturbation results to explain how plausible measurement changes affect rankings. |

The reference field dataset contains 2,200 samples across 22 crops. The garden catalogue has 77 plants. Garden labels come from synthetic conditions. Discuss the difference between matching those labels and predicting independently observed growing outcomes. See [model evaluation](MODEL_EVALUATION.md).
