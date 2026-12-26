# NeuroEvolve Phase 6: Ecosystem Diversity

## Objective

Extend the initial three biomes into a connected ecosystem with predator and prey populations. Study how habitat access, resource availability and inherited costs affect population dynamics.

Verify the [Phase 5 completion requirements](phase-5.md#completion-requirements) before starting. Implement only Phase 6 in this task.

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

- Architecture agent: Define habitat and ecological role interfaces.
- Simulation agent: Generate terrain and movement barriers.
- Mechanics agent: Implement feeding and reproduction rules.
- Research agent: Track population flows and ancestry.
- QA agent: Verify resource accounting and spatial performance.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 6 implementation

1. Inspect the existing world generator, spatial grid and generation-based inheritance.
2. Generate seeded terrain with configurable biome coverage and connected habitat patches.
3. Extend forests, grasslands and deserts with wetlands, tundra and mountains.
4. Represent rivers, cliffs, mud and vegetation through movement costs and traversal rules.
5. Validate spawn locations against habitat requirements and reachable resources.
6. Introduce herbivore and carnivore populations with separate diet and movement settings.
7. Model vegetation consumption, hunting, carcass depletion and decay using explicit energy transfers.
8. Resolve simultaneous feeding attempts in a stable order and prevent duplicate consumption.
9. Implement in-world reproduction.
   - Check maturity, available energy and cooldowns.
   - Apply parental costs and inherit traits through the existing genome operators.
   - Assign offspring identifiers and record birth tick and parentage.
10. Expand the initial 15 traits toward 50+ as each gains a measurable effect, cost and test.
11. Add scenario presets for isolated habitats, shared feeding grounds and predator–prey interaction.
12. Display biome boundaries, population counts and ancestry in the inspector.
13. Record births, deaths by cause, resource flows, habitat occupancy and lineage diversity.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Keep ecological roles independent of NEAT species membership.
- Use local spatial queries for encounters and breeding.
- Account for regeneration, decay and metabolic losses explicitly.
- Make population limits configurable and report when they intervene.
- Keep weather and disasters disabled until Phase 7.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Repeatable biome generation and valid spawning.
- Impassable boundaries and terrain movement costs.
- Diet restrictions and simultaneous feeding.
- Carcass creation, depletion and removal.
- Parental costs, inheritance and cooldowns.
- Birth and death counts within one tick.
- Trait trade-offs and invalid combinations.
- Extinction and isolated populations.

Benchmark mixed populations at several densities. Record encounter counts, tick throughput and memory use alongside population histories, including runs ending in extinction.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Biome, traversal and feeding compatibility tables.
- Trait catalogue with ranges, costs and inheritance rules.
- Scenario configurations and population accounting examples.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 6 is complete when:

- A seeded multi-biome scenario supports interacting predator and prey populations.
- Births and deaths reconcile with population totals.
- Resource flows and inherited costs can be traced through saved records.
- Habitat restrictions and lineage diversity are visible in experiment results.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 7.

Do not automatically proceed to Phase 7, push to GitHub or deploy anything without explicit authorization.
