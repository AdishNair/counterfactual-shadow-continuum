# CSC review slide deck

Target: 14 main slides, approximately 13 minutes, followed by a 4--6 minute demo.
Color key: **green = established**, **amber = incomplete/inconclusive**,
**red = failed/not demonstrated**, **gray = not tested/not applicable**.

## Slide 1 — Counterfactual Shadow Continuum (0:35)

**On slide**

- Non-actuating shadow execution for cloud--edge decision evaluation
- Author Name · Department · Institution
- Live traffic demonstration · verified Cycle 6 evidence

**Visual:** title plus a simplified branch motif from `fig1_architecture.png`.

**Speaker explanation:** CSC evaluates untaken actions without letting their
execution actuate the authoritative environment; this talk emphasizes both what
worked and what evidence still forbids.

## Slide 2 — The missing outcome problem (0:50)

**On slide**

- A live controller chooses one action.
- Only that chosen action produces an observed outcome.
- Untaken outcomes are counterfactual.
- Unsafe exploration is not an acceptable default.

**Visual:** one decision splitting into one observed and two dotted unobserved paths.

**Speaker explanation:** define counterfactual in plain language, then frame the
research question: can alternatives be evaluated safely, promptly, and credibly?

## Slide 3 — CSC in one picture (0:55)

**On slide**

- Production: authoritative
- Mirror: same action, calibration
- `K` alternatives: distinct untaken actions
- Mirror is not counted in `K`

**Visual:** `fig1_architecture.png`.

**Speaker explanation:** all branches share a declared starting anchor and input
window, but only production receives authority.

## Slide 4 — Architecture and actuator boundary (1:00)

**On slide**

- Coordinator captures state and exogenous inputs
- Production → token gateway → environment
- Shadows → normal actuation API → VAB
- Evidence is provenance-checked and gated

**Visual:** zoom on gateway versus Virtual Actuator Boundary.

**Speaker explanation:** VAB means a shadow can call its normal actuation
interface, yet the call terminates as `VIRTUAL_ONLY` rather than reaching production.

## Slide 5 — What distinguishes CSC (0:55)

**On slide**

1. Same-state branching
2. Same-action mirror for discrepancy
3. Distinct alternatives
4. Explicit non-actuation boundary
5. Completeness, calibration, and trust gates

**Visual:** `fig2_evidence_lifecycle.png`.

**Speaker explanation:** this evaluated combination differs from merely replaying
logs or running an unconstrained simulator; no claim of global novelty is made.

## Slide 6 — Prototype: Junction J1 (0:45)

**On slide**

- Actions: `NS_GREEN`, `EW_GREEN`, `BALANCED`
- Utility: negative mean total queue (higher is better)
- Deterministic captured inputs support replay
- Evaluation vehicle, not a validated physical twin

**Visual:** compact junction sketch plus action labels.

**Speaker explanation:** the traffic model provides controllable decisions and
inputs; it limits external validity and does not prove arbitrary-domain fidelity.

## Slide 7 — Evidence philosophy (0:55)

**On slide**

- Frozen registry and source-bound identities
- Immutable run directories and replay
- PASS / FAIL / INCONCLUSIVE / NOT TESTED / N/A
- Missing evidence never becomes PASS

**Visual:** lifecycle ending in a red fail-closed trust gate.

**Speaker explanation:** distinguish development tests from Gate A performance
evidence and Gate B deployment evidence; negative classifications are results.

## Slide 8 — Gate A: short-run yield (1:00)

**On slide**

- Normal: **96.22%**
- CPU: **95.78%** · Memory: **96.00%**
- Storage: **93.11%**
- 65,207 replays · 0 mismatches

**Visual:** `fig3_gate_a_yield.png`.

**Speaker explanation:** these are median warm K=2 complete-set fractions across
three short cohorts per condition, not long-run or real-time guarantees.

## Slide 9 — Gate A: the operating boundary (1:00)

**On slide**

- 120-ms delay → **0.22%** complete evidence
- 400-ms delay → **0%**
- Worst cadence: **61.757 ms**
- 10k continuous run: **NOT TESTED**

**Visual:** `fig4_delay_sensitivity.png`.

**Speaker explanation:** high baseline yield is insufficient; timely evidence
collapses sharply, and the blocked continuous condition leaves memory and
long-run completeness unresolved.

## Slide 10 — Gate B containment matrix (1:05)

**On slide**

- **8 PASS** · **2 FAIL**
- **1 INCONCLUSIVE** · **1 NOT TESTED** · **2 N/A**
- Exact digest · 5/5 runtime IDs · 0 unauthorized mutations

**Visual:** `fig5_gate_b_matrix.png`.

**Speaker explanation:** summarize the green controls first, then explicitly name
the four unresolved applicable rows.

## Slide 11 — What Gate B means (1:05)

**On slide**

**Demonstrated:** VAB; selected token, network, filesystem, and capability controls

**Not demonstrated:**
- A6 interlock (identity rejected first)
- A12 separable DNS/egress result
- A13 memory/PID enforcement
- A14 CPU throttling

**Visual:** two-column green/amber-red interpretation.

**Speaker explanation:** A6 is not a failed interlock; it is a failed attempt to
reach the interlock. All three logical nodes shared one physical host.

## Slide 12 — Live demo (0:30)

**On slide**

1. Start the live Junction J1 traffic challenge
2. Choose the authoritative production signal
3. Watch mirror and alternative forecasts fork from one anchor
4. Increase edge delay while production continues
5. Select a shadow recommendation manually; observe that it never self-actuates
6. Verify the VAB shadow-mutation counter remains zero

**Visual:** full-screen CSC Traffic Lab with the production junction and branch panel.

**Speaker explanation:** the browser model follows the implemented J1 action,
queue, horizon, mirror, shadow, and VAB concepts. It illustrates the mechanism
without being counted as new experimental evidence.

## Slide 13 — Limitations and next validation steps (1:05)

**On slide**

- One authored domain; one physical host
- Delay-sensitive evidence
- Long-run memory/cadence unknown
- Calibration is post-window
- Containment matrix incomplete
- **Policy learning remains disabled pending validity evidence**

**Visual:** amber/red limitation ladder.

**Speaker explanation:** containment and fidelity answer different questions;
systems success cannot authorize policy learning without validity evidence.

## Slide 14 — Contribution and conclusion (0:50)

**On slide**

- Bounded production/mirror/alternative architecture
- Source-bound systems and containment evaluation
- Strong short-run evidence in a narrow operating region
- Negative results define where CSC must not be used

**Conclusion:** viable research mechanism; not production-ready; learning blocked.

**Visual:** architecture → evidence → fail-closed decision.

**Speaker explanation:** close with the precise contribution and research needs:
external calibration, second domain, continuous study, multi-host evaluation,
and complete containment evidence.
