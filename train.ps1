$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run .\setup.ps1 first.' }
$fieldComparison = Join-Path $PSScriptRoot 'results\field_crop_model_comparison.csv'
$gardenComparison = Join-Path $PSScriptRoot 'results\garden_model_comparison.csv'
& $python -m field_crop.train
if ($LASTEXITCODE) { throw 'Field model training failed.' }
if (!(Test-Path $fieldComparison)) { throw 'Field-crop comparison CSV was not generated.' }
& $python run_notebooks.py
if ($LASTEXITCODE) { throw 'Garden notebook execution failed.' }
if (!(Test-Path $fieldComparison)) { throw 'Field-crop comparison CSV is missing after garden training.' }
if (!(Test-Path $gardenComparison)) { throw 'Garden comparison CSV was not generated.' }
& $python -m pytest -v --basetemp=.pytest_tmp
if ($LASTEXITCODE) { throw 'Integrated verification failed.' }
