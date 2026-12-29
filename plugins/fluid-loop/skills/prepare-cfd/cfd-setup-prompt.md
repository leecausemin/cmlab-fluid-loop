# CFD setup task (Agent 2)

Replace every `{field}` before sending. Write "none" if a field does not apply.

- **Project folder (absolute path):** {project_dir}
- **Task:** {task}
- **Project's CFD_GUIDE.md, which comes first (absolute path):** {project_cfd_guide}
- **CFD owner's advice for this task (absolute path):** {cfd_owner_guide}
- **CFD guide, fluent-setup.md (absolute path):** {guide}
- **Shape size (x, y, z in mm):** {size}
- **Logs or starting case:** {inputs}
- **Solver tool and number of trials approved by the user:** {approved_trials}

## Steps

1. Read the plan, configuration, criteria and the guides.
2. Do the task. For a new setup, write `CFD_SETUP.md` with a line for its status, `DRAFT` or `APPROVED by <name>`, and these sections:
   - operating conditions: fluid, speed, angle, and Reynolds number with its calculation
   - flow model: steady or unsteady, laminar or turbulent, and why
   - domain: size relative to the device, symmetry
   - boundary conditions for each named face
   - mesh: near-wall and thin-edge resolution, expected cell count, quality limits
   - solver settings and convergence criteria
   - outputs: how each metric in `config.yaml` is calculated, with reference area and length
   - handoff: geometry path, format, units, coordinate frame, revision and case key
   - `solver_options`: the filled-in block from `examples/fluent.example.yaml` in this plugin, for a run with `solver: fluent`. Convert fractions to shares, for example c/20 to 0.05. Keep `TBD` for every value that nobody has given, and put the source of the others in a comment
   - open points and who needs to decide them
3. Start from the values in the project's `CFD_GUIDE.md` and mark them `DEFAULT: CFD_GUIDE.md`. If there is none, every such value is a proposal and an open point for the CFD owner. Mark every other value as decided, with its source, or `PROPOSED: reason`. If a default does not suit this case, for example the turbulence model at this Reynolds number, keep it visible and propose the change with its reason. A new setup is always `DRAFT`.

## Report

Return the file written, the proposed values, the open points for the CFD owner, the main risks, such as very thin parts, and any trials with their outcomes.
