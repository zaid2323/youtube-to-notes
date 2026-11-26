param(
    [ValidateRange(1, 65535)]
    [int]$Port = 5678
)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.runtime'
$python = "$runtime/venv/Scripts/python.exe"
$nodeFolder = "$runtime/node-v22.16.0-win-x64"
$node = "$nodeFolder/node.exe"
$n8n = "$runtime/node_modules/n8n/bin/n8n"
if (!(Test-Path $python) -or !(Test-Path $node) -or !(Test-Path $n8n)) {
    throw 'Execute install.ps1 pour installer les dependances.'
}
if ($Port -eq 8765) { throw 'Le port 8765 est reserve au service de transcription.' }

$env:Path = "$nodeFolder;$env:Path"
$env:TEMP = "$runtime/tmp"
$env:TMP = $env:TEMP
$env:N8N_USER_FOLDER = $runtime
$env:N8N_HOST = 'localhost'
$env:N8N_LISTEN_ADDRESS = '127.0.0.1'
$env:N8N_PORT = "$Port"
$env:N8N_DB_PING_TIMEOUT = '30000'
$env:N8N_RUNNERS_BROKER_PORT = if ($Port -eq 5679) { '5680' } else { '5679' }
$env:N8N_PYTHON_ENABLED = 'false'
$env:N8N_DIAGNOSTICS_ENABLED = 'false'
$env:N8N_VERSION_NOTIFICATIONS_ENABLED = 'false'
$env:GENERIC_TIMEZONE = 'Africa/Casablanca'

$service = Start-Process -FilePath $python -ArgumentList 'fetch_transcript.py', '--serve' `
    -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput "$runtime/transcript.log" -RedirectStandardError "$runtime/transcript-error.log"
try {
    $ready = $false
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Milliseconds 250
        if ($service.HasExited) { throw 'Echec du service Python. Consulte .runtime/transcript-error.log.' }
        try {
            $health = Invoke-RestMethod 'http://127.0.0.1:8765/health' -TimeoutSec 1
            $ready = $health.status -eq 'ok'
        } catch {
            continue
        }
        if ($ready) { break }
    }
    if (!$ready) { throw 'Le service de transcription ne repond pas sur le port 8765.' }
    & $node $n8n start
    if ($LASTEXITCODE) { throw "n8n a quitte avec le code $LASTEXITCODE." }
} finally {
    if (!$service.HasExited) { Stop-Process -Id $service.Id }
}
