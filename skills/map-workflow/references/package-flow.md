# Package flow

**Problem** Long jobs get interrupted, fixes drift, a tool silently "corrects" a design fault, two sessions break one Unity project.
**Cause** Two sources of truth for geometry; hidden state; questions asked late.
**Fix**
Layout of a package: design files + one brief (steps, checks, stop reasons) + one report.
1. Before step 1: Unity answers, Play mode off, `git status` clean (commit user changes after asking), every named file exists and parses. Ask ALL foreseeable questions in one message, each with options and one recommendation.
2. Heavy geometry is computed outside the engine (files); the engine side only imports. A misfit is reported with id, place and cause, and the work stops; it is not corrected silently.
3. Before replacing an object, verify it is the expected old one (stable id and counts). Equal vertex and triangle counts alone do not prove it was already done.
4. One commit per step. Code and materials first, one rebuild at the end. Tag before a risky package.
5. Small reversible choices: take one, note it in the report. Stop only if something of the user would be lost, a file contradicts the scene, the look changes against an approved picture, or a fix failed twice.
6. Session ends early: the next one reads `git log` and continues at the first step without a commit.
7. Report: done, failed checks with cause, own decisions, open points, screenshots, FPS only if measured.

**Unity cautions**
- Never two sessions in one Unity project.
- Wait until compiling is finished and did not fail before calling new code.
- Values not declared in a shader's `Properties` are not saved.

**Script** none.
**Check** Re-running an import reports "no change"; `git status` clean afterwards.
**Tried and failed**
- Only comparing vertex/index counts to decide "already applied".
- Letting the importer fix a mismatch quietly: the design fault stayed hidden.
**Status** tested only in the source project.
