# NeuroEvolve architecture

## Simulation loop

The CLI loads immutable SimulationConfig settings. Engine.reset reconstructs the world and population from one local seeded Random stream. Both drivers call Engine.step. Only the visual driver imports Pygame. Reproduce a run with the same software, settings, controller, seed and tick count. Wall-clock metrics vary.

1. Regenerate due food, then gather local observations from the spatial hash. Each controller chooses a relative turn and throttle before any creature moves.
2. Resolve in ascending creature ID order. Limit radians turned and distance travelled by the genome and timestep. Sweep circles against rocks and clamp to boundaries. Honor explicit intake requests on contact up to capacity. The rule controller requests intake below 80% reserve. Earlier IDs win contested meals.
3. For dt = 1 / tick_rate seconds, subtract (basal_rate + vision_cost × vision) × dt + movement_cost × actual distance from energy. Subtract thirst_rate × dt times 0.8 in forest, 1 in grassland or 1.5 in desert from hydration. Clamp reserves at zero. Each empty reserve costs its damage rate × dt in health. Remove creatures at zero health or lifespan and average survival over completed lives.
4. Record tick duration and counts. Rendering reads state without drawing random numbers.

## Phase 2 controller contract

The engine regenerates food and snapshots all observations before any movement. A policy receives only an immutable tuple and a separate decision RNG (seed 17). Reset reconstructs both random streams. The neural policy shares one fixed, read-only network across the population. The inspector reads the recorded tuple, bounded request and actual execution without rerunning inference.

| Zero-based indices | Input | Units and bounds |
| --- | --- | --- |
| 0–2 | Energy, hydration, health | Fraction of individual capacity, 0 to 1 |
| 3 | Blocked | 1 during the short recovery period after clipped movement, otherwise 0 |
| 4–6 | Food | Visible flag, distance fraction, relative bearing |
| 7–9 | Water | Same order |
| 10–12 | Rock | Same order |

Sensors use a full circle without occlusion or wrapping. A target center must lie within vision. Choose the nearest available center, breaking ties by insertion ID. Distance is center distance divided by vision, from 0 to 1. Bearing is clockwise from heading in units of pi, from −1 inclusive to 1 exclusive. Missing targets encode as (0, 0, 0), coincident centers as (1, 0, 0).

The five outputs in order are turn, movement, eat, drink and rest. Turn spans −1 to 1 times the genome turn limit per tick, movement spans 0 to 1 times the maximum step. Movement and rest are independent strengths in [0, 1]. Positive rest at least as strong as movement suppresses translation only. The engine always permits requested turning and checks explicit intake requests for at most one meal and one drink. Metabolism continues during rest. A glancing rock contact projects the remaining displacement onto the tangent and sweeps that segment once more. A normal impact adds no sideways motion. Executed movement reflects actual distance after collisions. Executed intake flags record successful refills.

### Worked network example

Default widths are 13 → 16 → 5. The hidden list accepts up to 16 widths of 1–1024, including an empty list for a direct projection. Each layer computes W x + b. Seed 23 initializes normal weights with standard deviation 1 / sqrt(input width) and normal biases with standard deviation 0.1, or zero biases when disabled. Hidden activations support tanh and ReLU. The output uses tanh, takes the positive parts of movement and rest, and sets eat and drink for positive values. Zero outputs give no action.

For the unit test, one ReLU unit uses only energy 0.5. Its output is max(0, 2 × 0.5 − 0.25) = 0.75. Output weights (1, −1, 0, 0, 0) and biases (0, 0, 1, −1, 0) produce logits (0.75, −0.75, 1, −1, 0). The request turns by 0.635 of the limit, requests no translation because its movement output is negative and requests food only.

## Fixed-topology evolution

Version 1 stores immutable numeric tuples. Layout metadata records version, hidden widths, activation, bias flag, ordered trait names, bounds and derived length. The Phase 2 sensor and action orders are fixed. For each adjacent pair of widths n and m, append the m × n weight matrix in row-major order, then m biases when enabled. Disabled biases decode to zeros. Append the named trait values in configuration order. The example 13 → 16 → 5 network contains 208 + 16 + 80 + 5 network genes and three traits, 312 numbers in total. Parameters are bounded to [−5, 5]. Decoding creates independent read-only arrays.

| Eligible trait | Range | Simulation effect |
| --- | --- | --- |
| speed | 24–48 units/s | Actual travel costs movement_cost per unit |
| vision | 60–120 units | Sensing costs vision_cost × vision energy/s |
| basal_rate | 0.8–1.2 energy/s | Continuous energy expenditure, including rest |

The [example](configs/phase3.toml) lists the evolution defaults except that vision_cost is 0.002 instead of 0 for compatibility with older scenarios. It uses 10 ticks/s and one viewer creature. Use a subset of the three names or an empty array to evolve only parameters. The traits table can narrow their bounds. Other traits are sampled identically per scenario. Basal demand has no compensating benefit in this model, so low values may be favored.

### Evaluation and selection

Each training seed initializes a fresh map with one creature. Survival fraction S is completed ticks through death divided by the tick cap, at most one. No further ticks accrue after death. Efficiency E is credited energy and hydration points divided by total potential points in successful meals and drinks, or zero without intake. It measures refill utilization, not total calories acquired. Fitness is the mean over seeds of S × (survival_weight + efficiency_weight × E). With 600 of 1,200 ticks, 6 credited points from 10 offered and weights 1 and 0.1, the score is 0.5 × 1.06 = 0.53. Immediate death before any tick scores zero. A full-length run with no intake scores 1. There is no reward for specific actions, paths or movement.

