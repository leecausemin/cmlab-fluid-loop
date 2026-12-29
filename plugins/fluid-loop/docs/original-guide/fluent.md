# Fluent preparation and numerical verification

Read for a Fluent handoff, execution, or review of CFD evidence in an optimization study. For results review, use the verification section and any applicable study criteria. Do not start new runs or repeat intake.

## Handoff

Use the current study's inputs from the user or their designated CFD lead. Ask only for missing or conflicting items needed for this case. Collect them at handoff or submission unless one item blocks an earlier decision.

- **Geometry and domain.** Establish the geometry revision, configuration, units, domain definition, and any applicable reference quantities. If dimensions are given as ratios, confirm their reference and how they apply across candidates.
- **Mesh.** Establish the representation, local resolution, minimum resolvable features, and mesh quality requirements as applicable. When thickness matters, obtain the physical thickness and modeling limits separately. Do not derive either from domain size alone.
- **Operating conditions.** Obtain the relevant physical properties, boundary and initial conditions, solver settings, convergence and result acceptance criteria, and permitted numerical adjustments.

Use the requested format if compatible. Otherwise select a format the receiving tool can import, such as STEP for geometry or a supported mesh format for mesh transfer. Provide the accessible artifact path, format, units, coordinate frame, revision, case key, geometry checks, applicable settings, required outputs, and open items. Mark incomplete handoffs as drafts. Do not create redundant exports.

## Transfer geometry or mesh

1. Match the candidate and CAD revision to the [CAD inspection](cad.md#release-a-revision). Identify the analysis geometry, physical scale, and intended fluid regions. Confirm whether the supplied model already includes the fluid domain before creating one.
2. **CAD input.** Confirm the active reader and release. A [Workbench-supported format](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ref_cad/cadFileFormatSupport.html) such as STEP or SAT may require a compatible geometry import or conversion step before [Fluent Meshing](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/flu_ug/tgd_user_workflow_guided_tasks_import.html). Check the imported dimensions and body count. If the reader cannot load the file, request a supported export or use the team's verified conversion route.
3. **Meshing.** For clean, closed geometry use the appropriate watertight workflow. If repair is needed, use a supported repair workflow and verify that it preserved protected features and intentional openings. Inspect surface mesh, boundary labels, fluid regions, applicable layers, and volume mesh in order. With an existing surface mesh, start from that stage. With a verified Fluent volume mesh, read the mesh directly and skip regeneration.
4. **Solver import.** Confirm a known dimension in solver units after transfer. Avoid a second scale conversion. Map each boundary to its intended function using its label and location. A revised CAD export can split or rename faces. Check zone assignments before applying the case settings.

## Choose one execution route

Read [Study records and recovery](study-records.md) before submitting. Use the team's Fluent skill or MCP interface when available. Check which actions it actually exposes. Record the Fluent release and the route used in `request.release` and `request.execution_route`. Do not assume a particular backend from the presence of MCP.

| Available interface | Execution procedure |
|---|---|
| Team MCP with managed jobs | Map the full case key and accessible geometry or mesh path to the tool inputs. Submit once, retain its job ID and query that job for status, logs, and outputs. Preserve a local mapping if the tool cannot carry the full key. |
| [PyFluent](https://fluent.docs.pyansys.com/version/stable/user_guide/meshing.html) | Use the team's compatible session. For a meshing session, complete the applicable workflow and use `switch_to_solver()` when supported. For a solver session, load the verified mesh or study case. Apply the approved setup, configure monitors, initialize or resume as appropriate, run, and retrieve results. |
| [Fluent journal](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/flu_ug/flu_ug_JournalFile.html) | Replay a reviewed study-specific `.jou` through the team's batch interface or Fluent's Read Journal command. Verify the starting mode, release, input paths, units, zone names, execution commands, stopping limits, and output destinations first. If the journal already starts the solve, do not issue a second run. |

If MCP already invokes PyFluent or a journal, track that same attempt. Do not submit a second job through the underlying tool. After a timeout, reconcile the original attempt before any retry. If execution is unavailable or outside scope, stop with the handoff and identify the missing action.

For a run, keep the case and data files, transcript or log, monitor histories, and requested quantities with units when available. Link them to the full case key and submission ID. Separate solver completion from the numerical checks below.

## Verify numerical evidence

Apply these checks to the outputs used in a decision. Record evidence or the reason a check is inapplicable or unresolved. Use the study's numerical tolerances. If a necessary tolerance is missing, report the observed values and request a decision before certifying a pass.

- **Comparable setup.** Match operating conditions, physical models, reference definitions, discretization, and meshing strategy across candidates. Match local resolution and mesh quality where needed. Cell counts may differ. Check near-wall resolution, including `y+` when relevant to the [wall treatment](https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/flu_th/section_kbf_dl4_vvb.html). Document deviations and reassess affected comparisons.
- **Convergence.** Check [iterative convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/iterconv.html) using residual trends and the outputs used to judge designs. Check applicable mass and energy balances. For transient runs check convergence within each step, simulated duration, and the sampling or averaging window. Record balance definitions and any relevant sources or accumulation.
- **Resolution sensitivity.** Before claiming a CFD improvement, compare the reference and leading candidates on [systematically refined meshes](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) under the same protocol. Check time-step and domain sensitivity when relevant, varying one numerical factor at a time. Record changes in the reported values, the candidate-to-reference difference, and the ordering. A single refinement only tests sensitivity. Require further evidence to claim grid independence.
- **Decision.** If the ranking changes, numerical uncertainty could explain the gain, or verification exceeds the budget, report the comparison as provisional. Use it to plan further checks without claiming a verified improvement.
- **Recovery.** Diagnose failures from logs. Test permitted numerical remedies individually within the retry budget. Preserve the physical problem and acceptance criteria. Recheck comparability after a change. Never score a failed solve as design performance.

## Report the result

Record the result's provenance, settings, checks, units, uncertainty, and limitations. Use `cases[].quality.verdict` for numerical acceptance. A completed calculation can remain `unknown`. Even an accepted result may support screening only. Record the evidence for any design-level conclusion separately.
