# NeuroEvolve Phase 8: Memory, Communication and Social Behaviour

## Objective

Investigate whether memory and local signalling change group behaviour in the Phase 7 ecosystem. Define measurable hypotheses before comparing populations with different capabilities.

Verify the [Phase 7 completion requirements](phase-7.md#completion-requirements) before starting. Implement only Phase 8 in this task.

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

- Architecture agent: Specify controller state and message timing.
- Simulation agent: Implement bounded memory and reset rules.
- Mechanics agent: Build spatial signalling and interaction mechanics.
- Research agent: Define behavioural metrics and controls.
- QA agent: Audit information access and experimental confounds.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 8 implementation

1. Inspect controller state, local observations, replay and social encounter opportunities.
2. Define a hypothesis and observable outcome for each experiment before collecting results.
3. Add configurable short-term memory with explicit initial values, capacity and reset conditions.
4. Expose memory updates through the controller contract and save state per creature.
5. Implement a limited signal vocabulary with configurable range, energy cost and lifetime.
6. Queue outgoing messages for delivery on the next tick.
   - Filter by distance and receiver eligibility.
   - Resolve simultaneous messages consistently.
   - Expire old signals and remove stale references.
7. Add optional local interactions such as resource sharing with explicit donor costs and recipient benefits.
8. Create shared-resource and group movement scenarios without rewarding the target behaviour directly.
9. Record sender, receiver, delivery tick, interaction costs and subsequent actions.
10. Measure group alignment, neighbour distance, transfer frequency and recipient outcomes.
11. Compare baseline, memory-only, signalling-only and combined conditions with matched evaluation budgets.
12. Add shuffled-message and shared-resource controls to test alternative explanations.
13. Expose memory, messages and interaction histories in the inspector and replay.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Prevent access to global population data or future actions.
- Bound per-creature memory and message processing.
- Reset learned state at birth unless inheritance is explicitly under study.
- Distinguish message delivery from evidence that a signal affects behaviour.
- Keep reinforcement learning, lifetime learning and multi-agent learning optional follow-up studies.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Memory isolation between creatures and episodes.
- State restoration during an interaction.
- Range boundaries, delay and expiry.
- Stable ordering of simultaneous messages.
- Sender death before delivery.
- Energy accounting during resource transfers.
- Disabled capabilities and baseline equivalence.
- Known group metrics for stationary and aligned populations.

Measure memory per creature, message volume and tick cost at several densities. Report paired effects and uncertainty for each capability, including null or negative findings.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Memory layout, message protocol and interaction cost reference.
- Hypotheses, metric definitions and experimental controls.
- Matched scenario presets, replay examples and limitations.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 8 is complete when:

- Memory and signalling can each be enabled independently.
- Saved runs reproduce the same message and interaction histories.
- Experiments isolate capability effects across matched seeds.
- Reports distinguish measured behaviour from interpretations of cooperation or intent.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and recommendations for Phase 9.

Do not automatically proceed to Phase 9, push to GitHub or deploy anything without explicit authorization.
