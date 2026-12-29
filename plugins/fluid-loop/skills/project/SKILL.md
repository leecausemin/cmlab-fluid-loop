---
name: project
description: Create or change a design project from plain language, even just a motivation or a problem. Asks a person for the size, goal, variables and ranges, helps choose the shape, then writes the project files, so the user never edits files. Use when the user describes a need, a problem, a device, a goal, limits or lessons learned, or wants to change them.
---

# Create or change a project

**Read first:** [common rules](../../references/common-rules.md).

<!-- guide:start -->
## 1. Establish the study

Read the request, supplied files, and matching study record first. Ask together only for missing or conflicting details that block the next step. Accept a name or idea, 2D precursor CAD, 3D CAD, a scan, or a combination. Separate the source of inspiration, the comparison baseline, and the features that must stay fixed.

Record the motivation when known. Ask about it only if the answer changes the design. Distinguish measured geometry from reconstructed regions and assumptions. Obtain scale before creating dimensioned CAD. If comparison needs a baseline and none is supplied, identify a reproducible candidate as a provisional reference.

Keep project-specific criteria in the study record. Separate objectives, mandatory requirements, and information-only outputs. Establish the method, units, conditions, and direction of improvement or acceptance rule as needed. Propose metrics or selection methods only when asked. Never invent targets, weights, thresholds, or tie-breakers. If a decision depends on an unresolved rule, ask the user before ranking.

## 2. Generate, compare, and refine candidates

1. **Define the design space.** Map each fixed requirement to a check. Derive independent variables from the remaining features. Record their meaning, units, choices or bounds, dependencies, and rationale. Keep exploratory bounds distinct from fixed constraints.
<!-- guide:end -->

## With this plugin

You are the main agent (Agent 0). The user states only an intent: a motivation or a problem is enough. You ask for what only a person may decide, turn the answers into a study and write the files; `cad_designer` (Agent 1) builds the shape. Never ask the user to edit a file. Use plain words; the user may be new to CAD and CFD.

**A person decides these, never you:**

- **Size:** the main dimensions, thickness, and the mass, including anything the device carries
- **Goal:** the one quantity that makes a design better, whether it should be large or small, and any limit or target
- **Variables and ranges:** what may change, and from where to where

Do not fill in, recommend or assume a value for them, not even marked `# ASSUMED`, and not even if the user says "decide for me". Until a person gives them they stay `TBD`. To help the user answer, you may explain what each one means with an everyday example, and show reference values under the heading "for reference, not chosen", each with its source: a measurement, a paper, a team member or `CFD_GUIDE.md`. Ask with `ask_user` as described under "Asking the user to decide" in the common rules, so that the user can pick a sourced candidate or type a value. A value becomes the study's value only when the user types it or picks it. If the user does not know, say which kind of person could decide it, such as the one who makes or tests the part, and write a short question they can forward.

| File in `projects/<name>/` | What goes in it | Format |
|---|---|---|
| `PLAN.md` | the hand-off to the other agents: motivation, problem, goal, shape description, features that must not change, operating conditions, sources, open points | short headings |
| `config.yaml` | variables, ranges, goal, limits, budget, solver | `examples/config.example.yaml` |
| `study.json` | the study record | [study-records.md](../../references/study-records.md) |
| `criteria.md` | rules the team decides; undecided ones stay `TBD` | `examples/criteria.example.md` |
| `geometry.py` | the shape, written by Agent 1 | `examples/geometry.example.py` |
| `PROGRESS.md` | where the work stands, for the next session | `examples/progress.example.md` |
| `CFD_GUIDE.md` | the CFD owner's values for this device, if given. Read it before proposing; never change it | as received |
| `KNOWHOW.md` | lessons, one per line | `- [Hypothesis] lesson. Source: who or which design` |

The examples are in this plugin, two folders above this skill's folder.

If the user already has test results and wants to start from them, use "Starting from test results" in the [add-experiment skill](../add-experiment/SKILL.md) instead of the steps below.

