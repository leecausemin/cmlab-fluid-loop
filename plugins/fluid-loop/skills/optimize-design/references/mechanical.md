# Mechanical (FEA) guide

FEA is not part of the automated loop yet. Use this as a checklist when it is added.

- Use a reviewed baseline model and change only the geometry and the mapped loads.
- Record the source of every material property and thickness.
- Check supports and contacts: the model must not move freely or be over-constrained.
- If loads come from CFD, record the design ID and compare total force before and after mapping.
- Use large-deflection analysis when displacements are not small compared with the structure's thickness.
- Check mesh sensitivity where stress is reported. Stress at a sharp corner may never converge.
- Compare reaction forces with the applied loads.
