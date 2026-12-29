# Fluent runs, checks and results

The first part of this guide, on preparing a case, is in [fluent-setup.md](../../prepare-cfd/references/fluent-setup.md).

<!-- guide:start -->
## Choose one execution route

Read [Study records and recovery](../../../references/study-records.md) before submitting. Use the team's Fluent skill or MCP interface when available. Check which actions it actually exposes. Record the Fluent release and the route used in `request.release` and `request.execution_route`. Do not assume a particular backend from the presence of MCP.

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
<!-- guide:end -->
