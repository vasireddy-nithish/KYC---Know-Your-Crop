# Database design

The two original training datasets are imported as reference rows. The existing prediction history stores immutable request and result snapshots. A user-specific relationship provides authorization without altering or reassigning old rows.

```mermaid
erDiagram
    USER_ROLES ||--o{ USERS : defines
    USERS ||--o| USER_PROFILES : has
    USERS ||--o{ AUTH_SESSIONS : opens
    USERS ||--o{ SAVED_PROFILES : owns
    USERS ||--o{ USER_PREDICTIONS : owns
    PREDICTION_HISTORY ||--o| USER_PREDICTIONS : links
    PREDICTION_HISTORY ||--o{ RECOMMENDATION_RESULTS : ranks
    PREDICTION_HISTORY ||--o| ROBUSTNESS_RESULTS : summarizes
    ROBUSTNESS_RESULTS ||--o{ SENSITIVITY_RESULTS : projects
    USER_PREDICTIONS ||--o| SAVED_PREDICTIONS : bookmarks
    USER_PREDICTIONS ||--o{ SHARED_CASES : shares
    USERS ||--o{ SHARED_CASES : receives
    SHARED_CASES ||--o{ ADVISORY_NOTES : contains
    USERS ||--o{ STAKEHOLDER_FEEDBACK : submits
```

| Tables | Design |
| --- | --- |
| `plants`, `field_crop_samples`, `dataset_imports` | Primary keys for reference rows, indexed categories and labels, dataset fingerprints and import counts |
| `schema_migrations` | Version and SHA-256 checksum for each installed schema migration |
| `users`, `user_roles`, `user_profiles` | Unique normalized email, foreign-key role, one editable profile per account, salted password hash |
| `auth_sessions`, `auth_rate_limits` | Hashed tokens, CSRF checks and expiry, with rate-limit windows in MySQL |
| `prediction_history`, `user_predictions` | Immutable version-independent JSON snapshots and indexed user ownership. Existing guest rows have no owner link. |
| `recommendation_results`, `robustness_results`, `sensitivity_results` | Ranked results, stability summaries and one-at-a-time field projections. Complete scenarios and sweep points live in the JSON snapshot. |
| `saved_profiles`, `saved_predictions` | Unique profile preset name per user and module, and one editable bookmark per owned result |
| `stakeholder_feedback`, `shared_cases`, `advisory_notes` | Owner-scoped feedback, explicit sharing with a recipient officer, and notes scoped to the shared case |

Migration 1 maintains the reference tables and original prediction history. Migration 2 adds workspace tables and foreign keys. Migration 3 adds per-feature sensitivity projections for new field runs. These migrations use idempotent statements and a MySQL lock to serialize setup. MySQL DDL can commit partway through an interrupted migration. Once privileges or dependencies are available, rerun the command to finish the unrecorded version.

Queries use parameters for user-controlled values. Ownership joins and composite keys keep bookmarks and cases tied to a user's prediction. Transaction failures roll back prediction writes and related rows together. Saved-result deletion removes the bookmark. History visibility changes preserve agronomic request and result snapshots. Removing a shared case removes access to its advisory notes.

See [MySQL setup](MYSQL_SETUP.md) for permissions, provisioning, and test isolation.