Initialization, selection including crossover, and mutation use separate streams derived from the evolution seed. Environment and controller randomness remain separate. Rank by descending mean fitness then ascending ID. Copy elites unchanged under new IDs. Sample tournaments without replacement, excluding the first parent from the second tournament. Uniform crossover independently chooses each gene from either parent. Without crossover a single parent supplies the genes. Each nonelite gene independently mutates with the configured probability by adding Gaussian noise with standard deviation sigma times its permitted span, then clipping. Parent counts include elite copies and credit both crossover parents. Final candidates have zero children.

The champion is the best training candidate across all generations, with earliest ID winning ties. Held-out seeds are evaluated only after selection. Both baselines receive the same inherited trait values and maps as that champion. JSON history contains genes, parent IDs, elite status, offspring counts, per-seed outcomes and aggregates. Diversity is the mean population standard deviation per gene divided by its allowed span, with zero for fixed genes. Timing is stored separately.

## Experiment storage and replay

The [version 1 experiment](experiments/phase4.toml) resolves its config path relative to the TOML file. All five experiment keys are required. The example uses independent evolution seeds 42, 43 and 44, validation maps 21 and 22 and an interval of 2,000 aggregate engine ticks. Each candidate runs alone. The runner uses the same selection, scoring and inheritance as Phase 3. It freezes the best training candidate before validation and testing. Neither evaluation partition influences selection. Neural decisions receive the original observation vector and controller RNG only.

The run ID is SHA-256 over canonical JSON of resolved settings, software and protocol versions, controller identities, ordered inputs, interval and partitions. Evolution derives initialization, selection and mutation streams from the run seed. Each trial has its own scenario and policy RNG. Replay requires matching Python and NumPy versions and compatible simulator code. Cross-platform bitwise equivalence is untested.

### State boundaries

One aggregate tick advances one creature trial by one step. At death or the configured limit, the runner records the outcome and initializes the next trial before checkpointing. At the end of a training generation it ranks, breeds and advances the cohort first. State includes the phase, trial index, total tick, generation history, candidate IDs, parents, genes, selected champion, RNG states and finished observations. The next candidate ID is one above the maximum current ID. There are no within-trial births.

Static geometry, object IDs, the spatial index and network arrays rebuild from seeds and the active genome. The snapshot restores world time, resource availability, pending regrowth by object ID, creature state, collision timers, last decisions, metrics and both world and controller random streams. Tick and decision timings are excluded from verification. Selection and mutation RNG states include cached Gaussian values. Wall time for training segments is stored separately from state and excludes database writes.

Optional external events are stored in the manifest. They apply before the indicated zero-based local tick of every trial in stable TOML order. A food index counts only food patches, starting at zero. Setting availability clears earlier pending regrowth for that patch. These commands change the environment only. For example, append both entries below to disable patch zero and then re-enable it in the same tick.

```toml
[[inputs]]
tick = 10
food = 0
available = false

[[inputs]]
tick = 10
food = 0
available = true
```

### Compatibility boundaries

Application metadata supplies the package version. TOML input format 1 resolves to stored
manifest format 2. Protocol 1 and checkpoint format 1 retain Phase 9 tick semantics and
state encoding. SQLite schema 2 governs storage. Markdown and SVG report format 2 describes
verification and inclusion. These numbers evolve independently.

The implementation fingerprint hashes sorted package-relative POSIX paths and UTF-8 text
of all Python modules under neuroevolve with normalized newlines and length prefixes.
Caches, metadata, configuration files and host paths are excluded. Resolved simulation
settings, seed partitions and ordered inputs are separately covered by the manifest.
Exact Python, NumPy, application, protocol and source values gate execution. Legacy
records omit format and source in their canonical encoding. They require matching known
versions and disclose unknown source history. Inspection and exploratory reporting can
read supported records with execution mismatches.

UTC time, OS, machine architecture, checkout revision and working-tree status live outside
run identities. Unavailable Git fields are null. New databases record origin separately
from later batch executions. Replay JSON and reports identify the verifier without
writing to SQLite. A migrated database cannot retroactively establish its origin.

### SQLite schema version 2

| Table | Key | Stored values |
| --- | --- | --- |
| executions | id | Origin or batch execution metadata, separate from deterministic state |
| runs | id | Resolved manifest, pending/running/paused/failed/complete status and error |
| points | run, tick | SHA-256 state digest and compressed JSON for the first and latest boundaries |
| generations | run, generation | Best, median, diversity, trait ranges, lineage, genomes and raw training outcomes |
| durations | run, generation | Accumulated training wall seconds |
| trials | run, phase, candidate, mode, seed | Survival seconds, intake, potential refill, efficiency, distance, counts and fitness |

A single SQLite transaction stores each boundary and its results. Failed writes roll back together. The prior committed snapshot survives a failed transaction. Resume restores the latest state, validating checksums and reconstructed fields. Replay begins at the initial checkpoint, compares every recorded digest and checks generation and trial rows. Missing or failed runs are excluded from paired estimates and listed in the report. One replicate has no estimable standard error. The database retains all digests but only two full checkpoints per run. This supports forward replay and latest-state recovery, without arbitrary backward seeking. Snapshots include completed history, so storage overhead grows with population and generations.

### Upgrade and report transactions

Inspect columns, primary keys, run manifests and requested identities before writing.
Schema 1 may omit durations. Back it up through SQLite, reopen the copy read-only and
check integrity. Acquire an immediate transaction, recheck the version and layout, add
missing tables, validate and then update user_version. Any error rolls back the upgrade.
Only the first and latest checkpoints retain blobs. If recovery starts inside training
without a recorded prefix, a null timing prevents throughput based on a suffix alone.