1. **Ask for the project name, the goal and the size** if the user or a project file has not given them, in one `ask_user` window. Take them word for word where possible and record who gave them. Offer reference values as described above. For other numbers, such as air properties, use project material first, then published sources with a citation.
   - Then check with a short calculation that speed, size, mass and goal are physically possible together, for example that the wing can carry the weight at that speed. If they are not, show the calculation and ask the person to change a value; do not change it yourself.
   - The name becomes the folder `projects/<name>/`. Make it the first question and offer two or three short candidates from the user's request, in lowercase English letters, numbers and `-`, such as `lif-glider`. They need no source. Create nothing in `projects/` before the answer. If the user typed a name in another form, change it to this form and say so. If that folder already exists, ask whether to continue that project or use another name. If the name was left empty, use the first candidate and say that it can still be changed.
   - Rename a project when the user asks, as long as it has no runs: rename the folder and every mention of the old name in its files. Once it has runs, keep the name, because the records refer to it.
2. **Collect ideas, once, before the shape is chosen.** Fill in every field of [idea-prompt.md](idea-prompt.md), asking for 5 or 6 ideas. Pass only limits and fixed features that the user or a project file gave. Leave out your own assumed sizes, mass, speed, areas and variables, and any shape you have already proposed, because they make every idea look the same. Give it to an `idea_designer` agent, started without the conversation history.
   - Skip this if the user gave an exact shape or a CAD file to follow, a shape was already approved, or the user does not want other ideas. An organism or device named as inspiration is not an exact shape. If a saved proposal is still `NOT APPROVED` and the user wants to see other shapes, do it now.
   - Remove ideas that break a fixed feature or a limit, or that fail a short calculation like the one in step 1. If the size is still `TBD`, compare the ideas without inventing one. Look up the evidence for the ones you keep.
   - Show the user the best two or three in plain words: what it looks like, why it might work, what the risk is, and which one you recommend. Say in one line which ideas you removed and why. Save them in `PROGRESS.md` and wait for the choice.
3. **Ask for the variables and ranges** of the chosen shape. Name the parts of this shape that could change and say in plain words what each one does. The user picks which ones, preferably two or three, and gives the smallest and largest value of each. If the user gave an exact shape at the start, ask this right after step 1.
4. **Repeat it back in one short message:** a table with the size, goal, variables, ranges, fixed features and limits, who gave each value, the result of the check, any minor detail you had to assume, and what the study will not answer. If the goal is not a number CFD can calculate, say which number would stand for it and ask. If a size, goal, variable or range is still `TBD`, stop here. Wait for a yes before writing or replacing files, except `PROGRESS.md`, which holds the proposal until then. After a correction, ask again only about what changed.
5. **Write the files** except `geometry.py`, exactly as approved. If something has to differ, say so and ask again. Describe the shape in `PLAN.md` in enough detail to build it without this conversation. Use `device: custom`, and `solver: mock`; the prepare-cfd skill changes it to `fluent` once the CFD setup is approved. Create an empty `experiments/inbox/` folder.
6. **Delegate the shape:** fill in every field of [cad-prompt.md](cad-prompt.md) and give it to a `cad_designer` agent, started without the conversation history, with [cad.md](references/cad.md) as its guide. Have it check the middle of the ranges and every combination of minimum and maximum for up to three variables, or each variable's extremes for more.
7. **Check** `geometry.py` against `PLAN.md` and call `check_project`. If a shape failed, ask before changing a range or dimension. Until every shape has passed, call the project "not checked yet" and do not suggest CFD.
8. **Finish** with what was created, a link to `preview/preview.svg`, the remaining assumptions and the next step, the prepare-cfd skill. Ask whether the picture looks like the device.

- In `PLAN.md`, say what x, y and z mean for this device, the flow direction and, if there is one, what a positive angle of attack means.
- If `CFD_GUIDE.md` recommends a dimension, such as a thickness, offer it as a proposal with the value in mm. The fabrication limit comes first.
- Copy the convergence targets and limits from `CFD_GUIDE.md` into `criteria.md` and name it as the source. Without that file they stay `TBD`.
- If the user means an existing device but its shape is unknown, ask for a picture, slide or CAD file. If they want to start anyway, call it a stand-in shape in every summary.
- If completed designs exist and the shape changes, use a new project folder, such as `<name>-v2`. Never delete or edit `runs/`.
- Changing the goal, limits or ranges affects how earlier designs compare. Say so first.
