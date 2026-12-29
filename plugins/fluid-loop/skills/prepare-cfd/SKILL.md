---
name: prepare-cfd
description: Prepare the CFD setup for a finished CAD shape, including domain, mesh, boundary conditions and convergence criteria. Use after the shape has been approved and before optimization, or when the user or CFD owner wants to change the CFD setup.
---

# Prepare the CFD setup

**Read first:** [common rules](../../references/common-rules.md).

The `cfd_setup` agent (Agent 2) writes `CFD_SETUP.md`. You, the main agent, check it and talk to the user.

## Steps

1. Read the project's `PLAN.md`, `config.yaml` and `criteria.md`. If the shape does not exist or has not been checked, go back to the project skill.
2. Fill in every field of [cfd-setup-prompt.md](cfd-setup-prompt.md) and give it to a `cfd_setup` agent, started without the conversation history. The project's `CFD_GUIDE.md` comes first, then the CFD owner's advice in [cfd-owner-setup.md](references/cfd-owner-setup.md), then the CFD guide [fluent-setup.md](references/fluent-setup.md).
3. Check the result: the axes must match `PLAN.md`, the angle of attack must be applied only once, it must calculate every metric in `config.yaml`, and it must not present a proposal as decided.
4. Tell the user the setup in a few plain sentences, the main risks, and the questions for the CFD owner as text that can be forwarded.
5. Record decided values in `criteria.md` with who decided them. Change the status in `CFD_SETUP.md` to `APPROVED by <name>` only when the user says that the CFD owner has approved it.
6. To run in Fluent on this computer, after the approval: copy the approved `solver_options` from `CFD_SETUP.md` into `config.yaml` unchanged, set `solver: fluent`, and call `check_project`. It lists every value that is missing and whether Fluent was found. Ask the CFD owner for a missing value; never fill it in yourself. Then propose one trial design before the loop, so that the CFD owner can open `runs/<id>/result.cas.h5` and compare it with their own case.
7. If a real case then diverges or converges poorly, use the improve-convergence skill.

## What the built-in Fluent run covers

`submit_design` with `solver: fluent` runs one steady, incompressible flow around one solid, laminar or SST k-omega, with the air entering along +x and forces on the whole surface. It uses PyFluent directly. For anything else, such as transient flow, heat, moving parts or several bodies, say that it is not covered and use the CFD owner's own route. It was written for Fluent 2024 R2 to 2026 R1 and has been tested only against a stand-in, so treat the first real run as a check of the tool and tell the user so.

## Rules

- With the `mock` solver, a draft is enough to continue, because the setup is not used. Say so.
- With a real solver, do not start the optimization until the setup is approved.
- If the setup changes after designs have been completed, earlier designs must be run again before they can be compared. Say so before changing it.
