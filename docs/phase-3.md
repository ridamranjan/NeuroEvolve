# NeuroEvolve Phase 3: Fixed-Topology Neuroevolution

## Objective

Evolve Phase 2 network parameters and a configurable subset of the Phase 1 traits. Determine whether inherited changes improve survival or resource efficiency relative to the existing baselines.

Verify the [Phase 2 completion requirements](phase-2.md#completion-requirements) before starting. Implement only Phase 3 in this task.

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

- Architecture agent: Specify genome layout and versioning.
- Simulation agent: Connect inherited traits to simulation costs.
- Mechanics agent: Implement selection and variation operators.
- Research agent: Design generation evaluation and baseline comparisons.
- QA agent: Audit lineage records and deterministic runs.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 3 implementation

1. Inspect network dimensions, trait ranges and existing survival metrics.
2. Define a versioned genome layout for weights, biases and selected traits.
3. Implement reversible conversion between the genome and network arrays.
4. Select initial traits such as speed, sensory range and metabolic demand. Document their costs and valid ranges.
5. Initialize a seeded population with distinct identifiers and immutable parent records.
6. Evaluate candidates on a common set of scenario seeds with equal tick limits.
7. Define a configurable fitness calculation.
   - Record survival and resource efficiency separately.
   - Specify handling for early death and zero consumption.
   - Aggregate repeated evaluations before selection.
8. Implement tournament selection with deterministic tie handling and configurable elitism.
9. Apply crossover between compatible genomes and bounded mutation to offspring.
10. Create the next generation at the evaluation boundary and record each parent’s offspring count.
11. Track best and median fitness, trait spread, genome diversity and evaluation count.
12. Expose population size, generation limit and operator settings through configuration.
13. Compare selected networks with random and rule-based controllers on independent evaluation seeds.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Keep topology fixed and preserve the Phase 2 input ordering.
- Copy offspring arrays so mutation cannot modify parents or elites.
- Separate environment, selection and mutation random streams.
- Retain raw outcomes alongside aggregate fitness.
- Reserve continuous in-world reproduction for Phase 6.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Genome encoding and decoding round trips.
- Trait limits and associated energy costs.
- Fitness with zero resources or immediate death.
- Selection ties and elite preservation.
- Zero and full mutation probabilities.
- Parent isolation after crossover.
- Population size and lineage counts.
- Reproduction of a short multi-generation run.

Measure evaluations per second and generation duration. Compare independent runs using identical evaluation conditions and report variation even when fitness declines.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Genome field reference and fitness formula with a worked example.
- Small multi-generation configuration and execution instructions.
- Generation summaries and comparison with both baselines.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 3 is complete when:

- A seeded run reproduces parent choices, offspring and fitness histories.
- Inherited traits affect measured simulation costs.
- Saved genome parameters reconstruct the selected controller.
- Independent evaluations report outcomes for all three controller families.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 4.

Do not automatically proceed to Phase 4, push to GitHub or deploy anything without explicit authorization.
