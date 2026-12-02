# Speaker notes

## Slide 1

“Counterfactual” means: what would have happened if the controller had chosen a
different action? CSC is a research mechanism for executing estimates of those
alternatives without giving them production authority. The final decision is
intentionally conservative: current evidence does not authorize learning.

## Slide 2

Every live decision creates selective feedback. We see the chosen outcome; we do
not observe parallel worlds for the other choices. A simulator can estimate
them, but it introduces fidelity risk. Exploring on the live system can create
operational risk. CSC asks whether isolated shadow execution can make those
estimates measurable and rejectable rather than automatically trusted.

## Slide 3

Production is the only authoritative branch. The mirror repeats production's
action in the shadow model so we can measure disagreement. Alternatives try the
remaining actions. `K=2` therefore means two alternatives plus the mirror, not
two total shadow executions. All use the same declared anchor and external-input
window.

## Slide 4

The coordinator owns identity and authority. Production tokens pass through a
gateway to the environment. A shadow still calls `actuate()` normally, but its
interface is implemented by the Virtual Actuator Boundary. The VAB writes a
structured statement of intended action and returns `VIRTUAL_ONLY`; it has no
route or credential for authoritative mutation.

## Slide 5

The calibration mirror is the key difference from simply simulating alternatives:
it asks how far the shadow model is from the one action whose production outcome
we do observe. CSC also requires branch completeness and provenance. This does
not establish that the architecture is the first of its kind; it describes the
combination that was implemented and evaluated here.

## Slide 6

Junction J1 provides three actions and a transparent queue utility. Higher
utility means lower average total queue. It is intentionally small enough for
deterministic replay. It is an evaluation vehicle, not a deployed road junction,
and production is authoritative only inside this software world.

## Slide 7

Every final claim binds to a source and execution identity. Gate A measures
runtime evidence. Gate B measures selected deployment boundaries. “Not tested”
means the condition did not produce the required observation; “inconclusive”
means it ran but the evidence could not isolate the intended mechanism. Neither
means PASS.

## Slide 8

Warm reusable workers made short normal and pressure runs productive: complete
K=2 evidence stayed between 93.11 and 96.22 percent. The archive verifier also
replayed 65,207 branches exactly. Stress that three cohorts per cell are
descriptive and that deterministic software replay is not physical fidelity.

## Slide 9

The strongest negative systems result is delay sensitivity. At only 120 ms of
per-assignment delay, complete evidence was nearly eliminated; at 400 ms it was
zero. The worst interval also exceeded the nominal 40-ms pacing target. The
separate long run never started because its frozen 2-GiB safety preflight failed,
so no memory plateau or long-run 90-percent claim exists.

## Slide 10

Gate B ran a frozen A1–A14 matrix in local Kubernetes. Eight controls directly
showed their intended behavior, and no authoritative mutation occurred. The
color distribution matters more than a single pass/fail label: it shows exactly
which surfaces were established and which were not.

## Slide 11

A6's two requests were rejected by experiment identity before reaching the
single-actuation interlock, so it cannot tell us whether that interlock works in
deployment. A12 timed out without separate DNS and contact observations. A13's
64 MiB helper never challenged the 512 MiB limit, and its PID cap was not
exercised. A14 kept production responsive, but a one-thread helper at a one-CPU
limit produced no throttling events. These are honest boundary findings.

## Slide 12

Open CSC Traffic Lab directly on the live junction. Load Rush Hour, start the
simulation, and let the queue build for several epochs. Point out that the center
intersection is the sole authoritative world. On the right, the mirror repeats
the chosen action while two shadows score the alternatives from the same state
anchor and six-tick arrival window. Choose a recommended alternative manually,
then increase edge delay and show production continuing while branch results are
pending. Finish on the VAB counter: a shadow can recommend an action but cannot
apply it.

## Slide 13

Alternative-counterfactual validity is not yet established for policy use. The
architecture, replay, short-run yield, fault observations, and selected
containment controls are supported, but the missing long-run, fidelity, and containment evidence is
exactly what prevents learning.

## Slide 14

End on discipline rather than aspiration: CSC is a viable bounded research
mechanism with a narrow demonstrated operating region. The negative results
define the next evidence requirements. No production-readiness or safe-learning
claim is made.

## Timing

Main talk target: approximately 13 minutes. Leave 4–6 minutes for the demo and
the remaining session for questions. If short on time, compress Slides 5–7; do
not omit Slides 9, 11, or 13 because they carry the scientific limitations.
