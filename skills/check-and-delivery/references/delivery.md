# Delivery

**Problem** Missing files, changed pack materials, junk components on the receiving side.
**Cause** The working scene sent as is.
**Fix**
1. Clean a COPY of the scene.
2. Never send store asset files; send a list of required packages. Pack materials you changed go as renamed copies; check the licence.
3. Read every part of the package back.
4. Give the receiver a menu or script that checks the required packages.
5. Runtime code and shaders that the scene needs go with it.
**Settings** Project names, position and light of the receiving game stay in project notes, not here.
**Script** none included (bound to one project).
**Check** Read back; **import into an empty project** and play.
**Tried and failed** "No scripts in a package" (the scene needed its runtime code).
**Status** weak: import into an empty project was never tried; some references were left empty.
