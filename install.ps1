$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
py -3.12 -m venv .venv
if ($LASTEXITCODE) {throw 'Instala Python 3.12 con el lanzador py'}
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) {throw 'Error instalando Python'}
Push-Location frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE) {throw 'Error instalando paquetes de Node.js'}
    npm.cmd run build
    if ($LASTEXITCODE) {throw 'Error compilando la interfaz'}
} finally {Pop-Location}
Write-Output 'Ejecuta .\start.ps1'
