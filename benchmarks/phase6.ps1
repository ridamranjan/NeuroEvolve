# Run at repository root with Python 3.12 and the project environment active.
param([string]$Folder = "data/phase-6/benchmark")
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Path $Folder | Out-Null
$python = python -c "import sys;print(sys._base_executable)"
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = "$PWD/src;$PWD/.venv/Lib/site-packages"
    foreach ($count in 40, 80, 160) {
        $path = Join-Path $Folder "$count.json"
        $process = Start-Process -FilePath $python -NoNewWindow -PassThru -ArgumentList @(
            "-m neuroevolve --ecosystem configs/phase6-mixed.toml --headless --ticks 2500",
            "--population $count --output `"$path`""
        )
        $peak = 0
        while (!$process.WaitForExit(50)) {
            $process.Refresh()
            $peak = [Math]::Max([long]$peak,$process.PeakWorkingSet64)
        }
        if ($process.ExitCode -ne 0) { throw "Benchmark failed" }
        "$count,$peak" | Add-Content (Join-Path $Folder "peak-bytes.csv")
    }
} finally {
    $env:PYTHONPATH = $previous
}
