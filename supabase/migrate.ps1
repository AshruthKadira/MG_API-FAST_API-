param(
    [ValidatePattern('^[a-z]{20}$')]
    [string]$ProjectRef = 'kstuixrsnlenympnsadc',
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cli = Get-Command supabase -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty Source
if (-not $cli) {
    $bundledCli = Join-Path $repo '.local-dev/supabase-cli/node_modules/@supabase/cli-windows-x64/bin/supabase.exe'
    if (-not (Test-Path -LiteralPath $bundledCli -PathType Leaf)) {
        throw 'Install the Supabase CLI v3 or make the existing CLI available on PATH.'
    }
    $cli = $bundledCli
}

$pushArgs = @('--workdir', $repo, 'db', 'push', "--remote=$ProjectRef", '--skip-vault')
Write-Host "Supabase project: $ProjectRef"
& $cli @pushArgs --dry-run
if ($LASTEXITCODE -ne 0) { throw "Migration preview failed with exit code $LASTEXITCODE." }

if ($Apply) {
    & $cli @pushArgs --yes
    if ($LASTEXITCODE -ne 0) { throw "Migration apply failed with exit code $LASTEXITCODE. Check the migration history before retrying." }
}
