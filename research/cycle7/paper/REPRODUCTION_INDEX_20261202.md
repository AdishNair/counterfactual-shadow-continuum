# Final empirical paper reproduction index

Status: compiled research draft; no submission or formal safety claim.

## Primary scientific evidence

- Frozen independent analysis:
  `results/csc-regime-residual-analysis-20261118-v2/report.json`
- Raw frozen evaluation:
  `results/csc-regime-residual-evaluation-20261118-v1/`
- Regime-balanced freeze:
  `results/csc-regime-residual-freeze-20261118-v1/`
- Episode-harm development analysis:
  `results/csc-episode-harm-20261118-v2/report.json`

Primary result: mean paired top-action-regret reduction 0.549 vehicles/window,
episode-stratified bootstrap 95% interval [0.264, 0.853], over 24 independent
episodes and 72 decision windows. Fixed-target advice: 18/72, one harmful.

## External implementation evidence

- Frozen run specification:
  `research/operational/faculty-demo-run-spec-20261202-v1.json`
- Recorded normal run:
  `results/csc-faculty-cloud-normal-d163bff43b/`
- Recorded fault run:
  `results/csc-faculty-cloud-fault-15bde1363f/`
- Preserved diagnostic rehearsal:
  `results/csc-faculty-cloud-rehearsal-dfbad6767d/`
- Direct in-cluster ranking follow-up:
  `results/csc-cloud-replica-ranking-1af311d5f7/`
- Frozen direct-ranking protocol:
  `research/operational/cloud-replica-ranking-protocol-20261202-v1.json`
- Operator card:
  `research/operational/FACULTY_DEMO_RUN_CARD_20261202.md`

The normal run records 30/30 successful measured requests at each configured
reference replica count. Because service port-forward selected one backend pod,
it is external execution evidence, not replica-scaling evidence. The fault run
records comparison refusal and preserved 2/2 authoritative service continuity.
The direct ranking follow-up reached the expected number of backends but found
the current queue model selected three replicas while its declared measured
cost-aware objective selected one; it is one negative bounded observation, not
a calibrated cloud recommendation.

## Software verification

```powershell
python -m unittest tests.test_faculty_demo tests.test_cloud_pilot
```

Observed final gate: 28 tests passed. The tests do not replace deployment evidence.

## Paper build

Canonical source: `research/cycle7/paper/main.tex`.

```powershell
python research/cycle7/paper/build.py `
  --engine C:/Users/Adish/AppData/Local/csc-tex-tools/tectonic-0.17.0/tectonic.exe `
  --output results/NEW-UNIQUE-PAPER-BUILD
```

Accepted build: `results/csc-paper-final-build-20261202-v4/`. Its `build.json`
pins all inputs and compiler hash. The eight-page PDF is `out/main.pdf`, SHA-256
`aec5efb6044ab499244a59139f4ff18be2b4ed56c82ea2931e658b949f51aab6`.
