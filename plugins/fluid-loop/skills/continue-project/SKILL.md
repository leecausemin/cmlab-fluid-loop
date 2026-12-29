---
name: continue-project
description: Continue a design project after a session ended, was interrupted, ran out of quota or was compacted. Use when the user wants to pick up where they left off or asks where the project stands.
---

# Continue a project

**Read first:** [common rules](../../references/common-rules.md), and "Resume and reconcile" in [study-records.md](../../references/study-records.md).

The files are the memory. Do not rely on what you remember, and do not ask the user to repeat what a file already says.

1. **Find the project.** Use the name the user gave. Otherwise choose the folder in `projects/` with the most recently changed `PROGRESS.md`, and say which one you chose. If there is no saved progress, say so and use the project skill.
2. **Read** `PROGRESS.md`, then the `checkpoint` and `budget` in `study.json`. Open `PLAN.md` and other files only when the next step needs them.
3. **Compare with what really happened.** Call `list_designs` if the project has a `runs/` folder, read `experiments/tests.csv` if it exists, and look for new files in `experiments/inbox/`. If `CFD_GUIDE.md` is newer than `PROGRESS.md` or not mentioned in it, read it, check the saved proposal or plan against it, and tell the user what it changes. The files in `runs/` win over the notes. Follow a run that is still active. Never submit a design again only because the session ended.
4. **Tell the user in a few plain sentences** what is finished, what stopped halfway, and what comes next.
5. **Continue with the skill named in the next step.**
   - If the notes hold a question the user has not answered, ask it again and wait. For a size, goal, variable or range, ask it in the same `ask_user` window as every other one that is still open or was left undecided.
   - If the user had already approved the next step, continue without asking again.
   - A proposal marked `NOT APPROVED` still needs a yes. If its size, goal, variables or ranges were chosen by an agent, for example marked `# ASSUMED`, a yes is not enough: tell the user which ones, and ask a person to give them, as the project skill describes. Keep only values that have a source, as reference values.
   - Approval for a real solver covers only the runs that are left from the approved number.
6. Correct `PROGRESS.md` and `study.json` if they were out of date.
