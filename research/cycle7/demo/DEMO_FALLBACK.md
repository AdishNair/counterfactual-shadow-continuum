# Demo fallback

Use this path if the hosted CSC Traffic Lab cannot be reached. Do not troubleshoot
the network in front of the audience.

## Local fallback

From `csc-demo/`, use the already-installed local project:

```powershell
npm run build
npm run start
```

Open the printed local URL and follow `DEMO_SCRIPT.md`. The browser model does not
need Kubernetes, Docker Desktop, or the Gate B registry path.

## Static fallback

If a browser runtime is unavailable:

1. Show `presentation/figures/fig1_architecture.png` and identify production,
   mirror, shadows, and the VAB.
2. Use one traffic state example: NS queue 14, EW queue 3, and a six-tick window.
3. Explain that production commits one of `NS_GREEN`, `EW_GREEN`, or `BALANCED`.
4. Trace the same captured state and event window into the same-action mirror and
   two alternative shadows.
5. Explain that comparisons return as model evidence and cannot actuate production.

## Spoken fallback

“The interactive visual is unavailable, so I will trace the exact same CSC flow
on the architecture diagram: one authoritative junction, one same-action mirror,
and two non-actuating alternatives from a shared captured state.”
