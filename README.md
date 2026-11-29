# wildmeshing_hda

A Houdini digital asset for tetrahedral meshing with fTetWild and material-domain export to PolyFEM. It supports multi-input Booleans, reports mesh and domain counts, and lets you preview each domain in a different color.

1. Load [fTetWild_PolyFEM.hdanc](polyfem_handoff/fTetWild_PolyFEM.hdanc) into Houdini and create **fTetWild (PolyFEM)**.
2. Select the compiled fTetWild executable in **fTetWild Binary**, set `FTETWILD_BIN`, or make `FloatTetwild_bin` available on Houdini’s `PATH`. The mesher is a separate dependency. [Upstream fTetWild](https://github.com/wildmeshing/fTetWild)
3. Connect your closed surfaces, choose the Boolean operation, and press **Run fTetWild**. Use **Export PolyFEM Mesh** for a tagged MSH file, or select the node as PolyFEM’s **Source SOP**.

The asset was tested in Houdini 22.0.508 on macOS. The repository includes the Python source, HDA builder, validation scripts, and a synthetic two-domain example. The saved anatomical fixture and its generated meshes are local to the original validation workspace. Tests using that fixture require a local copy.

[Usage and build guide](polyfem_handoff/README.md) · [Two-domain example mesh](polyfem_handoff/checks/union/mesh_polyfem.msh) · [Domain color preview](polyfem_handoff/reference/domain-colors.png)
