# Matched runs with the same population and map across weight initializations.
foreach ($seed in 23, 24, 25) {
    python -m neuroevolve --config configs/survival.toml --controller neural --weight-seed $seed --headless --ticks 2500
    if ($LASTEXITCODE) { throw "Trial failed" }
}
