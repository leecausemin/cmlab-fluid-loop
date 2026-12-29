# Analyst task (Agent 4)

Replace every `{field}` before sending. Write "none" if a field does not apply.

- **Project folder (absolute path):** {project_dir}
- **Experiment folder (absolute path):** {experiment_dir}
- **What the user said, word for word:** {user_words}
- **Source files:** {sources}
- **Design ID, if known:** {design_id}
- **Goal of the study, with metric and unit:** {goal}
- **Decided experiment criteria:** {criteria}
- **Earlier experiments to compare with:** {earlier_experiments}

## Steps

1. Write `record.md` first, so that no measurement is lost: design ID, test date (never assume it was today), who tested it, conditions, dimensions as built, every repeat with units, observations and source files.
2. Match the tested part to a design with `list_designs`, then read its CFD values with `get_result`. If there is no certain match, leave it `unmatched` and skip the comparison.
3. Write `analysis.md`:
   - **Summary:** what happened, in two or three plain sentences
   - **Measured:** mean, spread and number of repeats for each quantity
   - **CFD against experiment:** both values, the difference and its percentage, or why they cannot be compared. Then call it `small`, `large` or `not decided`:
     - `small`: within the allowed difference in the criteria, or within the spread of the repeats
     - `large`: beyond both, or the tests put the designs in a different order from CFD by more than the spread
     - `not decided`: the allowed difference is `TBD` and the difference is beyond the spread, or there are no repeats to judge by
   - **Why they differ:** only for a `large` difference. Give the two or three most likely causes, most likely first. Consider measurement, fabrication, test conditions, CFD setup and missing physics. For each, give the evidence for and against in this data, whether it would push the value in the observed direction, and the smallest check that would confirm it. Label each as a hypothesis. For a `small` or `not decided` difference, write "No cause analysis" and nothing more.
   - **Compared with earlier experiments:** whether the order of the designs in the tests matches the order in CFD
   - **Feedback for the next design:** which variables to explore, in which direction, and the evidence. Say so if the data do not support any direction.
   - **Missing information:** only what would change the conclusion

## Report

Return both file paths, the measured values, the design ID, the comparison with `small`, `large` or `not decided`, the likely causes if it is large, the feedback and the missing information.
