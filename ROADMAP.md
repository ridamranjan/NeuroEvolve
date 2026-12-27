# NeuroEvolve development phases

Each phase builds on the previous one. Check a phase off in the [README](README.md#development-roadmap) once its completion criteria are documented. Keep the seed, configuration and software version with each experiment. Use headless runs for comparisons and visual runs for inspection.

## 1. Build the first playable simulation (complete)

See the [measured results](README.md#phase-1-measurements) and [implemented tick order](ARCHITECTURE.md#simulation-loop).

Follow the Phase 1 plan for package setup, validated configuration, a seeded fixed timestep, spatial queries, movement, obstacles, renewable resources and basic creature biology. Keep rendering separate from simulation updates.

**Done when** creatures can find and consume resources, collide with obstacles and die from depletion. Visual and headless runs agree for the same inputs, targeted tests pass and benchmarks cover 100, 500 and 1,000 creatures.

## 2. Compare controllers (complete)

See the [matched measurements](README.md#measured-comparison) and [controller contract](ARCHITECTURE.md#phase-2-controller-contract).

Define a common interface for local observations, internal state and actions. Connect random, rule-based and fixed-topology NumPy controllers to the same simulation. Record survival and resource use per run.

**Done when** all three controllers can run the same seeded scenarios, tests cover observation and action bounds, and a repeated run reproduces its metrics.

## 2.1. Validate movement and rest (complete)

Compare stationary and moving decisions across network initializations. Verify collision response, independent requests and energy costs without adding survival rules.

## 3. Evolve fixed networks and traits (complete)

See the [evolution instructions](README.md#phase-3-evolution).

Encode neural weights and a small set of traits with measurable costs. Define fitness, selection, crossover, mutation and inheritance. Track parentage, reproductive success and diversity across generations.

**Done when** tests verify inheritance and mutation limits, a seeded run reproduces multiple generations, and a report compares evolved controllers with both baselines across independent seeds. Improvement is a research question.

## 4. Make experiments repeatable (complete)

See [experiment commands and results](README.md#phase-4-experiments) and the [storage schema](ARCHITECTURE.md#experiment-storage-and-replay). SQLite batches support checkpoint recovery, ordered external inputs, verified replay and paired estimates across independent evolution seeds.

**Done when** a resumed run matches an uninterrupted run, replay reproduces recorded state at selected ticks and saved results regenerate the Phase 3 comparison with uncertainty estimates.

## 5. Evolve network topology (complete)

See [matched measurements](README.md#matched-measurements) and [graph evolution](ARCHITECTURE.md#feedforward-graph-evolution).

Introduce NEAT structural mutations, compatibility distance and speciation. Track network size and species membership. Use NEAT-Python as a reference.

**Done when** structural mutations produce valid networks, compatibility tests cover known genomes and a matched evaluation budget supports comparison with fixed networks on held-out scenarios.

## 6. Diversify the ecosystem (complete)

See [ecosystem presets and benchmarks](README.md#phase-6-ecosystem) and the [trait and energy rules](ARCHITECTURE.md#continuous-ecosystem).

Add procedural biomes, habitat barriers, food webs and in-world reproduction. Start with predator and prey populations. Expand niches and the trait catalogue toward 50+ configurable traits as their costs become testable.

**Done when** a multi-biome scenario records births, deaths, resource flows, lineage diversity and population changes. Tests cover feeding rules, habitat constraints and trait costs.

## 7. Introduce environmental change (complete)

Dynamic runs include regional rainfall, day and night, seasons, warming, drought, floods and wildfire. See the [presets and paired measurements](README.md#phase-7-dynamic-environments).

**Verified** through static regression, mid-event checkpoint replay and paired comparisons of survival, biome transitions, depletion and recovery.

## 8. Investigate social behaviour (complete)

Added bounded memory, delayed local signals, optional energy sharing and replay.
[Matched trials](README.md#phase-8-memory-and-local-signals) include shuffled-message
and common-resource controls. The short trials did not establish cooperation.
Lifetime learning and reinforcement learning remain optional future studies.

## 9. Benchmark and prepare a release (local candidate)

The [release notes](RELEASE.md) record the CPU matrix, spatial optimization, MIT decision,
offline installation test and remaining checks. The candidate includes the seeded demo and
a checkpointed example. Public distribution requires separate authorization.

## 10. Research integrity and experiment reliability

SQLite reports now replay completed experiments by default. The two legacy layouts
support backed-up migration. Fixed-topology champion evaluation records environmental
changes. The [Phase 10 measurements](RELEASE.md#phase-10-research-integrity) cover
restart equivalence, checkpoint growth and resource contention.

Reviewed phase specifications belong in the tracked roadmap and architecture, with
acceptance evidence in release notes. Version changes through Git review. Working
drafts in docs/ and generated results in data/ remain local and ignored.

## 11. Proposed priorities

1. Measure incremental checkpoint storage against the existing full-history reference.
2. Compare alternate contention policies using matched seeds and an explicit new
   simulation protocol before considering any change to resource allocation.
3. Evaluate longer runs and additional independent seeds before parallel execution.
