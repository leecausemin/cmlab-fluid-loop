---
name: propose-candidates
description: Propose several candidate 3D designs while keeping the features the user has locked. Use when the user asks for design candidates, alternatives or variations, or says which parts of a design must not change.
---

# Propose candidate designs

**Read first:** [common rules](../../references/common-rules.md).

<!-- guide:start -->
## 2. Generate, compare, and refine candidates

2. **Size the batch.** Estimate per-candidate cost across required operating points. Account for used and committed resources and reserve capacity for retries and verification. Choose a batch that fits the authorized limits and update estimates from actual costs.
3. **Explore.** Spread feasible samples across ranges and shape families. Record the sampling method and any random seed. Detect duplicate geometries before submission and identify intentional repeats. Link construction steps, parameters, and files to each revision.
<!-- guide:end -->

## With this plugin

This skill builds shapes only; it does not run CFD. Step 1 of the guide is in the [project skill](../project/SKILL.md); use that first if the project is missing or its variables change.

1. List the features that must not change in the user's words, and match each one to `geometry.py`. Ask about any you cannot match. Record them in `criteria.md` and `PLAN.md`.
2. Ask with `ask_user` for any `TBD` in the Candidates section of `criteria.md` that this step needs.
3. Propose the locked features, the variables and a table of candidates with a reason for each. Take the values from `recommend_designs`, which gives up to 5 at a time and names its sampling method; add your own only if the user asks. Wait for a yes.
4. Give [cad-prompt.md](../project/cad-prompt.md) to a `cad_designer` agent (Agent 1), started without the conversation history. Include this in its task: mark locked lines in `geometry.py` with `# LOCKED`, and build each candidate with `preview_geometry`. The preview folder is overwritten each time, so copy `model.step`, `preview.svg` and `design.json` to `candidates/<set>/<letter>/` before the next one.
5. Report every candidate, including any that failed to build, with pictures, variables, size and volume. Do not rank them by performance before CFD.
6. Let the user choose, then pass the chosen variables to the optimize-design skill.

A candidate that needs a different `geometry.py` belongs in its own project folder.
