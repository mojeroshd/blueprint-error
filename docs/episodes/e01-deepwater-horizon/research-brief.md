# E1 — Deepwater Horizon (BOP Miswiring) — Research Brief

Status: research started 2026-12-23. Branch: `episode/e01-deepwater-horizon`.
Approved title: **The Last Line of Defense Was Miswired**
Approved thumbnail text: **MISWIRED**
Approved hook: "The blowout preventer had two backup brains: one was miswired, and the other had a dead battery."

## Viewer gap to answer
How did miswiring happen inside such a critical safety system, why did
pre-deployment testing fail to catch it, and how did both backup control
pods fail in sequence?

## Primary source
U.S. Chemical Safety Board, *Investigation Report Volume 2: Explosion and
Fire at the Macondo Well* (Report No. 2010-10-I-OS, June 5, 2014),
official PDF: https://www.csb.gov/assets/1/6/20140605_Macondo_Vol2_(0605v1).pdf?15265
Public-domain federal investigation report; diagrams and cleared archival
photos to be selected and visually inspected before shotlisting.

## Verified mechanism (CSB Vol. 2)
- The AMF/deadman emergency system used two redundant subsea control pods,
  blue and yellow, each with two SEM computers, to initiate closure of the
  blind shear ram (BSR). Redundancy was meant to raise reliability; on the
  day, only one pod was functioning (Executive summary; §3.2).
- **Blue pod:** several SEM wires were missing, broken, disconnected, or
  miswired. CSB believes the deficient wiring erroneously signalled loss of
  rig power/communications once the AMF/deadman was armed, so the pod began
  monitoring for hydraulic-pressure loss and drained its critical 27-volt
  battery before April 20, 2010. It could not power the solenoid valves
  during the incident (§3.2.1.1).
- **Yellow pod:** the high-pressure shear-close solenoid Y103 was miswired
  (pins 1/4 on white, 2/3 on black; correct is 1/3 white, 2/4 black). Its
  redundant coils were designed to work in parallel; miswiring made them
  oppose each other, so with both coils energized the valve stayed closed.
  A second yellow-pod solenoid, 3A, was miswired the same way (§3.2.1.2).
- **The cancellation:** a drained 9-volt SEM B battery in the yellow pod
  likely left one Y103 coil inoperable at subsea temperature (~2 °C), so
  the other coil could act unopposed and initiate BSR closure. Phase I
  AMF/deadman tests succeeded three times, the first with delay until the
  SEM B battery died; CSB exemplar testing reproduced the effect
  (§3.2.1.3–§3.2.1.4, §3.2.2).
- **Why the well still was not sealed:** effective compression buckled the
  drillpipe off-center inside the BOP; the BSR partially closed and
  punctured the pipe instead of shearing and sealing it (§3.2.3).
- **Why testing missed it:**
  1. No assurance documentation shows the miswired solenoids were ever
     tested. Cameron and Transocean rebuild procedures both required
     energizing each coil individually **and both coils simultaneously**;
     the miswired valves open on one coil and stay closed on both, so
     following the procedure would have caught it. Internal emails suggest
     Y103 was likely rebuilt on the rig, with no confirmation record (§5.3.1).
  2. US rules did not require testing the high-pressure BSR close function
     before or during service; weekly tests could use the low-pressure
     function and still comply (§5.3.1).
  3. Deadman diagnostics were essentially nonexistent — open-loop, with no
     way to verify availability of each redundant subsystem (§5.3.2).
  4. Integrated AMF/deadman tests only need **either** pod to work, so a
     pass hides a dead pod/SEM. Cameron factory acceptance testing tested
     SEM A and SEM B of each pod separately; the blue-pod wiring defects
     and Y103 miswiring could not have passed it (§5.3.2).
  5. Human-factors fix CSB points to: color-coded plugs/receptacles, or a
     wiring design that makes incorrect assembly impossible (§5.3.3).

## Accuracy note on the approved hook
The hook is a simplification. In full: **both** pods had wiring defects
**and** battery failures; the blue pod was disabled, while in the yellow
pod the two failures fortuitously cancelled and likely fired the BSR,
which then could not seal around buckled pipe. Narration must state this
plainly right after the hook so the film never teaches the simplified
version as the mechanism.

## Visual plan (60/40, no filler)
- Archival/document (inspect every image before shotlisting): CSB BOP stack
  diagram, control-pod/SEM diagram, Y103 pin photograph vs correct schematic
  (CSB Fig. 3-1), Fig. 3-2 pod-failure diagram, rig/BOP archival photos with
  verified licence and credit on shot.
- Animated diagrams: two-pod redundancy map; blue-pod false-alarm battery
  drain timeline; Y103 opposing-coils animation (both coils = closed,
  one coil = open); test-gap comparison (integrated pass vs per-SEM FAT);
  buckled off-center pipe inside the BSR.
- Every on-screen number carries its unit (27 V, 9 V, ~2 °C, dates).

## Open items
- Push of main identity/palette/catalogue updates and creation of the
  remote episode branch are blocked until `mojeroshd/blueprint-error` is
  selected in the Muse GitHub App installation (connector returned 403).
- YouTube Studio / Google Flow sign-in is waiting on the owner in the live
  browser; research and text work continue without it.
- The supplied YouTube API key file was tested once against the YouTube
  Data API and returned API_KEY_INVALID; a valid key or Studio channel-ID
  read-back is needed before upload tooling is bound to @BlueprintError.
  No key values are stored in this repository.
