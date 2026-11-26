$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.runtime'
New-Item -ItemType Directory -Force -Path $runtime, "$runtime/tmp", "$runtime/npm-cache", "$runtime/pip-cache" | Out-Null
$env:TEMP = "$runtime/tmp"
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = "$runtime/pip-cache"
$env:npm_config_cache = "$runtime/npm-cache"
$env:npm_config_devdir = "$runtime/node-gyp"

$nodeFolder = "$runtime/node-v22.16.0-win-x64"
if (!(Test-Path "$nodeFolder/npm.cmd")) {
    $distribution = 'node-v22.16.0-win-x64.zip'
    $baseUrl = 'https://nodejs.org/dist/v22.16.0'
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing "$baseUrl/$distribution" -OutFile "$runtime/$distribution"
    Invoke-WebRequest -UseBasicParsing "$baseUrl/SHASUMS256.txt" -OutFile "$runtime/node-shasums.txt"
    $checksum = Get-Content "$runtime/node-shasums.txt" |
        Where-Object { $_ -match '  node-v22\.16\.0-win-x64\.zip$' }
    if (!$checksum -or (Get-FileHash "$runtime/$distribution").Hash -ne ($checksum -split ' ')[0]) {
        throw 'Somme de controle Node.js invalide.'
    }
    Expand-Archive -LiteralPath "$runtime/$distribution" -DestinationPath $runtime -Force
}
$env:Path = "$nodeFolder;$env:Path"

if (!(Test-Path "$runtime/venv/Scripts/python.exe")) {
    python -m venv "$runtime/venv"
    if ($LASTEXITCODE) { throw 'Creation de la venv Python impossible.' }
}
& "$runtime/venv/Scripts/python.exe" -m pip install -r "$PSScriptRoot/requirements.txt"
if ($LASTEXITCODE) { throw 'Installation des dependances Python impossible.' }
& "$nodeFolder/npm.cmd" install --prefix $runtime --no-audit --no-fund --save-exact n8n@2.10.4
if ($LASTEXITCODE) { throw 'Installation de n8n impossible.' }
