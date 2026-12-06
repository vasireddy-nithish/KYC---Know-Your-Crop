# Implementation plan

Historical garden-refactoring plan; its acceptance checklist is complete and this file is retained as a project record, not current model-serving guidance.

1. Pin the installed Python 3.14 dependencies in requirements.txt. Verify wheel-only installation, imports and pip check.
2. Centralize output directories in kyc_core.py. Bind the notebook runner to the local interpreter and kernel. Training must recreate root models even when those directories are absent.
3. Preserve grouped splits, pipeline preprocessing and validation selection. Add provenance, prediction round trips, water and pot perturbations, and soil analysis in the notebooks.
4. Guard backend startup, verify health, search, detail, recommendation and robustness over HTTP, and exercise frontend interactions where available.
5. Supply repeatable PowerShell setup, training and serving scripts. Document observed results and remaining limitations. Acceptance requires a clean notebook run, all seven trusted model artifacts, passing tests and loopback API verification.
