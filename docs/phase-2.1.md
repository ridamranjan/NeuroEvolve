# NeuroEvolve Phase 2.1 — Controller and behaviour validation

## Scope

Keep the [13 inputs and five outputs](ARCHITECTURE.md#phase-2-controller-contract) and the shared, fixed network. Only the network output values determine its commands. No minimum speed, forced exploration, automatic feeding, survival rewards or escape steering are added. The rule controller retains its explicit heuristics.

Rest and propulsion compete on equal scales. A stationary creature can still turn or consume a resource if requested. Rest saves travel energy, while basal energy use, thirst, ageing and depletion damage continue. There is no change to the biological rates. A blocked creature pays for actual displacement. Its controller can use the collision signal to turn away.

## Measurements

Run the following from the repository root with the environment active.

```powershell
python -m pytest -q
./benchmarks/phase2_1.ps1
python -m neuroevolve --compare --config configs/survival.toml --ticks 2500
```

The three networks used the same 20 creatures and map, simulation seed 49, controller seed 17, 10 ticks per second and a 2,500-tick limit. Each row is a single initialization. Distances are total world units across all creatures. The original measurements were taken before changing the simulator. All creatures died before the limit.

| Weight seed | Original distance | New distance | Moving steps | Rest steps | Idle steps | Blocked steps | Mean survival (s) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 23 | 308.39 | 14,114.72 | 13,713 | 1,154 | 1,412 | 0 | 81.395 |
| 24 | 73.81 | 358.95 | 658 | 13,459 | 0 | 0 | 70.585 |
| 25 | 5,992.23 | 2,914.15 | 3,917 | 5,932 | 4,421 | 0 | 71.350 |

One step is one living creature's decision. Rest counts a winning rest request. Idle means neither positive propulsion nor rest, including turning in place. Blocked means a propulsion attempt with displacement at most 1e-8 units. Partial slides count as moving and may still set the collision sensor.

| Controller | Mean survival (s) | Meals | Drinks | Distance (units) |
| --- | ---: | ---: | ---: | ---: |
| Random | 94.415 | 90 | 138 | 26,717.71 |
| Rule | 171.785 | 272 | 175 | 105,012.26 |
| Neural (untrained, seed 23) | 81.395 | 33 | 288 | 14,114.72 |

The default initialization moved more, while seed 25 moved less. Seed 24 spent most of its time resting. The trials measure the combined changes on one map. They do not establish a general survival advantage. Repeated drinks count successful contacts even for small refills.

## Regression checks

[Simulation tests](../tests/simulation/test_behaviour.py) use fixed neural outputs to verify that depleted reserves and touching resources cannot override controller decisions. They cover positive rest ties, neutral output, continued depletion, wall recovery by requested turning and collisions with two rocks. The [decision tests](../tests/simulation/test_decisions.py) check independent turning and resource intake during rest.
