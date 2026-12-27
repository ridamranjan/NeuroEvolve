# NeuroEvolve

**An artificial life, neuroevolution and emergent intelligence research platform.**

> Phase 10 verifies experiment reports by replay and records how each result was produced.

## Overview

NeuroEvolve explores how adaptive behaviour can emerge from neural networks, genetic inheritance and natural selection in a dynamic virtual ecosystem. Autonomous creatures perceive their surroundings, make decisions, compete for resources, reproduce and pass inherited characteristics to their offspring.

The goal is to investigate whether useful survival strategies, environmental specialization and collective behaviours can emerge without explicitly programming those strategies.

## Research objectives

- Evolve neural network weights and, eventually, network topology.
- Investigate adaptation to resource scarcity, obstacles and changing environments.
- Explore predator–prey coevolution, genetic diversity and speciation.
- Study the emergence of cooperation, communication, migration and other social behaviours.
- Compare evolutionary algorithms against random and rule-based controllers through reproducible experiments.

## Planned ecosystem

| System | Planned capabilities |
| --- | --- |
| World | Procedural terrain, forests, grasslands, deserts, tundra, wetlands and mountains |
| Obstacles | Rocks, rivers, cliffs, dense vegetation, mud, caves, snow and hazardous terrain |
| Resources | Vegetation, fruit, seeds, roots, water, meat, carcasses, minerals and shelter |
| Creatures | Herbivores, carnivores, omnivores, scavengers, aquatic and flying organisms; additional niches over time |
| Environment | Day/night cycles, seasons, rainfall, drought, floods, wildfires and climate changes |
| Biology | Energy, hydration, health, ageing, growth, reproduction and abstract fictional disease dynamics |
| Genetics | Mutation, crossover, inheritance, genetic drift, isolation and speciation |
| Intelligence | Sensory processing, neural controllers, memory, communication and optional lifetime learning |

### Creature genetics

The long-term goal is to support 50+ configurable inheritable characteristics across physical traits, sensory abilities, metabolism, environmental tolerance, reproduction, neural architecture, defence, communication and appearance.

Traits will have meaningful costs: greater speed may require more energy, armour may reduce agility, and more complex brains may increase metabolic demand. No single genome should be optimal in every environment.

### Neural intelligence

Neural controllers use local observations to request turning, movement, eating, drinking and rest. In ecosystem mode a carnivore can attack on contact through its eat request. Reproduction is a physiological simulation rule. Social presets support private memory, delayed local signals and optional transfers.

Fixed-topology genetic algorithms evolve weights and selected traits. The NEAT implementation also evolves feedforward structure. Reinforcement learning and multi-agent learning are optional advanced research directions.

## Proposed architecture

See the [architecture plan](ARCHITECTURE.md) for module boundaries, tick ordering, experiment design and delivery milestones.

```mermaid
flowchart TD
    A[World and resources] --> B[Sensory observations]
    B --> C[Neural controller]
    C --> D[Creature actions]
    D --> E[Physics and biology]
    E --> A
    E --> F[Selection and reproduction]
    F --> G[Inheritance and mutation]
    G --> C
    E --> H[Metrics and experiments]
    E --> I[Visualization]
```

The simulation will use a fixed timestep, independent of rendering, with seeded randomness and headless execution for reproducible experiments.

## Technology stack

| Technology | Intended use |
| --- | --- |
| Python | Core simulation and research engine |
| NumPy | Numerical operations and neural inference |
| Pygame-ce | Initial interactive visualization |
| Pytest | Automated testing |
| Numba | CPU acceleration after profiling |
| NEAT-Python | Neuroevolution reference and comparison |
| SQLite / Parquet | Experiment data and persistence |
| Matplotlib | Research visualization |
| PyTorch / Gymnasium / PettingZoo | Optional advanced learning experiments |

The project is designed for local, CPU-first execution without requiring external AI APIs, paid services or a dedicated GPU.

## Development roadmap

See the [full roadmap](ROADMAP.md) for completion criteria.

