# Fluid Loop

A Codex plugin that connects shape design, CFD, optimization and experiments
for fluidic devices.

```text
shape -> CFD -> optimization -> fabrication and test
  ^                                      |
  +---------- measured results ----------+
```

You set the goal, size, variables and ranges, and approve each design. Bayesian
optimization recommends the next one, and test results feed back into it.

> Early prototype. The Ansys Fluent connection is not implemented yet.

## Install

Requires [Codex](https://developers.openai.com/codex), Git and
[uv](https://docs.astral.sh/uv/).

```powershell
codex.cmd plugin marketplace add leecausemin/cmlab-fluid-loop
codex.cmd plugin add fluid-loop@cm-lab
```

Restart Codex, open your work folder and run `$fluid-loop:setup` once.

## Use

| Task | Command |
|---|---|
| Start a study | `$fluid-loop:project` |
| Continue a study | `$fluid-loop:continue-project <name>` |
| Prepare the CFD | `$fluid-loop:prepare-cfd <name>` |
| Choose the next design | `$fluid-loop:optimize-design <name>` |
| Add test results | `$fluid-loop:add-experiment <name>` |

Studies are saved in `projects/<name>/` inside your work folder.
Ansys, Inventor and AutoCAD need their own installation and license.
