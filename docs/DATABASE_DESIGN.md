# Database design

| Table | Key and purpose |
| --- | --- |
| dataset_imports | Dataset name identifies the reference CSV fingerprint and expected row count. |
| plants | Plant ID identifies the indexed name, scientific name, category, original catalogue order and full plant attributes. |
| field_crop_samples | Sample ID identifies one labelled row with the seven field measurements. |
| prediction_history | Auto-increment ID identifies one prediction, UTC timestamp, module, action, selected model and validated input/result JSON snapshots. |
| recommendation_results | Composite key (prediction ID, rank position) records one ranked recommendation and model score. Its prediction ID references prediction_history. |
| schema_migrations | Version and checksum identify installed schema revisions. |

One completed prediction can have many ranked results. A garden request with no eligible plants still records the completed analysis and has zero ranked children. The snapshot preserves explanations and source units. The normalized score uses a 0–1 scale. The field history display uses the original percentage. Both public history queries filter on module and action, then sort by timestamp and ID. The API selects only known input fields and the leading recommendation.

Older installations can contain additional private tables. Migration leaves them outside the active schema and keeps all existing relationships intact. The public server never queries those tables. See [migration and access privileges](MYSQL_SETUP.md).
