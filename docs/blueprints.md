# Blueprints

A blueprint describes the material required for one repeatable run and the output it produces.

1. Create a **Blueprint** in a workshop. Enter its output name, quantity and unit.
2. Add material requirements in the inline form. Enter each quantity for one run in the
   material's stock unit.
3. Save and check available runs, output and cost in the blueprint list or dashboard.

Available runs are the smallest whole number of runs supported by any requirement's posted stock
balance, with a minimum of zero. Available output is runs × output quantity. With no
requirements, capacity is unknown. Capacity uses on-hand stock, not stock after reservations,
and does not reserve material.

## Estimate material cost

Link a nonpositive [currency transaction](records.md) to each purchased lot. The entire
transaction amount is the cost of that lot. The estimate uses remaining posted quantities from
priced lots, oldest receipt first; undated lots follow dated lots. Costs remain separate by
currency.

The estimate is unavailable if output quantity is zero, a requirement cannot be filled from
priced lots, or a material has a nonzero net balance of posted movements without a lot. To
attribute an unallocated balance, post a reversing unallocated movement and a corresponding
movement against the appropriate lot. The original movements remain in the audit trail.

The last-made date comes from the most recent posted **Produced** inventory transaction linked
to a project using the blueprint.
