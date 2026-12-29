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

**1. Install the required programs** (skip any you already have).
You also need [Codex](https://developers.openai.com/codex).

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
```

**2. Set up Fluid Loop.** Close Codex, open a new terminal and run this once per
computer. It installs the plugin and registers its five agents in
`~/.codex/agents/`.

```powershell
uvx --refresh --from git+https://github.com/leecausemin/cmlab-fluid-loop fluid-loop setup
```

**3. Open Codex** in the folder you want to work in and trust it when asked.

To update, run the same command again. To check your setup, type
`$fluid-loop:setup` in Codex.

The plugin's first start downloads Python packages and can take a few minutes.
Ansys, Inventor and AutoCAD need their own installation and license.

## Use

**1. Say what you want to design.** Plain language is enough, in any language.

```text
$fluid-loop:project I want to design a small glider that flies as far as possible.
```

**2. Answer the questions.** Pick an option or type your own value. Leave a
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

| Other tasks | Command |
|---|---|
| Suggest several shapes | `$fluid-loop:propose-candidates <name>` |
| Prepare the CFD | `$fluid-loop:prepare-cfd <name>` |
| Choose the next design | `$fluid-loop:optimize-design <name>` |
| Summarize the results | `$fluid-loop:report-results <name>` |

Everything is saved in `projects/<name>/` inside your work folder.
