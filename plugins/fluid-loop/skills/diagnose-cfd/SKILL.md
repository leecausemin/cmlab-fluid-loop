---
name: diagnose-cfd
description: Diagnose a failed, stalled, diverged or suspicious CAD/CFD run. Use when a design fails, does not converge or gives implausible results.
---

# Diagnose a CFD run

**Read first:** [common rules](../../references/common-rules.md).

Diagnose first. Do not change the design or the baseline while investigating.

1. Call `get_status`, then read `status.json` and `worker.log` in the run folder. Read solver logs if there are any.
2. Find the first error, not the last one.
3. Check causes in this order:
   1. **Environment:** installation, license, disk space, stopped process
   2. **Inputs:** configuration, units, missing template
   3. **Geometry:** invalid solid, wrong scale, missing named faces
   4. **Mesh:** failed meshing, poor cells, missing boundary layers
   5. **Setup:** boundary conditions, material, reference values
   6. **Numerics:** time step, relaxation, initialization
   7. **Physics:** flow that is really unsteady, or a model that does not apply
4. Compare it with the closest successful run to see what differs.
5. Report the evidence, the most likely cause, your confidence and the smallest useful test.

## Correcting a real case that diverged or stalled

1. Agent 3 only reports the problem. Give the correction to a `cfd_setup` agent (Agent 2), started without the conversation history, with [cfd-setup-prompt.md](../prepare-cfd/cfd-setup-prompt.md). Use [cfd-owner-recovery.md](references/cfd-owner-recovery.md) as the CFD owner's advice, and name the run folder and its logs.
2. It may try up to 3 corrections, within the number of runs the user approved. It works on a copy in `convergence/` and never edits `runs/`.
3. Compare the corrected case with the setup used for the other designs. If the mesh strategy, model or solver settings differ, tell the user which designs must be run again before they can be compared.
4. If it still fails, record the design as failed or not converged. Never score it.

The fluid-loop tools cannot run corrections yet. Without a connected Fluent tool, Agent 2 stops after listing the causes and the proposed corrections.

If the baseline case itself converges poorly, suggest the improve-convergence skill.

Fixes to the environment can be followed by a new submission. The CFD owner's advice already allows needed corrections to the mesh and numerical settings of the failed case. Changes to the physics or the shared baseline need approval from the CFD owner, because they affect the comparison between designs.
