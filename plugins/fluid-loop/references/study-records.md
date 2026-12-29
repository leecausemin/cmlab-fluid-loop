<!-- guide:start -->
# Study records and recovery

Use this guide to record decisions, hand off analyses, and resume a study. For discussion or chat-only dry runs, keep state in the conversation without creating files or reserving IDs.

## Locations and ownership

- **Scratch files.** For requested work that needs scratch files, use a unique subfolder of the operating system's temporary directory. Remove only the scratch files created for that work when finished. Never rely on temporary files for a handoff, a live job, or recovery.
- **Persistent work.** Use the user's designated output folder. If unknown, ask before writing deliverables or study records. Honor an explicit record path or ID. Otherwise choose a short tag and the next unused three-digit number. Keep the study record under `<output_folder>/<study_id>/` using the team's agreed format. Never overwrite another study. Keep artifact paths relative to the record when practical.

These instructions describe the record and review process. The team or its connected framework handles storage, validation, and coordination between submitters. When several people share a study, identify who will submit each case. Documentation alone cannot enforce exclusive access.

## Field definitions

Use this page as the single source of allowed values. Keep solver execution, numerical quality, and design compliance independent. Test progress and design decisions have their own fields.

| Field | Allowed values | Meaning |
|---|---|---|
| `cases[].status` | See [Recording a solver attempt](#recording-a-solver-attempt) | Execution lifecycle only. A timeout is unresolved. |
| `cases[].quality.verdict` | `unknown`, `accepted`, `rejected` | Numerical quality for the specified purpose. Only a completed case may receive a definitive verdict. Its status stays `completed`. |
| `candidates[].requirement_checks[].verdict` | `unknown`, `pass`, `fail` | One mandatory requirement for one candidate revision and conditions version. Never derive it from job state or numerical acceptance alone. |
| `trials[].status` | See [Physical trials](#physical-trials) | Physical test progress. Completing a trial does not guarantee usable measurements. |
| `decisions[].outcome` | See [Design decisions](#design-decisions) | The chosen action for the identified candidate, group, or study. This field carries no execution authority. |

Give each mandatory requirement a unique `requirement_id` within its protocol. For every candidate evaluated in that version, include one check per requirement, initially `unknown`. Use an empty list if there are none. Each check or quality assessment carries a `reason` and an `evidence` array of source identifiers or paths. A definitive verdict requires both. Exclude confirmed violations. If a criterion cannot be checked, record what is missing.

### Physical trials

Start a scheduled test as `planned`. Use `running` once the test begins, `completed` when the test procedure finishes, `failed` when a confirmed execution problem prevents completion, and `cancelled` when the team intentionally calls it off. If a finished trial is excluded, keep its status and measurements and add `exclusion_reason`. Repeat tests receive new trial IDs. Do not infer failure from missing data.

### Design decisions

Identify the subject in `subject` using the relevant candidate and CAD revision, a list of candidates, or the study ID. Use one outcome per decision.

- `pending` — no decision has been made.
- `advance` — move the identified design to the named next stage.
- `exclude` — remove the identified design from consideration under the current criteria.
- `iterate` — generate a revised candidate or another batch.
- `request_evidence` — defer judgment and identify the specific missing observation or analysis.
- `stop` — end the current search under a stated stopping condition. Record whether the target was reached.

Record the reason, supporting case keys or trial IDs, and next action. Use separate decisions when different candidates need different actions. Preserve earlier decisions when new evidence changes the outcome.

## Identity and versioning

- `schema_version` identifies the record format. `conditions_version` identifies an immutable study protocol. Append a version when objectives, fixed requirements, evaluation rules, operating protocol, or numerical acceptance rules change. Preserve prior evidence and record which comparisons remain valid. Never relabel old results to match the active version.
- Within a study, a candidate's geometry is identified by `candidate_id` and `cad_rev`. Increment `cad_rev` when the geometry of that candidate changes. Give each operating point, analysis, or planned refinement level its own `case_id` under the applicable protocol. Increment `attempt` for a confirmed numerical retry of the same case. Each new attempt gets its own submission ID.
- Keep case keys unique. Trials and decisions inherit the enclosing study ID and carry their own conditions version. Give each trial a unique ID. Store full case keys in `decisions[].case_keys` and trial IDs in `trial_ids`. Link the evidence used, including the original versions. Map older or imported records only when their original conditions and identity can be established. Otherwise keep them unmatched.

When the team tracks a record's `revision`, check it before updating the record. If it has changed, reconcile the other contributor's work first.

## Recording a solver attempt

| Status | When to record it |
|---|---|
| `draft` | Inputs or geometry checks are still incomplete. |
| `ready` | Geometry and inputs are verified. The case is prepared for handoff. |
| `submitting` | Before an authorized submission, check for overlapping work, identify the submitter, and record the full case key, request, and unique `submission_id`. Verify that the record is available for recovery. |
| `submitted` | The solver acknowledged the job. Record its actual job ID and any available tracking information. |
| `completed` | The solver finished the requested run and returned outputs. Link them to the matching attempt. Leave quality unknown until reviewed. A synchronous tool can return results directly. |
| `failed` | The solver confirmed execution failure. Preserve the reason and supporting evidence. |
| `cancelled` | The team withdrew the attempt before dispatch or confirmed that a queued or running job was intentionally stopped. Record the reason and confirmation. |

Use the submission ID as a searchable label or idempotency key if the connected tool supports it. Keep unresolved jobs in the checkpoint. An ambiguous response or timeout does not establish failure.

### Cancelling a solver attempt

1. Match the attempt to the user's request or an agreed budget stop rule. Record the reason in `cases[].cancellation_reason` and block further dispatch of that attempt. If no submission was sent or is in flight, record the withdrawal immediately.
2. For a potentially active job, verify its identity before requesting cancellation. Keep the last known status, pending submission ID, and committed cost until the solver, scheduler, or designated submitter confirms the outcome. A request acknowledgement or timeout alone leaves the job unresolved. If the run finished or failed first, record that actual outcome.
3. On confirmed withdrawal or cancellation, set `status` to `cancelled` and record the confirmation source in `cases[].cancellation_evidence`. Clear the pending submission, account for incurred costs, and release only the unused commitment. Keep `quality.verdict` at `unknown`. Preserve partial outputs for diagnosis and exclude them from ranking.

## Check the record at handoff

- Verify that the study ID, conditions version, candidate, revision and case or trial references resolve to the original records. Check for duplicate full case keys, submission IDs, and trial IDs within the study.
- Match every mandatory requirement to one check for the applicable candidate revision and conditions version. Flag unsupported verdicts. Verify that decision evidence refers to the same subject and applicable conditions.
- Compare pending submissions with the checkpoint and committed costs. Resolve mismatches before dispatch. Preserve the source and flag an unresolved link instead of guessing its value.

## Resume and reconcile

1. Locate the study record by path or ID. If it is missing or ambiguous, ask for the correct record. Check the active conditions, CAD revisions, remaining budget, and next step.
2. Compare the checkpoint with every pending case. Query the connected tool using the job or submission ID, or ask the designated submitter to confirm the state. If found, continue tracking the original job. If unresolved, withhold resubmission and continue independent work.
3. Resolve outstanding cancellation requests using [Cancelling a solver attempt](#cancelling-a-solver-attempt). Never automatically retry a cancelled attempt. An authorized rerun with available budget gets a new attempt number and submission ID, as does a permitted retry after failure or numerical rejection.
4. For an interrupted submission with no cancellation request, return to `ready` with the same submission ID only after confirming the prior submitter has stopped and no request was sent or remains in flight.
5. Save the current status, decision evidence, pending work, and next step at each handoff or pause. Never invent missing identifiers, results, or approvals.

## Optional record example

The example below illustrates how a team using `study.json` can link a draft case, a candidate, and a planned trial. The same fields can be recorded in Markdown or mapped to the team's existing study format. Use only applicable fields and replace illustrative values with the current study's inputs. The example grants no execution authority.

```json
{
  "schema_version": 2, "revision": 0,
  "study_id": "STUDY-001",
  "conditions": [{
    "conditions_version": 1, "sources": [], "requirements": [
      {"requirement_id": "R1", "description": "Replace with a user-specified requirement"}
    ],
    "objectives": [], "decision_rules": [], "operating_protocol": {}, "acceptance": {}
  }],
  "candidates": [{
    "candidate_id": "A", "cad_rev": "r1", "generation": 1, "parent_ids": [],
    "parameters": {}, "artifacts": [], "geometry_checks": [],
    "requirement_checks": [{
      "conditions_version": 1, "requirement_id": "R1",
      "verdict": "unknown", "reason": "Awaiting evidence", "evidence": []
    }]
  }],
  "cases": [{
    "key": {
      "study_id": "STUDY-001", "conditions_version": 1, "generation": 1,
      "candidate_id": "A", "cad_rev": "r1", "case_id": "C1", "attempt": 1
    },
    "submission_id": null, "status": "draft",
    "cancellation_reason": null, "cancellation_evidence": null,
    "quality": {"verdict": "unknown", "reason": "", "evidence": []},
    "request": {
      "solver": "Ansys Fluent", "analysis": "CFD", "configuration": null,
      "execution_route": null, "release": null,
      "cad": {}, "materials": {}, "mass_properties": {}, "mesh": {},
      "flow": {}, "domain": {}, "references": {},
      "outputs": [], "acceptance": {}, "budget": {}
    },
    "result": null
  }],
  "trials": [{
    "trial_id": "T1", "conditions_version": 1, "candidate_id": "A",
    "cad_rev": "r1", "specimen_id": null, "status": "planned",
    "test_conditions": {}, "measurements": [], "sources": [], "exclusion_reason": null
  }],
  "decisions": [{
    "conditions_version": 1, "generation": 1, "case_keys": [], "trial_ids": [],
    "subject": {"candidate_id": "A", "cad_rev": "r1"},
    "outcome": "pending", "reason": null, "sampling_plan": {}, "next_action": null
  }],
  "budget": {"limits": {}, "used": {}, "committed": {}, "reserved": {}},
  "checkpoint": {
    "conditions_version": 1, "generation": 1, "last_completed_step": null,
    "pending_submission_ids": [], "missing_inputs": [], "next_action": null
  }
}
```

Record source roles, scale, transformations, and assumptions in the applicable protocol. Keep each request's acceptance settings consistent with its conditions version. Track settings, quality evidence, metrics with units, sources, costs, and limitations in the result. Preserve failures and exclusions. Update the budget and next action after each generation and before pausing. Keep unresolved jobs' costs committed.
<!-- guide:end -->

## With this plugin

The designated output folder is `projects/<name>/`, and `<name>` is the `study_id`. Agent 0 keeps the record in `study.json`, using the fields and allowed values in this file. The other agents report to Agent 0 and do not edit it.

| Guide | In this plugin |
|---|---|
| `conditions[]` | from `PLAN.md`, `config.yaml` and `criteria.md`; add a version when one of the listed rules changes |
| `candidates[]` | one entry per set of variables; `artifacts` links to `runs/<design_id>/` or `candidates/` |
| `cad_rev` | changes when the candidate's geometry changes. The tools refuse a changed `geometry.py` after completed designs, so continue in a new project folder and link the old study |
| `cases[]` | one entry per run; use the `design_id` as the job ID. Running a failed design again gives a new `design_id` and a new `attempt` |
| `cases[].status` | tool state `queued` or `running` is `submitted`; `completed` and `failed` are the same |
| `cases[].quality.verdict` | the tool's `converged` flag is evidence, not a verdict. Always `unknown` for `mock` |
| `requirement_checks[]` | the tool's `feasible` and `constraint_violations` are evidence. Always `unknown` for `mock` |
| `trials[]` | `experiments/<number>/`; link to `record.md` |
| `decisions[]` | the choice after each batch, with **observation, hypothesis, geometry change, evidence needed** in `reason` |
| `budget` | `max_designs` and any limits the user approved |

Files in `runs/` are written only by the tools. If `study.json` and `runs/` disagree, trust `runs/` and correct `study.json`.
