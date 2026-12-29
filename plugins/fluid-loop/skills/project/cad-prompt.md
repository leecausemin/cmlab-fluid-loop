# CAD task (Agent 1)

Replace every `{field}` before sending. Write "none" if a field does not apply.

- **Project folder (absolute path):** {project_dir}
- **Task:** {task}
- **CAD guide, cad.md (absolute path):** {guide}
- **CAD tool to use, AutoCAD, Inventor or CadQuery draft:** {cad_tool}
- **Example geometry.py (absolute path):** {example}
- **Reference pictures or CAD files:** {references}
- **Features that must not change:** {locked}
- **Axes, what x, y and z mean, and the flow direction:** {axes}
- **Shapes to check, with variables and units:** {shapes_to_check}

## Steps

1. Read the plan, configuration, criteria, guide and example.
2. Write or change `geometry.py` so that it matches the plan and the axes above.
3. Call `preview_geometry` for each shape to check, one at a time. Fix coding errors yourself.
4. Do the checks under "Release a revision" in the CAD guide that apply, and say which could not be done.
5. Build the middle design last, so that `preview/preview.svg` shows it.

## Report

Return the file written, a one-paragraph description of the shape, the fixed dimensions with their sources, the axes used, whether the shape already includes the angle of attack so that CFD does not apply it twice, each checked shape with its result, expected size, actual size and volume, anything that failed or was not checked, any change to the plan that you suggest, and, for a CadQuery draft, the parameters and construction steps for an AutoCAD or Inventor operator.
