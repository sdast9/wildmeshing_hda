"""Build the side-by-side SOP from the v7 package with hython."""
from pathlib import Path
import json
import tempfile
import os
import hou

base = Path(__file__).resolve().parent
original = base.parent / "fTetwildv7.hdanc"
target = base / "fTetWild_PolyFEM.hdanc"
with tempfile.TemporaryDirectory(dir=base) as tmp:
    staged = str(Path(tmp) / target.name)
    definition, = hou.hda.definitionsInFile(str(original))
    definition.copyToHDAFile(staged, new_name="fTetwild_polyfem::1.0",
                             new_menu_name="fTetWild (PolyFEM)")
    hou.hda.installFile(staged, oplibraries_file=None, force_use_assets=True)
    copy, = hou.hda.definitionsInFile(staged)
    copy.addSection("PythonModule", (base / "source/PythonModule").read_text())
    group = copy.parmTemplateGroup()
    button = hou.ButtonParmTemplate("export_polyfem", "Export PolyFEM Mesh",
                                    script_callback="hou.phm().export_polyfem(kwargs)",
                                    script_callback_language=hou.scriptLanguage.Python)
    group.insertAfter("reload", button)
    reload_button = group.find("reload")
    reload_button.setScriptCallback("hou.phm().reload_from_disk(kwargs)")
    group.replace("reload", reload_button)
    for key, title, rows in (("result_summary", "Volume Result", "2-6"),
                             ("input_warnings", "Input Warnings", "2-5")):
        report = hou.StringParmTemplate(key, title, 1)
        report.setTags({"editor": "1", "editorlines": rows})
        report.setConditional(hou.parmCondType.DisableWhen, "{ result_version >= 0 }")
        report.setConditional(hou.parmCondType.HideWhen, '{ ' + key + ' == "" }')
        group.insertBefore("background", report)
    colors = hou.ButtonParmTemplate("domain_colors", "Show / Hide Domain Colors",
                                    script_callback="hou.phm().toggle_domain_colors(kwargs)",
                                    script_callback_language=hou.scriptLanguage.Python)
    group.insertAfter("result_summary", colors)
    tips = json.loads((base / "source/parameter_help.json").read_text())
    parameter_docs = ["@parameters"]
    for name, tip in tips.items():
        template = group.find(name)
        parameter_docs.append(f"{template.label()}:\n    #id: {name}\n\n    {tip}")
        template.setHelp(tip)
        if name == "tetwild_bin":
            template.setDefaultValue(("",))
        group.replace(name, template)
    copy.setParmTemplateGroup(group)
    help_text = copy.sections()["Help"].contents().replace(
        "= fTetWild =", "= fTetWild (PolyFEM) =\n\n#type: node\n#context: sop\n#internal: fTetwild_polyfem::1.0"
    ).replace(
        "(pre-filled if you built it in the default location)",
        "or leave it blank to use FTETWILD_BIN or Houdini’s PATH")
    copy.addSection("Help", help_text + """
== PolyFEM handoff ==

With Load set to Tetrahedra, use this node as the Source SOP in PolyFEM and press Reload SOP Mesh.
The volume contains only points referenced by tetrahedra. Distinct points at the same location retain separate identities.
For a file with exact physical tags (including unclaimed Entity 0), press Export PolyFEM Mesh and load <basename>_polyfem.msh in PolyFEM.
The exported mesh uses Gmsh 2.2 ASCII and retains mesher coordinate precision and element quality.
The raw <basename>.msh contains the original mesher nodes and native group tags.
With Per-Input Entity Attribute disabled, the result uses the mesher's physical tags when available.

""" + "\n\n".join(parameter_docs) + "\n")
    hou.hda.uninstallFile(staged, oplibraries_file=None)
    os.replace(staged, target)
print(target)
