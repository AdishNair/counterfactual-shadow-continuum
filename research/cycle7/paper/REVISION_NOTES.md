# Final storyline and external implementation revision (2026-12-02)

The paper's single defensible storyline is that decision quality must be
measured directly: the selected lane/regime residual predictor reduces
top-action regret under ordinary and shifted demand, while selective advice
still exhibits a coverage--harm trade-off. The contribution is an empirical
simulator case study and reproducible evaluation method, not a new safety
certificate or traffic controller.

This revision adds two compact result tables with denominators, replaces the
local-only container paragraph with the recorded external OCI observation, and
states that Kubernetes port-forward selected one backend so the 1/2/3 replica
numbers are not scaling evidence. The distinct fault archive shows missing
evidence causing comparison refusal while the same two-replica authoritative
Deployment continues serving. Traffic and cloud evidence remain separate.

The subsequent direct in-cluster ranking follow-up is included as a negative
cloud result: it reached the expected 1/2/3 backend instances yet disagreed
with the queue model under a separately declared cost-aware objective. This
strengthens the safety boundary rather than a performance claim.

The accepted build is `results/csc-paper-final-build-20261202-v4/out/main.pdf`
(eight pages; SHA-256
`aec5efb6044ab499244a59139f4ff18be2b4ed56c82ea2931e658b949f51aab6`).
The reproduction index, numeric diff and venue shortlist are adjacent to this
file. Named authors must review claims, authorship, venue policy and costs before
any submission.

# Independent ranking and advice evaluation (2026-11-18)

The 2026-11-19 revision adds the uncollected 48/24 prospective risk protocol
and a controlled Docker/Kubernetes execution check. Runs and proof scope are
indexed in `deployments/FACULTY_DEMO.md`. These checks support orchestration
and abstention in the declared workload. The traffic validation remains a
separate simulator experiment.

The episode-harm paragraph reports an exploratory development comparison.
Its counts and gains come from `results/csc-episode-harm-20261118-v2/report.json`.
The predictor was selected using these episodes, so the manuscript requires
fresh calibration for any prospective episode-harm bound. The targeted
Humanize pass preserved all numerical and statistical claims.

The manuscript now connects the completed gate collapse to a separate question
about ranking quality. The new section compares aggregate and lane-specific
models on matched intervention labels, measures decision regret separately from
absolute MAE, and reports advice coverage alongside harm and utility. The
evidence supports a reproducible empirical case study and an engineering
improvement within the tested simulator. The 24 independent episodes reduce
top-action regret by 0.549 vehicles per window with one harmful recommendation
among 18. Established queue-based and rolling-horizon control anchor the novelty
assessment. The temporal-transfer hypothesis and formal harm control remain open.

The abstract, contributions, limitations and conclusion now reflect that scope.
Historical measurements are unchanged. The new figures in the text are rounded
from `results/csc-regime-residual-analysis-20261118-v2/report.json`. The audit
trail is in `research/operational/CSC_METHOD_IMPROVEMENT.md`.
The title and AI-use disclosure retain the author wording. Public availability,
venue requirements and submission remain author decisions.

# Publication revision (2026-11-13)

Status: scientifically scoped empirical/artifact draft, not submission-ready.
The canonical IEEE source compiles to six pages. Final substantive inspection passed on all six pages with 15 embedded fonts,
no Type3/undefined references/overfull boxes, and one harmless underfull paragraph.
Final build: `results/factual-transfer-paper-build-20261113-v5/`; PDF SHA-256
`ffc13aecbdba13cb0f66847fc68c125fb444ad8f1ca1899442cac763dab15766`. The corrected-source sustained attempt is preflight-blocked
with zero epochs, at `results/csc-sustained-corrected-evaluation-20261113-v1/`.
A preceding build timeout is preserved in build-v2; the same source compiled in
v3. Final v4/v5 incorporate explicit model parameters and the dimensionless
normalized-quantile caption, respectively. This changes no data or method.

## Storyline

