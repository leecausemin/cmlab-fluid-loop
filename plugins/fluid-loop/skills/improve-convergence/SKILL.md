---
name: improve-convergence
description: Improve the convergence of a CFD case for one fixed shape by reading logs, listing possible changes and testing them in order. Use when a baseline case diverges or converges poorly, before an optimization. For a single failed design, use diagnose-cfd.
---

# Improve convergence

**Read first:** [common rules](../../references/common-rules.md).

Find solver, mesh and domain settings that converge for one fixed shape. The result is a proposed baseline case, which the CFD owner approves.

The `cfd_setup` agent (Agent 2) reads the logs and runs the trials. You settle the points below with the user, then fill in [../prepare-cfd/cfd-setup-prompt.md](../prepare-cfd/cfd-setup-prompt.md), give this skill's path in its task so that it reads the Loop, Records and Rules sections, start it without the conversation history, and check what it reports. The CFD owner's rules in [cfd-owner-recovery.md](../diagnose-cfd/references/cfd-owner-recovery.md) come first, with the targets in the project's `criteria.md` and `CFD_GUIDE.md`. Also use the Convergence and Recovery checks in [fluent-run.md](../optimize-design/references/fluent-run.md).

## Before starting

1. Read the project's `criteria.md`. If it is missing, copy `examples/criteria.example.md` from this plugin.
2. These must be decided before any trial runs: the solver tool, starting case, convergence targets, settings the agent may change, and maximum number of trials. If one is `TBD`, ask for it. Until then you may read logs and propose changes, but not run them.
3. Confirm that the solver tool is available. The fluid-loop tools cannot run convergence trials yet, and the `mock` solver cannot be used for this. Without a real solver tool, stop after the list of proposed changes.
4. Get approval for the number of trials before using licenses.

## Loop

1. **Read the log.** Find where trouble first appears: the iteration, equation and, if available, the location in the mesh.
2. **List changes** that could help, using only settings the agent may change. Give the evidence, the expected effect and the cost of each. Follow the order in `criteria.md`; if it is `TBD`, propose an order and ask.
3. **Test one change at a time** on a copy of the case. Never overwrite the starting case or an earlier trial.
4. **Record** the trial before starting the next one.
5. **Compare** it with the targets. Keep a change only if it helped; otherwise go back to the last good case.

Stop when every target is met, the trials are used up, the list is empty, or the next change is not allowed.

## Records

Keep each study in `convergence/<number>/`, with one folder per trial for its case and log, and a `log.md` table:

| Trial | Based on | Change | Evidence | Outcome | Targets met | Kept |
|---|---|---|---|---|---|---|

## Finish

Report whether every target was met, with the values, the settings that changed from the starting case, the trials that failed, and what is still uncertain. Ask the CFD owner to approve the case. Only then does it become the baseline for optimization, and `CFD_SETUP.md` is updated to match.

## Rules

- Never loosen a target, change the shape or change a forbidden setting to make a run converge.
- A converged run is not automatically accurate. Say whether mesh and domain size were checked.
- Do not use this skill in the middle of an optimization. If the baseline changes, earlier designs must be run again before they can be compared.
