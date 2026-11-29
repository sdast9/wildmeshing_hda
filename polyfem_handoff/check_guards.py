"""Exercise native tags, invalid classification and unsupported boundary inputs."""
import shutil
from pathlib import Path
import sys
import hou
import numpy as np

base = Path(__file__).resolve().parent
source = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=False)
shutil.copyfile(source/"mesh.msh",out/"mesh.msh")
asset = base/"fTetWild_PolyFEM.hdanc"
hou.hda.installFile(str(asset),oplibraries_file=None, force_use_assets=True)
obj = hou.node("/obj").createNode("geo",run_init_scripts=False)
node = obj.createNode("fTetwild_polyfem::1.0",exact_type_name=True)
assert node.type().description() == "fTetWild (PolyFEM)", node.type().description()
for i in (0,1):
    node.setInput(i,obj.createNode("box"))
node.setParms({"work_dir":str(out),"basename":"mesh","compute_entity":0})
geo = node.geometry()
sys.path.insert(0,str(base.parent.parent/"fable_polyfem/houdini_HDAs/src"))
from common.msh_parser import read_msh
native = read_msh(source/"mesh.msh")["cells"]["tet"]["entity"]
np.testing.assert_array_equal(geo.primIntAttribValues("Entity"),native)
node.parm("export_polyfem").pressButton()
exported = out/"mesh_polyfem.msh"
valid = exported.read_bytes()
np.testing.assert_array_equal(read_msh(exported)["cells"]["tet"]["entity"],native)
node.parm("compute_entity").set(1)
assert node.geometry() is None and "Missing per-input" in str(node.errors()),node.errors()
np.save(out/"mesh_entity.npy",np.ones(1,dtype=int))
node.parm("reload").pressButton()
assert node.geometry() is None and "does not match" in str(node.errors()),node.errors()
try:
    node.hdaModule().export_polyfem({"node":node})
except hou.Error as exc:
    assert "does not match" in str(exc)
else:
    raise AssertionError("Invalid labels accepted")
assert exported.read_bytes()==valid
node.parm("compute_entity").set(0)
# ASCII mesh with a boundary triangle that uses a fifth node and a sparse
# positive node tag. Generic boundary conversion must never erase this element.
fixture = """$MeshFormat
2.2 0 8
$EndMeshFormat
$Nodes
5
1 0 0 0
2 1 0 0
3 0 1 0
4 0 0 1
999999999 1 1 0
$EndNodes
$Elements
2
1 4 2 9 9 1 2 3 4
2 2 2 8 8 2 3 999999999
$EndElements
"""
(out/"mesh.msh").write_text(fixture)
node.parm("reload").pressButton()
assert node.geometry() is None and "type 2" in str(node.errors()),node.errors()
try:
    node.hdaModule().export_polyfem({"node":node})
except hou.Error as exc:
    assert "type 2" in str(exc)
else:
    raise AssertionError("Boundary element silently dropped")
assert exported.read_bytes()==valid
print("Verified native per-tet tags, refusal of missing/invalid sidecar, mixed boundary topology rejection, and preservation of previous export after failure.")
