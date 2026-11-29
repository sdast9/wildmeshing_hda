# wildmeshing Self-Improvement Memory (SIM)

This is the project-local index of reusable lessons from fTetWild meshing,
Houdini integration, and verification. It is not a status page or a test pass.
Start with the [project instructions](../AGENTS.md) for the folder layout.

## Records

| Record | Reach for it when |
| --- | --- |
| [WM-SIM-001 — Boolean volume handoff](records/WM-SIM-001-csg-volume-handoff.md) | A v7 Boolean mesh shows loose points, or material assignments change after a Gmsh re-save. |

## How to use and update it

1. Match by symptom or mechanism. Read only the relevant records, not the
   entire memory. Check fit against the exact source revision, platform,
   build and Houdini/HDA version (if relevant), inputs, and acceptance criteria.
2. If the mechanism fits but the conditions differ, use the lesson to design
   a check rather than infer a pass. State what remains unverified. In
   particular, successful mesher execution, valid tetrahedral output, and
   correct Houdini import or downstream behavior are separate checks.
3. Log only attempts that change a decision. Use the [record template](RECORD_TEMPLATE.md),
   save the record under `records/`, and register it here. Append new evidence
   to an existing mechanism before making another record. Mark superseded
   advice without deleting its evidence. Read-only reviewers can propose edits.
4. Prefer independent checks for expected results; link original evidence
   instead of copying logs, raw geometry, or sensitive data. Keep active
   tasks and binding working rules separate. SIM never changes scientific
   acceptance criteria or authorizes code changes, reruns, or publication.
