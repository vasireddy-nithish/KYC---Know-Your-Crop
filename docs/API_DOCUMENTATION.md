# Public API

The interactive schema is at `/docs`, with machine-readable JSON at `/openapi.json`. All paths below use the same origin as the frontend.

| Method and path | Purpose |
| --- | --- |
| GET /health | Platform, database and model health |
| GET /api/database/health | Database mode and reference-data integrity |
| GET /api/field/ | Field service message |
| GET /api/field/health | Loaded field classifier |
| GET /api/field/metadata | Field classes, evaluation, feature importance and data ranges |
| POST /api/field/predict | Rank crops using the seven validated measurements |
| POST /predict | Compatibility alias for the same field prediction handler |
| GET /api/field/history | Latest 50 field predictions in descending time and ID order |
| GET /api/garden/ | Compatibility URL for the garden HTML |
| GET /api/garden/health | Garden service, model and plant count |
| GET /api/garden/metadata | Garden categories, evaluation and global importance |
| GET /api/garden/plants | Search by q and optional category |
| GET /api/garden/plants/{plant_id} | Full plant requirements and source attributes |
| POST /api/garden/recommend | Validate conditions and return ranked eligible plants. Optional limit is 1–77. |
| GET /api/garden/history | Latest 50 garden predictions in descending time and ID order |

## Try the APIs in PowerShell

```powershell
$base = 'http://127.0.0.1:8001'
$field = @{N=90; P=42; K=43; temperature=20.88; humidity=82; ph=6.5; rainfall=203}
Invoke-RestMethod "$base/api/field/predict" -Method Post -ContentType application/json -Body ($field | ConvertTo-Json)
Invoke-RestMethod "$base/api/garden/recommend" -Method Post -ContentType application/json -Body '{}'
Invoke-RestMethod "$base/api/field/history"
Invoke-RestMethod "$base/api/garden/history"
Invoke-RestMethod "$base/api/garden/plants?q=Mentha"
```

A successful prediction includes `X-History-Status` with `saved` after commit, `disabled` in offline mode or `unavailable` when MySQL cannot confirm persistence. Invalid requests return 422 before storage. History returns a JSON array containing ID, UTC creation time, public model inputs, leading recommendation and score. An empty array means no records. An unavailable database returns 503 with a safe diagnostic. A completed no-match garden recommendation has a null recommendation and score.
