# AutoCAD and Inventor for shape optimization

Use this guide when an optimization study needs editable geometry or CAD verification. Keep the user's originals intact. Work on a named candidate revision.

## Choose a route

| Starting point or deliverable | Preferred workflow |
|---|---|
| 2D precursor or fabrication drawing | AutoCAD. Preserve the editable DWG and supply DXF when requested. |
| Repeated changes to 3D dimensions or features | Inventor. Drive an IPT part or the relevant parts of an IAM assembly with named parameters. |
| Existing editable model | Stay in its native application if it supports the requested changes. A simple solid may stay in AutoCAD. |
| Concept or scan | Establish scale, reference planes and protected geometry first. Reconstruct only the surfaces or sections needed for the design and flag uncertain regions. |

Honor the user's tool choice. Do not require both applications for every case. Check whether the connected interface can edit, rebuild, export, and reopen the model. If access ends at a particular step, give the next operator the parameters and construction sequence. Identify which files actually exist.

## AutoCAD — profiles and simple solids

1. Confirm the drawing, model space, axes, and a known reference dimension. Check [insertion units](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Core/files/GUID-A58A87BB-482B-4042-A00A-EEF55A2B4FD8.htm) when inserting geometry. Recheck the dimension after import.
2. Separate fixed geometry, editable outlines, internal cuts, and construction lines. Modify only permitted features. Close the intended profile loops and check gaps, overlapping segments, and self-intersections. Preserve intentional openings.
3. For a flat deliverable, verify the DWG or DXF and stop. If a 3D state is required, establish how the pattern becomes that state. Do not silently extrude a drawing when its final shape depends on an unspecified assembly or forming step.
4. For a suitable solid, use planar regions and subtract inner cutouts. Use [EXTRUDE or LOFT](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-44020C98-A94C-42C9-976B-D032FEF014E6.htm) in solid mode with the specified sections or thickness. If the receiver supports SAT, use [ACISOUT](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Core/files/GUID-2C08F928-710D-4E3D-B02C-EDFF67C28809.htm) on the intended bodies. Verify the exported body count because unsupported entities may be omitted.

## Inventor — parametric 3D candidates

1. Establish the part or assembly revision and the intended configuration. For editable 2D source geometry, [import selected DWG or DXF layers into a sketch](https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-541DB455-8FC7-4CEC-BC4C-E270864217E4.htm). Verify the sketch scale and constraints before building features.
2. Anchor protected interfaces to reference geometry. Map each free variable to a named driving dimension or feature. Record its units and dependencies. For API operations, check [Inventor database units](https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-API/files/UnitsTypeEnum.htm) before assigning numeric values. Lengths use centimeters and angles use radians in database units.
3. Apply the candidate's parameters, rebuild, and inspect failed features, constraints, and interference. If an authorized iLogic rule measures or exports within the same rule, [write parameter changes and update the model](https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-iLogic/files/GUID-622DED58-5CCB-423C-89E6-57ABBEB139A5.htm) first. Never export the last successful shape under a failed candidate's ID.
4. Save the editable model and its required component links. When the receiving workflow supports STEP, export the intended bodies through the [STEP translator](https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-API/files/TranslatorAddIn5_Sample.htm). Reopen the exchange file independently of the source model.

## Release a revision

Compare the reopened file with the design record. Check units, frame, body count, bounding dimensions, protected interfaces and tolerances. For solids check closure, manifold topology and volume. For surfaces check intended openings, normals and connectivity. Inspect interference, gaps and self-intersections relevant to the design.

Record the candidate ID, CAD revision, parameter values, native file, exchange file if needed, a scale check, and inspection findings. Trace any solver simplifications to the same revision. If a required check fails, repair only free geometry and verify again. If unresolved, mark the handoff incomplete and withhold submission.

For CFD, follow [Fluent geometry import and execution](fluent.md). A native model, an exchange file, a mesh, and a solved case are distinct deliverables.
