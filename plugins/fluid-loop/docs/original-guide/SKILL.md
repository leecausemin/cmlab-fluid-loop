---
name: shape-optimization
description: Use for shape optimization studies that generate, compare, or refine CAD candidates against user-defined requirements. Includes AutoCAD and Inventor design work, Ansys Fluent handoffs, simulation review, experimental feedback, and resuming a study. Skip unrelated drafting, file conversion, and standalone solver tasks.
---

# Shape optimization with simulation and experimental feedback

The user defines the objective, fixed requirements, and decision rules. Codex derives free variables, generates geometry, evaluates evidence, and plans the next generation. Use Korean for questions, updates, and reports unless requested otherwise. Preserve identifiers, tool names, and units.

## Start at the requested stage

| Task | Instructions |
|---|---|
| Explore a concept | Use the supplied motivation and constraints. For a name alone, ask what the design should achieve and which features must stay unchanged. Do not offer preset objectives. |
| Generate or revise candidates | Follow [AutoCAD and Inventor](references/cad.md). For CAD-only work, finish with the requested geometry and checks. |
| Prepare or review CFD | Follow [Fluent handoff and verification](references/fluent.md). Stop before submission for a handoff. Review supplied results without launching new jobs. |
| Save, submit, cancel a solver job, attach evidence, or resume | Use [Study records and recovery](references/study-records.md) for all field definitions, allowed values, and recovery rules. Reconcile pending work before resuming. |
| Run a full study | Iterate within the authorized scope and budget. Read each reference when its stage begins. |

For chat-only work, keep state in the conversation. Before saving deliverables, use the user's designated output location or ask if none is known.

## Team tools and project boundaries

Use AutoCAD or Inventor for CAD and Ansys Fluent for CFD. Request Ansys Mechanical only for a structural or thermal check that the user requests or a stated requirement needs. Use connected team skills and MCP tools within their available capabilities. If a step is unavailable, prepare the handoff and continue independent work. Do not substitute a different solver.

Use the current study's materials and this project's own workflow. Preserve originals. Do not search for or import another project's code, settings, or fitted values. The checks below apply at the point where a mistake would affect the work. Routine inspection needs no setup review.

- **Before editing or exporting CAD**, verify the active document, revision, units, and destination. Avoid modifying the source or exporting a different candidate from an open session.
- **Before meshing or solving**, check settings that could carry over from another case, especially geometry scale, zone assignments, material properties, boundary conditions, reference quantities, and output paths. Repeat affected checks when the model, session, or protocol changes.
- **Before attaching results**, match the case key or trial identity and conditions version. Leave mismatched evidence unassigned.

Use approved study values for the current operation without changing application-wide defaults. If a consequential mismatch cannot be resolved, pause only that operation and state what is missing.

## 1. Establish the study

Read the request, supplied files, and matching study record first. Ask together only for missing or conflicting details that block the next step. Accept a name or idea, 2D precursor CAD, 3D CAD, a scan, or a combination. Separate the source of inspiration, the comparison baseline, and the features that must stay fixed.

Record the motivation when known. Ask about it only if the answer changes the design. Distinguish measured geometry from reconstructed regions and assumptions. Obtain scale before creating dimensioned CAD. If comparison needs a baseline and none is supplied, identify a reproducible candidate as a provisional reference.

Keep project-specific criteria in the study record. Separate objectives, mandatory requirements, and information-only outputs. Establish the method, units, conditions, and direction of improvement or acceptance rule as needed. Propose metrics or selection methods only when asked. Never invent targets, weights, thresholds, or tie-breakers. If a decision depends on an unresolved rule, ask the user before ranking.

## 2. Generate, compare, and refine candidates

1. **Define the design space.** Map each fixed requirement to a check. Derive independent variables from the remaining features. Record their meaning, units, choices or bounds, dependencies, and rationale. Keep exploratory bounds distinct from fixed constraints.
2. **Size the batch.** Estimate per-candidate cost across required operating points. Account for used and committed resources and reserve capacity for retries and verification. Choose a batch that fits the authorized limits and update estimates from actual costs.
3. **Explore.** Spread feasible samples across ranges and shape families. Record the sampling method and any random seed. Detect duplicate geometries before submission and identify intentional repeats. Link construction steps, parameters, and files to each revision.
4. **Evaluate.** Verify the requested geometry and run only authorized analyses. Apply the [record definitions](references/study-records.md#field-definitions) separately to solver execution, numerical quality, and design compliance. Compare matched conditions and document units, uncertainty, sources, and unresolved checks. Exclude confirmed violations. Never score missing or failed calculations as design performance.
5. **Adapt.** Compare designs differing in one independent variable when possible. Check whether changes exceed numerical uncertainty. Balance local refinement with unexplored regions. Record **observation → hypothesis → geometry change → evidence needed** and apply it to the next generation.
6. **Stop or seek evidence.** Use agreed improvement measures and observation windows to identify stagnation. Investigate uncertainty and search coverage before declaring a plateau. Numerical retries do not count as generations. Stop at the agreed target, stopping condition, budget limit, or need for experimental evidence.

## 3. Incorporate experiments and report

Select specimens using the user's criteria and available test capacity. Hand off the relevant revisions, test conditions, and measurements. Link returned results to their original conditions, candidate, revision, specimen, and trial. Preserve raw values, units, variability, and exclusion reasons. Compare matched predictions and observations. Keep calibration trials separate from independent validation.

Record what changed and why. With authorization and remaining budget, revise the design space and return to Section 2. Report actual artifacts, decision evidence, open questions, and the next step. For persistent work, update the checkpoint and budget after each generation and before pausing.
