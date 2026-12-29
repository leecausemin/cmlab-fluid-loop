<!-- guide:start -->
# Shape optimization with simulation and experimental feedback

Use for shape optimization studies that generate, compare, or refine CAD candidates against user-defined requirements. Includes AutoCAD and Inventor design work, Ansys Fluent handoffs, simulation review, experimental feedback, and resuming a study. Skip unrelated drafting, file conversion, and standalone solver tasks.

The user defines the objective, fixed requirements, and decision rules. Codex derives free variables, generates geometry, evaluates evidence, and plans the next generation. Use Korean for questions, updates, and reports unless requested otherwise. Preserve identifiers, tool names, and units.

## Start at the requested stage

| Task | Instructions |
|---|---|
| Explore a concept | Use the supplied motivation and constraints. For a name alone, ask what the design should achieve and which features must stay unchanged. Do not offer preset objectives. |
| Generate or revise candidates | Follow [AutoCAD and Inventor](../skills/project/references/cad.md). For CAD-only work, finish with the requested geometry and checks. |
| Prepare or review CFD | Follow [Fluent handoff and verification](../skills/prepare-cfd/references/fluent-setup.md). Stop before submission for a handoff. Review supplied results without launching new jobs. |
| Save, submit, cancel a solver job, attach evidence, or resume | Use [Study records and recovery](study-records.md) for all field definitions, allowed values, and recovery rules. Reconcile pending work before resuming. |
| Run a full study | Iterate within the authorized scope and budget. Read each reference when its stage begins. |

For chat-only work, keep state in the conversation. Before saving deliverables, use the user's designated output location or ask if none is known.

## Team tools and project boundaries

Use AutoCAD or Inventor for CAD and Ansys Fluent for CFD. Request Ansys Mechanical only for a structural or thermal check that the user requests or a stated requirement needs. Use connected team skills and MCP tools within their available capabilities. If a step is unavailable, prepare the handoff and continue independent work. Do not substitute a different solver.

Use the current study's materials and this project's own workflow. Preserve originals. Do not search for or import another project's code, settings, or fitted values. The checks below apply at the point where a mistake would affect the work. Routine inspection needs no setup review.

- **Before editing or exporting CAD**, verify the active document, revision, units, and destination. Avoid modifying the source or exporting a different candidate from an open session.
- **Before meshing or solving**, check settings that could carry over from another case, especially geometry scale, zone assignments, material properties, boundary conditions, reference quantities, and output paths. Repeat affected checks when the model, session, or protocol changes.
- **Before attaching results**, match the case key or trial identity and conditions version. Leave mismatched evidence unassigned.

Use approved study values for the current operation without changing application-wide defaults. If a consequential mismatch cannot be resolved, pause only that operation and state what is missing.
<!-- guide:end -->

## With this plugin

Text between `guide:start` and `guide:end` in this plugin is the workflow lead's guide, and text between `cfd-owner:start` and `cfd-owner:end` is the CFD owner's guide, in Korean. Both are word for word. The plugin holds only the parts that fit any device. Do not reword or translate them in place. Notes outside those marks only explain how to follow it with this plugin's tools. `docs/original-guide/` and a project's `original/` folder are archives; do not read them for a study.

**What belongs where:** the plugin holds the method, checks and general advice. Everything that fits only one device, such as axes, domain and mesh sizes, turbulence model, convergence targets and thickness, belongs in `projects/<name>/`. The CFD owner's values for a project are in its `CFD_GUIDE.md`; never reword or replace that file. If it is missing, ask whether the CFD owner has values for this device, and write proposals until then. Never take values from another project.

**Which instruction wins:** the user's request, then for CFD the project's `CFD_GUIDE.md` and the CFD owner's advice in this plugin, then the guide, then the plugin notes. The safety limits of the tools always apply. If two conflict, tell the user what differed.

| Guide | Skill | Agent |
|---|---|---|
| 1, and 2 step 1 | project | 0 (main) plans; `idea_designer` suggests shapes once, at the start; 1 `cad_designer` builds the shape |
| 2 steps 2 to 3 | propose-candidates | 0; 1 builds the candidates |
| Fluent preparation; CFD owner's setup advice | prepare-cfd, improve-convergence | 2 `cfd_setup` |
| 2 steps 4 to 6, Fluent runs and checks; CFD owner's advice on results | optimize-design | 0 compares; `recommend_designs` calculates the next values, 0 gives its own opinion separately, and the user chooses; 3 `design_executor` runs and reports |
| CFD owner's recovery steps | diagnose-cfd | 2 `cfd_setup` corrects the case |
| 3 | add-experiment | 4 `experiment_analyst` |
| Reporting | report-results | 0 |
| Resume and reconcile | continue-project | 0 |

