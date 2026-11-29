"""Rerun the saved Boolean node from its archived surface inputs in an empty work folder."""
import shutil
import sys
from pathlib import Path
import hou

base = Path(__file__).resolve().parent
original = base.parent / "test_case"
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=False)
hip = work / "untitled.hipnc"
shutil.copyfile(original / hip.name, hip)
hou.hipFile.load(str(hip), suppress_save_prompt=True, ignore_load_warnings=True)
v7 = base.parent / "fTetwildv7.hdanc"
asset = base / "fTetWild_PolyFEM.hdanc"
for definition in (v7, asset):
    hou.hda.installFile(str(definition), oplibraries_file=None, force_use_assets=True)
old = hou.node("/obj/geo1/fTetwild1")
node = old.changeNodeType("fTetwild_polyfem::1.0")
assert Path(node.type().definition().libraryFilePath()) == asset
for i in range(2):
    source = node.parent().createNode('file', 'archived_input')
    source.parm("file").set(str(original / f"fTetwild1_in{i}.obj"))
    node.setInput(i, source)
node.setParms({"work_dir":str(work), "background":0, "max_threads":2})
node.parm("run").pressButton()
print(node.errors(),node.evalParm("status"),flush=True)
assert node.evalParm("status").startswith("Done")
node.parm("export_polyfem").pressButton()
from collections import Counter
geo = node.geometry()
print("saved rerun",len(geo.points()),len(geo.prims()),Counter(geo.primIntAttribValues("Entity")))
assert all(p.vertices() for p in geo.points())

warning_text = node.evalParm("input_warnings")
for i, source in enumerate(node.inputs()[:2], 1):
    expected = f"Input {i} ({source.name()}) has 12 open boundary edges and 4 nonmanifold edges."
    assert expected in warning_text and expected in "\n".join(node.warnings())
assert node.evalParm("result_summary").startswith(f"{len(geo.points()):,} points · {len(geo.prims()):,} tetrahedra")
node.parm("reload").pressButton()
assert node.evalParm("input_warnings") == warning_text
assert node.geometry() and node.warnings()
# Reuse the same node in an isolated folder with a clean surface.
node.setParms({"work_dir":str(work/"clean"),"ideal_edge_length":0.22})
node.setInput(1,None)
node.setInput(0,node.parent().createNode("box"))
node.parm("run").pressButton()
assert node.evalParm("status").startswith("Done")
assert node.geometry() and not node.warnings() and not node.evalParm("input_warnings")
assert "Unclaimed (Entity 0) — 0 tets" in node.evalParm("result_summary")
node.parm("clear_files").pressButton()
assert not node.evalParm("result_summary")
print("Verified both archived input warnings, warning badge, reload and clean rerun.")
