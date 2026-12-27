# Phase 3 measurements

## Protocol

Run from the repository root after [installation](../README.md#getting-started). Each output must be a new file.

```powershell
foreach ($seed in 42, 43, 44) {
    python -m neuroevolve --config configs/phase3.toml --evolution-seed $seed --evolve "data/trial-$seed.json"
}
```

Local Windows CPU runs used Python 3.12.10 and NumPy 2.5.5. The [configuration](../configs/phase3.toml) evaluates eight candidates individually on maps 11 and 12 for up to 1,200 ticks at 10 Hz. Each generation has 16 training evaluations. Wall time includes generation statistics and breeding, excluding founder creation, held-out trials and file writes. Early death reduces runtime. The JSON reports contain all outcomes and lineage. See the [fitness definition](ARCHITECTURE.md#fixed-topology-evolution).

## Training generations

| Run seed | Generation | Best | Median | Diversity | Seconds | Evaluations/s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 0 | 0.72458 | 0.66229 | 0.02636 | 0.937 | 17.08 |
| 42 | 1 | 0.83774 | 0.71167 | 0.02244 | 1.081 | 14.79 |
| 42 | 2 | 0.93980 | 0.72458 | 0.01817 | 1.010 | 15.84 |
| 43 | 0 | 0.83792 | 0.71159 | 0.02609 | 0.532 | 30.10 |
| 43 | 1 | 0.83792 | 0.69125 | 0.02284 | 0.441 | 36.24 |
| 43 | 2 | 0.85209 | 0.74250 | 0.02067 | 0.444 | 36.03 |
| 44 | 0 | 0.74417 | 0.70131 | 0.02545 | 0.430 | 37.17 |
| 44 | 1 | 0.74417 | 0.73292 | 0.02428 | 0.441 | 36.31 |
| 44 | 2 | 0.83876 | 0.73750 | 0.01972 | 0.393 | 40.66 |

Best training scores rose by the final generation. Median fitness fell in generation 1 of run 43 and diversity declined in every run. Repeating run 42 reproduced the full history and comparison exactly excluding wall time.

## Held-out comparisons

Each row averages maps 31, 32 and 33, with survival capped at 120 seconds. Every saved champion reproduced its three original test outcomes. Baseline results vary because they use the corresponding champion's physical traits.

| Run | Policy | Survival (s) | Refill efficiency | Fitness |
| ---: | --- | ---: | ---: | ---: |
| 42 | Neural #23 | 87.37 | 0.1461 | 0.7382 |
| 42 | Random | 81.03 | 0.7074 | 0.7245 |
| 42 | Rule | 115.17 | 0.6053 | 1.0176 |
| 43 | Neural #22 | 74.57 | 0.7842 | 0.6726 |
| 43 | Random | 81.30 | 0.6506 | 0.7217 |
| 43 | Rule | 120.00 | 0.6429 | 1.0643 |
| 44 | Neural #20 | 67.30 | 0.3221 | 0.5816 |
| 44 | Random | 102.43 | 0.4556 | 0.8911 |
| 44 | Rule | 120.00 | 0.6032 | 1.0603 |

These small trials provide no consistent evidence of superiority over either baseline. The map set is small, survival is capped, and isolated evaluation excludes competition. The objective does not penalize circling or inactivity. Phase 4 should preserve complete run settings and support larger replicated comparisons.
