"""Check the packaged node's binary discovery, help and export using hython."""
import json
import os
from pathlib import Path
import sys
import tempfile

import hou
from houdinihelp import api as help_api

base = Path(__file__).resolve().parent
asset = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else base / "fTetWild_PolyFEM.hdanc"
binary = base.parent / "fTetWild/build/FloatTetwild_bin"
tips = json.loads((base / "source/parameter_help.json").read_text())
hou.hda.installFile(str(asset), oplibraries_file=None, force_use_assets=True)
obj = hou.node("/obj").createNode("geo", run_init_scripts=False)
node = obj.createNode("fTetwild_polyfem::1.0", exact_type_name=True)
assert Path(node.type().definition().libraryFilePath()) == asset
node.setInput(0, obj.createNode("box"))
assert node.parm("tetwild_bin").unexpandedString() == ""
node.updateParmStates()
assert all(node.parm(k).isHidden() for k in ("input_warnings", "result_summary"))
node.parm("csg_ops").set(1)
seen = set()
for parm in node.parms():
    template = parm.parmTemplate()
    if template.isHidden() or template.type() in (hou.parmTemplateType.Separator,
                                                   hou.parmTemplateType.FolderSet):
        continue
    name = "csg_op#" if parm.name() == "csg_op2" else parm.name()
    help_text = template.help()
    if not help_text:
        # Houdini serializes multiparm-count help through the asset help card.
        help_api.initialize()
        help_text = help_api.getParmTooltip("Sop", "fTetwild_polyfem", "1.0", "", "",
                                           name, template.label(), False)
    assert " ".join(help_text.split()) == tips[name], (name, help_text)
    seen.add(name)
assert seen == set(tips), set(tips) - seen
print(f"Verified {len(seen)} parameter tooltips including a generated Boolean operation.")

with tempfile.TemporaryDirectory(prefix="ftetwild setup ") as scratch:
    folder = Path(scratch)
    node.setParms({"work_dir":str(folder/"mesh"), "basename":"box", "background":0,
                   "max_threads":2, "ideal_edge_length":0.22})
    orig_path = os.environ["PATH"]
    os.environ["PATH"] = str(folder)
    hou.unsetenv("FTETWILD_BIN")
    node.parm("run").pressButton()
    assert "Choose the FloatTetwild_bin" in node.evalParm("status")
    assert not (folder/"mesh").exists()

    exe = folder/binary.name
    exe.symlink_to(binary)
    os.environ["PATH"] = str(folder) + os.pathsep + orig_path
    assert node.hdaModule().find_binary(node) == str(exe)
    hou.putenv("FTETWILD_BIN", str(folder/"missing"))
    node.parm("run").pressButton()
    assert "FTETWILD_BIN points to a missing" in node.evalParm("status")
    node.parm("tetwild_bin").set(str(binary))
    assert node.hdaModule().find_binary(node) == str(binary)
    hou.putenv("FTETWILD_BIN", str(binary))
    node.parm("tetwild_bin").set(str(folder/"missing override"))
    node.parm("run").pressButton()
    assert "fTetWild Binary points to a missing" in node.evalParm("status")
    node.parm("tetwild_bin").set("")
    assert node.hdaModule().find_binary(node) == str(binary)
    hou.unsetenv("FTETWILD_BIN")
    node.parm("run").pressButton()
    assert node.evalParm("status").startswith("Done"), node.evalParm("status")
    node.updateParmStates()
    assert node.parm("result_summary").isDisabled() and not node.parm("result_summary").isHidden()
    assert node.parm("input_warnings").isHidden()
    geo = node.geometry()
    assert geo and len(geo.prims()) > 0 and all(p.vertices() for p in geo.points())
    node.parm("export_polyfem").pressButton()
    assert (folder/"mesh/box_polyfem.msh").is_file()
    print("Blank-field PATH run and export passed with",len(geo.prims()),"tetrahedra.")
