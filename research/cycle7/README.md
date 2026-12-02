# Cycle 7 research package

**Status:** Existing IEEE manuscript extended with completed O4 and frozen O5 SUMO evaluation (2026-11-11). The original packaging/Gate A/B artifacts retain their historical scope.

The original Cycle 7 packaging turns the closed CSC Cycle 6 evidence into a paper draft, presentation,
review aid, and deterministic illustrative demo. The package preserves negative
and missing results; policy learning remains disabled because counterfactual
validity is not established.

## Evidence boundary

- Gate A source base: `b3d2a390590069d2528f1ad8329582c094c98bb4`
- Gate A identity: `0f54874839f58ed2ecdea80ce94a9f585c61ff5bbeebd53787e5f77dac89bb82`
- Gate B identity: `5c4e9bd2d853d189f5450f5e539bd0cb613fae6c842f543899e4a7d52fcb82b0`
- Frozen Gate B image: `sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1`

The two earlier Gate B identities remain aborted-attempt provenance. The final
Gate B evidence, not those attempts, controls all Cycle 7 statements.

## Artifacts

- [FINAL_RESULTS.md](FINAL_RESULTS.md): compact Gate A/B and architecture tables.
- [CLAIMS_AND_LIMITATIONS.md](CLAIMS_AND_LIMITATIONS.md): allowed and disallowed claims.
- [REVIEW_CHEATSHEET.md](REVIEW_CHEATSHEET.md): one-page oral-review aid.
- `paper/`: IEEEtran paper, verified bibliography, figures, and Overleaf guide.
- `presentation/`: 14-slide deck specification, notes, Q&A, and figures.
- `demo/`: bounded 4--6 minute illustrative demo, checklist, and fallback.

## Use

Upload `paper/main.tex`, `paper/references.bib`, and `paper/figures/` to the
official IEEE Conference Template project in Overleaf. Present
`presentation/SLIDE_DECK.md` with `SPEAKER_NOTES.md`. Run the demo only after
completing `demo/DEMO_CHECKLIST.md`; it is illustrative and creates no research
evidence. Claims and caveats are governed by `CLAIMS_AND_LIMITATIONS.md`.

Figures are regenerated with:

```powershell
python research/cycle7/generate_figures.py
```

The source values are in `figure_data.json`; sparse delay observations are not
interpolated.
