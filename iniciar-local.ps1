param([switch]$SinWorker)

$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath (Join-Path $backend '.env'))) {
    throw 'Falta backend/.env. Configura DATABASE_URL con tu conexion a Neon y SECRET_KEY.'
}
$backendRunning = $false
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) {
    try {
        $health = Invoke-RestMethod -Uri 'http://localhost:8000/health' -TimeoutSec 5
        $schema = Invoke-RestMethod -Uri 'http://localhost:8000/openapi.json' -TimeoutSec 10
        $backendRunning = $health.status -eq 'ok' -and
            $null -ne $schema.paths.'/admin/citas' -and
            $null -ne $schema.paths.'/catalogo/productos'
    } catch {
        $backendRunning = $false
    }
    if (-not $backendRunning) {
        throw 'El puerto 8000 esta ocupado por un servicio que no responde como la API de esta clinica. Revisa ese proceso antes de iniciar.'
    }
}

$processes = @(Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe' OR Name = 'node.exe'")
$workerRunning = @($processes | Where-Object {
    $_.ExecutablePath -ieq $python -and $_.CommandLine -match '\bapp\.tasks\.appointment_worker\b'
}).Count -gt 0
$frontendRunning = [bool](Get-NetTCPConnection -State Listen -LocalPort 4200 -ErrorAction SilentlyContinue)
$frontendStarting = @($processes | Where-Object {
    $_.CommandLine -and $_.CommandLine.IndexOf($frontend, [StringComparison]::OrdinalIgnoreCase) -ge 0 -and
        $_.CommandLine -match '(?:ng\.js|@angular[\\/]cli).*\bserve\b'
}).Count -gt 0

if (-not $backendRunning -or (-not $SinWorker -and -not $workerRunning)) {
    if (-not (Test-Path -LiteralPath $python)) {
        python -m venv (Join-Path $backend '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual de Python.' }
    }
    & $python -m pip install --disable-pip-version-check -r (Join-Path $backend 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias de Python.' }
    Push-Location $backend
    try {
        & $python -c 'import app.main'
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo cargar la API. Revisa la configuracion y dependencias.' }
    } finally {
        Pop-Location
    }
}

if (-not $frontendRunning -and -not $frontendStarting -and -not (Test-Path -LiteralPath (Join-Path $frontend 'node_modules\@angular\cli\bin\ng.js'))) {
    Push-Location $frontend
    try {
        npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias de Angular.' }
    } finally {
        Pop-Location
    }
}

function Start-LocalTerminal([string]$Title, [string]$Directory, [string]$Command) {
    $escapedTitle = $Title.Replace("'", "''")
    $script = "`$Host.UI.RawUI.WindowTitle = '$escapedTitle'; $Command"
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
    Start-Process powershell.exe -WorkingDirectory $Directory -ArgumentList @(
        '-NoProfile', '-NoExit', '-EncodedCommand', $encoded
    ) | Out-Null
}

$escapedPython = $python.Replace("'", "''")
if ($backendRunning) {
    Write-Host 'El backend ya esta funcionando en el puerto 8000; se reutiliza.'
} else {
    Start-LocalTerminal 'SMP - Backend' $backend "& '$escapedPython' run.py"
}
if (-not $SinWorker) {
    if ($workerRunning) {
        Write-Host 'El worker de este proyecto ya esta funcionando; se reutiliza.'
    } else {
        Start-LocalTerminal 'SMP - Citas automaticas' $backend "& '$escapedPython' -m app.tasks.appointment_worker"
    }
}
if ($frontendRunning -or $frontendStarting) {
    Write-Host 'El frontend ya esta funcionando o iniciando; se reutiliza.'
} else {
    Start-LocalTerminal 'SMP - Frontend' $frontend 'npm.cmd start'
}

Write-Host 'Frontend: http://localhost:4200'
Write-Host 'API:      http://localhost:8000/docs'
Write-Host 'Para detener cada proceso, presiona Ctrl+C en su ventana.'
