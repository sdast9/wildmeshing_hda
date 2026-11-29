"""Test optional Gmsh re-save routes and their actual receiver classifications."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

import hou
import numpy as np

base = Path(__file__).resolve().parent
tests = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=False)
hdas = base.parent.parent / "fable_polyfem/houdini_HDAs"
sys.path[:0] = [str(hdas/"src"),str(hdas/"tests")]
from common.msh_parser import read_msh
from test_subdomains_reload import load, new_node
for asset in ("sop_MSH_Reader.3.0.hdanc","object_stevenabramowitch.dev.PolyFEM.2.0.hdanc"):
    hou.hda.installFile(str(hdas/asset), oplibraries_file=None, force_use_assets=True)

for case in ("union","saved"):
    for route,flags in (("raw",[]),("export",[]),("all",["-save_all"])):
        src = tests/case/("mesh.msh" if route == "raw" else "mesh_polyfem.msh")
        target = out/f"{case}_{route}.msh"
        args = ["/opt/homebrew/bin/gmsh",str(src),"-0","-format","msh41",*flags,"-o",str(target)]
        subprocess.run(args,check=True)
        mesh,original = read_msh(target),read_msh(src)
        c,r = mesh["cells"]["tet"],original["cells"]["tet"]
        where = sorted(set(range(len(original["points"])))-set(r["corners"].ravel()))
        # Where Gmsh renumbers after dropping orphans, geometric keys are unique
        # in the box. For the saved model, original node tags survive and allow
        # us to distinguish all coincident node records.
        if where:
            coordinates = {tuple(np.round(x,12)):i for i,x in enumerate(original["points"])}
            oldrows = np.array([coordinates[tuple(x)] for x in np.round(mesh["points"],12)])
        else:
            oldrows = mesh["node_tags"]-1
        np.testing.assert_allclose(original["points"][oldrows],mesh["points"],rtol=1e-15,atol=3e-15)
        expected = [(tuple(row),int(tag)) for row,tag in zip(r["corners"],r["entity"])
                    if route != "export" or tag > 0]
        actual = [(tuple(row),int(tag)) for row,tag in zip(oldrows[c["corners"]],c["entity"])]
        assert Counter(actual) == Counter(expected)
        node = new_node(str(out/f"{case}_{route}_import"),f"{case}_{route}")
        load(node,str(target))
        geo = node.node("geo_1").geometry()
        np.testing.assert_array_equal(geo.primIntAttribValues("msh_physical_tag"),c["entity"])
        n = node.evalParm("num_volumes1")
        print("IMPORTED",case,route,len(geo.points()),len(geo.prims()),
              [node.evalParm(f"subdomain_info1_{i}") for i in range(1,n+1)],
              "ElementData",b"$ElementData" in target.read_bytes(),flush=True)
