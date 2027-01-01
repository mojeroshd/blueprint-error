# E10 systemic defects for Hark (not patched in episode, owner max-r2 rule)

Logged 2027-01-01 from Pass 1 (540p) frame verification. These are
toolchain/template class, not fixable in the cut:

1. HeroObject cross_section renders a plain hollow box beam splitting
   at mid-span (00:50, ~05:10, ~08:18), not the diagonal-11 /
   vertical-12 node shear failure. Episode cannot redraw the template.
2. AreaCompare scales by square area on a baseline, so bar heights
   are not linear in value (killed/injured, steel 4.8 vs 13, fee
   110k vs 61k read compressed). Template geometry, not episode data.
3. QuoteCard props.source_excerpt rendered but undeclared in spec
   parity (16 advisory divergences, E10_086/099/105/151 class).
4. counter_film_check 900s TIMEOUT on join (prior E10 runs) and
   540p H.264 level 32 != spec 40 gate on draft renders.
5. Diagram node reveal binding: causal chain order that differs from
   spoken word order cannot be authored (node content binds to its
   own spoken onset; last-node 1.2s settled hold) — clamping chain
   had to be dropped to a typed card in the cut.
