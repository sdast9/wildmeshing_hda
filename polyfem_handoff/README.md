# fTetWild to PolyFEM

Load [fTetWild_PolyFEM.hdanc](fTetWild_PolyFEM.hdanc) in Houdini and create **fTetWild (PolyFEM)**. It is a separate SOP type, `fTetwild_polyfem::1.0`. Choose the compiled mesher in **fTetWild Binary**, or leave the field blank if Houdini has `FTETWILD_BIN` set to the executable or can find `FloatTetwild_bin` on its `PATH`. On Windows the executable is `FloatTetwild_bin.exe`. Hover over a parameter label for help. Connect the closed surfaces, choose the Boolean operation and overlap ownership, select a new Work Folder, and press **Run fTetWild**.

After a run, the **Run** tab shows **Volume Result** with the number of points used by tetrahedra, the total tetrahedra, and counts for each Entity, including unclaimed Entity 0. Display the tetrahedra in a shaded Scene View and click **Show / Hide Domain Colors** to toggle a viewport color per Entity. The preview is local to this node. Toggling it preserves the geometry attributes and exported MSH bytes. [Two-domain viewport preview](reference/domain-colors.png). **Input Warnings** and the node’s warning badge identify exported surfaces with open or nonmanifold edges. **Reload Result** refreshes the volume counts and restores warnings recorded by this version in the matching run log.

- **File handoff.** Press **Export PolyFEM Mesh**. In PolyFEM 2.0, choose **Mesh File** and select `<work folder>/<basename>_polyfem.msh`. This Gmsh 2.2 ASCII file carries the exact domain tags, full-precision mesher coordinates, original tet order and element quality. Use this path when a mesh has unclaimed tets with `Entity = 0`. The [two-material example](checks/union/mesh_polyfem.msh) is ready to load.
- **Direct SOP handoff.** Set **Load** to **Tetrahedra** on the mesher. In PolyFEM 2.0 select **Geometry → Mesh Source → Houdini SOP**, set **Source SOP** to this node, and press **Reload SOP Mesh** after remeshing. With positive IDs this preserves the IDs. If zero is present, this receiver adds one to *every* physical tag before assigning materials. Its staged mesh uses Houdini point precision. Read the subdomain headers before reusing material settings across the two routes.
- **Existing writeMSH SOP.** Connecting `writeMSH::2` directly to the cleaned node and pressing **Save to MSH** also preserves its topology and `Entity` tags, including zero. This standalone writer exports at Houdini point precision and omits the diagnostic quality field. On this source there is no `class` attribute to shadow `Entity`.
- The plain `<basename>.msh` is the raw fTetWild cache used by the node. The dedicated export button reads it and its matching classification sidecar. Press the button again after remeshing to refresh the exported file. A cached v7 CSG result with per-input classification enabled needs its matching `_entity.npy`.

## What the extra points were

