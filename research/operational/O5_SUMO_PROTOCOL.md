# O5 independent SUMO reference protocol v1

Status: preregistration; frozen executable identity is emitted by `freeze` before
evaluation. Development/smoke are not confirmatory evidence. No trust gate changes.

## Questions and prespecified interpretation

- RQ1 (primary): does a development-calibrated J1 fluid forecast reduce mean
  absolute alternative mean-queue error against independent SUMO references,
  compared with persistence of the observed initial total queue? A reduction
  of at least 20% with a positive lower paired seed-bootstrap 95% interval on
  the absolute error reduction supports this bounded hypothesis; otherwise it
  is not supported. This threshold is a research comparison, not policy trust.
- RQ2: how do action-ranking agreement, simulation-derived selected-action
  regret, mirror error and horizon sensitivity vary across the frozen conditions?
  Descriptive estimation only; no physical causal interpretation or trust claim.
- RQ3: do the six evidence modes preserve identical factual SUMO trajectories,
  and what evidence/commit-time costs do they incur? Exact trajectory equality
  is required. Performance differences are descriptive on one uncontrolled host.

## Simulator, actions and information boundary

SUMO/TraCI 1.28.0; one isolated four-approach intersection, straight movements
only, one lane per approach, 200 m approaches, maximum speed 13.89 m/s, vehicle
sigma=0, one-second simulation steps, one simulation/RNG thread, no teleporting.
Three traffic actions: NS green, EW green, or NS then EW within the window.
`sumo-j1-straight-v1` enforces 5-second minimum green, 3-second yellow and
1-second all-red at each change. This differs explicitly from J1's instantaneous
switch semantics. No pedestrian/turning/physical signal-safety validation.

Five 20-second alternating safe warmup blocks end at t=100 in stable NS green.
The anchor contains stopped NS/EW queues, phase/age, past-20-second inserted
vehicle rates, current lane limits, observation time, seed and version. It omits
microscopic positions, speeds, pending insertions and future route demand.
Predictors reuse `ShadowWorldModel` on those aggregate anchors and constant
past-rate forecasts; they receive neither live TraCI nor saved microstates nor
routes. Known lane restrictions are recorded but omitted from the fluid dynamics
as a declared mismatch. No realized future arrivals enter the predictor.

The trusted evaluation harness alone restores SUMO microstates including RNG
state and fixed route demand into a separate reference process. Every action's
trajectory is an offline simulation-based reference. Same-action production is
factual only within that simulator execution. Alternative trajectories are not
physical causal counterfactuals. SUMO save-state limitations are addressed by a
no-lane-change straight network, deterministic Krauss vehicles, high-precision
states and exact same-action trace comparisons. Each rollout fully reloads the
network/routes plus saved state with TraCI `load`; development diagnosis found
that successive `simulation.loadState` calls retained state that caused collisions.
A persistent six-phase program must precede connection definitions in the network;
ephemeral `online` programs and unbound programs are not accepted. Other car-following models and
platform-portable RNG replay are not claimed.

Production uses the existing HMAC/epoch gateway and a private capability-bound
SUMO world. Pure shadow tasks log VirtualActuator events and cannot receive the
production connection/capability. Controlled baseline replay resets are performed
only by the harness, never by shadow tasks. No learner or automatic promotion.

## Conditions, baselines and replication

Development: two SHA-derived `development` seeds, moderate and asymmetric demand,
20/40-second horizons, queue-responsive production. Select service rate from
0.5/0.8/1.2 vehicle/s by minimum development mean queue MAE across three actions;
ties choose the smaller rate. No other fitting or post-evaluation tuning.

Evaluation: six disjoint SHA-derived `evaluation` seeds from the namespace
`CSC-O5-20261111`, six scenarios, two horizons (20/40 seconds), two production
policies and six execution modes. This is 36 seed/scenario simulator
blocks, 144 policy/horizon windows, 864 mode executions. The independent
replication unit for inference is the seed (n=6), not the 864 correlated windows.
All fixed seeds/conditions and selected rate are emitted before collection.
These seeds are unrelated to Cycle 4's unopened trust holdout; do not open it.

Demand: independent per-second, per-approach Bernoulli planned departures:
low=.06, moderate=.18, high=.36; asymmetric=.30 NS/.06 EW; change=.06 before
t=100 and .36 afterward; restriction=.18 with E approach maximum speed reduced
to 3 m/s at t=100. These are planned insertions, not guaranteed arrival rates.
The change is hidden from online forecasts. Route files record complete demand
for offline references. There is no future demand optimization or scenario selection.

