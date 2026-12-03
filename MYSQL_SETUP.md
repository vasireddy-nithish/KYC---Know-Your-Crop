# KYC Integrated — MySQL setup

This upgrade targets the KYC Integrated ZIP, not later uninspected edits in GitHub. It adds MySQL Server 8.0+ (8.4 LTS recommended) through Oracle MySQL Connector/Python 9.7.0 and python-dotenv 1.2.2. Both original HTML pages and FastAPI API paths remain intact. Python 3.14 is supported by Connector/Python 9.5 and later: https://dev.mysql.com/doc/connector-python/en/connector-python-versions.html. The connector has a universal wheel: https://pypi.org/project/mysql-connector-python/9.7.0/.

## 1. Install and start MySQL Server

Download MySQL Community Server at https://dev.mysql.com/downloads/mysql/. Install MySQL Workbench if desired at https://dev.mysql.com/downloads/workbench/. Workbench is a client, not the database server. Configure a local server on port 3306, and keep it running. Use your server administrator account in Workbench only for initial provisioning. Do not use root from the application.

Run the following SQL as an authorized MySQL administrator. Replace the password placeholder with a strong unique password. If the database or user already exists, inspect it first; do not drop an existing database to resolve an account error. If necessary, choose a fresh database name and a fresh application account and match the .env settings.

```sql
CREATE DATABASE kyc CHARACTER SET utf8mb4;
CREATE USER 'kyc_app'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_A_STRONG_UNIQUE_PASSWORD';
GRANT SELECT, INSERT, DELETE, CREATE, INDEX ON kyc.* TO 'kyc_app'@'127.0.0.1';
```

The privileges allow schema creation, reference-data reseeding and history storage only inside this database. For a hardened deployment, separate migration and runtime accounts, grant runtime SELECT on reference tables and INSERT on prediction_history, and require verified TLS for remote connections. This local prototype explicitly rejects remote database hosts. Never expose port 3306 through ngrok or the Internet.

## 2. Python dependencies and configuration

Run from the integrated project root. On Windows, use the existing `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: mysql-connector-python==9.7.0 python-dotenv==1.2.2
.\.venv\Scripts\python.exe -m pip check
Copy-Item .env.example .env
notepad .env
```

If there is no environment yet, run `setup.ps1` first (or the existing manual Python setup for macOS). On macOS, replace `.\.venv\Scripts\python.exe` with `./.venv/bin/python`, use `cp .env.example .env`, and edit the file with VS Code. Do not overwrite an existing `.env` without checking its contents.

Set `KYC_DB_PASSWORD` to the actual password from step 1. Quote a password containing whitespace or `#` according to dotenv syntax. Do not commit `.env`, put the password in JavaScript, or paste it into chat. `KYC_DB_MODE=mysql` enables persistence. If unset or `off`, the app remains in explicit CSV-only demo mode. Environment variables override `.env` settings.

## 3. Create tables and seed the database

```powershell
.\.venv\Scripts\python.exe -m database init
.\.venv\Scripts\python.exe -m database status
```

Expected counts (provided CSVs): 77 plants, 2,200 field crop samples. `init` creates tables if absent, then replaces reference table data in one transaction and writes dataset SHA-256 values. It does not delete prediction history. Only run `init` against a dedicated KYC database, never an unrelated schema. The table definition is in `database/schema.sql`. It is an initial schema, not a full migration system. Back up the database before future schema changes.

## 4. Run both modules

If needed (e.g. the CSV bytes changed after a Git checkout or the local scikit-learn version differs), regenerate artifacts by running `train.ps1` on Windows, or the two Python training commands on macOS. Then rerun `database init` if catalogue/field data changed. Model startup still verifies the original CSV hashes and feature schema. The `.gitattributes` file protects the two source CSVs from future line-ending conversion; existing copies may require local retraining once.

```powershell
.\start.ps1
```

Or directly:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001 and http://127.0.0.1:8001/api/database/health. In MySQL mode, database outages produce an HTTP 503 for affected operations instead of silently skipping persistence. In offline mode, the health endpoint explicitly reports disabled. Existing prediction response JSON is unchanged.

Submit a field-crop prediction, a garden recommendation and a garden robustness request. The service writes each successful result once per successful request; retried requests are separate events. Invalid requests and plant lookups are not logged. History contains supplied agronomic inputs and model outputs, not personal identities. Do not make history publicly accessible. The pages disclose history storage when MySQL mode is enabled.

## 5. Inspect and verify with Workbench

```sql
USE kyc;
SHOW TABLES;
SELECT COUNT(*) AS plants FROM plants;
SELECT COUNT(*) AS field_samples FROM field_crop_samples;
SELECT module_name, action_name, COUNT(*) AS predictions
FROM prediction_history GROUP BY module_name, action_name;
SELECT prediction_id, created_at, module_name, action_name, model_name,
       JSON_EXTRACT(result, '$.recommended_crop') AS field_crop
FROM prediction_history ORDER BY prediction_id DESC LIMIT 10;
```

CLI count: `python -m database history-count` (use the project interpreter).

Normal regression suite uses mocked database operations and forces offline mode to avoid writing to an actual database:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v --basetemp=.pytest_tmp
```

Opt-in real database test after setup (writes three test predictions, preferably use a disposable test database):

```powershell
$env:KYC_DB_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m pytest tests/test_database.py -m mysql_live -v --basetemp=.pytest_tmp
Remove-Item Env:KYC_DB_LIVE_TEST
```

On Mac use `KYC_DB_LIVE_TEST=1 ./.venv/bin/python -m pytest tests/test_database.py -m mysql_live -v --basetemp=.pytest_tmp`.

## Data architecture and scope

- `plants`: 77 indexed plant records plus complete validated attributes as JSON. The garden API reads MySQL when enabled, verifies the content against the trained CSV catalogue, then supplies it to the unchanged scikit-learn pipeline. A stale or edited catalogue is rejected; change the source CSV, validate it, retrain and reseed instead of editing a production table directly.
- `field_crop_samples`: 2,200 labelled training samples with typed SQL columns. This is a queryable reference copy. The field classifier still uses the existing saved model, not live database rows. The notebook workflows still use CSV snapshots.
- `dataset_imports`: source fingerprints and record counts to detect stale imports. Field health checks import metadata and row count, not each numeric field value.
- `prediction_history`: successful field predictions, garden rankings and garden robustness analyses, with input/output JSON and timestamp. It is not a labelled dataset of cultivation outcomes and must not be reused as real ground truth.

This version adds no authentication, user accounts, private garden profiles, remotely accessible database or dashboard. Every teammate creates an independent local database; GitHub shares code, not the MySQL service or history. A central shared production database would require a separate secured deployment, access controls, TLS, retention and backup policy. The original garden data is low confidence and synthetic-rule training limitations remain.

## Verification status

27 tests passed on Linux/Python 3.13.5 with the existing scikit-learn 1.8.0 environment (18 original + 9 new). One real MySQL test was skipped by design: no MySQL server or connector installation was available in the build environment. The SQL DDL, real MySQL authentication, transactions and JSON round-trip, local Windows/macOS installation, and browser rendering of the new status message remain unverified until local testing. No remote repository has been changed. The patch is based on the prior integrated ZIP; review the diff against later local changes before applying.
