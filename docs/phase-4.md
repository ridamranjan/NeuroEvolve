# NeuroEvolve Phase 4: Reproducible Experiments and Replay

## Objective

Turn the Phase 3 comparison into a repeatable experiment. Support interrupted runs, deterministic replay and analysis from saved results without rerunning evolution.

Verify the [Phase 3 completion requirements](phase-3.md#completion-requirements) before starting. Implement only Phase 4 in this task.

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

- Architecture agent: Define run identifiers and state boundaries.
- Simulation agent: Implement checkpoint and restore operations.
- Mechanics agent: Build the batch runner and scenario partitions.
- Research agent: Store results and generate analysis tables.
- QA agent: Test interruption, replay and data integrity.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 4 implementation

1. Inspect every mutable subsystem and enumerate the state required at a tick boundary.
2. Define a run manifest with software version, resolved configuration, scenario, seeds and controller identity.
3. Partition training, validation and held-out scenarios before starting a batch.
4. Expand experiment configurations into uniquely identified runs with independent seed streams.
5. Store run status, per-generation metrics and evaluation outcomes in SQLite or Parquet.
6. Implement versioned checkpoints containing:
   - Tick, world, resources, creatures and pending events.
   - Population, genomes, lineage and generation progress.
   - Random generator states, identifier counters and accumulated metrics.
7. Write checkpoints atomically and validate compatibility before restoring.
8. Record external inputs with tick numbers and deterministic ordering.
9. Replay from a checkpoint and compare state at selected ticks.
10. Support headless batch execution, failure reporting and restart without duplicate results.
11. Calculate paired differences and uncertainty across independent runs.
12. Regenerate the Phase 3 tables and plots directly from stored observations.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Keep storage and analysis outside the simulation update loop.
- Use explicit schema versions and reject unsupported formats clearly.
- Keep held-out results out of training and model selection.
- Exclude wall-clock timing from deterministic state comparisons.
- Preserve the last valid checkpoint after a failed write.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Manifest validation and seed partition overlap.
- Checkpoint round trips during a generation.
- Corrupt, incomplete and incompatible files.
- Identical uninterrupted and resumed outcomes.
- Replay with simultaneous external inputs.
- Interrupted batch restart and duplicate prevention.
- Aggregation with missing or failed runs.
- Known summary statistics on a small fixture.

Report checkpoint size, save and restore time, replay throughput and storage overhead for a representative experiment. State the number of independent runs used for uncertainty estimates.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Example experiment manifest and storage schema.
- Commands for batch execution, interruption, resume and replay.
- Analysis instructions and a reproducible Phase 3 report.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 4 is complete when:

- Resumed and uninterrupted runs agree at the same tick and generation.
- Replay reproduces the recorded state at each verification point.
- A restarted batch retains completed results exactly once.
- Saved data regenerates the controller comparison with uncertainty estimates.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 5.

Do not automatically proceed to Phase 5, push to GitHub or deploy anything without explicit authorization.
