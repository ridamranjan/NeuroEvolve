# NeuroEvolve Phase 7: Dynamic Environments

## Objective

Introduce reproducible environmental changes into Phase 6 habitats. Measure how populations respond to predictable cycles, temporary disturbances and sustained changes in resource availability.

Verify the [Phase 6 completion requirements](phase-6.md#completion-requirements) before starting. Implement only Phase 7 in this task.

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

- Architecture agent: Define simulation calendar and event ordering.
- Simulation agent: Implement local weather and terrain effects.
- Mechanics agent: Connect environmental conditions to creature costs.
- Research agent: Design paired disturbance experiments.
- QA agent: Validate event replay and recovery metrics.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 7 implementation

1. Inspect the simulation clock, biome data, resource regeneration and event storage.
2. Define configurable day length, season duration and climate trends in simulation ticks.
3. Implement daylight and seasonal modifiers for sensing and resource growth.
4. Generate seeded regional rainfall and dry periods independently of controller randomness.
5. Define event records with start tick, duration, affected cells, intensity and recovery rules.
6. Implement configurable disturbances.
   - Drought reduces water availability and vegetation growth.
   - Flooding changes traversal and accessible habitat.
   - Wildfire removes vegetation and creates temporary hazards.
7. Specify how overlapping events combine and when expired effects are removed.
8. Apply gradual climate shifts separately from periodic seasonal changes.
9. Expose local conditions through bounded observations while preserving legacy controller presets.
10. Display active events, affected regions and calendar time in the visualizer.
11. Checkpoint the calendar, event queue, regional state and weather generator.
12. Run paired scenarios from identical starting states with a selected disturbance enabled and disabled.
13. Measure survival, habitat transitions, resource depletion and time to recovery against a predefined threshold.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Drive all changes from simulation ticks.
- Keep base terrain separate from temporary modifiers.
- Bound resource rates and define handling for stranded creatures.
- Record actual event footprints and intensity histories.
- Keep a static-environment preset for regression tests.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Calendar rollover and seasonal boundaries.
- Repeatability of regional weather schedules.
- Zero-duration and invalid events.
- Overlapping hazards and expiration order.
- Resource depletion and recovery limits.
- Traversal changes during flooding.
- Checkpoint restoration during an active event.
- No recovery before the end of a run.

Measure the cost of weather updates and widespread disturbances. Report paired outcomes across independent seeds and identify populations that never recover during observation.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Calendar units, event schema and effect precedence.
- Static, seasonal and disturbance scenario examples.
- Recovery definition, migration metric and paired analysis procedure.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 7 is complete when:

- Identical seeds reproduce event timing and spatial coverage.
- Resuming during a disturbance preserves subsequent effects.
- Disabling environmental changes reproduces the static scenario.
- Paired reports quantify survival, migration and recovery with uncertainty.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 8.

Do not automatically proceed to Phase 8, push to GitHub or deploy anything without explicit authorization.
