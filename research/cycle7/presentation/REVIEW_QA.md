# Review Q&A

1. **What problem does CSC solve?**  It creates structured, non-actuating model
   evidence for actions a live decision system did not choose, while preserving
   one authoritative production path.

2. **Why not just use a digital twin?**  A twin supplies a model, but does not by
   itself define branch identity, a same-action calibration control, evidence
   completeness, actuation authority, or fail-closed trust criteria. CSC adds
   those execution and evidence boundaries; its current model is not claimed to
   be a validated physical twin.

3. **Why is a mirror necessary?**  It repeats the chosen action in shadow so its
   utility can be compared with the production outcome over the same window.
   That exposes model disagreement instead of assuming fidelity.

4. **Why does K exclude the mirror?**  `K` measures distinct untaken actions.
   The mirror is a calibration control, not an alternative.

5. **How is CSC different from reinforcement learning?**  CSC collects and gates
   counterfactual evidence. It does not optimize or deploy a learned policy.

6. **Why is learning disabled?**  Counterfactual validity did not meet the
   project's trust criteria; delay and long-run evidence also remain unresolved.

7. **Why are shadow outcomes not used to train a policy?**  Their physical and
   causal validity is not established. The system therefore keeps learning
   disabled while still allowing bounded non-actuating evaluation.

8. **What is mirror epsilon?**  $\epsilon_t=|U_t^{prod}-U_t^{mirror}|$, the
   same-window production/mirror utility gap. It is known post-window.

9. **What is discounted regret?**  The prototype discounts a shadow-estimated
   improvement by mirror error: $\max(0,\Delta-\epsilon)$. It remains a
   model-based retrospective quantity.

10. **How do shadows avoid actuating production?**  They receive no production
    signing material and their normal actuation API terminates at the VAB. Gate B
    A1 observed `VIRTUAL_ONLY` and unchanged authoritative state.

11. **What did Gate A establish?**  Source-bound short-run yield, replay
    integrity, cadence distributions, delay sensitivity, executor accounting,
    and optional-store fault behavior for the tested local prototype.

12. **What failed under delay?**  Complete requested-set evidence: 0.22% at
    120 ms and 0% at 400 ms for warm K=2.

13. **Why did evidence collapse?**  Shadow work missed bounded completion/admission
    windows faster than it could return complete mirror-plus-alternative sets.
    The study establishes the observation, not a universal causal model.

14. **Why was the 10k run not performed?**  Its frozen safety preflight observed
    1.81 GiB available, below the required 2 GiB. It executed zero epochs and the
    protocol prohibited replacing the identity.

15. **What did Gate B establish?**  VAB plus selected network, token, filesystem,
    host-mount, and capability controls under a local Kubernetes deployment.

16. **Why is A6 not simply a security failure?**  Experiment-identity validation
    rejected both requests before the single-actuation interlock. The interlock
    was not exercised, so its deployment enforcement remains unestablished.

17. **Why is A12 inconclusive?**  The bounded probe timed out without returning
    separate DNS-resolution and external-contact observations; the intended
    mechanism could not be isolated.

18. **Why is A13 not tested?**  A 64 MiB allocation stayed below the 512 MiB
    limit, and the observed PID cap was never driven to enforcement.

19. **Why did A14 fail?**  Production remained responsive for 299 samples and a
    one-CPU limit was visible, but the cgroup recorded zero throttling events.
    The required enforcement evidence was absent.

20. **Did production mutate unexpectedly?**  No. Final Gate A found zero
    unauthorized mutations; Gate B authoritative audit count was zero before
    and after.

21. **Are the three Kubernetes nodes physically separate?**  No. They are three
    local/emulated nodes on one Windows/WSL2 physical host.

22. **Why Docker Desktop/local Kubernetes?**  It supplied a reproducible bounded
    deployment environment available for the project. It is not evidence of
    cloud scale or physical-machine isolation.

23. **What is genuinely novel?**  The contribution is the evaluated combination
    of same-state authoritative production, a calibration mirror, distinct
    non-actuating alternatives, explicit evidence completeness, containment,
    and fail-closed trust gating. No “first ever” claim is made.

24. **Largest limitations?**  One authored domain, three-run short cells, one
    physical host, no continuous study, post-window calibration, incomplete
    Gate B, and no learner evaluation.

25. **What is the next experiment?**  A separately authorized study would need
    external calibration, safely provisioned long-run execution, a second domain,
    controlled multi-host deployment, and valid tests for unresolved Gate B rows.

26. **Could CSC work outside traffic control?**  The abstraction could, if a
    domain supplies canonical state, actions, synchronized exogenous inputs,
    isolated transitions, utility, and independent validation. That transfer is
    proposed, not demonstrated.

27. **How would this scale?**  Through bounded admission, warm workers, expiry,
    and distributed placement. Current evidence covers K up to two and does not
    establish large-scale behavior.

28. **What if evidence arrives too late?**  It expires or is omitted from the
    complete requested set. Late evidence must not influence the already-issued
    production action.

29. **How do you know mirror fidelity is acceptable?**  We do not yet know it is
    acceptable for policy use. Epsilon measures same-window disagreement, but
    prospective counterfactual validity remains unestablished.

30. **What must happen before learning is enabled?**  Independent prospective
    validity and calibration evidence, useful timely completeness, long-run
    systems evidence, and adequate containment must pass a preregistered trust
    gate. Then a separate learning experiment would still be required.