A simulator can reproduce the production action while its alternative-action
errors remain unidentified. CSC supplies an auditable non-actuating reference
substrate; it does not solve causal identification. The completed 80-episode
study supplies a negative result: zero held-out advice in four paired settings.
Exploratory diagnosis separates finite conservative episode-max bounds,
inherited comparator abstention, prediction mistakes and limited beneficial
opportunities. A controlled temporal-transfer study validates its error factors
on development data but stops on memory during confirmation. Its partial
held-out outcomes are not used to estimate a transfer effect. The paper therefore
supports a transparent negative case study and artifact; a novel method or
original general failure characterization is not established.

## Changes and numeric provenance

The paper now centers factual/differential error, information timing, legal SUMO
forks, calibrated advice and its diagnosis. Infrastructure history and weak
persistence accuracy comparisons no longer carry the argument. Their archives
and tables remain in the repository. The prior uncommitted manuscript, PDF,
bibliography and notes are preserved in
`results/factual-transfer-manuscript-before-20261113-v1/`.

- Completed-study numbers: `results/action-transfer-analysis-20261112-v1/` and
  `results/action-transfer-verification-20261112-v3/`. Display rounding only:
  -.032986 -> -.033; interval [-.084635,0] -> [-.085,.000]; matched retrospective
  -.842188 -> -.842 with [-1.203559,-.481250] -> [-1.204,-.481].
- New exploratory diagnosis: `results/action-transfer-diagnosis-20261113-v2/`.
  The v1 source-copy error remains archived. No old outcome was changed.
- Development-only factors: `results/factual-transfer-development-analysis-20261113-v1/`.
  Eight episodes are shared across four conditions, not 32 independent units.
- Confirmation status: `results/factual-transfer-final-partial-verification-20261113-v1/`.
  148/300 windows verified, 152 missing. No partial effect estimates or risk curves.
- Generated tables/figure: `results/factual-transfer-paper-export-20261113-v2/`.
  Every plotted bound and advantage uses the same positive candidate set.
- Corrected the Veritas publication year to SIGCOMM 2023 (2022 preprint), using
  the authors' repository and DOI. Added verified SPIBB, COPP, Boyer, on-policy
  correction and conformal risk-control references. The 2026 policy-coupled
  decision paper is explicitly a preprint.

## Verified conference shortlist (checked 2026-11-13)

No venue was contacted or paid. No submission, registration or public upload.
Official source captures are `research/operational/final_publication_venues.json`.

