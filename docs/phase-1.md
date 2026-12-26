# NeuroEvolve Phase 1: Project Foundation

## Objective

Build the foundation of NeuroEvolve, an extensible, CPU-first, open-source artificial life, neuroevolution and emergent intelligence research platform.

The long-term project will support diverse creatures, evolving neural networks, genetic inheritance, multiple species, biomes, obstacles, resource cycles, weather, disasters, social intelligence, speciation, reinforcement learning and reproducible scientific experiments.

Implement only Phase 1 in this task while designing the architecture to accommodate future phases.

## Environment

- Working directory: `NeuroEvolve/`
- OS: Windows 11
- Hardware: Intel Core i7-1255U, 16 GB RAM
- Python 3.12
- CPU-only execution
- Local and offline operation after dependency installation
- No paid services, external AI APIs or GPU requirements

## Multi-agent coordination

Use specialized agents where available:

- Architecture agent: project structure, interfaces and simulation architecture.
- Simulation agent: world engine, fixed timestep, spatial indexing and collision handling.
- Biology agent: creature state, initial genome and metabolism.
- Visualization agent: Pygame-ce renderer and interactive controls.
- QA agent: testing, reproducibility, performance and code review.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 1 implementation

1. Inspect the working directory before making changes.
2. Establish a clean Python package using `pyproject.toml` and a modular `src/` layout.
3. Implement a validated TOML-based configuration system.
4. Implement a deterministic simulation engine with configurable random seeds and fixed timesteps.
5. Separate simulation logic completely from rendering.
6. Support both visual and headless execution.
7. Create a configurable 2D world with:
   - Forest, grassland and desert biomes.
   - Food resources with regeneration.
   - Water sources.
   - Physical obstacles.
   - World boundaries.
8. Implement spatial hash grid indexing for nearby-object queries and collision detection.
9. Implement an initial creature population with unique identifiers, position, orientation, energy, hydration, health, age and genome.
10. Implement 15 configurable inheritable characteristics with validated ranges.
11. Implement movement, obstacle collisions, resource consumption, metabolism, dehydration, ageing and death.
12. Implement a replaceable controller interface with random and simple rule-based baseline controllers. Do not present these as learned intelligence.
13. Implement a basic Pygame-ce visualization with:
   - Pan and zoom.
   - Pause and resume.
   - Single-step execution.
   - Simulation speed controls.
   - Creature selection.
   - Creature characteristics inspector.
   - Population and performance statistics.
   - Reset using a configurable seed.
14. Implement basic metrics for population, deaths, resource consumption, survival time, tick duration and simulation throughput.
15. Provide a command-line entry point for visual and headless execution.

## Engineering requirements

- Prefer readable, maintainable and modular code.
- Use type hints and clear interfaces.
- Use NumPy where beneficial.
- Avoid premature optimization; profile before introducing Numba or multiprocessing.
- Avoid unnecessary dependencies, abstractions and empty placeholder modules.
- Avoid quadratic all-pairs spatial calculations where practical.
- Keep configuration separate from implementation.
- Ensure rendering does not modify simulation state or consume simulation randomness.
- Use explicit units and documented biological formulas.
- Handle invalid configuration and runtime errors gracefully.
- Do not implement fake ML results or fabricated benchmarks.
- Do not introduce neural evolution, reinforcement learning or advanced ecosystem mechanics during this phase.

## Testing

Add targeted unit and integration tests covering:

- Configuration validation.
- Deterministic simulation behaviour.
- Spatial queries and collision detection.
- Creature movement and boundaries.
- Resource regeneration and consumption.
- Energy and hydration calculations.
- Creature death and removal.
- Headless execution.
- Independence of rendering and simulation state.

Benchmark the engine with 100, 500 and 1,000 creatures. Report actual measured tick throughput, CPU usage and memory consumption where available. Do not claim performance targets that have not been measured.

## Documentation

Create and maintain:

- `README.md`
- `AGENTS.md`
- `docs/ARCHITECTURE.md`
- `docs/ROADMAP.md`
- `pyproject.toml`
- `.gitignore`
- Default configuration file

Document installation, execution, controls, architecture, current limitations, testing and future development phases.

## Completion requirements

Phase 1 is complete when:

- The simulation runs locally in visual and headless modes.
- Creatures interact correctly with resources and obstacles.
- Creature biological state is updated consistently.
- Identical configurations and seeds produce reproducible results.
- Targeted tests pass.
- Actual performance measurements are documented.
- The architecture supports future neural controllers and evolutionary mechanisms without major restructuring.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 2.

Do not automatically proceed to Phase 2, push to GitHub or deploy anything without explicit authorization.