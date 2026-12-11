# Semiconductor fab primer

A fab turns blank silicon wafers into chips through hundreds of process steps. The hierarchy is simple and strict: a **lot** is a batch of wafers that travel together, a **wafer** is one disk, and a **die** is one chip site on that wafer.

## Yield and excursions

Yield is the share of dies that pass electrical test. A **yield excursion** is a sudden drop below the expected baseline. Engineers then ask which process context the failing lots share: step, tool, chamber, recipe, or time window.

## Why pattern shape matters

Defect maps are spatial. The shape is a clue, not a diagnosis:

- **Edge-ring** patterns often point at etch or CMP uniformity near the wafer edge.
- **Center** and **donut** patterns often point at deposition or spin processes that vary with radius.
- **Scratch** patterns often point at handling, robots, or a contact path.
- **Random** particles often point at contamination rather than a single tool signature.

Chamber matching matters because two chambers on the same tool can drift apart. A lot that visited chamber B of ETCH-07 is not interchangeable with a lot that visited chamber A of the same tool. Genealogy, the record of which lot touched which chamber at which step, is what makes commonality analysis possible.

## What WaferTrace does with this

Shift notes are extracted into lot, wafer, step, tool, chamber, defect type, and action. Wafer maps become grids. Genealogy becomes a graph and a tree. Commonality then ranks the tool-chamber pairs that are over-represented among failing lots.
