# E1 — The Last Line of Defense Was Miswired — Narration Draft

Status: draft for text-lock review, 2026-12-23. Every factual claim below
is sourced to CSB Macondo Investigation Report Volume 2 (2014); section
tags are production notes, not spoken text.

## Hook
The blowout preventer had two backup brains: one was miswired, and the
other had a dead battery. [Approved hook]

That is the short version. The full version is worse — because both
backup brains were miswired, both had failing batteries, and the only
reason the last line of defense fired at all is that two separate
failures cancelled each other out. [CSB exec. summary; §3.2]

## 1. The last barrier
On April 20, 2010, at the Macondo well in the Gulf of Mexico, the
Deepwater Horizon crew was temporarily abandoning a well they planned to
return to. When control of the well was lost, one machine stood between
the reservoir and the sea: the blowout preventer, sitting on the seabed,
built to cut the drillpipe and seal the well shut. [CSB Vol. 2 intro; §2]

Its final move was the blind shear ram — two cutting blades driven
together by hydraulic pressure. If everything on the rig failed, an
emergency system called the AMF, or deadman, was supposed to fire that
ram on its own. [§2.3.2–§2.3.3]

## 2. Two brains, by design
The deadman did not trust a single controller. It had two redundant
subsea control pods, painted blue and yellow, and inside each pod, two
computers. Either pod could order the shear ram closed. That redundancy
was the point: one failure should never be enough. [§2.3.1]

The order travelled through solenoid valves — small electric valves that
open a path for hydraulic fluid. The critical valve for the high-pressure
shear close was called Y103. Inside it, two coils were designed to pull
together, in parallel, so either computer could open the valve alone, or
both could open it together. [§2.3.1.1; §3.2.1.2]

Remember that design. It is exactly where the wiring went wrong.

## 3. Blue pod: the battery that drained itself
When investigators traced the blue pod's wiring against the manufacturer's
drawings, they found wires missing, broken, disconnected, or miswired.
[§3.2.1.1]

The Chemical Safety Board believes that once the deadman system was armed,
that deficient wiring made the blue pod think the rig above it had already
gone dark — one of the three conditions that starts the emergency
sequence. So the pod sat on the seabed, awake, watching for the final
signal, spending its critical 27-volt battery. By April 20, that battery
was drained. The blue pod could not power its valves at all. [§3.2.1.1]

One backup brain was already dead. Nobody on the rig could see it,
because the deadman system had essentially no diagnostics: no way to ask
each redundant subsystem, "are you still alive?" [§5.3.2]

## 4. Yellow pod: two coils fighting each other
The yellow pod looked like the survivor. It was not clean either.

Its Y103 solenoid was wired wrong. Pins that should have carried the
white wires and the black wires were crossed, so when both coils were
energized together — exactly what the deadman sequence does — their
magnetic fields opposed each other and cancelled out. The valve stayed
closed. Energize one coil alone, and it opened perfectly. Energize both,
the way the emergency system was designed to, and nothing moved.
[§3.2.1.2]

A second solenoid in the same pod was miswired the same way. [§3.2.1.2]

So how did the shear ram move at all that night? Because of the second
failure. One of the yellow pod's 9-volt computer batteries was drained —
likely unable to work in water near 2 degrees Celsius. That dead battery
silenced one coil. The other coil finally pulled unopposed, the valve
opened, and the blind shear ram fired. [§3.2.1.3; §3.2.2]

In later testing, the same pattern repeated: the sequence succeeded three
times, the first time only after that battery died during the test. The
Board rebuilt the miswiring in an exemplar valve and reproduced it. A
miswired valve plus a dying battery equals a working emergency system —
by accident. [§3.2.1.3–§3.2.1.4]

## 5. Why no test caught it
This is the part viewers rightly ask about: how does wiring this critical
get deployed untested?

First, the test that would have caught it existed. Both the manufacturer
and the rig operator had rebuild procedures that said: energize each coil
alone, then energize both coils together. A miswired valve passes the
first test and fails the second — it stays closed. But investigators
could find no documentation that the miswired valves were ever tested.
Internal emails suggest Y103 was likely rebuilt on the rig itself, taken
from rebuilt inventory, with no assurance record to confirm it. [§5.3.1]

Second, the rules never forced the right test in service. Regulations did
not require testing the high-pressure shear-close function — the exact
function the deadman uses — before or while the blowout preventer was
deployed. Weekly function tests could use the low-pressure close and
still comply. [§5.3.1]

Third, even a full deadman test could hide the damage. The sequence only
needs one pod to succeed. Test the whole system, watch the ram close, and
you learn nothing about the pod that silently could not. The
manufacturer's factory acceptance test was stricter: it tested each
computer in each pod separately. The Board's conclusion is blunt — the
blue pod's wiring and the yellow pod's miswired valve could not have
passed that factory test. [§5.3.2]

Redundancy, tested only as a whole, is not redundancy verified. It is
redundancy assumed.

## 6. Fired — and still not sealed
Even then, the story does not end with a heroic save. The shear ram
likely did fire on April 20. But pressure inside the drillpipe had
buckled the pipe off-center inside the blowout preventer. The blades
closed on pipe that was no longer where the machine expected it, partially
closed, punctured it, and the well kept flowing. [§3.2.2–§3.2.3]

Eleven men died. The well flowed into the Gulf for months. And the last
line of defense had been compromised long before that night — not by the
explosion, but by crossed wires, drained batteries, and tests that never
asked each backup to prove itself alone. [CSB Vol. 2 findings]

## Close
The fix the investigators point to is almost embarrassingly physical:
color-code the plugs so they cannot be crossed, or design the connector
so wrong assembly is impossible — and then test every redundant path
independently, because a backup you have never tested alone is not a
backup. It is a hope with a battery. [§5.3.3; §5.3.2]

Next time on Blueprint Error: Challenger, and the meeting where engineers
were told to take off their engineering hats.
