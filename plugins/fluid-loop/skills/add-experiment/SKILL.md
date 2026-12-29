---
name: add-experiment
description: Turn experimental results into feedback for the next design. Use when the user reports measurements, puts test files in experiments/inbox, or has notes, photos or videos of a fabricated design, and wants them organized, interpreted or used to improve the design. Also use to start a new project from test results that already exist, without CFD.
---

# Learn from an experiment

**Read first:** [common rules](../../references/common-rules.md).

<!-- guide:start -->
## 3. Incorporate experiments and report

Select specimens using the user's criteria and available test capacity. Hand off the relevant revisions, test conditions, and measurements. Link returned results to their original conditions, candidate, revision, specimen, and trial. Preserve raw values, units, variability, and exclusion reasons. Compare matched predictions and observations. Keep calibration trials separate from independent validation.

Record what changed and why. With authorization and remaining budget, revise the design space and return to Section 2. For persistent work, update the checkpoint and budget after each generation and before pausing.
<!-- guide:end -->

## With this plugin

Section 2 of the guide is split over the project, propose-candidates and optimize-design skills.

The user tests a fabricated design, then gives the path of a folder or file with the results, tells you the result in words, or puts files in `projects/<name>/experiments/inbox/`. The `experiment_analyst` agent (Agent 4) organizes and interprets it. You check the analysis with the user and turn it into the next design.

**If there is no project yet, or it has no CFD results,** follow "Starting from test results" below for what differs.

1. **Collect.** Read the project's files and `criteria.md`. If `criteria.md` is missing, copy `examples/criteria.example.md` from this plugin. Look in `experiments/inbox/`, and create it if it is missing. If the user gave a path outside the project, list what is there first, then copy the result files into the inbox and work on the copies. Never move, rename, edit or delete anything at the user's path. Skip files that are clearly not results and name them; ask before copying if the folder is very large or mixes several studies. If the same files were already filed under an earlier experiment, say so and do not record them twice. If nothing was reported and the inbox is empty, ask for the folder path and stop.
2. **Group** the files and the user's words into tests: one design under one set of conditions. If the grouping is unclear, ask. If the allowed difference between CFD and experiment is `TBD`, propose one with its reason and ask before anyone compares the values, so that the result cannot influence the limit. If the user cannot decide yet, continue with `TBD`.
3. **Delegate.** For each test, create `experiments/<number>/`, starting at `001`. Fill in every field of [analyst-prompt.md](analyst-prompt.md) and give it to an `experiment_analyst` agent, started without the conversation history. Do not do its work yourself unless the user agrees.
4. **Check** the values in `record.md` against the sources yourself.
5. **Tell the user** in plain words: what was measured, how it compares with CFD and what is missing. If the difference is large, add the most likely causes and how to check them. If it is small, say in one line that CFD and the test agree well enough, and do not discuss causes. If it is not decided, show the difference and ask whether to analyze it. Ask them to confirm the numbers, with at most two other questions.
6. **File the sources.** Once the user confirms, move that test's files from the inbox to `experiments/<number>/raw/` without changing them. If one file covers several tests, keep it with the first and name its path in the other records. The inbox then holds only new results.
7. **Record** the trial and its measurements in `study.json`, using the rules under "Physical trials" in [study-records.md](../../references/study-records.md).
8. **Feed the result into the next round of optimization.** Choose one next step from the table, give its reason, and wait for a yes. Do not end with the analysis alone.

| Result | Next step |
|---|---|
| No CFD results to compare with | Continue with "Starting from test results" below |
| Small difference, target met in the test | Stop, if the stopping criterion in `criteria.md` is met |
| Small difference, target not met | Continue with the optimize-design skill from the tested design, using the values that `recommend_designs` calculates from CFD and the confirmed test |
| Large, probably measurement | Repeat the test |
| Large, probably fabrication | Measure the part. Run CFD on the shape as built, or tighten the limits so that the next design can be made accurately |
| Large, probably test conditions | Run CFD at the conditions of the test, using the prepare-cfd skill |
| Large, probably CFD setup or missing physics | Correct the setup with the prepare-cfd skill and the CFD owner, then run the tested designs again before any new one |
| The test shows a limit or an effect that the study left out | Change the variable, range, limit or goal with the project skill |

For a large difference, do the smallest check first; do not search for new designs with CFD until its cause is settled or the user decides to go on. Write in `PROGRESS.md` what the experiment changed for the next round and its number. The optimize-design skill starts from there.

- Never adjust CFD values to match an experiment. `recommend_designs` models the difference separately and leaves the records unchanged.
- One experiment is weak evidence. Say how many designs have been tested before drawing a trend.
- If the tests rank the designs differently from CFD, say that CFD may not be a reliable guide yet, and recommend checking it before more optimization.
- Do not use unconfirmed numbers to choose a design.
- Add lessons to `KNOWHOW.md` as `[Hypothesis]`, citing the experiment and design ID.

### Starting from test results

Use this when the user has test results but no CFD, even right after setup. CFD can be added later. The people still decide the name, goal, variables and ranges.

1. **Look first.** List the files at the user's path and read them without changing or copying anything. Find the shapes tested, the dimensions that differ between them, the measured quantities with units, the repeats and the test conditions. Do not guess a missing dimension from a photo or a file name.
2. **Ask in one `ask_user` window,** if there is no project yet: the project name (as the project skill describes), the goal, any limit, and one question for each dimension that differs between the tested shapes: keep it as a variable, and its range. Offer the measured quantities as goals. For a range, offer the tested smallest and largest value, with "tested range" as the source, and "do not vary" as another option. A third call may settle what the files leave unclear, such as a missing unit.
3. **Show one table** with the name, goal, limits, variables, ranges and the test conditions, and wait for a yes. Then create the project: `PLAN.md`, `criteria.md`, `PROGRESS.md` and `config.yaml` with `device: custom` and `solver: none`. Leave `max_designs` out. No `geometry.py` or CFD setup is needed yet.
4. **File the tests** with steps 1 to 7 above. Skip the allowed difference and the comparison with CFD, and use the test names in place of design IDs. Give all the old tests to one `experiment_analyst` agent as one experiment, `experiments/001/`, with a single `record.md` and `analysis.md` that list every test. Do not start an agent for each test: it costs far more and adds nothing.
5. **Write `experiments/tests.csv`** from the records, with one row per repeat, not averages: the columns `test`, each variable, the objective and any limits, named as in `config.yaml` and in its units.
   - Use the dimensions as built where they were measured.
   - Include only tests made under the same conditions. List the others in `PROGRESS.md` with the reason. If two groups of conditions are both large, ask which one the study is about.
   - If only averages exist, write one row per test and say that the measurement error is then unknown.
   - Show the user the table and ask them to confirm the numbers before anything is calculated from them.
6. **Recommend the next shape** with "From test results only" in the optimize-design skill. It needs at least five different shapes, or two for each variable if that is more. With fewer, it suggests shapes that fill the gaps.

Say plainly what this can and cannot show: it finds better shapes within the tested conditions, but does not explain the flow. Never call these results CFD.
