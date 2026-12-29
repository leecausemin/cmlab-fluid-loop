<!-- guide:start -->
# Fluent preparation and numerical verification

Read for a Fluent handoff, execution, or review of CFD evidence in an optimization study. For results review, use the verification section and any applicable study criteria. Do not start new runs or repeat intake.

## Handoff

Use the current study's inputs from the user or their designated CFD lead. Ask only for missing or conflicting items needed for this case. Collect them at handoff or submission unless one item blocks an earlier decision.

- **Geometry and domain.** Establish the geometry revision, configuration, units, domain definition, and any applicable reference quantities. If dimensions are given as ratios, confirm their reference and how they apply across candidates.
- **Mesh.** Establish the representation, local resolution, minimum resolvable features, and mesh quality requirements as applicable. When thickness matters, obtain the physical thickness and modeling limits separately. Do not derive either from domain size alone.
- **Operating conditions.** Obtain the relevant physical properties, boundary and initial conditions, solver settings, convergence and result acceptance criteria, and permitted numerical adjustments.

Use the requested format if compatible. Otherwise select a format the receiving tool can import, such as STEP for geometry or a supported mesh format for mesh transfer. Provide the accessible artifact path, format, units, coordinate frame, revision, case key, geometry checks, applicable settings, required outputs, and open items. Mark incomplete handoffs as drafts. Do not create redundant exports.

## Transfer geometry or mesh

1. Match the candidate and CAD revision to the [CAD inspection](../../project/references/cad.md#release-a-revision). Identify the analysis geometry, physical scale, and intended fluid regions. Confirm whether the supplied model already includes the fluid domain before creating one.
2. **CAD input.** Confirm the active reader and release. A [Workbench-supported format](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ref_cad/cadFileFormatSupport.html) such as STEP or SAT may require a compatible geometry import or conversion step before [Fluent Meshing](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/flu_ug/tgd_user_workflow_guided_tasks_import.html). Check the imported dimensions and body count. If the reader cannot load the file, request a supported export or use the team's verified conversion route.
3. **Meshing.** For clean, closed geometry use the appropriate watertight workflow. If repair is needed, use a supported repair workflow and verify that it preserved protected features and intentional openings. Inspect surface mesh, boundary labels, fluid regions, applicable layers, and volume mesh in order. With an existing surface mesh, start from that stage. With a verified Fluent volume mesh, read the mesh directly and skip regeneration.
4. **Solver import.** Confirm a known dimension in solver units after transfer. Avoid a second scale conversion. Map each boundary to its intended function using its label and location. A revised CAD export can split or rename faces. Check zone assignments before applying the case settings.
<!-- guide:end -->

The rest of this guide, on running, verifying and reporting, is in [fluent-run.md](../../optimize-design/references/fluent-run.md).
