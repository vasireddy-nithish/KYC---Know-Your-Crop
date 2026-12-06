# API documentation

Base URL for localhost is `http://127.0.0.1:8001`. All write bodies are JSON unless the route requires no body. Swagger is at `/docs` and the machine-readable contract is at `/openapi.json`.

## Health and public recommendations

| Method | Path | Operation |
| --- | --- | --- |
| GET | `/health` | Model and database health |
| GET | `/api/database/health` | Database and reference dataset status |
| GET | `/api/auth/status` | Account service readiness |
| GET | `/api/field/health`, `/api/field/metadata` | Loaded model, comparison metrics, importance and perturbation defaults |
| POST | `/api/field/predict`, `/predict` | Ranked field crop results with local explanation and training support |
| POST | `/api/field/robustness?trials=100&seed=42` | Seeded field trials and one-at-a-time sweeps |
| GET | `/api/garden/health`, `/api/garden/metadata` | Garden catalogue and synthetic evaluation metrics |
| GET | `/api/garden/plants?q=tomato`, `/api/garden/plants/tomato` | Catalogue search and plant detail |
| POST | `/api/garden/recommend?limit=5` | Ranked conditional candidates, feasibility checks and support |
| POST | `/api/garden/robustness?trials=100` | Stability under model-defined garden perturbations |

### Field prediction input

```json
{"N":90,"P":42,"K":43,"temperature":20.88,"humidity":82,"ph":6.5,"rainfall":203}
```

For field robustness, use the same measurements with optional `"mode": "individual"` and `"perturbations": {"rainfall": 12, "ph": 0.25}`. Half-widths are absolute in submitted units. Unspecified widths use the defaults shown in metadata. Use zero to hold a measurement fixed. Valid trials are 2–500. Original `/predict` clients can continue sending the seven measurements. The legacy selector is ignored.

### Garden example

```json
{"location":"balcony","sunlight_hours":4,"temperature_c":26,"ph":6.5,"diameter_cm":30,"depth_cm":25,"volume_l":12,"category":"vegetable"}
```

Garden defaults fill omitted measurements. Both modules' robustness results include baseline ranking, retention, and trial details. Garden scores measure agreement with a synthetic rule teacher. Field scores come from the selected classifier. See [model evaluation](MODEL_EVALUATION.md).

## Accounts and authorization

`POST /api/auth/register` accepts `email`, `password` (12–128 characters), and `role` (`farmer` or `home_gardener`). `POST /api/auth/login` accepts email and password. A successful registration or login sets the HttpOnly `kyc_session` cookie and a readable `kyc_csrf` cookie. Use the session cookie on protected reads. For signed-in POST, PATCH and DELETE requests, send `X-CSRF-Token` equal to the CSRF cookie. This includes signed-in predictions. Guest calls to prediction endpoints remain available. Guest history stays unassigned to an account.

`GET /api/auth/me` returns the current user. `POST /api/auth/logout` revokes the session. Public registration cannot grant privileged roles. An authorized operator can bootstrap the first admin through the CLI in [MySQL setup](MYSQL_SETUP.md).

| Resource | Read | Create | Edit | Delete |
| --- | --- | --- | --- | --- |
| Personal profile | `GET /api/profile` | `POST /api/profile` | `PATCH /api/profile` | `DELETE /api/profile` |
| Growing presets | `GET /api/profiles[/{id}]` | `POST /api/profiles` | `PATCH /api/profiles/{id}` | `DELETE /api/profiles/{id}` |
| Raw history | `GET /api/history[/{id}]` | Sign in and run a model | Immutable | `DELETE /api/history/{id}` hides an owned result |
| Bookmarks | `GET /api/saved-predictions[/{id}]` | `POST /api/saved-predictions` | `PATCH /api/saved-predictions/{id}` | `DELETE /api/saved-predictions/{id}` |
| Feedback | `GET /api/feedback[/{id}]` | `POST /api/feedback` | `PATCH /api/feedback/{id}` | `DELETE /api/feedback/{id}` |

Personal profiles take `display_name`, optional `location` and `bio`. Presets take a `name`, `module` (`field` or `garden`), and `inputs` validated with that module's measurement rules. Bookmarks take `prediction_id`, `label` and optional `notes`. Feedback takes `subject` and `message`. PATCH accepts changed fields only.

| Role | Routes |
| --- | --- |
| Farmer | `GET /api/officers`, `POST /api/cases` with `prediction_id` and `officer_id`, `DELETE /api/cases/{id}` to revoke |
| Case participants | `GET /api/cases`, `GET /api/cases/{id}` |
| Assigned extension officer | POST under `/api/cases/{id}/notes` and PATCH or DELETE at `/api/cases/{id}/notes/{note_id}` |
| Administrator | `GET /api/admin/overview`, `GET /api/admin/users`, `PATCH /api/admin/users/{id}` |

List routes accept `limit` and `offset` where specified by Swagger. Inaccessible owned records generally return 404 to avoid revealing their existence. Common errors include 401 for a missing session, 403 for role or CSRF violations, 409 for duplicate records, 422 for validation errors, 429 for auth rate limits, and 503 for database, migration or temporary auth capacity failures. Validation errors omit raw submitted values.

## Postman

Import [KYC.postman_collection.json](../KYC.postman_collection.json). Set `base_url`, `email`, and a disposable `password` in the collection or a local environment. Leave the cookie jar enabled for authenticated requests. Registration and login capture the CSRF cookie for later writes. The collection captures IDs from profile, history and bookmark requests so later requests can operate on those records. Run the **Public**, **Session**, and **Signed-in workflows** folders as needed. Registration and login require MySQL schema version 2.
