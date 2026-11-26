# Native Windows x64 workstation. Arguments after the script name go to the NABLA CLI.
$ErrorActionPreference = 'Stop'
$options = $args
$root = $PSScriptRoot
$bundle = Join-Path $root 'distribution/nabla-windows-x86_64'
$manifest = Join-Path $bundle 'SHA256SUMS'
$version = (Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.Substring(0, 16)
$state = Join-Path $root '.nabla-local'
$runtime = Join-Path $state "win-$version"
$python = Join-Path $runtime 'python/python.exe'
$ready = Join-Path $runtime 'ready'
$cli = Join-Path $root 'nabla/scripts/af.py'

$architecture = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
if ($env:OS -ne 'Windows_NT' -or $architecture -ne 'AMD64') {
    throw 'This workstation bundle requires Windows x64. See START-HERE.md.'
}

function Invoke-Python {
    & $python -I -X utf8 @args
    if ($LASTEXITCODE -ne 0) { throw "Bundled Python exited with code $LASTEXITCODE." }
}

# Separate terminals can start skills at the same time during the first installation.
[IO.Directory]::CreateDirectory($state) | Out-Null
$lockPath = Join-Path $state 'windows-install.lock'
$deadline = [DateTime]::UtcNow.AddMinutes(10)
while ($true) {
    try {
        $lock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
        break
    } catch [IO.IOException] {
        $code = $_.Exception.GetBaseException().HResult -band 0xffff
        if ($code -notin 32, 33 -or [DateTime]::UtcNow -ge $deadline) { throw }
        Start-Sleep -Milliseconds 250
    }
}
try {
    if (!(Test-Path -LiteralPath $ready) -or !(Test-Path -LiteralPath $python)) {
        foreach ($line in [IO.File]::ReadLines($manifest)) {
            if ($line -notmatch '^([0-9a-f]{64})  (cpython-[\d.]+\.tar\.gz|wheels/[\w.+-]+\.whl)$') {
                throw 'Invalid bundle manifest entry.'
            }
            $expected = $Matches[1]
            $file = Join-Path $bundle $Matches[2]
            if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
                throw "Checksum mismatch: $file"
            }
        }
        # An interrupted installation has no ready marker. Rebuild its private runtime.
        if (Test-Path -LiteralPath $runtime) { Remove-Item -LiteralPath $runtime -Recurse -Force }
        [IO.Directory]::CreateDirectory($runtime) | Out-Null
        & tar.exe -xf (Join-Path $bundle 'cpython-3.12.13.tar.gz') -C $runtime
        if ($LASTEXITCODE -ne 0) { throw 'Could not extract the Windows Python runtime.' }
        Invoke-Python -m ensurepip
        Invoke-Python -m pip --isolated --disable-pip-version-check install --no-index --only-binary=:all: `
            --find-links (Join-Path $bundle 'wheels') -r (Join-Path $root 'nabla/requirements-data.lock.txt') `
            'nabla-mdh-sdk==0.1.0+fa741588'
        Invoke-Python -m pip --isolated --disable-pip-version-check check
        Invoke-Python $cli verify
        [IO.File]::WriteAllText($ready, '')
    }
} finally { $lock.Dispose() }

if ($options.Count -eq 0) {
    Invoke-Python $cli verify
    Write-Output 'NABLA is ready. Run .\start-nabla.ps1 --demo or open nabla/ in your agent.'
} elseif ($options.Count -eq 1 -and $options[0] -eq '--demo') {
    $job = Join-Path $root ('nabla-demo.' + [guid]::NewGuid().ToString('N'))
    [IO.Directory]::CreateDirectory($job) | Out-Null
    Invoke-Python (Join-Path $root 'nabla/experiments/demo/prepare_sber_bars.py') --output "$job/bars.parquet"
    Invoke-Python $cli target-shares generate --bars "$job/bars.parquet" --output "$job/signals"
    Invoke-Python $cli target-shares evaluate --bars "$job/bars.parquet" --bundle "$job/signals" --output "$job/run"
    Invoke-Python $cli evo-report --input "$job/run" --out "$job/report" --format both --human-detail both
    Write-Output "$job/report/SUMMARY.pdf" "$job/report/REPORT.pdf"
} else {
    & $python -I -X utf8 $cli @options
    exit $LASTEXITCODE
}
