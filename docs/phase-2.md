# NeuroEvolve Phase 2: Controller Comparison

## Objective

Extend the Phase 1 controller interface so random, rule-based and fixed-topology neural controllers can face equivalent decisions. Establish the performance of an untrained network before introducing evolution.

Verify the [Phase 1 completion requirements](phase-1.md#completion-requirements) before starting. Implement only Phase 2 in this task.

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

- Architecture agent: Define observation and action contracts.
- Simulation agent: Implement local sensors and visibility rules.
- Mechanics agent: Build NumPy inference and adapt both baselines.
- Research agent: Prepare matched scenarios and metrics.
- QA agent: Verify controller isolation and reproducibility.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 2 implementation

1. Inspect the Phase 1 controllers, spatial grid, creature state and tick order.
2. Define an ordered observation vector with documented units and bounds.
   - Include nearby food, water and obstacles relative to heading.
   - Encode missing targets separately from zero distance.
   - Include energy, hydration and health fractions.
3. Query the grid within each creature’s sensory range and resolve equal distances by stable identifier.
4. Capture observations before applying any creature’s action for the tick.
5. Map outputs to bounded turning, movement, eating, drinking and resting requests.
6. Keep collision handling, resource availability and action costs in the simulation.
7. Adapt random and rule-based controllers to the same information and action limits.
8. Implement a NumPy feedforward network with configurable hidden widths, biases and activation functions.
9. Initialize weights from a dedicated seed and keep them fixed throughout each run.
10. Expose controller selection through TOML and the command line.
11. Display the selected creature’s inputs, requested action and executed action in the inspector.
12. Run all three controllers against matching initial populations, maps and tick limits.
13. Export survival time, resources consumed, distance travelled and decision time per run.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Prevent access to hidden world state through controller arguments.
- Validate tensor shapes and finite outputs before applying actions.
- Separate controller randomness from world generation.
- Keep the input ordering stable for future genome encoding.
- Defer training, mutation and recurrent state.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Targets outside sensory range and at world edges.
- Missing and equidistant targets.
- Action clipping and conflicting requests.
- A hand-calculated forward pass with known weights.
- Invalid shapes and non-finite values.
- Seeded random decisions and rule-based responses.
- Equivalent initial conditions across controller types.
- Visual and headless agreement.

Measure decision time and total tick throughput for each controller at 100, 500 and 1,000 creatures. Separate timing variation from simulation outcomes.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Controller configuration examples for all three modes.
- Observation and action reference with a worked forward pass.
- Baseline comparison table with seeds, tick limits and units.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 2 is complete when:

- All three controllers complete the same scenario through the shared interface.
- The inspector explains how a selected action was produced.
- Repeated seeded runs reproduce behaviour and resource metrics.
- The comparison identifies the neural controller as untrained.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 3.

Do not automatically proceed to Phase 3, push to GitHub or deploy anything without explicit authorization.
