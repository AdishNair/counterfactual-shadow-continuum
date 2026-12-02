# CSC review cheatsheet

**Problem:** real decision systems observe the chosen action's outcome, not the
outcomes of untaken alternatives.

**CSC:** one authoritative production branch + one same-action calibration
mirror + `K` distinct, non-actuating alternative branches. The mirror is not in
`K`.

**Core contribution:** source-bound counterfactual evaluation with authoritative
actuation separated from model-based shadow execution, plus explicit evidence
and trust gates.

**Best Gate A numbers:** normal/CPU/memory/storage warm K=2 completeness =
**96.22 / 95.78 / 96.00 / 93.11%**. **65,207** replayed branches, **0**
mismatches, **0** unauthorized mutations. Executor high-water: 12 tasks and
43,268 request bytes; zero rejections. Worst interval: 61.757 ms.

**Critical negative result:** delay collapsed completeness: **120 ms -> 0.22%**;
**400 ms -> 0%**. The 10,000-epoch condition was preflight-blocked before any
epoch, so long-run completeness and memory plateau remain untested.

**Gate B:** **8 PASS / 2 FAIL / 1 INCONCLUSIVE / 1 NOT TESTED / 2 N/A**;
**0 authoritative mutations**. A6 did not reach the interlock; A12 did not
separate DNS/contact evidence; A13 did not exercise its limits; A14 observed no
CPU throttling. Three Kubernetes nodes shared one physical host.

**Final:** Counterfactual validity is not established; policy learning remains disabled.

**One-sentence conclusion:** CSC demonstrates a viable bounded shadow-execution
mechanism and several containment controls, but current evidence is insufficient
to justify policy learning or production-readiness claims.

**Provenance:** Gate A
`0f54874839f58ed2ecdea80ce94a9f585c61ff5bbeebd53787e5f77dac89bb82`;
Gate B `5c4e9bd2d853d189f5450f5e539bd0cb613fae6c842f543899e4a7d52fcb82b0`;
image `sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1`.
