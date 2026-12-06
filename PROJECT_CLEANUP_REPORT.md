# KYC project cleanup and GitHub preparation

## Inventory and size

The [original inventory](docs/PROJECT_INVENTORY.md) records the classification and original location of project entries. It counts installed packages and their directories under the local virtual environment as an aggregate. The shareable set excludes the local environment, private credentials and generated caches.

| Measure | Before | After |
| --- | ---: | ---: |
| Files including local environment | 30,417 | 30,359 |
| Directories including local environment | 4,521 | 4,433 |
| Shareable files | 175 | 175 |
| Shareable size in bytes | 21,863,527 | 21,161,519 |

The largest retained file is the 5,567,422-byte training dataset. The serving bundle is 3,663,517 bytes. No shareable file exceeds 10 MB.

## Retained, removed and relocated

| Area | Cleanup decision |
| --- | --- |
| Runtime | Retained the FastAPI routes, API and database packages, local web assets, setup scripts, data, serving models and migrations. Both compatibility imports are exercised by tests. |
| Research | Retained training code, active notebooks, historical notebooks and archived evaluation summaries. Retained the garden candidate artifacts covered by research tests. Runtime loads its own selected pipeline, metadata and support artifacts by filesystem path. |
| Field artifacts | The deployed field API loads the serving bundle and metadata. Superseded `NBClassifier.pkl` and `RandomForest.pkl` are recoverable from the private backup. |
| Generated clutter | Removed eight project Python cache directories, seven root Pytest cache directories and the empty `field_crop/results/` directory. |
| Documentation | Moved detailed root Markdown guides to `docs/` and repaired relative references. Kept README at the root, with setup instructions, stakeholder roles, a structure map and screenshots. |
| Evidence | Kept the final browser harnesses, run text, reports, redacted screenshots, database evidence and ML evaluation. The earlier frontend ZIP is recoverable from the private backup. |
| Local configuration | Kept the working `.venv` and private `.env` locally. The ignore rules cover private environments, caches, test scratch data, ngrok configuration and private backups. |

The private backup is stored beside the project in `KYC-Cleanup-Private-20261206/project-before.zip`. Byte comparisons against this archive found no changes to retained application, model, dataset, notebook or test files.

## Verification

- Dependency check passed with no broken requirements.
- Default Pytest collected 68 tests and passed 65, with three opt-in tests skipped in 6.78 s.
- Full Pytest passed all 68 tests, including MySQL persistence, transactions and stakeholder workflows, in 15.20 s. The disposable MySQL instance ran on loopback port 33316 and its files were removed after the run. Both suites reported two existing dependency deprecation warnings.
- The app tests exercised the HTML routes, static assets, API compatibility and prediction contracts. The full Chrome and Newman runs linked below are prior redesign evidence. Neither was rerun in this cleanup pass. Newman was unavailable on PATH. [Browser evidence](reports/ui-redesign/browser.md) · [Previous runtime evidence](reports/ui-redesign/runtime.md)

## GitHub readiness and security

The password field in `.env.example` is empty. Scans found no configured secret literals in the shareable files or private backup entries, including the nested frontend ZIP. The repository directory had no Git metadata or history. The recorded MySQL password exposure remains a public-sharing blocker until authorized rotation is confirmed.

Once the repository owner approves publication, create an empty GitHub repository and substitute its actual owner and repository name below. Inspect the staged names before committing.

```powershell
Set-Location 'C:\Users\Nithish\Downloads\KYC-Portableee'
git init -b main
git add --all
git status --short
git diff --cached --name-only
git diff --cached --check
git commit -m "Prepare Know Your Crop project for GitHub"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```
