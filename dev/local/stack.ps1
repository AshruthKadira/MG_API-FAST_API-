param(
    [Parameter(Mandatory)]
    [ValidateSet('start', 'serve', 'smoke', 'stop')]
    [string]$Action,
    [string]$Frontend
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
if (!$Frontend) { $Frontend = Join-Path (Split-Path $repo -Parent) 'frontend' }
$local = Join-Path $repo '.local-dev'
$stack = Join-Path $local 'stack'
$cliDir = Join-Path $local 'supabase-cli'
$cli = Join-Path $cliDir 'node_modules/.bin/supabase.cmd'
$venv = Join-Path $local 'stack-venv'
$python = Join-Path $venv 'Scripts/python.exe'
$runner = Join-Path $PSScriptRoot 'run.py'
$compose = Join-Path $PSScriptRoot 'compose.yaml'
$network = 'mahendra-local-loopback'

function Invoke-Checked {
    param([string]$Program)
    & $Program @args
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE" }
}

function Use-FrontendNode {
    $bundled = Join-Path $Frontend '.toolchain/node_modules/node/bin'
    if (Test-Path (Join-Path $bundled 'node.exe')) { $env:Path = "$bundled;$env:Path" }
    $script:node = (Get-Command node.exe).Source
    $script:npm = Join-Path (Split-Path (Get-Command npm.cmd).Source -Parent) 'node_modules/npm/bin/npm-cli.js'
}

if ($Action -eq 'start') {
    Invoke-Checked docker info --format '{{.ServerVersion}}'
    Use-FrontendNode
    if (!(Test-Path $python)) { Invoke-Checked python -m venv $venv }
    Invoke-Checked $python -m pip install -r (Join-Path $repo 'requirements.txt')
    if (!(Test-Path $cli)) {
        Invoke-Checked $node $npm install --prefix $cliDir --no-audit --no-fund supabase@3.6.0
    }
    $supabase = Join-Path $stack 'supabase'
    $migrations = Join-Path $supabase 'migrations'
    New-Item -ItemType Directory -Path $migrations -Force | Out-Null
    Copy-Item (Join-Path $PSScriptRoot 'supabase.json') (Join-Path $supabase 'config.jsonc') -Force
    Copy-Item (Join-Path $PSScriptRoot 'legacy-ledger.sql') (Join-Path $migrations '00000000000000_legacy_ledger.sql') -Force
    Copy-Item (Join-Path $repo 'supabase/migrations/*.sql') $migrations -Force
    $keyFile = Join-Path $supabase 'signing_keys.json'
    if (!(Test-Path $keyFile)) {
        Invoke-Checked $cli --workdir $stack gen signing-key --algorithm ES256 --append
    }
    if (!(docker network ls --filter "name=^${network}$" --format '{{.Name}}')) {
        Invoke-Checked docker network create --opt 'com.docker.network.bridge.host_binding_ipv4=127.0.0.1' $network | Out-Null
    }
    Invoke-Checked $cli --workdir $stack --network-id $network start -x 'postgrest,postgres-meta,studio,realtime,storage-api,imgproxy,edge-runtime,logflare,vector,supavisor' -o json | Out-Null
    Invoke-Checked $cli --workdir $stack migration up
    Invoke-Checked docker compose -f $compose up -d
    Invoke-Checked $cli --workdir $stack status -o json | & $python $runner prepare
    if ($LASTEXITCODE -ne 0) { throw 'Local seed or configuration failed' }
}
elseif ($Action -eq 'serve') {
    $listeners = Get-NetTCPConnection -LocalPort 8010,8011 -State Listen -ErrorAction SilentlyContinue |
        Where-Object LocalAddress -in '127.0.0.1','0.0.0.0','::'
    $appListener = $listeners | Where-Object LocalPort -eq 8010 | Select-Object -First 1
    if ($appListener) {
        $appProcessId = $appListener.OwningProcess
        $process = Get-CimInstance Win32_Process -Filter "ProcessId=$appProcessId"
        if ($process.CommandLine -match 'dev[\\/]local[\\/]run\.py"?\s+serve\b' -and
            ($listeners | Where-Object { $_.LocalPort -eq 8011 -and $_.OwningProcess -eq $appProcessId })) {
            try {
                $status = Invoke-RestMethod 'http://127.0.0.1:8010/ready' -TimeoutSec 5
            }
            catch {
                throw "Mahendra OS is running on port 8010 (PID $appProcessId), but the readiness check failed. Review the running server and local database before restarting."
            }
            if ($status.status -eq 'ready') {
                Write-Host "Mahendra OS is already running at http://127.0.0.1:8010 (PID $appProcessId)."
                return
            }
        }
    }
    if ($listeners) {
        $ports = ($listeners | ForEach-Object { "$($_.LocalPort) (PID $($_.OwningProcess))" }) -join ', '
        throw "The local stack needs ports 8010 and 8011. These ports are already in use: $ports. Stop the existing listener before running serve."
    }
    Use-FrontendNode
    Push-Location $Frontend
    try {
        if (!(Test-Path 'node_modules/@angular/cli')) { Invoke-Checked $node $npm ci }
        Invoke-Checked $node $npm run build
    }
    finally { Pop-Location }
    Invoke-Checked $python $runner serve --frontend $Frontend
}
elseif ($Action -eq 'smoke') {
    Invoke-Checked $python $runner smoke
    Use-FrontendNode
    Invoke-Checked $node (Join-Path $PSScriptRoot 'browser-smoke.cjs') $Frontend
}
else {
    Invoke-Checked $cli --workdir $stack --network-id $network stop
    Invoke-Checked docker compose -f $compose stop
}