Policies: fixed 20-second alternating target (EW at t=100); queue-responsive
chooses the larger stopped directional queue (NS ties). Actions are held/planned
over the same horizon for every mode. This is a one-decision experiment, not
closed-loop policy improvement. BALANCED is evaluated as an alternative action.

Modes: production only; conventional one distinct alternative (first in ACTIONS
order); same-action mirror only; two alternatives without mirror; mirror+K=2
synchronous; mirror+K=2 asynchronous. All have identical demand/state/action
and one production decision; one shared host and maximum three local threads.
Different branch counts incur different declared work, not hidden extra budgets.
Mode order is deterministically permuted within seed/scenario/horizon/policy,
using its identity plus `mode-order` as a dedicated shuffle seed.
The dedicated adapter harness reuses CSC gateway, anchors, model and virtual
actuator; its thread scheduling does not validate the existing process executor.
Intentional mismatch: service rate multiplied by 1.5, evaluated offline against
the same references; it never changes production. Persistence predicts constant
initial total queue for every action and breaks ranking ties in ACTIONS order.

## Metrics and analysis

Primary outcome: absolute difference between predicted and SUMO mean total
halted queue (vehicles), averaged over untaken actions, conditions and then seeds.
Mirror error uses the executed action and is post-window. Reference vehicles
are halted at speed <0.1 m/s. Waiting is integrated halted queue (vehicle-seconds).
Throughput counts exits from incoming lanes, not network trip arrivals; separately
record completed trips. Delay sums per-second max(0,1-speed/allowedSpeed) over
incoming vehicles (vehicle-seconds); mean current cumulative vehicle waiting
time is also recorded. The fluid predictor is scored on queue only; its other
metrics are not asserted semantically equivalent to SUMO delay/throughput.

Action agreement: predicted best action belongs to the reference optimum set,
with 1e-9 tie tolerance and ACTIONS-order predictor tie break. Regret is reference
minimum mean queue subtracted from reference mean queue of the predicted best
action (vehicles), not a deployed policy outcome. Score full three-action sets
only; no fabricated ranking for missing branches. No uncertainty model exists,
so predictive coverage, confidence calibration and abstention curves are N/A.

Report per-seed means, aggregate effect sizes, condition tables, all failures and
exclusions. Bootstrap paired whole seeds 2,000 times using analysis seed 91917;
percentile 95% intervals describe finite six-seed uncertainty without an
asymptotic or multiple-comparison significance claim. Never bootstrap epochs as
independent. Commit latency includes scheduling and synchronous prediction wait
before authorized action commit; total window wall time includes simulator I/O.
Record all raw traces, gateway audits, errors, run counts, source/config/route/
snapshot hashes, commands, package/binary versions and peak host-process RSS
where available. No causal scheduling speedup claim or real-time requirement.

## Failure, acceptance and reproduction

Prerequisites: focused adapter/authority tests and real simulator smoke pass.
Smoke asserts four live controlled movements, exact signal-state readback, no
collisions/teleports, and exact state-reset/reference and production trajectory
equivalence across all six modes. The complete evaluation runs once after source freeze.
Any source mismatch, simulator failure, trace divergence or incomplete collection
is a failure with retained traceback, partial index and artifact manifest; do not
exclude failed cells or replace them. A new attempt requires a targeted correction,
new identity and explicit disposition. Negative RQ1 findings are not software bugs.
Require all 864 mode records and expected references for a complete campaign.
Integrity/reconstruction checks run without re-executing unchanged simulations.

Commands (use the isolated Python containing the pinned requirements):
`python -m unittest tests.test_sumo_adapter -v`;
`python -m experiments.sumo_o5 smoke --output results/NEW-SMOKE`;
`python -m experiments.sumo_o5 calibrate --output results/NEW-DEVELOPMENT`;
`python -m experiments.sumo_o5 freeze --calibration results/NEW-DEVELOPMENT --output research/cycle7/o5/frozen-protocol.json`;
`python -m experiments.sumo_o5 evaluate --protocol research/cycle7/o5/frozen-protocol.json --output results/NEW-EVALUATION`.

Protocol, source snapshot and selected model are sealed before evaluation starts.
Analysis produces tables/figures from immutable results. Keep negative findings,
Decision D, blocked learning, historical protocols and completed O4 unchanged.
