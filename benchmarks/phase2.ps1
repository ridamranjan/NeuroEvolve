# From the project root with the Python environment activated.
foreach ($count in 100, 500, 1000) {
    python -m neuroevolve --compare --population $count --ticks 100
    if ($LASTEXITCODE) { throw "Benchmark failed" }
}
python -m neuroevolve --compare --config configs/survival.toml --ticks 2500
