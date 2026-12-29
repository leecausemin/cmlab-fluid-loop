# Criteria

The agent copies this file to `projects/<name>/criteria.md` and fills it in there. The team decides every value.
`TBD` means undecided: the agent must ask, and must not guess or use a default.
Replace `TBD` with the value, its unit and who gave it.
Take the convergence values from the project's `CFD_GUIDE.md` if it exists. Without it they stay `TBD`.
Lines marked (CFD owner's general rule) apply to every device unless the user or the CFD owner changes them.

## Candidates (owner: CAD workflow)

- Features that must not change: TBD
- Number of candidates: TBD
- Minimum thickness and other fabrication limits: TBD
- How different candidates must be from each other: TBD
- How to choose which candidates go to CFD: TBD

## Convergence (owner: CFD)

- Solver tool and version: TBD
- Reviewed starting case: TBD
- Residual targets: TBD
- Quantities that must become steady, and within what tolerance: TBD
- How often to check, and maximum iterations: TBD
- Mass balance tolerance: TBD
- Mesh quality limits: no negative volumes (CFD owner's general rule). Numerical limits: TBD
- Domain size, relative to the device: TBD
- Mesh independence, when needed: TBD
- Settings the agent may change: only what the failure needs, such as local mesh size or first layer height (CFD owner's general rule). Other settings: TBD
- Settings the agent must not change: the shape, the physical conditions, and steady to transient without the user's approval (CFD owner's general rule)
- Order to check: logs, then mesh quality, units and shape, then boundary conditions, material and settings (CFD owner's general rule)
- Maximum number of corrections: 3 (CFD owner's general rule). Time per trial: TBD

## Experiments (owner: experiments)

- Measured quantities and units: TBD
- Test conditions to record: TBD
- Number of repeats: TBD
- Difference between CFD and experiment that is acceptable, decided before comparing: TBD
- What to do when the difference is larger: analyze the likely causes and check them before new designs. When it is smaller, no cause analysis (project owner's rule)
- When to stop the design-experiment loop: TBD
