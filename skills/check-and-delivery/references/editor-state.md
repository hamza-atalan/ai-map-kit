# Editor state

**Problem** Values are lost; a tool takes a hand-made test value as the real one; a build changes settings files.
**Cause** Undeclared material values are not saved; unsaved marks; hidden editor state.
**Fix**
- Declare values in shader `Properties`.
- After a build restore the changed settings files.
- Before deciding the scene is broken, compare with a temporary copy.
- After a manual trial reload the saved scene.
- Mesh rewritten inside an existing asset keeps references but destroys the comparison base: measure first.
- Writing terrain heights re-snaps trees: take trees from the original data afterwards.
**Settings** Unity specific.
**Script** none.
**Check** `git status`.
**Status** tested only in the source project.