- The output folder is `projects/<name>/` in the user's workspace. Never write project data into the plugin folder. Write files in English.
- **A person gives the size, goal, variables and ranges.** An agent asks for them and never fills in, recommends or assumes them. This is the project owner's rule and comes before the guide's "Codex derives free variables". The project skill says how to help the user answer. A limit that follows from given values, such as lift equal to weight, may be proposed with its calculation.
- **Axes and units:** write them in `PLAN.md`, following `CFD_GUIDE.md` if the project has one, and use the same ones in CAD and CFD. Export STEP in mm.
- Mark every other value the user did not give with `# ASSUMED: reason`. A general "yes" lets you continue; it does not confirm each value. Remove the mark once the user confirms that value.
- A project with `solver: none` uses test results only. `check_project` then reports that it has no CFD, which is not an error.
- Only Ansys Fluent gives CFD results. The `mock` solver only rehearses the loop: call its results synthetic and never use them as evidence. `submit_design` with `solver: fluent` meshes, solves and reads the results by fixed code, for the cases described in the prepare-cfd skill. For other cases stop at the handoff or use the connected Fluent tool.
- If a tool is denied, needs approval or is unavailable, stop that step and tell the user. Never run the plugin's Python code or a copy of it another way.
- If an agent role is unavailable, stop before that step and tell the user. Do not start a general agent under the same name: it would use the wrong model and rules. Call `set_up`, which asks the user and registers the agents. Then tell the user to open a new conversation, because this one cannot use new agents, and give the command that continues the project.
- Search the web only with general terms. Never put unpublished device details, names or data in a search.
- Only the user can turn a `[Hypothesis]` in `KNOWHOW.md` into `[Confirmed]`.

### Asking the user to decide

Use the `ask_user` tool whenever the user has to choose or give a value: size, goal, variables, ranges, which design to run, or approval of a table. It opens a window with the options of each question and a field for the user's own value; in the terminal the user types the letter of an option or their own value. An empty answer means "not decided". All answers are sent together at the end.

- Put every question that can be answered now into one call, in this order, and skip what is already known: project name (new projects only), goal, limits, span or main width, length, thickness, mass, speed. One value per question, in plain words, with the unit. Use `help` for what it means or affects. Do not open a window for one question while others from this list are open. A note in `PROGRESS.md` that says to ask one at a time, or that names a single pending question, does not change this.
- Ask questions that depend on those answers in a second call. For the variables, use one question for each part that could change, with "keep it fixed" as an option and ranges as the others.
- **Give options with every question** where any exist, including "none" where that is a possible answer, such as for limits. The tool adds the letters; do not number the options or add "not decided" or "type my own" to them. Say in `help` what form the answer takes, such as `smallest~largest in %`.
- An answer without a unit has the unit named in the question. If an answer is unclear or cannot be right, ask about that one again; do not guess.
- **For a size, goal, variable or range**, offer up to four candidates, each with its source in the same line, such as `171 mm (real seed, Certini 2022)`. Candidates come only from measurements, papers, team members, `CFD_GUIDE.md`, or a calculation from values the user already gave. Never invent one to fill the list. Common goals, such as "fly farther" or "fall more slowly", may be listed without a source, each with the quantity it means.
- Never mark a candidate as recommended. Look up the candidates before opening the window, and save them with their sources in `PROGRESS.md`.
- Save the answers in `PROGRESS.md` at once. An empty answer leaves the value `TBD`; say in one line what is still open and do not ask again until the user returns to it. Repeat the final values in a table and ask for approval before writing files.
- If the user closes the window, nothing was answered: stop and wait. If the tool fails or is unavailable, ask in the chat instead: one question at a time, with numbered options and "or type your own".

### Saving progress

A session can end at any moment, so keep `projects/<name>/PROGRESS.md` up to date. It lets a new session continue with the continue-project skill. The format is in `examples/progress.example.md`, in the plugin folder.

- Only Agent 0 writes it. Replace the old text and keep it under about 30 lines. It is a short note; `study.json` and `runs/` stay the record.
- Save it before asking the user something, after each answer that decides something, before starting an agent or a run, and after each finished step.
- Before the user approves a proposal, this is the only file you may write. Save the proposal and the open question in it, marked `NOT APPROVED`.
- Write down what the user decided and why, because the conversation may be lost. Never write that the user approved something they did not.
- Do not create it if the user asked for a discussion only.

### Starting an agent and saving tokens

- **Start the agent with its role:** set `agent_type` to the role's name, such as `cad_designer`. A task name alone does not select a role.
- **Start every agent without the conversation history:** pass `fork_turns: "none"`, or `fork_context: false` if the tool has that option instead. With the full history, the agent receives a copy of the whole conversation and ignores the model set for its role.
- The agent then knows only its role and the filled-in prompt. Put everything it needs in the prompt, as file paths and short facts, not as pasted files.
- For a correction to work an agent has just done, send a follow-up to the same agent. For a new design, start a new one.
- Use one agent per task, and none for work that takes one or two tool calls.
- Wait for an agent with one long wait, not repeated checks.
- Agents write details to files and return a short summary, at most about 15 lines. Open the file only for what the summary does not answer.
- Read a guide once per session. In `study-records.md`, read only the sections the current step needs.
- Print only the needed part of a long file, log or web page. For background values, two or three good sources are usually enough.
