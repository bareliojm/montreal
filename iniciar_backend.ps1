$ErrorActionPreference = 'Stop'
$montrealRaiz = $PSScriptRoot
& (Join-Path $montrealRaiz 'venv\Scripts\python.exe') (Join-Path $montrealRaiz 'Backend\manage.py') runserver 127.0.0.1:8000