| Target | Scope and route | Dates and limits | Review/publication/author requirements |
|---|---|---|---|
| [ACM SIGSIM-PADS 2027](https://sigsim.acm.org/conf/pads/2027/blog/cfp/) | Modeling methodology, V&V/UQ, digital twins; empirical short paper candidate if sufficiently differentiated | Second call Jan 22 2027 AoE; conference Jun 9-11 Atlanta. [Author rules](https://sigsim.acm.org/conf/pads/2027/blog/ifa/): full 10 or short 4 ACM pages, excluding references/appendices | Dual-anonymous; ACM proceedings/Open; in-person author presentation required. Optional artifact review after acceptance, not an acceptance shortcut. Homepage has a contradictory 2026 year in one deadline line; CFP and submission section give2027. |
| [ACM/SPEC ICPE 2027](https://icpe2027.spec.org/tracks-and-submissions/) | EERCS empirical/case-study or [Emerging Research](https://icpe2027.spec.org/tracks-and-submissions/emerging-research-track/) route; performance-evaluation fit must be demonstrated | [Dates](https://icpe2027.spec.org/important-dates/): EERCS abstract Nov 9/paper Nov 16 2026 (abstract deadline already passed); Emerging Feb 1 2027 AoE. Research 10 ACM pages; Emerging 6, excluding references/appendices | Double-anonymous. Research reviewed by at least 3 PC members; emerging uses tailored review. Emerging title must include required Position or Work In Progress suffix. ACM main/companion proceedings according to track; in-person presentation, author registration and APC/institutional coverage required. |
| [SCS ANNSIM 2027](https://scs.org/annsim/) | Simulation methodology and AI/ML in simulation; conditional alternative | Organizer lists Dec 18 2026 papers, May 17-21 2027 Wroclaw. AI/ML call mentions full papers up to 12 pages | Author-submission page currently says content coming soon. General review/anonymity/template rules and 2027-specific AI restrictions are not fully verified. Organizer states intended digital-library archiving; indexing is not guaranteed. Keep conditional until author kit is published. |

[ACM authorship policy, updated May 14 2026](https://www.acm.org/publications/policies/new-acm-policy-on-authorship)
requires substantial accountable human contributions. AI use in conducting
research must be described in Methods; its current writing-assistance policy
is different from older disclosure guidance. The paper includes research-method
and manuscript disclosures. SCS's 2026 author kit requires disclosure, but cannot
establish its full 2027 requirements. No claim of IEEE sponsorship/Xplore/Scopus
indexing is made for these targets. All candidate limits refer to their own
formats; six IEEE pages is not an ACM compliance check.

## Needs author decision

The named authors must independently assess scientific content, originality,
actual human contributions, citations and the substantive AI assistance. They
must choose a track and approve its fit, costs/attendance and release license.
Then the same canonical manuscript needs the chosen template and anonymity rules;
no duplicate paper is needed. The present source retains author identities and
has no public artifact DOI/URL. It is a research draft, not a compliant submission.
No stronger novelty or method claim is supported, and no new scientific pivot is
recommended or authorized by these notes.

## Historical revision notes

# Revision notes ? argument-focused rewrite

## Storyline

A traffic-signal controller observes the queues produced by the green phase it
chooses, but cannot observe the queues that the unchosen phase would have
produced from the same state. Running alternatives beside production can provide
model-based evidence without exposing production to those alternative actions.
The systems question is whether that evidence is complete, timely and admitted
under an enforceable authority boundary. The scientific question is whether the
model predicts useful differences between actions. The paper keeps these
questions separate.

CSC's idea is to capture a decision state, execute production with exclusive
actuation authority, and run a same-action mirror and distinct alternatives
through virtual actuators. Evidence admission checks provenance, state/input
hashes, completion and deadlines. The mirror tests model disagreement for the
action production actually takes; it does not make every alternative trustworthy.

Four findings carry the argument. First, reusable workers produce high short-run
complete-evidence fractions under the tested normal and bounded-pressure
conditions, but complete evidence collapses with assignment delay under the
configured deadline. Production survival and evidence availability are different
properties. Second, token, assignment-store, message-subject and CPU-quota tests
observe specific enforcement boundaries, while memory verification is
inconclusive and PID enforcement is untested. These are per-test observations
across bounded deployments, not an end-to-end hostile-containment certification.
Third, a forecast-using calibrated fluid predictor improves mean queue error
relative to stationary persistence in the SUMO cohort, but loses a restricted
condition and incurs action-ranking errors; the reduction is a predictor
comparison rather than an effect of branching. Fourth, the simulation execution
modes agree on production trajectories, yet asynchronous execution has no mean
commit-latency advantage in that lightweight workload.

The findings argue for evaluating execution, evidence admission and predictive
validity separately. State capture and authorization can protect production
while delay or model mismatch makes the alternative evidence unsuitable for
control. A controller therefore needs an explicit decision about when evidence
is usable; successful execution is not that decision.

The evaluation covers one physical host, a bounded set of resource/network
probes and one simulator geometry. The continuous study did not execute. Six
seed units limit interval reliability and do not represent independent operating
environments. Physical counterfactual observations, prospective trust,
whole-host adversarial containment, durable authority recovery and policy
promotion are outside the findings. Learning and policy promotion stay blocked.

The full branch-event count table is in a supplement: its detailed
accounting supports auditability, but the unexplained counter matrix interrupts
the main argument. The main paper will state the evidence-loss mechanisms and
missing-timestamp limit without treating counters as additional independent runs.

## Structural changes

- Regenerated every section from the storyline rather than retaining the
  paragraph sequence of the prior draft. The ten-section E1?E3 structure stays.
- The introduction opens with the traffic-signal choice and its missing outcome.
  The abstract focuses on execution and prediction findings, without the
  infrastructure pilot. Its 120 successful requests are in the E2 table.
- Sections IV?V give one present-tense architecture and its implementation.
  Component addition and deployment-iteration narration are gone.
- E2 Methods state what is tested, why controls are needed and the enforcement
  criteria. One sentence documents the interlock, DNS/contact and CPU probe
  redesign after the first run and before the corresponding measurements.
- The containment table has one final outcome per test. Memory is INCONCLUSIVE;
  PID is a separate NOT TESTED row. CPU, service and cleanup evidence are included
  without mixing defective probes into final outcomes. E2 prose reports only
  CPU and memory/PID findings. Per-test evidence spans bounded deployments; it
  is not presented as one integrated test on a single software configuration.
- **Counter-table choice:** moved the complete 23-cell matrix to Supplementary
  Table S1 in SUPPLEMENT.md. All cells, counts and missing-timestamp definitions
  are identical; column headings use words instead of D/F/L/U. The main paper
  states the evidence-loss finding and cites the supplement.
- Moved K=2 into the text preceding the alternative-error equation; the equation
  uses 1/K. The reproducibility paragraph is a short availability statement
  immediately before the Conclusion, outside E3.
- Removed reporting-history language, duplicate prose lists and repeated table
  values. Results paragraphs start with findings; Discussion interprets the
  implications rather than repeating measurements. Negative conditions, failed
  memory verification, incomplete evidence, the unexecuted continuous study and
  blocked promotion remain findings.
- Caption text identifies the data, units, replication and interval type where
  applicable. No figure was regenerated: every figure PDF is byte-identical to
  the pre-pass asset. Natural column bottoms avoid stretched float pages;
  IEEE class, font sizes, margins and paper geometry are unchanged.

## Protocol timing and final-outcome interpretation

The table reports the latest valid observation for each test, not a retrospective
replacement of the historical archive. The token/filesystem and Redis/NATS
measurements come from separate deployments. Their component scope is stated
once in Methods and bounds the containment claim in Limitations.

The archive shows that the interlock request binding, separated DNS/contact
controls and binding CPU quota were changed after observing the first run.
The corresponding source/configuration was fixed before the reported
measurements. The paper therefore does **not** call the complete E2 evaluation
pre-registered. The resource/authorization protocol record was written at
2026-11-11T09:49:04.632983+00:00, before its broker/request observations; this does
not undo knowledge of the diagnostic outcomes. Memory observer adjustments also
followed failed observation, and the measurement criterion still was not met.
That outcome is INCONCLUSIVE, not a successful repair.

E1 has its protocol record before collection, and E3 fixes source, calibration
and criterion before evaluation. The source timestamps and exact experiment
versions remain in their respective archives. No blanket assertion that all
experiments shared a prospective protocol is made.

## Numeric diff

The programmatic check expands every included table. The article's expanded
source contains **416 numeric tokens before and 258 after**. This change is
primarily relocated counters and removed duplication, not changed measurements.
The complete token/context ledger is revision-numeric-diff.json.

- The 23 supplementary rows match the counter table exactly, cell by cell.
- Numeric sequences for the simulator-results, execution-modes, scenario-results
  and per-seed tables match the pre-pass source. No further rounding was applied.
- All original point estimates, bootstrap intervals, sign-test values, seeds/run
  counts, horizons, quotas and observed outcomes used as findings keep their
  exact values and precision. No new number, statistic or experimental result
  was computed for this rewrite.
- The only newly unique numeric strings in article source are `0.17`, `0.19`
  and `0.41`, which are table column-width settings, not results.
- All uniquely removed counter values are in Supplementary Table S1 unchanged.
  After accounting for that supplement, the only removed unique strings are
  `0.37` (a column width), `299` and `512` (the non-binding diagnostic probe's
  response count and memory quota). The 64-MiB diagnostic allocation is also
  omitted from the narrative, though 64 still occurs in the sign-test fractions.
  These were not successful quota-enforcement measurements. Their exact values
  and historical dispositions remain in the pre-pass source and experiment
  archives; none is reassigned to a final test.
- The 120-request pilot is removed only from the abstract and moved into the
  E2 table. The 12-task/43,268-byte maxima and 61.757-ms cadence tail remain in
  Results. Scheduled/executed/blocked counts are expressed in Methods/Results,
  not repeated in a table. Software versions and protocol parameters are kept
  only where needed to judge or reproduce the setup.
- The table's final outcomes remove historical FAIL/N/A/iteration labels as the
  requested final-protocol reporting, rather than changing any raw evidence.
  Final memory/PID uncertainty and all valid negative findings remain explicit.

### Numeric-token occurrence ledger

Counts include duplicated mentions and typesetting constants. An absent change
means the before/after occurrence count is identical. Contexts and exact source
hashes are in the machine audit.

| Token | Before | After |
|---|---:|---:|
| `0` | 52 | 10 |
| `0.050` | 2 | 1 |
| `0.17` | 0 | 1 |
| `0.18` | 2 | 1 |
| `0.19` | 0 | 1 |
| `0.22` | 3 | 1 |
| `0.222` | 3 | 2 |
| `0.235` | 2 | 1 |
| `0.365` | 2 | 1 |
| `0.37` | 1 | 0 |
| `0.41` | 0 | 1 |
| `0.568` | 2 | 1 |
| `0.574` | 2 | 1 |
| `0.688` | 2 | 1 |
| `0.708` | 2 | 1 |
| `0.778` | 3 | 2 |
| `0.785` | 2 | 1 |
| `1` | 24 | 12 |
| `1.001` | 2 | 1 |
| `1.046` | 2 | 1 |
| `1.5` | 2 | 1 |
| `1.617` | 2 | 1 |
| `1.793` | 2 | 1 |
| `10` | 2 | 1 |
| `101` | 1 | 0 |
| `1095` | 1 | 0 |
| `114` | 1 | 0 |
| `120` | 6 | 2 |
| `1203` | 1 | 0 |
| `1215` | 1 | 0 |
| `13` | 2 | 0 |
| `139` | 1 | 0 |
| `1402` | 1 | 0 |
| `142` | 1 | 0 |
| `1485` | 1 | 0 |
| `15` | 3 | 2 |
| `2` | 25 | 12 |
| `2.029` | 3 | 2 |
| `2.143` | 2 | 1 |
| `2.947` | 2 | 1 |
| `20` | 14 | 12 |
| `2385` | 1 | 0 |
| `24` | 1 | 0 |
| `2713` | 1 | 0 |
| `2747` | 1 | 0 |
| `28` | 1 | 0 |
| `29` | 1 | 0 |
| `292` | 1 | 0 |
| `299` | 1 | 0 |
| `3.841` | 3 | 2 |
| `31` | 2 | 0 |
| `33` | 1 | 0 |
| `387` | 1 | 0 |
| `388` | 1 | 0 |
| `40` | 12 | 9 |
| `400` | 3 | 1 |
| `42` | 1 | 0 |
| `427` | 1 | 0 |
| `43` | 1 | 0 |
| `434` | 1 | 0 |
| `45` | 1 | 0 |
| `452` | 1 | 0 |
| `48` | 2 | 0 |
| `5` | 3 | 2 |
| `5.522` | 2 | 1 |
| `510` | 1 | 0 |
| `512` | 1 | 0 |
| `54` | 2 | 1 |
| `6` | 7 | 4 |
| `60` | 2 | 1 |
| `61` | 1 | 0 |
| `61.757` | 2 | 1 |
| `62` | 2 | 1 |
| `636` | 1 | 0 |
| `64` | 3 | 2 |
| `65,207` | 2 | 1 |
| `69` | 2 | 1 |
| `70` | 2 | 1 |
| `72` | 3 | 2 |
| `8` | 2 | 1 |
| `80` | 2 | 1 |
| `82` | 1 | 0 |
| `83` | 1 | 0 |
| `864` | 3 | 2 |
| `89` | 2 | 0 |
| `93` | 2 | 0 |
| `95` | 3 | 4 |

## Section 9 checks

### 1. Log-book detector

The compiled LaTeX closure was searched for every banned term from skill
section 2, plus archived/we-then/file-extension/hash patterns. There were zero
prose, table or caption hits. PDF extraction after normal end-of-line
hyphenation removal also had zero hits. Necessary includegraphics/input paths
are compilation syntax, not printed prose. The title and protected AI disclosure
were not edited. The one Methods sentence about probe redesign is intentional
and required to report test-design timing honestly; it is not a result history.
Unused historical assets are outside the compiled manuscript closure.

### 2. Table, figure and paragraph claims

- Related-work table: each row places a literature family against CSC's specific
  execution/admission scope; it supports the gap, not an exhaustive novelty claim.
- Runtime table: each condition row supports short-run complete-evidence
  availability and its pressure dependence; three paired runs form each cell.
- Containment table: each of its 18 rows tests one named boundary or execution
  property. Virtual actuation, direct access, role, signature and epoch rows
  support authority separation. The interlock row supports single acceptance.
  Redis and NATS rows support tested permissions/admission. Filesystem, process-root
  and socket rows support the bounded container mechanisms. DNS/contact and
  service-network rows support those observed paths. Memory and PID rows state
  the incomplete verification. CPU supports observed quota enforcement; service
  execution and cleanup support actual execution and resource removal.
- Simulator metric table: model rows compare prediction quality with persistence;
  rates and intervals are not credited to CSC branching.
- Mode table: every row links requested work to commitment latency, supporting
  RQ3 and fair accounting of different branch counts.
- Scenario table: every condition/horizon row supports nonuniform predictive
  behavior, including the condition that favors persistence.
- Per-seed table: each row supports the direction of the paired reduction at the
  correct unit; it does not turn windows into independent samples.
- Supplementary Table S1: each cell supports auditable loss-event accounting;
  missing completion times stay unclassified rather than inferred.
- Fig. 1 supports authorization-path separation. Fig. 2 supports the core anchor,
  branch, virtual-actuation and admission design. Fig. 3 supports deadline-specific
  delay collapse. Fig. 4 supports horizon sensitivity and the model comparison.
- Introductory/related-work paragraphs motivate missing outcomes and distinguish
  model inference from execution. Problem/architecture paragraphs define that
  boundary. Implementation/Methods paragraphs specify what a reader needs to
  judge the measurements. Discussion interprets the findings; Limitations ties
  each uncertainty to the conclusion it prevents. No results paragraph is kept
  solely to locate a file, describe an edit, or recount a development attempt.

### 3. Abstract, introduction and conclusion consistency

All three tell the same story: authority separation and complete evidence are
systems properties, while alternative quality requires model evaluation. The
abstract is 175 words. Its 864 configurations and six seeds appear in E3;
MAE 2.029/3.841 and agreement 0.778/0.222 appear in the simulator table; 47.18%
and 56/72 appear in RQ1. Delay collapse, the restricted-approach reversal, the
unexecuted continuous condition and inconclusive memory are in Results.
The conclusion adds no number and does not upgrade trust or operational scope.

### 4. Results first-sentence test

Reading only the opening sentences gives the following findings, rather than
an account of project operations:

- Complete evidence was frequent in short normal and bounded-pressure runs, but was not available for every requested comparison (Table [tab:runtime]).
- Assignment delay nearly eliminated complete evidence under the configured admission policy.
- Production continued through the tested optional-storage faults even when durable complete evidence disappeared.
- Replay confirmed computational agreement in the short runs.
- Memory preflight prevented the continuous condition from starting.
- Production cadence had nonuniform tails under pressure.
- Queue measurements reached the task bound without executor rejection.
- CPU quota enforcement was observed under bounded pressure (Table [tab:containment]).
- Memory verification was INCONCLUSIVE because pressure killed its observer.
- Execution modes agreed on the factual simulator trajectory throughout the cohort.
- The calibrated fluid predictor reduced alternative queue error relative to stationary persistence by 47.18% (Table [tab:sumo-results]).
- Every seed had a positive paired reduction (Table [tab:paired-seeds]).
- Action choice was imperfect despite lower average error.
- The mirror exposed same-action model error.
- The aggregate improvement was not uniform across operating conditions.
- Asynchronous dispatch did not reduce mean action-commit latency in the simulator workload (Table [tab:sumo-modes]).
- Queue-responsive control had a lower factual mean queue in the single-window comparison.

### 5. Stranger test

The reader can reconstruct the outline without repository knowledge: the signal
choice and authority boundary; the process workers, queue deadline and injected
sleep; the allowed/prohibited controls and resource criterion; the traffic
geometry, safe reference transitions, reduced predictor state and service update;
the development/evaluation split; and the seed-level metrics and intervals.
Locators, image/commit hashes and iteration identifiers are not needed to judge
those claims and stay in companion material. Exact executable reproduction and
public access still depend on the authors completing the availability statement.

### 6. Numeric check

The source/table/supplement comparisons above passed. No data or result figure
was regenerated, no experiment was rerun, and no experiment code changed.
All four figure files and bibliography bytes compare exactly with the pre-pass
copies. The 24 citation keys are the same. Historical probe data were not
rewritten or converted to successful enforcement observations.

### 7. Compilation, notation and references

The final artifact has 9 US-Letter IEEEtran conference pages including references.
All nine rendered pages were visually inspected; no substantive layout defects were found.
The PDF has 22 embedded fonts, no Type 3 fonts, no errors, no overfull/underfull boxes and no
undefined references or citations. Every main table and figure is cited;
Supplementary Table S1 is explicitly cited in E1. Captions and headers state
units, replication and interval type where applicable. All symbols are defined
at use: epoch/state/input/action/K and mirror discrepancy; predictor direction,
tick, queue, forecast, phase/age, service and indicator; horizon/reference queue,
selection, error and regret. Domain terms CSC/SUMO/TraCI/VAB/HMAC/ACL/TTL are
defined, as are OOM/PID/cgroup. Common CPU/HTTP/DNS/TCP/RSS notation follows the
requested audience convention. CSE(AIML) in the unchanged affiliation block is
for author confirmation. The alternative-error equation contains no K=2 clause;
the evaluated K=2 case is in the preceding text.

## NEEDS AUTHOR DECISION

- **Title:** unchanged. Decide whether cloud?edge accurately conveys design
  intent for single-host evidence; no field or multi-host deployment is implied.
- **AI-use disclosure:** unchanged. Authors must approve its scope, attribution,
  wording and compliance with the selected venue's generative-AI policy.
- **Availability:** fill `[repository or availability statement: authors to decide]`
  after deciding access and release permissions. No public URL or DOI is invented.
- **Final-protocol scope:** per-test observations span different bounded source/
  deployment configurations. They are not one integrated adversarial-workload
  evaluation of every current component. The manuscript says so in Methods and
  Limitations. Do not present the table as a complete hostile-containment gate.
- **Protocol timing:** E2 corrections followed the first run and preceded the
  corresponding measurements. The article deliberately avoids calling the
  whole E2 study pre-registered. Confirm this wording against the source records
  if a target venue requests a formal registration account. No unresolved timing
  fact is guessed; absolute timestamps stay out of the article.
- **Process-root scope:** the protected-file probe reads a container process-root
  path, not an independently observed host-root path. Its PASS denotes the
  observed permission denial. Authors should not describe it as a host-escape or
  host-root isolation validation.
- **Source/model boundaries:** directional aggregates are not a per-lane
  microscopic predictor. The capture contract fixes phase/age after warmup and
  stores lane limits that the fluid transition does not use. The article
  describes those restricted semantics, not arbitrary live-state reconstruction.
- **Memory/PID and missing data:** the memory observer did not survive to collect
  its required counters, PID pressure was not exercised, and some late receipts
  lack completion timestamps. These remain incomplete findings. A stronger claim
  requires new instrumentation/experiments, not a different table label.
- **Supplement choice:** the full counter matrix is Supplementary Table S1 in
  SUPPLEMENT.md, with all values unchanged and plain-word definitions. Decide the
  venue's preferred supplementary format and release it with the manuscript;
  it is not part of the nine-page article budget.
- **Additional evaluation:** stronger forecast-aware baselines, more independent
  seeds/networks, a finer delay sweep, sustained execution, binding PID/resource
  probes, authority recovery and multi-host/physical evaluation require separate
  protocols. Exposed evaluation seeds are not fresh confirmatory samples.
- **Related work:** choose and verify primary references for production shadow/
  dark-launch and canary deployment (operational comparison), deterministic
  record-and-replay (state/input reconstruction), simulation-in-the-loop traffic
  control (reference/action timing), and online what-if or digital-twin decision
  support (model fidelity and decision use). No reference was added here.
- **Authorship and submission:** confirm names, affiliations and contributions,
  including CSE(AIML). No target conference, acceptance, author approval or
  submission readiness is asserted.

## Evidence, source backup and remaining uncertainties

The pre-pass source, tables, figures and PDF are at
`results/manuscript-argument-rewrite-20261111T133720Z-205cc6af/original/`.
The final build is `build-final-article/`, the executable checks are
`verify_article.py`, and the numeric/PDF checks and renders share that root.
The experiment archives and source snapshots referenced by ARTIFACTS.md are
unchanged. This rewrite does not alter that historical artifact index.

No numerical inconsistency was silently corrected. Two source/presentation
issues were resolved without changing results: durable record delivery is
separate from complete branch comparisons, and LATE receipt labels are not
proof of post-deadline model completion. The protected-file probe is described as a container process-root read: its
`/proc/1/root/etc/shadow` target is not an independently observed host-root
access path. The row keeps the observed denial and PASS outcome for that
bounded permission check, without claiming host-root isolation.

The exact causes of every FAILED worker
completion and missing completion times remain unavailable in the inspected
records, so no causal allocation is reported. No other uncertain sentence is
kept as a new established finding. A single-host simulator comparison is not
physical counterfactual truth, resource non-interference or operational readiness;
learning and promotion stay blocked.


## Cross-domain scientific closure ? 2026-11-12

Status: feasible campaign complete; architectural verdict INCONCLUSIVE.

The argument now distinguishes shared local execution from a distinctive
architectural contribution. E4 reports 324 matched traffic/cloud queueing runs;
E5 reports a separate 10,000-epoch condition and bounded Docker quotas. These
are separate from E1's preflight-blocked identity and the earlier Kubernetes
observer failure. The new full-width Table VIII comes from immutable data.

Numeric additions: 9,720 production epochs; 18,821 comparative branch replays;
whole-set admission gains of 24.67/23.33 pp with descriptive seed intervals
24.0?26.0/22.0?24.0; 80.15% sustained completeness (7,614/9,500), 275 failures,
2,377 drops, 37,348 sustained replays, late RSS/Python slopes +218.30/+3.661
B/epoch, and 64-MiB/16-PID quota observations. Historical simulator and containment
table values are unchanged. Persistence's 0.222 agreement is explicitly its fixed
tie-break result, not action discrimination. The verified 75/s offered demand
versus at most 25/s service at 120 ms explains ordinary overload.

Post-hoc mirror correlations and context-preserving controls are exploratory.
There is no prospective trust or learning result. Seven primary-source references
were added; Itzal's expanded author preprint and CausalSim's author preprint are
identified separately from peer-reviewed metadata/primary implementation docs.
The final bibliography has 31 cited entries.

Analysis clarification: the frozen basic analysis already reports a zero lower
endpoint for cloud-normal whole-set gain. The detailed report's alternate seed
ordering produces a 1.85e-17 floating endpoint; its exact-count derivative restores
zero with the same draws. Preserve both reports and use the frozen basic analysis
for primary intervals. The partial-capacity intervals agree across these analyses.
No observations, thresholds or workload conditions were changed.

A post-collection worker-reservation correction is software-tested only (223
executions in the complete gate); no corrected-source performance result replaces
any measured failure. The generic archive cannot attribute every RuntimeError.

Final source: main.tex/references.bib and cross_domain_results.tex. Final build:
results/csc-paper-build-20261112-v2/ from repository root; pinned cached Tectonic
0.17.0. The 11-page PDF has embedded fonts, no Type 3 fonts, undefined citations/
references or overfull boxes. Substantive render inspection is recorded in
results/csc-paper-inspection-20261112-v2/. PDF SHA-256:
479dbf40e98a4dab8d1994f47a46b27487ee59ef4721684daf874e38d1be7094.
Build v1 is retained; v2 clarifies cloud utility/units and acronym definitions,
without changing measured values. AI disclosure/named authors remain unchanged;
no new Humanize workflow was used. No venue was selected and nothing submitted.

NEEDS AUTHOR DECISION: availability statement, named-author approval, target venue,
anonymization/page/category and AI-policy compliance. Publication competitiveness
and CSC-specific novelty are not established by successful compilation.
