# Run KYC with MySQL 8

Use a local MySQL server. In the examples, replace the sample password placeholders with separate local secrets. Use the MySQL command-line tools from their installation directory if they are outside PATH.

## Fresh installation

From PowerShell, open the MySQL client. Enter your operator password at its prompt.

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

Check whether the target exists with `SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'kyc_final';`. If it exists, inspect its tables and counts before proceeding. For a new installation, create the database and use a local setup account. Reuse an existing account only if its grants are appropriate and you have its credentials.

```sql
CREATE DATABASE kyc_final CHARACTER SET utf8mb4;
CREATE USER 'kyc_setup'@'localhost' IDENTIFIED BY 'YOUR_SETUP_PASSWORD';
GRANT SELECT, INSERT, CREATE, REFERENCES ON `kyc\_final`.* TO 'kyc_setup'@'localhost';
```

Copy the configuration template only when creating a new configuration.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set the following values in the local file. Process environment variables override these settings.

```dotenv
KYC_DB_MODE=mysql
KYC_DB_HOST=127.0.0.1
KYC_DB_PORT=3306
KYC_DB_NAME=kyc_final
KYC_DB_USER=kyc_setup
KYC_DB_PASSWORD=YOUR_SETUP_PASSWORD
```

```powershell
.\.venv\Scripts\python.exe -m database init
.\.venv\Scripts\python.exe -m database status
```

Initialization creates the six current tables and seeds the 77 plants and 2,200 field samples. A repeated initialization checks the existing import fingerprints and counts.

## Optional migration of an older installation

For a fresh installation, skip to **Serving privileges**.

1. Stop the previous application and other writers. Record the counts with `SELECT module_name, action_name, COUNT(*) FROM prediction_history GROUP BY module_name, action_name;`.
2. Back up the whole existing schema to a private location outside the website. Use a new backup filename. The dump includes any legacy private records. Run in PowerShell with a database operator that can read the complete schema:

```powershell
$backup = Join-Path $env:USERPROFILE ("kyc-" + (Get-Date -Format yyyyMMdd-HHmmss) + "-backup.sql")
mysqldump -u root -p --single-transaction --no-tablespaces --result-file=$backup kyc
if ($LASTEXITCODE -ne 0) { throw "Backup failed" }
```

3. Verify the backup by restoring it into a new, empty rehearsal schema. In the MySQL client, substitute the actual backup path using forward slashes:

```sql
CREATE DATABASE kyc_rehearsal CHARACTER SET utf8mb4;
USE kyc_rehearsal;
SOURCE C:/private/path/to/kyc-backup.sql
SELECT module_name, action_name, COUNT(*) FROM prediction_history GROUP BY module_name, action_name;
```

4. Give the setup user the same setup grants on the rehearsal schema. Point `KYC_DB_NAME` at it and run the commands below. Compare the history counts and test both history pages. Repeat against the intended schema after verifying the rehearsal.

```powershell
.\.venv\Scripts\python.exe -m database migrate
.\.venv\Scripts\python.exe -m database status
.\.venv\Scripts\python.exe -m database history-count
```

Migration 004 creates the ranked-result table if absent. It accepts previously installed versions 2 and 3, preserves existing prediction IDs and snapshots, and leaves legacy private tables and foreign keys intact. Existing field/predict and garden/recommend snapshots can appear in the shared histories. Legacy robustness actions are excluded. The application has no dependency on the old ownership table. Physical removal of legacy data is a separate operator decision requiring explicit approval. For rollback, switch the former application to a verified pre-upgrade restore. Retain the upgraded database separately to preserve any later submissions.

## Serving privileges

After setup, create a separate serving user. In the MySQL client:

```sql
CREATE USER 'kyc_public_app'@'localhost' IDENTIFIED BY 'YOUR_APP_PASSWORD';
GRANT SELECT ON kyc_final.plants TO 'kyc_public_app'@'localhost';
GRANT SELECT ON kyc_final.dataset_imports TO 'kyc_public_app'@'localhost';
GRANT SELECT ON kyc_final.field_crop_samples TO 'kyc_public_app'@'localhost';
GRANT SELECT, INSERT ON kyc_final.prediction_history TO 'kyc_public_app'@'localhost';
GRANT INSERT ON kyc_final.recommendation_results TO 'kyc_public_app'@'localhost';
```

Change `KYC_DB_USER` and `KYC_DB_PASSWORD` in .env to this serving user and restart KYC. Keep the local configuration and dumps private.

## Verify the fresh installation

Run the initializer twice using the setup account. In the MySQL client, select the target and check the initial counts before submitting either form.

```sql
USE kyc_final;
SELECT DATABASE();
SHOW TABLES;
SELECT COUNT(*) FROM plants;
SELECT COUNT(*) FROM field_crop_samples;
SELECT COUNT(*) FROM prediction_history;
SELECT COUNT(*) FROM recommendation_results;
```

Expect six tables and counts of 77, 2200, 0 and 0 respectively. Switch .env to the restricted serving account. Run these commands in the project folder:

```powershell
Get-ChildItem Env:KYC_DB* | Select-Object -ExpandProperty Name
.\.venv\Scripts\python.exe -m database status
.\start.ps1
```

The first command shows only the names of shell overrides. Clear stale overrides in the launching shell. Open http://127.0.0.1:8001/, submit one field and one garden prediction, then open both history pages. Refreshing a history page should leave its count unchanged. To inspect the two new entries, run the following with the setup account against kyc_final:

```sql
SELECT module_name, action_name, COUNT(*)
FROM prediction_history GROUP BY module_name, action_name;
SELECT prediction_id, rank_position, recommendation_key, model_score
FROM recommendation_results ORDER BY prediction_id, rank_position;
```

## Live regression test

Provision an isolated schema named `kyc_public_test` with the same setup grants for a dedicated test user. Set the local connection variables for that instance, then run:

```powershell
$env:KYC_DB_MODE = 'mysql'
$env:KYC_DB_NAME = 'kyc_public_test'
$env:KYC_DB_LIVE_TEST_NAME = 'kyc_public_test'
$env:KYC_DB_LIVE_TEST = '1'
.\.venv\Scripts\python.exe -m pytest -q -m mysql_live
```

The test initializes the isolated schema, inserts real records, reads each history and checks rollback.
