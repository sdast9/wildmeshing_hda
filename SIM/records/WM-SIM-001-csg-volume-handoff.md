# WM-SIM-001 — Compact by tet incidence and export Boolean ownership separately

**Applies when** a v7 Boolean result displays a surrounding point cloud, or a Gmsh re-save changes material counts. **Status** tested with the project’s linear fTetWild volume output and PolyFEM 2.0. Higher-order nodes, mixed-dimensional meshes and arbitrary point fields need their own checks.

## November 29, 2026

The control compared the v7 SOP, raw MSH 2.2 and a Gmsh 4.1 re-save. The two overlapping unit boxes gave an independent ownership plane, interface area and per-domain volumes. [Prediction](../../polyfem_handoff/reference/prediction.txt)

On macOS arm64, Houdini 22.0.508, clean fTetWild `d7d99bb4387a07895b9adce058dc7305f6b6e5ab` and the packaged v7 HDA, only 302 of 1,980 raw nodes were incident to the control’s 1,203 tetrahedra. Gmsh kept all incident nodes. Raw MSH tags gave the overlap to the last input. The SOP’s first-input priority was stored in its per-tet sidecar. The saved scene’s archived mesh had zero unused points and one unclaimed tet. A default Gmsh re-save of the corrected export dropped that tet. MSH 4.1 with Save All retained it. [Control](../../polyfem_handoff/reference/control.log) · [Gmsh tests](../../polyfem_handoff/reference/roundtrip.log)

The verified candidate compacts by index without welding, writes the SOP’s Entity per tet, and retains its scalar diagnostic field. Both direct receiver paths passed the analytic interface and per-cell material checks. The real two-material solves had one linear basis function per retained vertex. For exact IDs with Entity 0, use the file path because the PolyFEM SOP importer shifts all IDs to positive values. [Environment, commands and scope](../../polyfem_handoff/README.md) · [Solver outputs](../../polyfem_handoff/reference/solution.log)
