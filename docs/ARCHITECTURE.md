# Application architecture

```mermaid
flowchart LR
    Browser[Browser or Postman] --> App[FastAPI main:app on port 8001]
    App --> Web["Frontend pages and static assets"]
    App --> Field["Field API"]
    App --> Garden["Garden API"]
    App --> Workspace["Account and stakeholder API"]
    Field --> FieldModel["Selected field model and support reference"]
    Garden --> GardenModel["Garden pipeline and synthetic support reference"]
    Field --> Storage["MySQL transaction layer"]
    Garden --> Storage
    Workspace --> Storage
    Storage --> MySQL[(Local MySQL)]
    CSV["Source CSVs"] --> Research["Training module and notebooks"]
    Research --> FieldModel
    Research --> GardenModel
```

1. The browser fetches a page and the page-specific JavaScript from the same origin. A form sends a JSON body to the corresponding API.
2. FastAPI applies session and CSRF checks for signed-in writes, then Pydantic validates the request. Public recommendation calls work without a session.
3. A request uses the module's loaded model. The field router ranks crops and evaluates training support. The garden router loads the verified catalogue, uses the model to rank candidates, and applies explicit feasibility and safety filters.
4. MySQL mode persists a successful response and its inputs before the API returns. Account ownership and related result summaries share the same transaction when workspace migrations are installed. SQL failures roll back.
5. The browser renders the result and warnings. Signed-in users manage profile presets, history, and editable labels or notes through the dashboard.

| Path | Responsibility |
| --- | --- |
| `main.py`, `api_errors.py` | ASGI entry point, routing, static compatibility, security headers, and shared errors |
| `api/field.py`, `field_crop/` | Field requests, feature columns, reproducible experiment, diagnostics and serving artifacts |
| `api/garden.py`, `kyc_core.py` | Garden API, feature engineering, teacher rules, filters, support and sensitivity |
| `notebooks/`, `run_notebooks.py` | Reproduce the garden experiment and its result files |
| `api/accounts.py`, `database/accounts.py`, `database/workspace.py` | HTTP workflow handlers and role checks, identity persistence, and owner-scoped SQL for profiles, history, feedback and cases |
| `database/store.py`, `database/migrate.py`, `database/__main__.py` | Connection lifecycle, transactions, migration registry and operator commands |
| `web/` | Portal, module views, stakeholder dashboard, scripts, stylesheet and icon |
| `tests/`, `research_tests/` | Integration regressions, optional live MySQL tests and candidate artifact checks |
| `api/archive/`, `field_crop/notebooks/ML_MODELS_original.ipynb` | Historical research records |

The recommendation endpoints run in the FastAPI thread pool. Model artifacts load at process startup and are shared for reads. Each database transaction owns its connection and cursor. See [API documentation](API_DOCUMENTATION.md) and [test report](TEST_REPORT.md).
