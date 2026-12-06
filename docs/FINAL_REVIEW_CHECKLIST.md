# Final review checklist

## Latest QA status

The 6 December 2026 independent review passed 68 of 68 tests with isolated MySQL enabled. Chrome passed all four stakeholder workflows, and Newman passed the 42-request collection. The existing database verified at schema 3 with authentication ready. [Final verification report](FINAL_VERIFICATION_REPORT.md)

| Before the evaluation | Status | Evidence or action |
| --- | --- | --- |
| Run the local app and both tools | PASS | Start with `start.bat` and open `http://127.0.0.1:8001/`. |
| MySQL persistence, migrations, CRUD and consent | PASS | Dedicated tests passed. Original data was verified read-only. |
| Reproduce model results and compare support with stability | PASS | Use the four field examples and the garden synthetic-label scores. |
| Browser and collection demonstration | PASS | Use the redacted screenshots and Newman evidence. |
| Close the exposed credential finding before sharing | BLOCKED | An authorized administrator must rotate the database password that appeared in the old template and update the private configuration. |
| Public ngrok demonstration | BLOCKED | Restore the existing tunnel and verify the public URL separately if needed. |
| Presentation delivery and individual viva | MANUAL REVIEW | Rehearse the demo and explain the model split, support score and schema relationships in your own words. |

## Official rubric

| Criterion | Marks | Demonstration evidence |
| --- | ---: | --- |
| Presentation | 5 | Explain the crop-suitability problem, evidence, architecture and technology. Use the eight-slide structure in the viva guide. |
| Code execution | 20 | Start the integrated site. Run both models, show a validation failure and a robustness result. Explain the request path and use the test report as evidence. |
| Database design | 5 | Explain keys and relationships with the ER diagram. Demonstrate profile and bookmark CRUD, prediction persistence and a rollback check. |
| Stakeholder usage | 5 | Show registration, account isolation, farmer and gardener workflows, consent-based officer access and admin role controls. |
| Project innovation | 5 | Show local explanations, unfamiliar input detection and sensitivity trials. Explain how to collect stronger validation evidence. |
| Total | 40 | Evaluators assign marks. |

The official form includes a five-mark deduction for projects limited to basic input and prediction. Demonstrate the sensitivity, support, CRUD, and stakeholder workflows.

## Demo sequence

1. Start the app. Check both model services, MySQL data counts, and account readiness.
2. Sign in as a farmer. Create a field profile, view it, change a measurement and show how to delete a disposable preset.
3. Predict with the rice example. Show the global feature chart, local score changes, and a stability trial. Try invalid humidity and a physically valid but low-support input.
4. Save and label an output. Share a field case. In a second browser session, sign in as the assigned officer, inspect the case and add advice. Revoke the case from the farmer account.
5. Sign in as a gardener. Look up tomato, apply a safety filter, predict and run garden robustness.
6. Sign in as the administrator. Show users, import metadata and aggregate activity with demo accounts.
7. Show the actual training outputs, migration record, test results and a Postman request. Keep the distinctions between benchmark accuracy, synthetic agreement and real-world evidence explicit.

The local database already has schema 3. Use [MySQL setup](MYSQL_SETUP.md) for a fresh environment, [the model report](MODEL_EVALUATION.md) for measured results, and [the test report](TEST_REPORT.md) for verification scope.
