# NeuroEvolve 0.1.0 local candidate

Phase 9 packages a seeded social ecosystem, checkpoint replay and a matched experiment.
It adds a CPU path for center-distance queries. The original path is selectable with
`--reference`. Neural weights and action selection are unchanged.

## Offline quick start

Use Windows x64 and Python 3.12. From the checkout, obtain dependencies once with network
access. The remaining steps use local files. Use an empty destination for the clean environment.

```powershell
py -3.12 -m pip download --only-binary=:all: -d data/phase-9/wheels numpy==2.5.5 pygame-ce==2.5.9 setuptools==84.2.1 wheel==0.48.0 packaging==26.4
py -3.12 -m pip wheel --no-index --find-links data/phase-9/wheels --no-deps -w data/phase-9/dist .
py -3.12 -m venv "$env:TEMP/neuroevolve-demo"
$python = "$env:TEMP/neuroevolve-demo/Scripts/python.exe"
& $python -m pip install --no-index --find-links data/phase-9/wheels data/phase-9/dist/neuroevolve-0.1.0-py3-none-any.whl
& $python -m neuroevolve demo
```

From the installed environment, run `neuroevolve demo`. Left click inspects a creature.
Use Space to pause, N for one step, +/- to change speed, right drag to pan, wheel to zoom,
Home to fit, R to reset and Esc to exit. If no display is available use the headless commands.

```powershell
neuroevolve demo --headless --ticks 35 --checkpoint trial.bin
neuroevolve demo --resume trial.bin --headless --ticks 45 --output trial.json
neuroevolve social pair --ticks 80 --seeds 49 50 51 --output pairs.json
```

If the executable is missing, use the environment's Python with `-m neuroevolve`.
If pip cannot find a wheel, verify the interpreter version and wheel architecture.
Use fresh file names for reports and checkpoints. Keep the installed data directory intact.
Only the demo configuration chain ships in the wheel. Historical examples require the checkout.

## Benchmark matrix

Measured on Windows 11 build 26300, Intel Core i7-1255U, 12 logical processors,
CPython 3.12.10 x64, NumPy 2.5.5 and pygame-ce 2.5.9. Base revision `9d79117` with
local Phase 9 changes, benchmark source fingerprint `d24901d98315`. The matrix JSON
contains full hashes. Seed 49, CPU only. Each row uses its own process, five warm-up
ticks and three reset runs. Setup measures initial engine construction after imports.
No JIT compilation. CPU is median process time divided by elapsed time, 100% per logical
core. Peak is the Windows process peak working set through measurement, including setup.
The last column gives initial setup milliseconds. Tick time is reciprocal median throughput.
Background activity varied, including concurrent profiling. Ranges are descriptive.

| Workload | Founders | Median ticks/s (min–max) | ms/tick | CPU % | Peak MiB | Setup ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rule | 100 | 254.66 (252.47–264.99) | 3.93 | 98.62 | 33.79 | 5.84 |
| Evolved | 100 | 112.08 (89.16–116.50) | 8.92 | 97.52 | 36.17 | 29.60 |
| Reference | 100 | 67.28 (65.04–79.77) | 14.86 | 98.24 | 49.07 | 90.59 |
| Full | 100 | 82.71 (75.87–90.69) | 12.09 | 100.76 | 49.16 | 74.65 |
| Rule | 500 | 53.49 (41.07–94.23) | 18.69 | 98.90 | 35.01 | 15.02 |
| Evolved | 500 | 58.83 (55.26–65.03) | 17.00 | 98.05 | 37.23 | 21.32 |
| Reference | 500 | 19.45 (19.31–19.60) | 51.41 | 97.26 | 103.04 | 174.04 |
| Full | 500 | 24.91 (24.90–25.37) | 40.14 | 98.58 | 103.95 | 157.44 |
| Rule | 1,000 | 50.70 (38.75–51.68) | 19.72 | 98.50 | 36.38 | 14.82 |
| Evolved | 1,000 | 31.56 (29.97–33.22) | 31.69 | 100.27 | 38.61 | 29.40 |
| Reference | 1,000 | 5.17 (5.10–7.27) | 193.59 | 99.14 | 170.28 | 298.70 |
| Full | 1,000 | 8.51 (7.15–9.02) | 117.56 | 97.91 | 170.25 | 311.03 |

Rule uses current defaults at 60 Hz for 300 ticks. Phase 1 recorded one run per size
(295.2, 54.7 and 29.9 ticks/s), without repeated-run variation or an identical dependency
manifest. CPU sampling and startup accounting differed. No historical speedup is inferred.
Evolved uses the Phase 3 champion from evolution seed 42 for 60 ticks at 10 Hz.
Reference and Full run the demo at 10 Hz for 60 ticks with 20% predators and a limit
of 1,500. Only the social neighbour search differs. At all sizes the final report hashes
match after excluding wall timings. These are short headless runs. At 1,000 founders
the full ecosystem fell below real time.

### Component profile

A separate cProfile run at 500 founders covered ten steps after five warm-ups.
Cumulative neighbour search took 670 ms on the reference path and 361 ms on the new path.
The optimized ecosystem steps took 1,403 ms including 134 ms in neural inference.
Profiled costs overlap. The primary target was spatial work, so no neural batching or
Numba dependency was introduced. For the same state after 15 ticks, five samples after
one warm-up gave median offscreen draw 6.41 ms, save 1,431 ms and load 1,092 ms.
The checkpoint occupied 4,394,377 bytes. Drawing excludes display presentation.

### Reproduction

Use the checkout with the development extras installed. Run the isolated wheel check
after the offline build. The matrix creates a Phase 3 champion if absent and reuses it.

```powershell
python -m pytest -q --basetemp=.pytest_cache/phase9
ruff check src tests benchmarks
python benchmarks/phase9.py
python benchmarks/profile_phase9.py
python tests/integration/check_wheel.py
```

## Dependency notices

The project uses MIT, copyright © 2026 NeuroEvolve contributors. See LICENSE.md.
The project wheel depends on separately installed packages. NumPy 2.5.5 declares
BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0. pygame-ce 2.5.9 identifies its license
as LGPL-2.1-or-later. Consult the installed distributions for their bundled library
notices. Build and development tools are separate from the runtime.

## Release checklist

- [x] Maintainer selected MIT and confirmed the copyright holder.
- [x] CPU matrix, matched reference comparisons and regression tests.
- [x] Packaged presets, controls, headless report and checkpoint workflow.
- [ ] Manual display and input check on the target laptop. Automated SDL uses a dummy display.
- [ ] Review long-run history growth and checkpoint latency before large studies.
- [ ] Confirm third-party notices if redistributing dependency binaries.
- [ ] Obtain separate authorization for publication. No release has been published.
