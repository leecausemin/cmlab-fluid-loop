---
name: report-results
description: Summarize recorded designs as tables, figures and slide-ready findings. Use when the user asks for a progress report, result figures or presentation material.
---

# Report results

**Read first:** [common rules](../../references/common-rules.md).

<!-- guide:start -->
Report actual artifacts, decision evidence, open questions, and the next step.
<!-- guide:end -->

## With this plugin

1. Call `list_designs` with the absolute project path. Use only recorded values. `reports/` has a short report for each design.
2. Start with the goal, the baseline and the best feasible design.
3. Prepare:
   - a table of designs with variables, metrics, convergence and feasibility;
   - a plot of the objective against design ID, with the best value so far;
   - plots of the objective against each variable; and
   - geometry or flow images of the baseline and best design, if they exist.
4. Put units on every axis and column. Use the same scale when comparing images.
5. Show failed and unconverged runs. State how many there were.
6. Keep CFD and experimental values in separate columns and show the difference between them.
7. Separate what was measured, what was simulated and what is an interpretation.

Mock results are synthetic. Label every mock table and figure "SYNTHETIC - NOT CFD", never mix them with real results, and never present them as research findings.
