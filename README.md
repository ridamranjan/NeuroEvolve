# NeuroEvolve

**An artificial life, neuroevolution and emergent intelligence research platform.**

> Phase 1 is playable. The simulation uses random or rule-based controllers. Learning and evolution remain future work.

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

Each creature receives local observations and internal biological signals, processes them through a neural controller, and produces actions such as movement, turning, eating, drinking, resting and reproduction. Later controllers may support hunting, signalling, memory and environmental manipulation.

The initial learning approach will evolve fixed-topology neural networks using genetic algorithms. NEAT (NeuroEvolution of Augmenting Topologies) will subsequently be explored to evolve network structure. Reinforcement learning and multi-agent learning are optional advanced research directions.

## Proposed architecture

See the [architecture plan](docs/ARCHITECTURE.md) for module boundaries, tick ordering, experiment design and delivery milestones.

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

See the [full roadmap](docs/ROADMAP.md) for completion criteria and the [Phase 1 plan](docs/phase-1.md) for the first milestone.

- [x] **Phase 1** — Build the first playable simulation
- [ ] **Phase 2** — Compare controllers
- [ ] **Phase 3** — Evolve fixed networks and traits
- [ ] **Phase 4** — Make experiments repeatable
- [ ] **Phase 5** — Evolve network topology
- [ ] **Phase 6** — Diversify the ecosystem
- [ ] **Phase 7** — Introduce environmental change
- [ ] **Phase 8** — Investigate social behaviour
- [ ] **Phase 9** — Benchmark and prepare a release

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

The viewer limits catch-up to 12 ticks per frame and can slow down under load. Creatures can overlap each other. Biomes are fixed bands, water is unlimited and food regrows in place. There is no reproduction, so every population eventually dies out.

### Phase 1 measurements

Run `./benchmarks/phase1.ps1` from PowerShell with the environment active. Each row is one local Windows Python 3.12.10 headless run of 300 ticks with seed 49 and the rule controller. Throughput covers engine steps. CPU is process time divided by wall time (100% represents one logical core). CPU and peak working set are sampled every 50 ms including startup.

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

A license has not yet been selected. Open-source release is intended.
