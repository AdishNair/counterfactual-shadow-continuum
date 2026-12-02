# Live demo script

**Duration:** 4--6 minutes. **Status:** interactive explanation; not research evidence.

## Opening (20 seconds)

“This intersection is the authoritative production world. I control its signal.
CSC captures the same queue state and future arrivals, then runs a same-action
mirror and two alternative plans without letting any shadow touch production.”

## Run

Open the published **CSC Traffic Lab** and keep it full-screen.

1. **Load Rush Hour:** show the production junction, live arrivals, and the
   north--south/east--west queue counters.
2. **Start production:** choose `NS_GREEN` and start the 60-epoch challenge.
   Explain that only the center junction is authoritative.
3. **Show the anchor:** identify the epoch-specific J1 anchor in the CSC Shadow
   Edge panel. The mirror and two alternatives use that same captured state and
   six-tick arrival window.
4. **Compare branches:** point out the mirror's same action and the two different
   shadow signal plans. Use final queue, throughput, and negative mean-queue
   utility to explain the comparison.
5. **Accept a recommendation:** click **Choose next** on the best forecast. Make
   clear that the operator changes production; the shadow does not actuate.
6. **Demonstrate edge delay:** move the delay control toward 400 ms. Production
   continues while the shadow panel visibly enters `PENDING`.
7. **Trigger the incident:** switch to Lane Incident and show the EW blockage.
   Let the alternative forecasts respond to the same external input window.
8. **Close at the VAB:** highlight `Shadow mutation blocked: 0`. The only path to
   production remains the operator-selected signal plan.

## Close (20 seconds)

“CSC lets us ask what would have happened under other actions while preserving
one authoritative world. This live model explains that mechanism; the archived
campaign remains the source of the reported research measurements.”
