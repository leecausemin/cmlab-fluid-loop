# Executor task (Agent 3)

Replace every `{field}` before sending. Write "none" if a field does not apply.

- **Project folder (absolute path):** {project_dir}
- **Task:** {task}
- **Design variables, with units:** {variables}
- **Rationale to record:** {rationale}
- **Reference design to compare with:** {reference}
- **Input files:** {inputs}
- **Project's CFD_GUIDE.md and the sections to read, which come first (absolute path):** {project_cfd_guide}
- **CFD owner's advice (absolute path):** {cfd_owner_guide}
- **Guide to read (absolute path):** {guide}
- **Project notes for this task:** {project_notes}
- **Done when:** {done_when}

## Steps

1. Read the guides, unless they are "none".
2. Call `submit_design` once with the variables and rationale above.
3. Call `get_status` with `wait_sec: 50` until the state is `completed` or `failed`. For runs of an hour or more, return "still running" with the design ID instead of waiting; the main agent will ask again.
4. Call `get_result`.
5. Write `reports/<design_id>.md` in the project folder, also for a failed run:
   - design ID, variables with units and the rationale
   - state, convergence, metrics with units, limits met or broken
   - change from the reference design, if one was given
   - for a real run, from `cfd-summary.json` in the run folder: each convergence target with its value, mesh size and quality, mass imbalance, `y+` if turbulent, times, the reference values used, and which outputs named in the guides are missing
   - warnings, errors and run folder
   - anything that looks implausible, labelled as an observation
   If the result is synthetic, start the report with "SYNTHETIC - NOT CFD".

## Report

Return the report path, the design ID, state, synthetic flag, convergence, metrics, feasibility, constraint violations, warnings, errors and run folder.
