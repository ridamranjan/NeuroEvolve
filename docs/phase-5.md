# NeuroEvolve Phase 5: Evolving Network Topology

## Objective

Extend fixed-topology evolution with NeuroEvolution of Augmenting Topologies (NEAT). Compare structural evolution with Phase 3 networks using the Phase 4 experiment runner.

Verify the [Phase 4 completion requirements](phase-4.md#completion-requirements) before starting. Implement only Phase 5 in this task.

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

- Architecture agent: Define graph genome and inference interfaces.
- Simulation agent: Implement innovation tracking and structural mutation.
- Mechanics agent: Develop compatibility and species allocation.
- Research agent: Set comparison budgets and reference cases.
- QA agent: Check graph invariants and replay consistency.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 5 implementation

1. Inspect the fixed genome format, controller contract and checkpoint schema.
2. Represent nodes and connections with stable identifiers, weights, enabled flags and innovation numbers.
3. Create minimal input-to-output genomes compatible with Phase 2 observations.
4. Track matching structural innovations across lineages within the configured innovation scope.
5. Implement add-connection and split-connection mutations.
   - Reject duplicate links and cycles in feedforward mode.
   - Disable the original edge when splitting it.
   - Preserve required input and output nodes.
6. Compile enabled connections into deterministic evaluation order.
7. Align crossover genes by innovation number and define inheritance for disabled and unmatched genes.
8. Compute compatibility distance from excess genes, disjoint genes and matching weight differences.
9. Assign genomes to representatives and apply fitness sharing within species.
10. Allocate offspring quotas, preserve elites and handle stagnant species without losing the entire population.
11. Checkpoint innovation history, representatives, quotas and graph genomes.
12. Track enabled edges, hidden nodes, species sizes and survival across generations.
13. Compare with fixed networks on held-out scenarios and use NEAT-Python as a documented reference.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Keep the original fixed-network path available.
- Separate evolutionary species from ecological roles.
- Document distance normalization for small genomes.
- Use equal evaluation counts, scenario seeds and tick limits.
- Defer recurrent networks and lifetime learning.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Innovation reuse and distinct structural changes.
- Edge splitting and invalid connection rejection.
- Known feedforward graph outputs.
- Crossover with unmatched and disabled genes.
- Hand-calculated compatibility distances.
- Species thresholds and integer quota rounding.
- Extinction and stagnation handling.
- Checkpoint restoration before structural mutation.

Measure inference time, evaluations per second and network growth. Report evaluation budgets and elapsed CPU time separately for each method.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Graph genome schema and structural mutation diagrams.
- Compatibility formula, sharing rules and reference version.
- Matched experiment configuration and held-out comparison.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 5 is complete when:

- Every accepted structural mutation yields an executable network.
- Known genome pairs produce the documented distance and assignment.
- Restoration preserves innovation history and offspring allocation.
- The report compares performance, complexity and cost under equal evaluation budgets.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 6.

Do not automatically proceed to Phase 6, push to GitHub or deploy anything without explicit authorization.
