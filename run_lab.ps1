$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python -u failover_test.py 2>&1 | Tee-Object -FilePath results\failover.log
exit $LASTEXITCODE
