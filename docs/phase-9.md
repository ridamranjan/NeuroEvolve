# NeuroEvolve Phase 9: Benchmarking and Release Preparation

## Objective

Prepare a reproducible local release candidate for NeuroEvolve. Establish the cost of the completed simulation, improve measured bottlenecks and verify that a new user can run both the interactive demo and a research experiment.

Verify the [Phase 8 completion requirements](phase-8.md#completion-requirements) before starting. Implement only Phase 9 in this task.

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

- Architecture agent: Review packaging and supported configurations.
- Simulation agent: Profile CPU and memory bottlenecks.
- Mechanics agent: Prepare the interactive demo and controls.
- Research agent: Reproduce experiments and benchmark tables.
- QA agent: Verify clean installation and release readiness.

Coordinate shared interfaces before parallel implementation. Assign exclusive file ownership to avoid conflicting changes. A lead agent must integrate and verify all contributions.

## Phase 9 implementation

1. Inspect the package metadata, dependencies, test suite, documentation and Phase 1 measurements.
2. Define a benchmark matrix covering the original workload, evolved controllers and the full ecosystem.
3. Record hardware, OS, Python and dependency versions, revision, seeds and scenario settings.
4. Run warm-ups and repeated measurements at 100, 500 and 1,000 creatures where feasible.
5. Profile spatial queries, neural inference, ecosystem updates, rendering and storage separately.
6. Prioritize bottlenecks by measured impact and change one component at a time.
7. Evaluate NumPy batching or optional Numba acceleration only where profiling supports it.
8. Compare optimized runs with reference outcomes and retain a CPU fallback.
9. Prepare a seeded interactive demonstration with:
   - Pause, step, speed, pan, zoom and reset controls.
   - Creature inspection, population statistics and environment overlays.
   - A documented low-cost preset for the target laptop.
10. Provide a short headless experiment with checkpoint, resume and report generation.
11. Build a local distribution and install it in a clean Python 3.12 environment outside the source tree.
12. Verify packaged configuration files, entry points and offline operation after installation.
13. Review dependency licenses and record the maintainer’s project license decision before public distribution.
14. Prepare release notes, known limitations and a checklist of unresolved issues.

## Engineering requirements

- Use type hints, validated TOML settings and explicit units.
- Preserve deterministic headless execution and keep rendering independent of simulation state.
- Keep benchmarks comparable by matching workloads and reporting configuration differences.
- Separate compilation, startup and steady-state timings.
- Avoid required GPU, network or paid service dependencies.
- Exclude caches, private data and generated run histories from distribution.
- Keep publication and deployment separate from local verification.
- Report only measured results and document missing data.

## Testing

Add targeted unit and integration tests covering:

- Clean installation and imports outside the checkout.
- Default and invalid command-line options.
- Visual controls, reset and headless execution.
- Reference and optimized simulation trajectories.
- Optional acceleration unavailable or disabled.
- Checkpoint, replay and report generation.
- Packaged example configurations and offline startup.
- Full regression suite and documented limitations.

Report median tick throughput, tick duration, peak memory and CPU usage where available. Include run counts and variation. Identify missing Phase 1 data and avoid speedup claims for unmatched workloads.

## Documentation

Create and maintain:

- `README.md`, `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.
- Installation guide, quick start, controls and troubleshooting.
- Benchmark methodology, measured tables and reproduction commands.
- Example experiment, release notes, dependency notices and license status.

Document configuration defaults, execution commands, test procedures and known limitations.

## Completion requirements

Phase 9 is complete when:

- A clean installation runs the interactive demo and headless example.
- Regression tests pass and optimized paths preserve documented behaviour.
- Benchmark results identify hardware, workloads, versions and uncertainty.
- The release checklist records the license decision and any remaining publication blockers.
- Targeted tests pass and actual performance measurements are documented.

At completion, provide a concise summary of implemented features, modified files, test results, measured performance, known limitations and release readiness.

Do not publish a release, push to GitHub or deploy anything without explicit authorization.