- [x] **Phase 1** - Build the first playable simulation
- [x] **Phase 2** - Compare controllers
- [x] **Phase 3** - Evolve fixed networks and traits
- [x] **Phase 4** - Make experiments repeatable
- [x] **Phase 5** - Evolve network topology
- [x] **Phase 6** - Diversify the ecosystem
- [x] **Phase 7** - Introduce environmental change
- [x] **Phase 8** - Investigate social behaviour
- [x] **Phase 9** - Benchmark and prepare a release
- [x] **Phase 10** - Verify research results and preserve experiment compatibility

## Research methodology

Experiments will compare random, rule-based and evolved controllers under equivalent conditions using multiple independent random seeds. Evaluation will include survival time, resource efficiency, reproductive success, genetic diversity, neural complexity, adaptation to unseen environments and computational performance.

Emergent behaviour is a research hypothesis, not a guaranteed outcome. Results will be reported with appropriate uncertainty, limitations and reproducible configurations. No synthetic demonstration metrics will be presented as measured results.

## Getting started

Use Python 3.12. From the repository root in PowerShell, install once and run locally.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m neuroevolve --config configs/default.toml
python -m neuroevolve --headless --ticks 1800 --seed 49 --population 100 --controller rule
python -m pytest -q
ruff check src tests
```

The installed `neuroevolve` command accepts the same options. Use `--controller random` for the second baseline. Omit `--config` for built-in defaults. CLI seed and population override TOML. The optional `[traits]` table can narrow any of the [15 sampling intervals](src/neuroevolve/biology/genome.py). Equal bounds fix a trait.

| Input | Effect |
| --- | --- |
| Left click | Inspect a creature |
| Right drag, wheel, Home | Pan, zoom, fit world |
| Space, N | Toggle pause, pause and advance one tick |
| + / - | Adjust speed from 0.25× to 8× |
| R, Esc | Reset with the configured seed, exit |

The viewer limits catch-up to 12 ticks per frame and can slow down under load. Creatures can overlap each other. The original simulation uses three biome bands and has no births. Use an ecosystem preset for continuous reproduction.

### Phase 10 verified experiments

From the checkout, start with a fresh directory. Substitute `phase5-neat.toml` for the
graph experiment in another directory. Run one writer per database.

```powershell
$run = "data/phase-10/$([guid]::NewGuid())"
$db = "$run/fixed.sqlite"
python -m neuroevolve experiment batch $db --manifest experiments/phase5-fixed.toml --stop-after 50
python -m neuroevolve experiment inspect $db
python -m neuroevolve experiment resume $db
python -m neuroevolve experiment replay $db
python -m neuroevolve experiment report $db --output "$run/verified.md"
python -m neuroevolve experiment report $db --output "$run/exploratory.md" --unverified
```

The default report replays every completed replicate before replacing its Markdown and SVG.
Incomplete runs are listed separately. With no completed runs only a status summary appears.
One independent seed gives no standard error. The exploratory option skips replay, checks
keys, ranges and scores, and labels its outputs UNVERIFIED. It cannot establish trajectory
agreement. Use dedicated filenames. Replay tests consistency, not authorship.

#### Recovery

Read-only inspection reports stored and current software and any execution mismatch.
Resume and batch automatically back up supported schema 1 databases next to the original
before upgrading. Missing historical timings remain unavailable. On failure stop all
writers, keep the original and use the printed backup path. Validate the backup before
copying it to a fresh path. Never replace an open SQLite database.

```powershell
$backup = (Get-Item "$db.*.v1.bak" | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
python -m neuroevolve experiment inspect $backup
python -m neuroevolve experiment replay $backup
# After successful checks
[IO.File]::Copy($backup, "$run/recovered.sqlite", $false)
python -m neuroevolve experiment resume "$run/recovered.sqlite"
```

Use the recorded Python, NumPy and application versions and, for new runs, the same
package source. A new experiment is required when deterministic settings differ.
[Storage compatibility](ARCHITECTURE.md#experiment-storage-and-replay) covers legacy limits.

#### Champion evaluations

```powershell
python -m neuroevolve --config configs/phase3.toml --evolve "$run/winner.json"
python -m neuroevolve --champion "$run/winner.json" --headless --seed 31 --output "$run/map31.json"
python -m neuroevolve --champion "$run/winner.json" --headless --ticks 50
python -m neuroevolve --champion "$run/winner.json" --headless --population 2 --allow-environment-change
```

A full held-out trial defaults to the first test seed, one creature and the saved tick
budget. Shorter trials are previews. Other maps and changed environments are evaluations.
The evaluation block records both settings and changes. Supply a compatible `--config`
when a legacy file lacks settings. Its original conditions remain unknown. Overrides
cannot bypass chromosome validation. The champion input stays untouched.

### Phase 9 local candidate

Start the seeded demo with `neuroevolve demo` after installation. The [32-creature preset](configs/phase9-demo.toml)
has six predators, 26 herbivores and a 10 Hz simulation. The first drought starts at tick 16,
flooding at tick 31 and wildfire at tick 50. Use the controls above to inspect creatures.
The alternate `--reference` option uses the original CPU neighbour search.

For a short offline experiment, run these commands from any directory in the installed environment.
Choose unused output paths. Resume adds ticks to the checkpoint.

```powershell
neuroevolve demo --headless --ticks 35 --checkpoint data/phase-9/demo.bin
neuroevolve demo --headless --resume data/phase-9/demo.bin --ticks 45 --output data/phase-9/report.json
neuroevolve social pair --ticks 80 --seeds 49 50 51 --output data/phase-9/pairs.json
```

The report contains weather, interaction records, energy balance and population measures.
The paired report compares six conditions using the packaged preset. The default headless
demo lasts 120 ticks. [Release notes](RELEASE.md) cover offline installation, troubleshooting,
the benchmark matrix, dependency notices and release limitations.

### Phase 8 memory and local signals

Select a creature to see memory, outgoing token and recent interactions. Use Space to pause
and N to advance one tick. Resume a checkpoint without `--headless` to inspect its continuation.
Use fresh output paths for each run.

```powershell
python -m neuroevolve social run configs/phase8-group.toml
python -m neuroevolve social run configs/phase8-shared.toml --headless --ticks 130 --checkpoint data/phase-8/active.bin
python -m neuroevolve social resume data/phase-8/active.bin --headless --ticks 110 --output data/phase-8/replay.json
python -m neuroevolve social pair configs/phase8-group.toml --ticks 240 --seeds 49 50 51 --output data/phase-8/movement.json
python -m neuroevolve social pair configs/phase8-shared.toml --ticks 240 --seeds 49 50 51 --output data/phase-8/scarcity.json
python benchmarks/phase8.py
python -m pytest -q --basetemp=.pytest_cache/social-tests
```

[Controller contract and defaults](ARCHITECTURE.md#phase-8-social-controller-contract)
describe timing and costs. Set `capacity = 0` to disable memory, `signals = false` for
silence, or `sharing = false` to prevent transfers. Networks determine memory writes,
signal content, transfer requests and movement. No target behaviour earns a reward.

#### Matched social experiments

The group scenario has 110 plant patches and 20 water sources. The shared-resource scenario
has 12 and 3. Both start with 40 herbivores, no predators and a 640 × 384 map.
Each seed fixes terrain, weather and founder networks within a scenario. Every arm runs
240 ticks at 10 Hz. The baseline permits transfers with memory and signalling disabled.
Memory-only and signals-only enable one capability each. Combined enables both. Two further
arms randomize the choice of local message or disable transfers while retaining common resources.

Alignment is mean cosine similarity of actual displacement with the closest neighbour
within 64 units at tick start, excluding pairs with either stationary. Distance averages
nearest-neighbour separation where a neighbour is present. Pairs are directed. Transfer
frequency counts successful transfers per 1,000 creature decisions. Missing measurements
are null and only complete seed pairs contribute to differences and standard errors.

The table gives the directional hypotheses and measured paired differences ± standard error
over seeds 49, 50 and 51. Each row subtracts the comparison arm from the first arm.

| Hypothesis | Comparison | Group | Shared resources |
| --- | --- | ---: | ---: |
| Memory increases alignment | Memory vs baseline | −0.036 ± 0.123 | −0.066 ± 0.058 |
| Signals reduce distance | Signals vs baseline | +1.02 ± 0.87 | −0.67 ± 0.75 |
| Both increase transfer frequency | Combined vs baseline | −33.11 ± 10.73 | −10.13 ± 23.30 |
| Intact signals improve alignment | Combined vs shuffled | −0.006 ± 0.047 | −0.033 ± 0.044 |
| Transfers increase final mean energy | Combined vs sharing disabled | +0.02 ± 1.27 | −0.85 ± 0.84 |

In the combined arms, all recipients with observed next-tick outcomes survived to that
measurement. Mean recipient energy was 55.06 in the group scenario and 52.44 with scarce
resources. The no-transfer arm has no recipients. These short runs with initially random
weights give no consistent evidence of coordinated movement. Delivery alone cannot establish
a behavioural response or cooperation. Signal costs can affect the baseline comparison,
and shuffling cannot change a single available token.

#### Density benchmark

Measured on the group map over 100 ticks with seed 49. Four memory values took 168 bytes
per animal in Python 3.12 including the tuple and floats, excluding indexes and history.
Broadcasts can be received by multiple creatures and persist for two ticks.

| Founders | Broadcasts | Deliveries | Mean ms/tick |
| ---: | ---: | ---: | ---: |
| 20 | 1,856 | 951 | 1.27 |
| 40 | 3,653 | 3,299 | 2.49 |
| 80 | 7,295 | 7,328 | 5.06 |

### Phase 7 dynamic environments

Start the visualizer or run a headless comparison from the repository root.
Use new paths for saved files. Headless resume runs the specified number of additional ticks.

```powershell
python -m neuroevolve climate run configs/phase7-disturbance.toml
python -m neuroevolve climate run configs/phase7-static.toml --headless
python -m neuroevolve climate run configs/phase7-seasonal.toml --headless
python -m neuroevolve climate run configs/phase7-disturbance.toml --headless --ticks 220 --checkpoint data/phase-7/active.bin
python -m neuroevolve climate resume data/phase-7/active.bin --headless --ticks 380
python -m neuroevolve climate pair configs/phase7-disturbance.toml --event 0 --seeds 49 50 51 --ticks 600 --output data/phase-7/drought.json
python -m pytest -q --basetemp=.pytest_cache/climate-tests
```

Gold borders show drought, blue shows flood and red shows fire. The calendar displays
active intensities. Select a creature to inspect local rainfall and warming.
[Calendar and event settings](ARCHITECTURE.md#phase-7-dynamic-environments) describe
the seven extra neural inputs. Static runs retain the original network dimensions.

#### Paired climate measurements

Select event 0 for drought, 1 for flood or 2 for wildfire. Each seed sets the world,
policy and initialization seeds. Both arms use the same dynamic layout, founders and
rain draws. The control omits only the selected event. Other events may affect recovery.

Founder survival averages simulated seconds alive up to the horizon. Migration counts
biome changes between the start and end of each movement across all animals, including
offspring. Vegetation depletion is the largest fractional drop from baseline between event
onset and run end, floored at zero. Baseline is mean global plant energy over the last
10 available pre-event ticks, or starting energy for tick zero. Recovery is confirmed after
10 consecutive ticks at or above 90% of baseline after the fade ends. Delay includes those
10 ticks. A zero baseline or unconfirmed recovery gives null. Reports list unrecovered
seeds and use only complete pairs for each estimate.

Measured treatment minus control, mean ± standard error across seeds 49–51, 600 ticks
at 10 Hz with 80 founders. All pairs reached the vegetation threshold.

| Event | Founder seconds | Biome changes | Depletion (percentage points) | Recovery delay (ticks) |
| --- | ---: | ---: | ---: | ---: |
| Drought | −3.28 ± 0.58 | −13.33 ± 6.01 | +2.84 ± 1.24 | +166.33 ± 83.48 |
| Flood | +0.15 ± 0.45 | −7.33 ± 5.24 | −0.01 ± 0.61 | −137.67 ± 70.05 |
| Wildfire | −2.77 ± 0.27 | −3.00 ± 2.52 | +77.13 ± 2.85 | +106.00 ± 7.23 |

Weather and resource overlay updates averaged 116.1 µs/tick over the full drought
treatment runs (303.2 simulation ticks/s). During the map-wide drought and fade,
updates averaged 190.3 µs/tick versus 76.4 in the same control window.
The flood window averaged 184.6 versus 148.6 and wildfire 241.7 versus 70.8 µs/tick.
Timings vary with load and population. These short trials cover three seeds.
Global vegetation recovery can mask local losses and does not establish population recovery.

### Phase 6 ecosystem

Run from the project root with the environment activated. Click a creature to inspect its role, parents, founder line, biome, 21 inherited traits and last decision. Space pauses and N advances one tick. Green creatures are herbivores, orange creatures are carnivores and muted red circles are carcasses.

```powershell
python -m neuroevolve --ecosystem configs/phase6-mixed.toml
python -m neuroevolve --ecosystem configs/phase6-isolated.toml --seed 49
python -m neuroevolve --ecosystem configs/phase6-shared.toml --headless --ticks 500
python -m neuroevolve --ecosystem configs/phase6-mixed.toml --headless --ticks 2500 --output data/phase-6/example.json
```

| Preset | Starting herbivores / carnivores | Purpose |
| --- | ---: | --- |
| [Mixed](configs/phase6-mixed.toml) | 60 / 20 | Predator and prey interaction across a river crossing |
| [Isolated](configs/phase6-isolated.toml) | 48 / 12 | An unbroken river and different habitat permissions |
| [Shared](configs/phase6-shared.toml) | 75 / 0 | Competition for 32 plant patches on a smaller map |

Use a fresh output file. Visual runs with `--output` save on exit. JSON includes population histories, parent IDs, inherited costs, deaths, resource transfers and an energy balance. The simulation uses fixed-topology individual networks and in-world births. Phase 5 graph evolution and Phase 4 checkpoint replay remain separate experiment modes. Ecological roles do not encode a hunting or escape policy. There is no target population or automatic replacement after extinction.

#### Mixed population measurements

Run `./benchmarks/phase6.ps1 -Folder data/phase-6/new-density` in PowerShell with the project virtual environment active. The benchmark starts separate processes on a 640 × 384 map with seed 49, neural initialization seed 23, 20 carnivores, 10 ticks per simulated second and 2,500 ticks per run. Increasing total population also changes predator fraction. Throughput covers only ticks that started with living creatures. Memory is sampled peak process working set, including Python and NumPy, at 50 ms intervals.

| Start | Births | Attack contacts | Hunting deaths | Extinction tick | Active ticks/s | Peak MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 8 | 41 | 1 | 1,906 | 1,195.2 | 33.67 |
| 80 | 18 | 88 | 1 | 2,283 | 704.7 | 34.25 |
| 160 | 75 | 412 | 17 | 1,906 | 273.1 | 35.98 |

| Start | Tick 500 | Tick 1,000 | Tick 1,500 | Tick 2,000 | Tick 2,500 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 43 | 4 | 1 | 0 | 0 |
| 80 | 89 | 6 | 2 | 1 | 0 |
| 160 | 175 | 8 | 3 | 0 | 0 |

In the 80-creature run, 80 founders + 18 births - 77 dehydration deaths - 19 starvation deaths - 1 hunting death - 1 age death = 0 survivors. All three populations died out without hitting the cap. These single-seed observations do not establish long-term stability. See the [ecology rules and trait catalogue](ARCHITECTURE.md#continuous-ecosystem). Test with `python -m pytest -q`.

### Phase 5 topology evolution

Run from the repository root in the activated environment. Choose a new folder for the first command. It writes two SQLite databases and a comparison JSON file.

```powershell
python -m neuroevolve.research.topology data/phase-5/example
python -m neuroevolve experiment report data/phase-5/example/neat.sqlite --output data/phase-5/example/neat.md
python -m neuroevolve experiment replay data/phase-5/example/neat.sqlite
python -m neuroevolve --graph-db data/phase-5/example/neat.sqlite --evolution-seed 42
```

The viewer loads the selected graph on the first held-out map. Use `--seed 32` for another map or `--headless --ticks 1200` for a JSON summary. With multiple creatures the viewer shares the same winner across them. Training still evaluates candidates individually.

For a resumable graph-only experiment use the Phase 4 batch and resume commands with [phase5-neat.toml](experiments/phase5-neat.toml). A separate [fixed manifest](experiments/phase5-fixed.toml) uses the same [configuration](configs/phase5.toml). The comparison command times fresh batches only. Use the experiment commands to resume an interrupted arm and report its results separately.

#### Matched measurements

Local Windows CPU measurements, Python 3.12.10 and NumPy 2.5.5. Each method used three independent evolution seeds. Per seed, ten candidates × four generations × two training maps gave 80 training evaluations. Validation and testing added 6 and 9 evaluations across neural, random and rule-based controllers. Every trial used one creature and a limit of 1,200 ticks at 10 Hz. Training maps were 11 and 12, validation maps 21 and 22 and held-out maps 31–33. Selection used training results only.

| Seed | Fixed survival (s) | Graph survival (s) | Fixed fitness | Graph fitness | Graph winner hidden / enabled |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42 | 72.63 | 73.77 | 0.6053 | 0.6316 | 1 / 67 |
| 43 | 77.30 | 87.60 | 0.6827 | 0.7331 | 1 / 67 |
| 44 | 81.47 | 69.87 | 0.7066 | 0.5822 | 1 / 66 |

The paired mean survival difference (graph minus fixed) was -0.056 seconds with a 6.35-second standard error across three seeds. This small experiment shows no clear survival advantage. Fixed winners had 16 hidden nodes and 288 weights. Graph populations started with 65 links and no hidden nodes. By generation 3 they averaged 1.2 hidden nodes and 66.5 enabled links, with three genetic species per run.

| Method | Total evaluations | CPU seconds | Wall seconds | Evaluations/s | Mean decision (µs) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed | 285 | 8.52 | 8.80 | 32.40 | 9.16 |
| Graph | 285 | 7.47 | 7.86 | 36.27 | 7.35 |

Batch timing includes persistence and all baseline trials. Decision time averages 5,000 calls per selected network on one observation per seed, excluding sensing and compilation. The models differ in size and execution backend. These timings do not isolate the cost of topology evolution.

See the [graph schema and genetic operators](ARCHITECTURE.md#feedforward-graph-evolution). Run `python -m pytest -q` for structural, replay and regression checks. Both methods use the same action mapping. There are no survival rules or rewards for specific movement patterns in either neural policy.

### Phase 4 experiments

From the activated environment, run the [example experiment](experiments/phase4.toml). Use a new SQLite filename to start a separate batch. The first command deliberately pauses after 413 engine steps to demonstrate recovery.

```powershell
python -m neuroevolve experiment batch data/phase-4/example.sqlite --manifest experiments/phase4.toml --stop-after 413
python -m neuroevolve experiment resume data/phase-4/example.sqlite
python -m neuroevolve experiment replay data/phase-4/example.sqlite
python -m neuroevolve experiment report data/phase-4/example.sqlite --output data/phase-4/reports/comparison.md
python -m neuroevolve.research.benchmarks data/phase-4/example.sqlite
```

Omit `--stop-after` to run continuously. Ctrl+C leaves the last committed checkpoint available for resume. Repeating the batch command with the same manifest skips completed runs. Resume uses the stored settings. A changed manifest requires a new database. Run one writer per file. Replay verifies recorded states and observations headlessly. The report command reads SQLite directly and writes a Markdown table and a sibling SVG plot. Use a dedicated output name because report files are replaced.

The example keeps the [Phase 3 settings](configs/phase3.toml) and adds validation maps 21 and 22. Selection uses maps 11 and 12 only. All three policies are evaluated on the same inherited body for validation and on held-out maps 31–33. Evolution seeds 42–44 are the three independent replicates. Each difference below averages paired maps within a run before estimating the mean and sample standard error across runs.

| Neural minus baseline | Survival difference (s) | Standard error (s) | Fitness difference | Standard error |
| --- | ---: | ---: | ---: | ---: |
| Random | −11.84 | 12.24 | −0.11496 | 0.09894 |
| Rule | −41.98 | 7.39 | −0.38329 | 0.05768 |

The generated report includes the training plot and paired estimates. These three small runs offer limited precision. The same maps are reused across replicates. All 89 verification points matched across 166,753 ticks and all nine training generations and 27 held-out trials matched fresh Phase 3 runs. See [storage and replay](ARCHITECTURE.md#experiment-storage-and-replay) for the schema, input format, measured overhead and limitations. Test with `python -m pytest -q` and `ruff check src tests`.

### Phase 3 evolution

Use the [small configuration](configs/phase3.toml) to evolve eight candidates over three generations, then watch the champion on held-out map 31. Choose a fresh output filename for each run. Evolution runs headlessly.

```powershell
python -m neuroevolve --config configs/phase3.toml --evolve data/phase-3/example.json
python -m neuroevolve --config configs/phase3.toml --champion data/phase-3/example.json --seed 31
python -m neuroevolve --config configs/phase3.toml --champion data/phase-3/example.json --seed 31 --headless --ticks 1200
```

Use `--evolution-seed 43` with `--evolve` to change initialization and breeding while keeping the scenario seeds fixed. Complete champion files restore their original environment and costs automatically. The viewer runs the saved policy. Each candidate is evaluated alone and breeding happens between generations.

The [Phase 3 configuration](configs/phase3.toml) reproduces the trial setup. Across three short runs the selected networks beat random on mean survival once. The rule controller survived longer in all three. See the [genome and fitness reference](ARCHITECTURE.md#fixed-topology-evolution) for the exact objective. Run `python -m pytest -q` to check inheritance, mutation limits, repeatability and saved network reconstruction.

### Phase 2 controller comparison

Run these commands from an activated environment. The viewer shows the last completed decision when you select a creature. Pause and press N to inspect one decision at a time. Click empty terrain to restore the controls.

```powershell
python -m neuroevolve --controller neural
python -m neuroevolve --controller random --headless --ticks 600
python -m neuroevolve --compare --config configs/survival.toml --ticks 2500
New-Item -ItemType Directory -Force data/phase-2 | Out-Null
./benchmarks/phase2.ps1 | Set-Content -Encoding utf8 data/phase-2/phase2.jsonl
```

The CLI overrides the mode in [default.toml](configs/default.toml). Each configuration below can be used as a standalone TOML file. Omitted settings use the built-in defaults.

```toml
[simulation]
[controller]
mode = "random"
seed = 17
```

```toml
[simulation]
[controller]
mode = "rule"
```

```toml
[simulation]
[controller]
mode = "neural"
weight_seed = 23
hidden = [16]
activation = "tanh"
bias = true
```

See the [input and action reference](ARCHITECTURE.md#phase-2-controller-contract) for bounds and a worked example. Run the test commands above to check all three modes, including SDL dummy-display agreement.

#### Phase 2.1 behaviour validation

Select a creature to see its movement state. A positive rest request stops translation if it equals or exceeds the move request. Turning, eating and drinking remain independent. A glancing collision can slide along the surface. A direct impact can still stop a creature until its controller changes direction.

Use `python -m neuroevolve --controller neural --weight-seed 24` to inspect another untrained network. Run `./benchmarks/phase2_1.ps1` for three initialization trials. The JSON counts moving, resting, idle and fully blocked creature steps separately. The default network moved on 84.2% of creature steps in the survival scenario. Other seeds can remain mostly inactive.

#### Measured comparison

The following tables record the original Phase 2 baseline before Phase 2.1 changed action resolution and collision handling.

Each row used world seed 49, controller seed 17 and weight seed 23 on Windows with Python 3.12.10 and NumPy 2.5.5. The [survival scenario](configs/survival.toml) ran 20 creatures for 2,500 ticks at 10 ticks per simulated second. All 20 died in each run. Counts are successful interactions, including partial refills. Distance is summed over creatures.

| Controller | Mean survival (s) | Meals | Drinks | Distance (world units) |
| --- | ---: | ---: | ---: | ---: |
| Random | 92.14 | 79 | 132 | 24,064.79 |
| Rule | 148.03 | 198 | 124 | 74,757.77 |
| Neural (untrained) | 70.62 | 1 | 0 | 308.39 |

The timing trials used 100 ticks at 60 ticks per simulated second. Each cell reports mean **microseconds per decision / engine ticks per wall second**. Decision timing includes action validation and excludes sensing. Total throughput includes sensing and physics. Each measurement is a single run and can vary with load.

| Creatures | Random | Rule | Neural (untrained) |
| ---: | ---: | ---: | ---: |
| 100 | 2.65 / 305.93 | 3.01 / 316.83 | 36.36 / 148.12 |
| 500 | 2.81 / 54.79 | 3.12 / 57.12 | 27.62 / 36.47 |
| 1,000 | 2.80 / 29.63 | 3.38 / 26.83 | 27.80 / 18.18 |

No deaths occurred in the short timing trials. JSON reports null for mean completed lifetime when there are no deaths. Mean survival includes living creatures at their age when the trial ends. Compare behaviour separately from timing fields. One world and one network initialization provide a baseline for this scenario only.

### Phase 1 measurements

For the historical Phase 1 results, use commit `0fde26b` and run `./benchmarks/phase1.ps1` from PowerShell with the environment active. Each row is one local Windows Python 3.12.10 headless run of 300 ticks with seed 49 and the rule controller. Throughput covers engine steps. CPU is process time divided by wall time (100% represents one logical core). CPU and peak working set are sampled every 50 ms including startup.

| Creatures | Ticks/s | Mean ms/tick | CPU | Peak MiB |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 295.2 | 3.39 | 95.4% | 16.6 |
| 500 | 54.7 | 18.28 | 95.7% | 17.2 |
| 1,000 | 29.9 | 33.42 | 97.2% | 18.1 |

These five simulated seconds cover initial movement. A separate 15,000-tick run with 10 creatures and the same seed recorded 124 meals, 81 drinks and 10 deaths with a mean lifetime of 174.82 simulated seconds.

## Learning resources

- [Python tutorial](https://docs.python.org/3/tutorial/)
- [NumPy fundamentals](https://numpy.org/doc/stable/user/basics.html)
- [The Nature of Code](https://natureofcode.com/)
- [3Blue1Brown — Neural Networks](https://www.3blue1brown.com/topics/neural-networks)
- [NEAT original paper](https://nn.cs.utexas.edu/downloads/papers/stanley.ec02.pdf)
- [NEAT-Python documentation](https://neat-python.readthedocs.io/)
- [OpenStax Biology 2e](https://openstax.org/details/books/biology-2e)

## Development philosophy

NeuroEvolve is a self-directed learning and portfolio project. Its implementation is written by the developer, with AI used as a tutor for conceptual explanations, debugging guidance, research assistance and code review rather than generating the implementation.

The emphasis is on understanding the algorithms, building reliable software and documenting genuine experimental findings.

## License

[MIT](LICENSE.md) © 2026 NeuroEvolve contributors. See [dependency notices](RELEASE.md#dependency-notices).
