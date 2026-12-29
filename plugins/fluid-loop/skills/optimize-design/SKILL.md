---
name: optimize-design
description: Run a closed-loop CAD and CFD design optimization. Use when the user asks to explore, optimize or continue designs for a project with a config.yaml.
---

# Optimize a design

**Read first:** [common rules](../../references/common-rules.md).

<!-- guide:start -->
## 2. Generate, compare, and refine candidates

4. **Evaluate.** Verify the requested geometry and run only authorized analyses. Apply the [record definitions](../../references/study-records.md#field-definitions) separately to solver execution, numerical quality, and design compliance. Compare matched conditions and document units, uncertainty, sources, and unresolved checks. Exclude confirmed violations. Never score missing or failed calculations as design performance.
5. **Adapt.** Compare designs differing in one independent variable when possible. Check whether changes exceed numerical uncertainty. Balance local refinement with unexplored regions. Record **observation → hypothesis → geometry change → evidence needed** and apply it to the next generation.
6. **Stop or seek evidence.** Use agreed improvement measures and observation windows to identify stagnation. Investigate uncertainty and search coverage before declaring a plateau. Numerical retries do not count as generations. Stop at the agreed target, stopping condition, budget limit, or need for experimental evidence.
<!-- guide:end -->

The CFD owner's rule for comparing designs:

<!-- cfd-owner:start -->
최적화 목적이나 평가 기준을 강제하지 않는다. 사용자의 목표에 따라 필요한 공력 성능을 산출하고 상대적 이득을 판단한다. 기준 형상이 있을 때 동일한 물리 조건과 일관된 기준량으로 개선율을 계산한다. 기준값이 0에 가까우면 절대 차이를 사용한다. 기준 형상이나 필요한 비행 물성이 없으면 임의로 가정하여 개선율·종단속도·안정성을 확정하지 않는다.
<!-- cfd-owner:end -->

## With this plugin

You are the main agent (Agent 0). `design_executor` (Agent 3) runs each design and writes its report. Within the loop only numbers change, so the tools rebuild the shape. Call Agent 1 or 2 again only when the shape itself or the CFD setup must change.

**Before the loop**

1. Read `PLAN.md`, `config.yaml`, `criteria.md`, `KNOWHOW.md`, `study.json` and each experiment's `analysis.md`. If `experiments/inbox/` has files, offer the add-experiment skill first. After an experiment, start the new round from the tested design and the changes the user approved, not from the beginning.
2. Call `check_project`. If it is not ready, offer the project skill. Show the assumptions; with a real solver, get them confirmed.
3. Read `CFD_SETUP.md`. If it is missing, use the prepare-cfd skill. With a real solver it must say `APPROVED`; with `mock` a draft is enough.
4. Call `list_designs`, compare it with `study.json` and settle pending cases.
5. State the goal, variables, solver and remaining budget. With a real solver, get approval for the number of runs.

**Choosing the next design: two separate opinions, and the user decides.** The calculation gives one and you give the other. Neither may be changed to match the other.

1. Start with candidates the user already chose, if any. Otherwise prepare both opinions, in this order:
   - **Your reasoning, first.** Before calling `recommend_designs`, choose one design inside the bounds from the recorded results, the confirmed experiments, `KNOWHOW.md` and flow physics. Write it in `PROGRESS.md` as "AI reasoning": the values, observation, hypothesis, what you expect to happen, and what would prove you wrong. Say so if the data do not support a direction. Do not edit it after seeing the calculation.
   - **The calculation, second.** Call `recommend_designs`, for one design or a small batch of up to 5. After a confirmed experiment, pass the mean and standard error of the objective for each tested design in `measured`, but only where the test and CFD describe the same shape and conditions. Settle a large difference first, as the add-experiment skill describes.
2. Show the user both, clearly labelled, in one short table: the source (name the method the tool returned, or "AI reasoning"), the values with units, the expected result, and the reason in one plain sentence. Give the calculation's predicted range; give your own expectation in words, not as an invented number. Say whether test data were used. Below the table say in one or two sentences where the two agree or differ and why. Also point out any problem, such as a shape that cannot be made.
3. Ask which to run with `ask_user`: the calculation, the AI's or both; the user can also type other values, and an empty answer means not yet. Wait for a clear answer. Approval of the budget, the project or an earlier design does not count. Never call `submit_design`, or start an agent that does, before this answer. Record in `PROGRESS.md` both opinions and what the user chose.
4. If `little_left_to_gain` is true, say so and suggest stopping or testing the best design.

If `recommend_designs` fails or is unavailable, tell the user and show your reasoning only as an AI opinion, never as the calculated result. Run nothing until the user decides.

**For each approved design**

1. Write the rationale: the source of the values (calculation and its method, AI reasoning, or the user), whether the user changed them, and the design and experiment IDs behind it. Where CFD and a confirmed experiment disagree, trust the experiment and say so.
2. Fill in every field of [executor-prompt.md](executor-prompt.md) and give it to a `design_executor` agent, started without the conversation history, with the project's `CFD_GUIDE.md`, [cfd-owner-run.md](references/cfd-owner-run.md) and [fluent-run.md](references/fluent-run.md) as its guides, or "none" with the `mock` solver. Give it only what this design needs.
3. With `solver: fluent`, a run can take hours. While it runs, tell the user the design ID and that they can come back later with the continue-project skill. Do not submit it again.
4. Check the outcome yourself with `get_result` and `reports/<design_id>.md`. If a run failed, diverged or did not converge, use the diagnose-cfd skill; Agent 2 makes any correction, not Agent 3.
5. Update `study.json` and `PROGRESS.md`, then propose the next step: another recommendation, a different shape (project skill), a different CFD setup (prepare-cfd skill), or stop. Also stop when two runs in a row fail for the same reason. If the goal stops improving, you decide what to change and propose it to the user; the idea agent is only for the start of a project.

**From test results only** (`solver: none`, or no converged CFD results yet)

Follow "Choosing the next design" with these differences. Skip the steps about CFD setup, budget and `submit_design`; nothing is simulated.

1. Check that the user has confirmed the numbers in `experiments/tests.csv`.
2. Write the AI reasoning first, as above. Then call `recommend_from_tests` instead of `recommend_designs`. The tool calculates the means and the measurement error from the repeats; do not calculate or change them yourself.
3. Tell the user which tests were used, any limit that could not be checked for lack of data (`limits_without_enough_data`), and that the recommendation holds only for the conditions tested.
4. After the user chooses, write `experiments/test-request.md`: the shapes to make with their dimensions, the best tested shape to repeat beside them as a reference, the same test conditions, the quantities to measure, and at least three repeats each. Offer the project skill to build the CAD shape, and wait for a yes.
5. New results come back through the add-experiment skill, which adds rows to `tests.csv`. Then recommend again.

When real CFD is ready, change `solver`, run the tested shapes in CFD first, and go on with `recommend_designs` and `measured`.

**Finish** with the best design that meets the requirements, how it compares with the reference, failed runs and main uncertainties. Call it the best found within this budget, not optimal. If the results are not synthetic, propose the experiment as the next step and, after a yes, write `experiments/test-request.md`: the best design and the reference to make, their design IDs and STEP files, the dimensions to check on the finished part, the conditions CFD used, and the quantities to measure with units and repeats, taken from `criteria.md`. The result returns through the add-experiment skill and starts the next round. Add lessons to `KNOWHOW.md` as `[Hypothesis]` with design IDs.

Other guides: [cad.md](../project/references/cad.md), [fluent-setup.md](../prepare-cfd/references/fluent-setup.md), [mechanical.md](references/mechanical.md).
