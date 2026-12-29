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

> Early prototype. The Ansys Fluent run is written but has not been tested with a real Fluent yet.

## Install

**1. Install the required programs** (skip any you already have).
You also need [Codex](https://developers.openai.com/codex).

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
```

**2. Add the plugin.** Open a new PowerShell window and run:

```powershell
codex.cmd plugin marketplace add leecausemin/cmlab-fluid-loop
codex.cmd plugin add fluid-loop@cm-lab
```

On macOS or Linux, type `codex` instead of `codex.cmd`.

**3. Set it up once per computer.** Restart Codex, open the folder you want to
work in, trust it when asked, and type:

```text
$fluid-loop:setup
```

It asks whether to register the agents and, if it finds Inventor or AutoCAD,
whether to connect them. Then **restart Codex and open a new conversation**,
because Codex loads these only at the start.

The first start downloads Python packages and can take a few minutes. Ansys,
Inventor and AutoCAD need their own installation and license.

## Use

**1. Say what you want to design.** Plain language is enough, in any language.

```text
$fluid-loop:project I want to design a small glider that flies as far as possible.
```

**2. Answer the questions**, starting with a name for the project. Pick an option or type your own value. Leave a
question empty if you have not decided yet.

**3. Keep talking normally**, for example "looks good" or "make the wing wider".
You do not need to edit any files.

**4. Come back later** with the name of your study:

```text
$fluid-loop:continue-project my-glider
```

**5. Add test results** by giving the folder that holds them. The original files
are not changed.

```text
$fluid-loop:add-experiment my-glider C:\data\glider-test
```

**Already have test results?** You can start from them without a project or CFD:

```text
$fluid-loop:add-experiment I have test results in C:\data\old-tests. Start a new project from them.
```

It asks for the name, goal and ranges, then recommends the next shape to make.
It needs at least five different shapes with their dimensions.

| Other tasks | Command |
|---|---|
| Suggest several shapes | `$fluid-loop:propose-candidates <name>` |
| Prepare the CFD | `$fluid-loop:prepare-cfd <name>` |
| Choose the next design | `$fluid-loop:optimize-design <name>` |
| Summarize the results | `$fluid-loop:report-results <name>` |

Everything is saved in `projects/<name>/` inside your work folder.
