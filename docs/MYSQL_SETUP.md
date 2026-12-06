# MySQL setup

KYC uses MySQL 8.0 or later and the pinned Connector/Python dependency. It accepts a local loopback database host. The existing `.env` takes effect when the process has no override. Keep the MySQL port private.

## Provision an empty database

Run this as an authorized MySQL administrator. Substitute your chosen database, account and strong password.

```sql
CREATE DATABASE IF NOT EXISTS kyc CHARACTER SET utf8mb4;
CREATE USER 'kyc_app'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_A_STRONG_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, REFERENCES
ON kyc.* TO 'kyc_app'@'127.0.0.1';
```

For an existing installation with the original project grants, sign in to MySQL using the application account and check `SELECT CURRENT_USER(), DATABASE();`. An authorized administrator can grant missing privileges using that account's exact host and database. The example below matches the supplied installation names. Skip the grant if it is already in place.

```sql
GRANT UPDATE, REFERENCES ON kyc.* TO 'kyc_app'@'127.0.0.1';
```

A separate migration account can hold `CREATE`, `INDEX` and `REFERENCES` if preferred. The application account needs read access to the reference tables and migrations. It needs the appropriate `SELECT`, `INSERT`, `UPDATE` and `DELETE` privileges for transactions in the application tables. Catalogue and training-data editing is unavailable through the website.

## Configure and migrate

Use the project Python environment and keep local credentials in `.env`. This example copies `.env.example` only for an unconfigured checkout.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set `KYC_DB_MODE=mysql`, `KYC_DB_HOST`, `KYC_DB_PORT`, `KYC_DB_NAME`, `KYC_DB_USER` and `KYC_DB_PASSWORD`. The template uses `127.0.0.1:3306`, database `kyc`, and user `kyc_app`. Enter your own password only in the private `.env`. Set `KYC_DB_MODE=off` for CSV/model operation without account or persistence features.

For a fresh schema, install the migrations and import the two source datasets.

```powershell
.\.venv\Scripts\python.exe -m database init
.\.venv\Scripts\python.exe -m database status
```

For a populated original KYC schema, retain your existing data and credentials. Check `/api/auth/status` first. A database already at version 3 needs only the status checks below.

```powershell
.\.venv\Scripts\python.exe -m database status
.\.venv\Scripts\python.exe -m database history-count
```

If a schema upgrade is pending and the account has the necessary privileges, run `.\.venv\Scripts\python.exe -m database migrate` in the project shell.

`init` seeds empty reference tables and verifies existing imports. A fingerprint or row-count mismatch stops the operation. Migrations are additive and recorded by version and checksum. See [database design](DATABASE_DESIGN.md).

## Check status

- `GET /api/database/health` reports connected with 77 plants and 2,200 samples, or disabled when explicitly offline.
- A database failure returns HTTP 503 with a safe error message and diagnostic code, such as invalid credentials, missing database, missing tables or dataset mismatch.
- `GET /api/auth/status` reports whether the account schema is ready. An original four-table database can serve predictions while account migration is pending. Migration 3 enables queryable sensitivity summary rows for new field robustness runs.
- Once a demo user has registered, an authorized local operator can bootstrap an administrator with `python -m database promote-admin demo-admin@example.com`. The admin dashboard manages further role changes.

## Run opt-in live tests

Provision a separate database with a name such as `kyc_review_test` and grant privileges to a dedicated test user using the provisioning SQL above. In a new PowerShell session, configure `KYC_DB_MODE=mysql`, the test host, port, user and password in process variables. Set the dedicated schema explicitly.

```powershell
$env:KYC_DB_NAME = 'kyc_review_test'
$env:KYC_DB_LIVE_TEST_NAME = 'kyc_review_test'
$env:KYC_DB_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m pytest -q -m mysql_live --basetemp=.pytest_mysql
```

Close that terminal when finished to discard its overrides. Live tests write disposable accounts and predictions to the dedicated schema. Ordinary tests force offline mode unless they substitute mocked database access.