Reports and CLI replay use a read-only snapshot. Completed runs require matching ordered
generations, candidate IDs, partitions, modes and scores. Efficiencies and fitness are
recomputed with the original scoring function and relative and absolute tolerance 1e-12.
Verified mode also reconstructs the seeded initial session, checks checkpoint digests,
completion and exact serialized scientific rows. Pair by map before averaging across
independent seeds. Stage both artifacts in the destination directory and restore the prior
chart if Markdown replacement fails. Two filesystem renames cannot guarantee crash atomicity.

### Local measurements

The [example batch](README.md#phase-4-experiments) ran under Windows, Python 3.12.10 and NumPy 2.5.5. Replay with database verification measured 12,380, 13,374 and 12,574 ticks/s for seeds 42–44. Median compressed state size was 39,893 bytes over five saves at ticks 414–418 of seed 42. Median transactional save and restore times were 14.09 ms and 15.12 ms. The three-run database occupied 1,077,248 bytes. Retained checkpoint blobs accounted for 365,524 bytes. Generation and trial JSON accounted for 521,819 bytes. The remaining 189,905 bytes include manifests, checksums, indexes and SQLite page overhead. These measurements depend on the machine and workload.

## Feedforward graph evolution

An optional `[neat]` table in the experiment manifest selects structural evolution. Without it, the Phase 4 manifest and checkpoint formats remain unchanged. The [reference configuration guide for NEAT-Python 1.1.0](https://neat-python.readthedocs.io/en/latest/config_file.html) describes compatibility, stagnation and reproduction settings. NeuroEvolve implements its own operators. NEAT-Python is a design reference only. The local rules below define the numerical behaviour. No external NEAT package is required.

### Genome and mutations

Graph format 1 stores a sorted node ID list and connection records with innovation ID, source, target, weight in [-5, 5] and enabled flag. Nodes 0–12 follow the existing observation order, 13–17 follow the action order and IDs from 18 are hidden. Founders connect all inputs to all outputs with 65 normally sampled weights of standard deviation 1/sqrt(13). Both matched arms use tanh, no bias and scenario-sampled physical traits held identical across candidates. The fixed arm uses the configured hidden layer and the graph arm starts without one.

```mermaid
flowchart LR
    subgraph Before
        A[Source] -->|weight w| B[Target]
    end
    subgraph Split
        C[Source] -. disabled w .-> D[Target]
        C -->|1| H[New hidden node]
        H -->|w| D
    end
    subgraph Addition
        E[Another source] -->|new weight| F[Existing target]
    end
```

A run-wide registry reuses innovation numbers by ordered endpoint pair. Splitting the same innovation reuses a hidden ID across lineages. A split disables the original gene. Tanh on the inserted node can change the response. New links use uniform weights in [-1, 1]. Duplicate pairs, self-links, incoming links to inputs, outgoing links from outputs and cycles are rejected. Disabled edges participate in cycle checks so later reactivation remains safe. Only enabled weights contribute to the compiled topological evaluation, summed in innovation order. Neural inference has no access to fitness, species or world objects.

Crossover aligns by innovation. Choose matching weights with equal probability. If either parent disabled the gene, disable it with probability 0.75. Only the fitter parent supplies unmatched genes and the node set, with lower ID breaking a tie. Each weight independently uses the Phase 3 Gaussian mutation settings, followed by independent split and addition attempts. The defaults for split and addition are 0.25 and 0.30. The matched experiment uses 0.35 and 0.40.

### Compatibility and reproduction

Distance is (E + D) / N + 0.4 × W. E counts unmatched innovation IDs beyond the smaller maximum ID, D counts other unmatched IDs and W is mean absolute matching weight difference, zero without matches. Disabled genes count. N is the larger edge count, replaced by 1 below 20. For innovation sets {0, 1} and {0, 2} with a 0.5 difference on gene 0, E = D = 1 and distance is 2.2. They group together at threshold 2.2 and separate at 2.19.

Assign candidates in ID order to the nearest representative within the inclusive threshold (default 0.16), preferring lower species IDs on ties. Create a new group when none qualifies. Each group's best member represents it next generation. Empty groups disappear. Genetic species have no ecological role. A group without a fitness record improvement for five generations (three in the example) receives no quota unless it owns the global leader.

Reserve the configured global elites from eligible groups. Each member contributes fitness divided by species size, so a group's summed contribution equals its mean fitness. Divide remaining slots proportionally, equally if all contributions vanish. Round down and give spare slots to largest fractional remainders, breaking ties by species ID. Select the first parent by tournament and an optional distinct second parent uniformly within the same group. Final generation quotas are zero because reproduction stops.

Snapshots include innovations, splits, next species ID, representatives, ages, best scores, stagnation counts, quotas, cohort genomes, parentage, champion and random streams. Generation summaries retain species membership, survival outcomes, hidden counts and enabled edge counts. Dense-vector diversity is unavailable for graphs. Recurrent links, lifetime learning and evolving physical traits alongside the graph are outside this implementation.

## Continuous ecosystem

The opt-in [mixed preset](configs/phase6-mixed.toml) loads validated simulation, controller, evolution, trait and ecosystem settings. Default Ecology values are 10 predators, cap 250, speeds 1 and 1.2 times inherited speed, maturity 10 seconds, cooldown 20 seconds, parent cost 28, mate radius 28 units, plant energy 35, decay 1 unit/s and history every 100 ticks. Presets override counts and the cap. The configured initial population includes predators. The two habitat lists default to all biomes. Simulation seed controls geometry and spawn positions. Controller weight seed controls founding genomes and inheritance. Policy randomness uses its own seed.

### Habitat and movement

The coverage array follows the table order. Integer percentages sum to 100. The generator divides a seeded, shuffled sequence of biome lengths along a serpentine grid path, rounding cumulative lengths to whole cells. This connects each patch before obstacles. Grid cells are at least 32 units wide and tall. Minimum world size is 256 × 192. A north–south river has one crossing unless isolation is enabled. Cliffs, rocks and river cells are impassable. Water sources for drinking are separate. Flood fill labels four-neighbor components for each role after habitat restrictions. Founders need reachable water and plants, and predators also need live prey in their component. These checks guarantee initial access only.

| Biome | Default % | Travel multiplier D | Thirst multiplier |
| --- | ---: | --- | ---: |
| Forest | 22 | 1.35 for vegetation | 0.8 |
| Grassland | 30 | 1 | 1 |
| Desert | 12 | 1 | 1.5 |
| Wetland | 14 | 1 + 0.9 × (1 - grip) for mud | 0.7 |
| Tundra | 12 | 1.2 | 0.9 |
| Mountain | 10 | 1.6, no plant patches | 1.2 |

Movement divides speed by D at the departure cell. Travel energy multiplies displacement by D at the arrival cell. Radius-sized substeps check bounding-box corners against barriers and restricted cells. Bodies may overlap. Sensors use straight-line distance without occlusion. The ecosystem uses the same 13 observations and five outputs. The nearest edible target fills the food slot. There is no separate threat input and no automatic evasion, steering, eating or drinking.

### Transfers and tick order

| Role | Plants | Live herbivores | Live carnivores | Carcasses | Water |
| --- | --- | --- | --- | --- | --- |
| Herbivore | Eat | No | No | No | Drink |
| Carnivore | No | Attack | No | Eat | Drink |

Advance regrowth and decay, index creatures and remains, snapshot observations, request all actions, move all bodies, then rebuild the spatial hash. Resolve intake in stable creature ID order. A positive eat request below capacity can take one bite or attack one touching target. Attack contacts count attempted damage ticks, including repeated attacks. Damage is (40 + 80 × strength) × (1 - 0.6 × prey armor) × dt. Death transfers remaining energy into a single carcass. A successful killer may immediately consume a portion. Subsequent eaters only have access to the remainder. An exhausted patch regrows after regen_seconds. Carcasses decay linearly to zero. Water is unlimited and tracked in hydration units separately.

After intake, charge metabolism and classify deaths. Pair eligible survivors locally by ascending ID within role and connected region. Each needs maturity, completed cooldown and at least 1.5 times the parent cost in energy. Each pays the cost and a quarter of its hydration. The newborn receives both hydration contributions and 80% of the combined energy. It appears at the first parent's position if clear for the maximum radius, and first acts next tick. A cap intervention counts a tick when an eligible pair would exceed the limit. Birth logs retain both parent IDs. Lineage diversity counts distinct first-parent founder lines among living individuals, not genetic species.

Energy across bodies, plants and carcasses follows initial energy + regeneration - metabolism - adaptation upkeep - digestion loss - birth loss - decay. Transfers between stores cancel. For 80 founders, the measured opening balance was 11,821.827 and regeneration added 2,345. Costs were 6,965.468 metabolic, 1,443.477 adaptation, 729.669 digestive, 201.600 birth and 1,325.976 decay. The final stores contained 3,500.636 energy units. The unrounded residual was under 0.000000001. Zero populations still allow regrowth and decay.

### Inherited trait catalogue

| Original fields | Inclusive ranges | Effect or cost |
| --- | --- | --- |
| radius, speed, turn_rate | 3–6 units, 24–48 units/s, 2–5 rad/s | Clearance and contact, displacement cost, maximum turn |
| vision, lifespan | 60–120 units, 120–240 s | Local range and configured vision cost, age limit |
| max_energy, max_hydration, max_health | 80–120 each | Storage and damage capacities |
| basal_rate, movement_cost | 0.8–1.2/s, 0.02–0.04/unit | Continuous and distance-based energy use |
| thirst_rate | 1–2/s | Hydration expenditure before habitat factor |
| food_gain, water_gain | 25–45, 35–55 | Maximum raw bite and drink |
| starvation_damage, dehydration_damage | 4–8/s, 6–10/s | Health lost per empty reserve |

Each additional trait ranges from zero to one and costs 0.06 × its value in energy per second. Grip reduces mud drag. Insulation lowers extra cold expenditure to 0.45 × (1 - insulation) per second in tundra and mountains. Digestion retains 60% + 40% × digestion of raw intake. Armor reduces incoming attack damage. Strength increases attack damage. Fertility scales cooldown by 1 - 0.4 × fertility.

Every founder receives a distinct sampled fixed network. Existing chromosome crossover and bounded mutation handle the network and configured evolved genes. Other body fields and adaptations independently choose either parent's value, then apply the same mutation probability and Gaussian scale within their bounds. Both parents must have the same role. Neural controllers never receive fitness, ancestry or role as instructions. Reproduction is automatic physiology independent of the action vector. The catalogue currently covers 21 measured traits. Further expansion toward 50 requires additional tested trade-offs. No weather, disaster events, lifetime learning or recurrent state are included.

## Phase 7 dynamic environments

[Climate presets](configs/phase7-disturbance.toml) resolve `base.preset` relative to their TOML file.
The static option disables the overlay and keeps the 13-input layout. Dynamic networks inherit
seven more inputs in order — daylight, season index divided by three, regional rain, warming,
drought, flood and fire. Each lies in [0, 1]. Only the network supplies its five action requests.
Movement constraints, metabolism, injuries and intake are resolved by the ecosystem.

### Calendar and disturbances

1. Before sensing on zero-based tick t, compute daylight from a cosine cycle starting at midnight.
   Default days last 120 ticks. Spring, summer, autumn and winter each last 300 ticks.
   Warming rises by 0.0001 per tick up to 1 independently of the calendar. Each quadrant draws
   rain every 30 ticks with a 40% chance of a dry interval, otherwise uniform intensity.
   The weather stream uses climate seed 71 and the world seed.
2. Each `[[events]]` entry specifies `kind`, `start`, positive `duration` and an in-bounds
   `area = [column, row, width, height]` in zero-based cells. Exclude permanent barriers.
   Intensity defaults to 1 in (0, 1]. After full strength for duration ticks, fade over
   `fade` intermediate linear steps (default 0). Remove at start + duration + fade.
   Concurrent events of one kind take the maximum per cell. Different kinds apply together.
3. Flood levels of at least 0.5 close cells to incoming creature centers. Residents may move
   within their cell or leave for open cells. Flood drag reduces propulsion by up to 75%.
   Water availability uses a stable per-source threshold against drought and warming offset
   by rain. Any fire burns vegetation before regrowth and stops growth until it expires.
   Otherwise light, season, rain, warming and drought scale regeneration speed from 0 to 2.
   The base terrain and permanent connectivity stay unchanged.
4. Light and season scale sensory range. After movement and intake, local drought and warming
   increase thirst. Fire costs 10 health points per simulated second at full intensity.
   Record deaths and transfers using the ecosystem ledger. Trace rows hold completed ticks,
   vegetation energy, available water sources, population and cumulative biome transitions.

### Reproducibility

The versioned compressed JSON checkpoint includes resolved settings and event schedule,
weather generator and rainfall, population and chromosomes, resource timers, ledger, decisions
and the simulation random streams. Restore regenerates the base map from its seed, then rebuilds
temporary effects at the last processed tick. Use the same software version. Timing fields
measure wall time and vary. The renderer reads these overlays without advancing any stream.
The JSON report records actual footprints, rain draws and changes to active event intensities.

## Phase 8 social controller contract

The [group preset](configs/phase8-group.toml) and [scarce shared resources preset](configs/phase8-shared.toml)
extend a dynamic neural scenario. With `enabled = false` the Phase 7 layout and decisions remain
unchanged. The matched baseline instead uses the same 27 inputs and 13 outputs as every social
trial and masks unavailable channels. These networks require their own chromosomes.

### Information and timing

1. Before movement, find at most eight nearest other living creatures within `radius` (64 world
   units by default), including the boundary. Rank by center distance, then ID. The spatial
   query may scan more bodies in crowded cells. No creature gets global counts, IDs, other
   brains, directed targets, future actions or a meaning for any token.
2. A sender has one active broadcast. A token emitted at zero-based tick t is eligible on
   ticks t+1 through t+`lifetime` (default 2, maximum 32). A new emission replaces it after
   all decisions. Silence leaves it until expiry. Death removes the broadcast. Range uses
   current positions. Select the first eligible neighbour, or in the shuffled control take
   a uniform random first choice among local broadcasts keyed by seed, tick and receiver.
   A lone message is unchanged. The same broadcast can reach multiple receivers and ticks.
3. Append four private memory slots and three one-hot token inputs to the Phase 7 observation.
   Missing inputs are zero. Memory capacity is 0–4 (default 4), initialized at birth and
   episode reset to `initial` (default 0, range −1 to 1). The first five tanh outputs retain
   the original action mapping. The next four overwrite enabled memory slots for the next
   decision. The largest positive of three scores selects a token, ties favour the first.
   The final positive output sets the fraction of a possible transfer. There are no social
   rewards, prescribed responses or lifetime weight updates.
4. After movement and feeding, living senders pay `cost` (0.02 energy per broadcast) if
   affordable. Offers resolve in creature ID order to the nearest other living animal within
   `contact` (18 units). Debit up to `amount` (0.5 energy) times the offer, limited by donor
   reserves before incoming gifts and recipient headroom. Credit `efficiency` (0.8) times
   the debit and book the difference as loss. Metabolism and reproduction follow.
5. Reports log sends, deliveries with prior memory and requested action, transfers and the
   recipient's next action and energy after feeding. A follow-up counts once per transfer.
   Dead recipients contribute zero energy. Final-tick transfers lack follow-up and are excluded
   from those means. Checkpoints retain memory, broadcasts, pending follow-ups and histories
   alongside climate state. The inspector shows three recent events per creature.
   Historical logs grow with run length and are never controller inputs.

## Phase 9 distribution and spatial queries

The console entry point and module share one parser. The demo loads three relative TOML
files from the checkout or the installed environment's `share/neuroevolve` directory.
It uses the existing social engine, checkpoint format, renderer and paired experiment runner.
No network service, JIT compiler or GPU is required.

For local social contacts the grid enumerates centers in the query bounding box, evaluates
Euclidean distance once, filters living non-self IDs, sorts by distance and ID, and retains
eight candidates. The original body-overlap search followed by center filtering remains
available via `--reference` and is used for radii larger than five grid cells. Object
sensing and collision detection still account for body radii. Search selection has no
effect on network weights, inputs or action semantics.

[Phase 9 measurements](RELEASE.md#benchmark-matrix) separate setup, simulation, offscreen
drawing and checkpoint costs. The benchmark compares deterministic report digests while
tests compare decisions and memory at each step.

## Longer-term design

The diagrams, storage schema and protocols below describe proposed extensions.

[System boundaries](#system-boundaries) · [Configuration](#configuration) · [Tick protocol](#tick-protocol) · [World and creatures](#world-and-creatures) · [Controllers and evolution](#controllers-and-evolution) · [Persistence](#persistence) · [Experiments](#experiments) · [Delivery plan](#delivery-plan)

## System boundaries

Run one simulation per process on a local CPU. The same engine drives visual, headless and replay sessions. Only the simulation commits changes to the world. A renderer may skip frames without skipping simulated time. A research runner may schedule many runs without sharing their mutable state.

```mermaid
flowchart TD
    CLI["Command line or experiment runner"] --> Config["Validated configuration and seeds"]
    Config --> Engine["Core fixed-step engine"]
    Engine --> Sim["Simulation coordinator"]
    Sim --> World["Terrain, spatial grid and resources"]
    Sim --> Population["Population and biology"]
    World --> View["Local observations"]
    Population --> View
    View --> Brain["Controller"]
    Brain --> Intent["Requested actions"]
    Intent --> Resolve["Movement and interaction resolution"]
    Resolve --> Commit["Commit tick and emit events"]
    Commit --> Sim
    Commit --> Metrics["Research metrics"]
    Commit --> Render["Read-only Pygame view"]
    Commit --> Store["Checkpoint and event log"]
    Metrics --> Evolution["Selection and inheritance"]
    Evolution --> Next["Next evaluation population"]
    Next --> Sim
```

Arrows show data flow. Python imports should stay one-way. Core defines the stepping contract. The application entry point constructs a scenario and passes it to the engine. Domain modules exchange small records through the coordinator. They should never import the application entry point.

| Package under `src/neuroevolve/` | Owns | Boundary |
| --- | --- | --- |
| `__main__.py` | Startup, mode selection, exit status | Construct services once and report invalid settings before starting |
| `core/` | Configuration, clock, engine and ordered events | Advance integer ticks without importing Pygame |
| `simulation/` | Scenarios, population membership and ecosystem updates | Coordinate stages and resolve conflicting requests |
| `world/` | Terrain, biomes, obstacles, weather, resource stocks and spatial index | Expose bounded queries and apply accepted world changes |
| `biology/` | Creature state, genome, metabolism, health and reproduction | Compute costs and lifecycle transitions from explicit inputs |
| `intelligence/` | Sensors, controllers, neural inference, memory and actions | Return requests from permitted observations |
| `evolution/` | Fitness, selection, crossover, mutation and speciation | Produce offspring genomes from evaluated parents |
| `research/` | Experiments, metrics and benchmarks | Compare runs without changing their trajectories |
| `storage/` | Checkpoints, replay and result database | Serialize versioned records at consistent boundaries |
| `visualization/` | Camera, controls, inspector and renderer | Read snapshots and submit commands through the engine |

## Configuration

The current [SimulationConfig](src/neuroevolve/core/config.py) is a frozen, slotted dataclass. All six fields accept integers and reject booleans. The [unit tests](tests/unit/test_config.py) exercise this boundary.

| Setting | Default | Valid range | Interpretation |
| --- | ---: | --- | --- |
| `world_width` | 1280 | ≥ 1 | Horizontal simulation units |
| `world_height` | 720 | ≥ 1 | Vertical simulation units |
| `tick_rate` | 60 | ≥ 1 | Updates per simulated second |
| `initial_population` | 100 | ≥ 0 | Creatures at initialization |
| `initial_food` | 200 | ≥ 0 | Initial food count |
| `seed` | 49 | ≥ 0 | Root seed for the run |

### Planned startup sequence

1. Merge defaults, TOML and explicit command-line overrides in that order. Reject unknown fields and identify the failing setting in each error.
2. Validate cross-field constraints such as whether a creature fits inside the map. Bound placement attempts and identify the failing habitat if spawning is impossible.
3. Save the resolved settings, scenario version, software revision and dependency versions. Treat a change to a world rule as a new run.
4. Derive independent random streams for terrain, spawning, weather, decisions and evolution using stable numeric stream identifiers. Record the generator algorithm and stream mapping. Adding a display must consume no simulation draws.
5. Generate terrain, place resources and creatures, then build the spatial index. For a resumed run restore state instead of repeating initialization.
6. Start the selected driver. A headless run needs a finite tick or evaluation budget. Record the reason for termination, including extinction or user cancellation.

## Tick protocol

Use an integer tick index and a fixed duration of `1 / tick_rate` simulated seconds. At the default rate, 600 updates represent ten simulated seconds regardless of wall time. Headless execution advances as quickly as possible. Visual execution accumulates wall time, processes whole ticks and can reduce rendering frequency when behind.

```mermaid
sequenceDiagram
    participant D as Driver
    participant S as Simulation
    participant W as World
    participant C as Controllers
    participant B as Biology
    participant O as Observers
    D->>S: Advance tick t with ordered commands
    S->>W: Apply due environmental events and regeneration
    S->>W: Query a stable view of local surroundings
    S->>C: Deliver observations and pending messages
    C-->>S: Action requests and pending memory updates
    S->>W: Resolve movement and contested resources
    W-->>S: Accepted movement and actual intake
    S->>B: Apply costs, intake and lifecycle rules
    B-->>S: State changes, deaths and eligible births
    S->>S: Commit population, index and tick t+1
    S-->>O: Publish events, metrics and snapshot
    S-->>D: Return completion status
```

### Ordering and invariants

- Collect decisions before moving any creature. A stable view can use read-only arrays or staged writes. Avoid copying the entire world for each observer.
- Resolve collisions before feeding. Use final positions for interaction eligibility. Group claims by resource ID and apply a documented tie rule, initially ascending creature ID. Check for systematic advantages to older identifiers in experiments.
- If two creatures each request four units from a stock of five, the first receives four and the second one. Charge and credit actual transfers. The stock ends at zero.
- Apply deaths before births. A newborn becomes eligible to act on the following tick. Never reuse identifiers during a run. Rebuild or update the index before exposing committed state.
- Order external commands by tick and sequence number. Pausing advances no ticks. Single-step commits exactly one tick. Pan, zoom and selection affect only the camera.
- Stop on invalid numerical state with the run ID, tick and entity ID. Preserve the last valid checkpoint and mark the run failed.

## World and creatures

Use continuous positions in world units, headings in radians and speeds in units per simulated second. Keep screen coordinates in the camera. Store static terrain separately from transient environmental modifiers so a flood can expire without overwriting the underlying biome.

| State | Authoritative representation | Derived data |
| --- | --- | --- |
| Terrain | Seeded cells, biome IDs, elevation and traversal rules | Walkable regions and render tiles |
| Resource | ID, position, type, stock, capacity and regeneration rate | Nearby food and water candidates |
| Creature | ID, position, heading, age, energy, hydration, health and genome reference | Local sensor vector and inspector view |
| Genome | Version, trait values and controller parameters | Effective speed, sensory radius and inference plan |
| Environment | Calendar, event queue, footprint and duration | Local visibility, hazard and growth modifiers |
| Population | Living IDs, parent records, births and deaths | Counts by lineage, habitat and ecological role |

### Spatial queries

Map a position to a grid cell by flooring each coordinate divided by cell size. Search every cell intersecting the query bounds, then filter candidates by exact distance, obstacle geometry and visibility. Include the full movement segment when testing fast creatures against thin obstacles. Compare grid queries with exhaustive queries on small seeded maps. Measure candidate counts in crowded cells before changing the index.

### Biology and ecology

Start with 15 bounded traits. Each trait definition needs a unit, valid range, default, inheritance rule, affected calculation and measurable cost. Expand toward 50+ traits as those calculations gain tests. Keep inherited parameters separate from changing state such as current energy.

Proposed accounting for one update, with rates expressed per simulated second and discrete costs charged once per accepted event:

```text
energy_next = clamp(energy + absorbed_food - basal_rate * dt
                    - distance * movement_cost - event_costs, 0, capacity)
stock_next  = min(capacity, stock + growth_rate * dt) - allocated_intake
living_next = living + births - deaths
```

Track hydration separately. Define depletion damage, ageing and recovery in configuration. Log waste when intake exceeds capacity. Treat these as simulation assumptions to calibrate. For Phase 6, account for parental investment, carcasses, decay and trophic transfers. For Phase 7, combine temporary modifiers in a documented order and record the affected cells. Test overlapping events and restoration of the original terrain.

## Controllers and evolution

| Contract | Inputs | Output and constraint |
| --- | --- | --- |
| Observe | Local candidates, heading and internal state | Ordered, normalized values with explicit missing-target indicators |
| Decide | Observation, private memory and controller stream | Bounded requests for turning, motion, feeding, drinking or rest |
| Resolve | Requests, geometry and available stocks | Accepted actions and rejection reasons |
| Evaluate | Completed episodes, budgets and raw outcomes | Fitness components and aggregate score |
| Reproduce | Compatible parents, trait bounds and variation settings | Independent offspring genome and parent IDs |

Use the same sensor and action limits for random, rule-based and NumPy controllers. Record input order, shape, activation functions and output decoding with each genome version. A changed observation layout requires an explicit migration or a new controller. Reject invalid shapes and non-finite actions before committing a tick.

```mermaid
flowchart LR
    G["Genome population"] --> E["Evaluate on shared training seeds"]
    E --> F["Aggregate raw outcomes"]
    F --> S["Select parents"]
    S --> V["Crossover and mutation"]
    V --> G
    F --> C["Select candidate on validation scenarios"]
    C --> H["Frozen held-out evaluation"]
    H --> R["Report with baselines and uncertainty"]
```

1. **Fixed topology.** Encode weights, biases and selected traits in a versioned layout. Keep elites unchanged, copy offspring arrays and measure diversity alongside fitness. Store selection settings and generation boundaries.
2. **NEAT.** Track innovation IDs, enabled connections and node genes. Reject cycles in feedforward mode. Align genes by innovation, assign species by compatibility and reconcile integer offspring quotas with the population budget.
3. **Ecological reproduction.** Reuse genome operators when living creatures reproduce. Keep generational evaluation and continuous reproduction as separate scenario modes to prevent replacing an ecosystem twice. Ecological roles and NEAT species have different meanings.
4. **Social experiments.** Give each creature bounded private memory. Deliver eligible local messages on the following tick. Charge explicit costs and record sender, receiver and delivery time. Compare with memory disabled, signals disabled and shuffled signals.

## Persistence

Begin with local SQLite for run metadata and metrics. Consider Parquet exports for large analytical tables once measured workloads justify them. Keep generated data under the ignored `data/` directory. Commit small reproducible configurations separately.

| Proposed record | Unique key | Minimum contents |
| --- | --- | --- |
| Run | Run ID | Manifest, seed mapping, revision, status and stop reason |
| Episode | Run, generation, candidate, scenario, replicate | Budget, survival, consumption and fitness components |
| Tick sample | Run, episode, tick | Population, resource stocks, births and deaths |
| External input | Run, episode, tick, sequence | Command type and payload |
| Lineage | Run, individual ID | Parent IDs, genome version and birth generation or tick |
| Checkpoint | Run, episode, tick | Schema version, file location and integrity metadata |

### Recovery protocol

1. At a committed tick, capture the world, living population, genomes, memory, pending messages, scheduled events, ID counters, generator states and accumulated metrics. Include generation progress, innovations and species representatives when applicable.
2. Write a temporary snapshot, validate it, publish it atomically and then register it in the results database. Keep the previous valid snapshot until registration succeeds.
3. On restore, reject incompatible schemas with a clear diagnostic. Rebuild derived indexes and verify references before advancing. Resume from the next unprocessed input.
4. Replay ordered commands and compare canonical state at selected ticks. Exclude frame timing, wall time and camera position. Use unique record keys to prevent double counting after restart.

Target exact repeatability within a recorded software and hardware environment. Evaluate cross-platform numerical differences separately before promising identical trajectories.

## Experiments

Use independent training seeds as replicates. Pair competing methods on the same scenario seeds, initial populations and tick budgets. Keep validation separate from the final evaluation. Repeated ticks from a single run do not constitute independent samples.

| Question | Controlled comparison | Report |
| --- | --- | --- |
| Does evolution improve survival? | Random, rule-based, untrained and evolved policies | Survival, resource efficiency, seed count and paired differences |
| Does topology help? | Fixed versus evolving topology at equal evaluation counts | Held-out outcomes, enabled edges, hidden nodes and CPU time |
| How do populations recover? | Matched worlds with and without disturbance | Habitat transitions, mortality and time to a predefined recovery threshold |
| Does signalling affect behaviour? | Enabled, disabled and shuffled messages | Transfer frequency, group alignment, recipient outcomes and costs |

Define denominators, handling of zero intake and the recovery window before collecting data. Report extinctions, failures and runs that never recover. Preserve raw observations and regenerate summaries with uncertainty across independent runs. No phase requires a positive research finding.

### Performance and verification

Target Windows 11, Python 3.12, an Intel Core i7-1255U and 16 GB RAM. Use the same seeded workload at 100, 500 and 1,000 creatures. Record warm-up, repeats, tick budget, CPU usage, peak memory, median throughput and tail tick latency. Measure visual and headless execution separately. Profile before adding Numba or multiprocessing.

| Verification layer | Required evidence |
| --- | --- |
| Unit | Configuration bounds, geometry, accounting, known neural outputs and genome round trips |
| Integration | Contested resources, extinction, birth ordering, weather overlap and delayed messages |
| Reproducibility | Matching state for repeated seeds, visual versus headless and resumed versus continuous execution |
| Performance | Comparable workloads, environment metadata and before/after profiles |
| Distribution | Clean installation outside the checkout, offline demo and reproducible headless example |

## Delivery plan

Each phase extends the previous verified milestone. Retain earlier scenarios as regression fixtures.

| Phase | Main dependency and work | Exit evidence |
| --- | --- | --- |
| 1. Foundation | Validated settings → clock → world queries → biology → visual and headless drivers | Seeded resource interactions, rendering independence and baseline measurements |
| 2. Controllers | Stable observation and action layout | Three controllers evaluated under matched conditions |
| 3. Evolution | Reversible network encoding and trait costs | Reproducible generations, ancestry and baseline comparison |
| 4. Experiments | Serializable state and run manifests | Interrupted run matches continuous execution and results regenerate reports |
| 5. NEAT | Versioned genomes and matched evaluation budgets | Valid graph mutations and held-out comparison |
| 6. Ecosystems | Spatial rules, trait costs and inheritance | Habitat, energy, births and deaths reconcile across populations |
| 7. Environment | Restorable event queue and regional state | Paired disturbance experiments and repeatable recovery measurements |
| 8. Social behaviour | Private state and delayed local messages | Controlled experiments isolate memory and signal effects |
| 9. Release | Regression scenarios and measured profiles | Clean install, demo, documented results and license decision |

### First implementation sequence

1. Extend configuration loading and test precedence, invalid inputs and empty populations.
2. Build a headless clock and a minimal seeded scenario. Test that stepping once and running one tick agree.
3. Add a bounded map, spatial queries and one renewable resource. Verify conservation with two competing creatures.
4. Add metabolism, hydration and death, then run both baseline controllers. Record deterministic state at selected ticks.
5. Attach Pygame-ce to snapshots and verify that pausing, inspecting and changing speed leave simulated outcomes unchanged.
6. Capture the Phase 1 benchmark matrix and document limitations before expanding the controller interface.

### Decisions to revisit

| Decision | Initial choice | Revisit when |
| --- | --- | --- |
| Conflict fairness | Stable ID ordering | Outcomes correlate with ID after controlling for location and age |
| Spatial structure | Uniform grid | Dense-cell candidate counts dominate measured tick time |
| State layout | Clear domain records and NumPy inference | Profiling identifies object traversal or copying as a bottleneck |
| Storage | SQLite plus versioned snapshots | Batch analysis or write contention limits throughput |
| Advanced learning | Keep lifetime learning optional | Evolution baselines and held-out evaluation are reproducible |
