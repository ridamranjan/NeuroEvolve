# Run from repository root with the virtual environment active.
$python = python -c "import sys;print(sys._base_executable)"
foreach ($count in 100,500,1000) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $process = Start-Process -FilePath  $python -WorkingDirectory "$PWD/src" -ArgumentList "-m neuroevolve --headless --ticks 300 --population $count" -NoNewWindow -PassThru
    $peak = 0
    $cpu = 0
    while (!$process.WaitForExit(50)) {
        $process.Refresh()
        $peak = [Math]::Max([long]$peak, $process.PeakWorkingSet64)
        $cpu = $process.TotalProcessorTime.TotalSeconds
    }
    $timer.Stop()
    if ($process.ExitCode -ne 0) { throw "Benchmark failed" }
    "N={0} CPU={1:F1}% peak={2:F1} MiB" -f $count, (100*$cpu/$timer.Elapsed.TotalSeconds), ($peak/1MB)
}
