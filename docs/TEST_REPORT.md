# Verification report summary

## UI redesign regression

The pre-redesign default suite passed 65 tests with three opt-in skips in 10.82 s. The redesigned default suite passed 65 with the same three skips in 9.21 s. On disposable MySQL, all 68 passed in 17.97 s with two existing dependency warnings. The installed dependencies passed pip check. Newman passed all 48 assertions across the 42 exported requests and all 30 assertions across 23 additional stakeholder requests.

Chrome verified all four roles, both recommendation tools, both analytics sections, consent withdrawal and the officer case-switch regression. Eight page/view URLs at 320, 768 and 1280 px passed the responsive checks. The run recorded zero unexpected local HTTP failures or JavaScript errors. [UI report and screenshots](UI_REDESIGN_REPORT.md) ? [Runtime evidence](../reports/ui-redesign/runtime.md) ? [Browser evidence](../reports/ui-redesign/browser.md)

## Earlier independent verification

The 6 December 2026 independent QA results supersede the preliminary implementation checks. [Final verification report](FINAL_VERIFICATION_REPORT.md)

| Automated run | Collected | Passed | Failed | Skipped | Duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline default suite | 60 | 57 | 0 | 3 | 6.49 s |
| Final default suite | 68 | 65 | 0 | 3 | 9.63 s |
| Final suite with isolated live MySQL | 68 | 68 | 0 | 0 | 21.52 s |

The final runs had zero expected failures and zero execution errors. The default skips are the three explicitly opt-in MySQL checks. Both final runs reported two dependency deprecation warnings. `pip check` passed in the working and fresh Windows environments.

- **PASS** for all three live MySQL tests, additive and idempotent migration, relation integrity, CRUD, prediction persistence and rollback. Read-only verification found 77 plants, 2,200 field samples, seven history rows and the active administrator ID 1 on the existing database. [Database evidence](../reports/verification/database.md)
- **PASS** for Chrome across all four stakeholder workflows and four core pages at 320, 768 and 1280 px. The final run recorded zero unexpected local HTTP or JavaScript failures. [Browser evidence and screenshots](../reports/verification/browser.md)
- **PASS** for the 42-request Newman collection with 48 assertions, plus 23 role-specific requests with 30 assertions. [Execution evidence](../reports/verification/execution.md)
- **PASS** for the three independent notebook replays, both model pipelines, seeded field stability and scope checks, and 41 invalid field request probes. [ML evidence](../reports/verification/ml.md)
- **BLOCKED** for public ngrok verification because the agent was stopped. Authorized rotation of the password previously present in the shareable template remains pending. [Final verification report](FINAL_VERIFICATION_REPORT.md)

Run the normal suite with the project interpreter.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

For the live tests, configure a separate test instance and schema as described in [MySQL setup](MYSQL_SETUP.md), set `KYC_DB_LIVE_TEST=1`, and run the suite again.