In a fresh v7 union of two overlapping unit boxes, the raw mesh contained 1,980 nodes and 1,203 linear tetrahedra. Exactly 302 nodes occurred in tet connectivity. The v7 cook created all 1,980 Houdini points. The only point attribute was position. `Entity` and `quality` were primitive attributes. Gmsh 4.1 re-export retained the 302 incident nodes and all 1,203 tetrahedra. Source inspection explains the surplus. The CSG cut marks rejected tetrahedra removed, while the MSH writer enumerates vertices by their own removal flag. The v7 loader uses the entire resulting node table. [Original HDA control](reference/control.log) · [Boolean selection](https://github.com/wildmeshing/fTetWild/blob/d7d99bb4387a07895b9adce058dc7305f6b6e5ab/src/MeshImprovement.cpp) · [Raw writer](https://github.com/wildmeshing/fTetWild/blob/d7d99bb4387a07895b9adce058dc7305f6b6e5ab/src/MeshIO.cpp)

The new cook and export select exactly the node indices used by the retained cells, in original node-table order, and remap connectivity. Distinct coincident nodes and shared interface nodes keep their separate or shared identities. Per-input classification uses the v7 overlap rule. With classification disabled, the candidate reads the physical tag on each individual raw tet, including multiple tags within a single binary block. Gmsh re-saving the raw cache sees the mesher's native tags, which assign these overlaps to the last containing input. It cannot see v7's classification sidecar. The specialized reader accepts fTetWild's linear-tet output. A file containing separate boundary elements or unsupported nodal fields requires a different import path and is refused. [Implementation](source/PythonModule) · [Guard checks](reference/guards.log)

## End-to-end checks on November 29, 2026

Both boxes span −0.5 to 0.5 along y and z. Input two is translated by +0.5 along x. The expected union volume is 1.5. Every tet was checked against the analytic ownership plane. Every interface face was shared by two tets with different labels and identical vertex IDs. Direct file connectivity and coordinates were compared with the raw retained vertices, and the re-saved mesh was compared after accounting for Gmsh reordering and renumbering. No explicit lower-dimensional elements occurred in these raw meshes. The three routes were exercised using the actual packed HDAs under hython.

| Candidate fixture | Raw → incident points | Tets per HDA Entity | Geometric and solver checks |
|---|---:|---|---|
| First input owns overlap | 1,996 → 293 | 1 = 721, 2 = 382 | Volumes 1.0 and 0.5. All 50 interface triangles lie on x = 0.5, area 1.0. Both file and SOP solves exited 0. |
| Last input owns overlap, ASCII raw mesh | 2,029 → 298 | 1 = 469, 2 = 650 | Volumes 0.5 and 0.9999988. All 36 interface triangles lie on x = 0, area 1.0. Both receiver paths verified. |
| Single box | 708 → 708 | 1 = 3,047 | Volume 1.0. SOP solve exited 0. |
| Copied saved v7 mesh | 8,208 → 8,208 | 1 = 18,060, 2 = 10,735, 0 = 1 | All 28,796 tets survived both receiver paths. Five coincident-coordinate duplicates are referenced nodes and remained distinct. |

The first candidate union had 1,703 unused points, all outside the union box. Its raw Gmsh re-save produced group counts 402 and 701. The corrected file produced 721 and 382, matching first-input ownership on every tet. For all fixtures we verified the elementwise tags, incidence, positive orientation, quality array, subdomain headers, and per-element PolyFEM body IDs. Independent mesher runs produced different valid tessellations. The box coordinates, interface area and expected material ownership are the regression oracle. [Union](checks/union/verified.json) · [Reversed priority](checks/last/verified.json) · [Single box](checks/single/verified.json) · [Saved mesh](checks/saved/verified.json)

The two-material solves used Neo-Hookean materials with E = 10,000 and 20,000 on bodies 1001 and 1002, respectively, a fixed bottom and a prescribed top displacement of −0.01 along z over one step. PolyFEM’s **Run in Background** completed both. Each solve reported 293 linear basis functions and zero flipped elements. The final HDF files confirmed the body ID on every tet and the full imposed displacement. The maximum difference between corresponding file-route and SOP-route displacement components was 1.42 × 10⁻¹⁰. The single-domain regression reported 708 basis functions and zero flipped elements. [File solve](checks/union/file/output/log.txt) · [SOP solve](checks/union/sop/output/log.txt) · [Final field checks](reference/solution.log)

### Saved scene and optional Gmsh conversion

The saved v7 scene references a missing `~/Downloads/main_MiddleFinger.stl`. The archived mesh is already free of unused nodes. The exact-tag file kept its single unclaimed tet as a separate ungrouped subdomain. File import mapped original Entities 1, 2, 0 to solver bodies 1001, 1002, 1003. SOP import shifted the tags and mapped original Entities 0, 1, 2 to solver bodies 1001, 1002, 1003. Separately, the copied scene ran the candidate from its two archived OBJ surfaces, using the saved union, coarsening and manifold-surface settings with two threads. It freshly generated 8,177 referenced nodes and 28,602 tets, split 17,875 and 10,727. Both archived surfaces reported 12 boundary edges and four nonmanifold edges. The original upstream STL-to-remesh cook and an anatomical solve were outside the verified result. [Scene control](reference/control.log) · [Fresh scene run](reference/saved-rerun.log)

For an optional MSH 4.1 geometry file, convert the **tagged export** with `gmsh input_polyfem.msh -0 -format msh41 -save_all -o output41.msh`. In the saved case Gmsh's default write omitted the single ungrouped tetrahedron. **Save all elements** retained it and the other 28,795 cells with their tags. Both re-saves omitted the diagnostic ElementData section. The direct 2.2 export preserves it. Each converted file was opened through PolyFEM’s Mesh File entry point. [Gmsh and receiver checks](reference/roundtrip.log)

## Versions and reproduction

Validation used macOS 26.7.3 arm64, Houdini 22.0.508 and Gmsh 4.15.2-git. From the wildmeshing project root, the executable was `fTetWild/build/FloatTetwild_bin`. The nested fTetWild checkout was clean at `d7d99bb4387a07895b9adce058dc7305f6b6e5ab`. The packaged v7 PythonModule, PythonCook and DialogScript matched the unpacked sections. The receiver assets were the project copies under `../fable_polyfem/houdini_HDAs`. The real solver was `../fable_polyfem/polyfem/build/PolyFEM_bin`. Its manifest identifies a clean build of `98e7b713f92e412b3d1ffc79c4e9fd8f7879382c`; the current checkout at that revision has local instruction-file edits. Exact input, binary, package and example hashes are recorded. [SHA-256 manifest](reference/SHA256SUMS) · [PolyFEM build manifest](checks/union/file/output/run-manifest.json)

Run these from the wildmeshing project root. Choose an unused scratch path. The build command regenerates the candidate package. The verification scripts load HDA definitions only in their test sessions.

```sh
HYTHON=/Applications/Houdini/Current/Frameworks/Houdini.framework/Versions/Current/Resources/bin/hython
CHECK=$(mktemp -d /tmp/wildmeshing-handoff.XXXXXX)
export FTETWILD_BIN="$PWD/fTetWild/build/FloatTetwild_bin"
"$HYTHON" -B polyfem_handoff/build.py
"$HYTHON" -u -B polyfem_handoff/probe_v7.py "$CHECK/control"
"$HYTHON" -u -B polyfem_handoff/verify.py "$CHECK/checks"
"$HYTHON" -u -B polyfem_handoff/check_roundtrip.py "$CHECK/checks" "$CHECK/roundtrip"
"$HYTHON" -u -B polyfem_handoff/check_guards.py "$CHECK/checks/union" "$CHECK/guards"
"$HYTHON" -u -B polyfem_handoff/check_saved.py "$CHECK/saved-rerun"
/opt/homebrew/bin/python3.13 -B polyfem_handoff/check_solution.py "$CHECK/checks"
```

The box runs used relative edge length 0.22, epsilon 0.001, stop energy 10 and two threads. The saved run used relative edge length 0.05. The checks log includes the expanded executable paths and complete mesher, Gmsh and solver command lines. [Commands and HDA callbacks](reference/checks.log) · [Verification script](verify.py)
