"""hython -B verify.py NEW_DIRECTORY [saved | union | single | last ...]"""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

import hou
import numpy as np

base = Path(__file__).resolve().parent
root = base.parent
fable = root.parent / "fable_polyfem"
hdas = fable / "houdini_HDAs"
sys.path[:0] = [str(hdas / "src"), str(hdas / "tests")]
from common.msh_parser import read_msh
from test_subdomains_reload import add_sideset, new_node
assets = [base / "fTetWild_PolyFEM.hdanc", hdas / "sop_MSH_Reader.3.0.hdanc",
          hdas / "sop_writeMSH.2.hdanc", hdas / "object_stevenabramowitch.dev.PolyFEM.2.0.hdanc"]
for asset in assets:
    hou.hda.installFile(str(asset), oplibraries_file=None, force_use_assets=True)
    definition, = hou.hda.definitionsInFile(str(asset))
    assert definition.isCurrent()
    print("ASSET", definition.nodeTypeName(), asset)
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=False)

def stats(values):
    return {int(k): int(v) for k, v in sorted(Counter(values).items())}

def analytic(p, t, labels, case):
    xyz = p[t]
    volumes = np.linalg.det(xyz[:, 1:] - xyz[:, :1]) / 6
    assert np.all(volumes > 0)
    by_tag = {int(tag): float(volumes[labels == tag].sum()) for tag in set(labels)}
    if case == "saved":
        return {"volumes": by_tag}
    if case == "single":
        np.testing.assert_allclose(by_tag[1], 1, atol=0.002)
        assert set(labels) == {1}
        return {"volumes": by_tag}
    cut = 0.5 if case == "union" else 0
    x = xyz[:, :, 0]
    np.testing.assert_array_equal(labels, np.where(x.mean(1) < cut, 1, 2))
    assert np.all(x[labels == 1] <= cut + 1e-7) and np.all(x[labels == 2] >= cut - 1e-7)
    np.testing.assert_allclose([by_tag[1], by_tag[2]], [cut+0.5, 1-cut], atol=0.002)
    incidence = defaultdict(list)
    for row, tag in zip(t, labels):
        for face in combinations(row, 3):
            incidence[tuple(sorted(face))].append(tag)
    assert all(len(adj) <= 2 for adj in incidence.values())
    shared = [f for f, adj in incidence.items() if len(set(adj)) == 2]
    plane = [f for f in incidence if np.all(np.abs(p[list(f), 0]-cut) < 1e-7)]
    assert set(plane) == set(shared) and shared
    a, b, c = p[np.array(shared)].transpose(1,0,2)
    area = np.linalg.norm(np.cross(b-a, c-a), axis=1).sum() / 2
    np.testing.assert_allclose(area, 1, atol=0.002)
    return {"volumes": by_tag, "shared_faces":len(shared), "shared_area":float(area), "plane_x":cut}

def compare_gmsh(raw_path, raw, used, destination):
    path = destination / "reference41.msh"
    subprocess.run(["/opt/homebrew/bin/gmsh", str(raw_path), "-0", "-format", "msh41", "-o", str(path)], check=True)
    ref = read_msh(path)
    point_tags = ref["node_tags"]
    ref_tet = ref["cells"]["tet"]
    assert set(ref["cells"]) == {"tet"} and len(ref["points"]) == len(used)
    assert len(np.unique(ref_tet["corners"])) == len(used)
    # Gmsh can renumber nodes after dropping orphans. Fall back to exact
    # incidence matched through coordinate keys on the unique-coordinate box fixtures.
    raw_points = raw["points"]
    raw_tags = raw["node_tags"]
    if set(point_tags) == set(raw_tags[used]):
        lookup = dict(zip(raw_tags, range(len(raw_tags))))
        old = np.array([lookup[k] for k in point_tags])
    else:
        keys = {tuple(np.round(raw_points[i], 12)):i for i in used}
        assert len(keys) == len(used)
        old = np.array([keys[tuple(x)] for x in np.round(ref["points"], 12)])
    assert set(old) == set(used)
    np.testing.assert_allclose(ref["points"], raw_points[old], atol=3e-15, rtol=1e-15)
    def incidence(corners, tags):
        return Counter((tuple(row), int(label)) for row, label in zip(corners, tags))
    original = raw["cells"]["tet"]
    assert incidence(old[ref_tet["corners"]], ref_tet["entity"]) == incidence(original["corners"], original["entity"])
    return stats(ref_tet["entity"])

def compare_solver_mesh(path, p, t, labels, approximate):
    mesh = read_msh(path)
    assert set(mesh["cells"]) == {"tet"}
    cell = mesh["cells"]["tet"]
    np.testing.assert_array_equal(cell["entity"], labels)
    np.testing.assert_array_equal(np.sort(cell["corners"],axis=1),np.sort(t,axis=1))
    np.testing.assert_array_equal(mesh["points"], p.astype(np.float32) if approximate else p)
    pts = mesh["points"][cell["corners"]]
    assert np.all(np.linalg.det(pts[:,1:] - pts[:,:1]) > 0)

def receive(node, path, directory, route, p, t, labels, case):
    receiver = new_node(str(directory / route), "solver_" + case + "_" + route)
    if route == "sop":
        receiver.setParms({"mesh_source1":"sop", "sop_path1":node.path()})
        receiver.parm("load_sop1").pressButton()
        staged = Path(receiver.evalParm("file_location1"))
        labels = labels + max(0, 1 - int(labels.min()))
        compare_solver_mesh(staged, p, t, labels, True)
    else:
        receiver.parm("file_location1").set(str(path))
        receiver.parm("file_location1").pressButton()
    groups = sorted(set(labels), key=lambda x:(x <= 0,x))
    assert receiver.evalParm("num_volumes1") == len(groups)
    source = receiver.node("geo_1").geometry()
    np.testing.assert_array_equal(source.primIntAttribValues("msh_physical_tag"), labels)
    ids = {int(tag):1001+i for i,tag in enumerate(groups)}
    headers = []
    for v, tag in enumerate(groups,1):
        headers.append(receiver.evalParm(f"subdomain_info1_{v}"))
        receiver.setParms({f"materials1_{v}":receiver.hdaModule().MATERIAL_TOKENS.index("NeoHookean"),
                           f"E1_{v}":10000*v, f"nu1_{v}":0.3})
        if case != "saved":
            add_sideset(receiver, v, "axis:-z:-0.49", 0, "[0,0,0]")
            add_sideset(receiver, v, "axis:+z:0.49", 0, '[0,0,"-0.01*t"]')
    receiver.parm("write_only").pressButton()
    params = directory / route / "input/params.json"
    data = json.loads(params.read_text())
    volumes = np.loadtxt(params.parent / "volumes1.txt", dtype=int)
    np.testing.assert_array_equal(volumes, [ids[int(i)] for i in labels])
    mats = {m["id"]:m["E"] for m in data["materials"]}
    assert mats == {1000+i:10000*i for i in range(1,len(groups)+1)}
    result = {"headers":headers,"material_E":mats,"physical_to_body":ids}
    if case in ("union","single") and (case == "union" or route == "sop"):
        receiver.parm("run_background").pressButton()
        run = receiver.hdaModule()._run_for(receiver)
        assert run is not None, receiver.evalParm("run_status")
        proc = run["popen"]
        print("SOLVE",proc.args, params.parent,flush=True)
        code = proc.wait(timeout=300)
        receiver.hdaModule().poll_runs()
        assert code == 0, Path(run["log"]).read_text()[-2000:]
        result.update(solve_exit=code, run_status=receiver.evalParm("run_status"))
    return result

def run(case):
    out = work / case
    out.mkdir()
    obj = hou.node("/obj").createNode("geo",case,run_init_scripts=False)
    node = obj.createNode("fTetwild_polyfem::1.0",exact_type_name=True)
    assert Path(node.type().definition().libraryFilePath()) == assets[0]
    node.setParms({"basename":"mesh","work_dir":str(out),"background":0,"max_threads":2,"ideal_edge_length":0.22})
    for i in range(1 if case == "single" else 2):
        if case == "saved":
            source = obj.createNode("file")
            source.parm("file").set(str(root/f"test_case/fTetwild1_in{i}.obj"))
        else:
            source = obj.createNode("box")
            source.parm("tx").set(i*0.5)
        node.setInput(i, source)
    if case == "saved":
        for ext in (".msh","_entity.npy"):
            shutil.copyfile(root/"test_case"/("fTetwild1"+ext), out/("mesh"+ext))
        node.parm("reload").pressButton()
    else:
        if case == "last":
            node.setParms({"entity_priority":"last","additional_options":"--no-binary"})
        node.parm("run").pressButton()
    g = node.geometry()
    assert g is not None, node.errors()
    raw_path = out/"mesh.msh"
    raw = read_msh(raw_path)
    assert set(raw["cells"]) == {"tet"} and raw["cells"]["tet"]["gmsh_types"] == [4]
    rt = raw["cells"]["tet"]["corners"]
    used, inverse = np.unique(rt.ravel(), return_inverse=True)
    p, t = raw["points"][used], inverse.reshape(-1,4)
    labels = np.array(g.primIntAttribValues("Entity"))
    summary = node.evalParm("result_summary").splitlines()
    assert summary[0] == f"{len(used):,} points · {len(t):,} tetrahedra", summary
    assert len(summary) == 2 + len(set(labels) - {0}), summary
    for tag in set(labels) | {0}:
        count = int((labels == tag).sum())
        prefix = f"Entity {tag}" if tag else "Unclaimed (Entity 0)"
        assert f"{prefix} — {count:,} {'tet' if count == 1 else 'tets'}" in summary
    assert not node.evalParm("input_warnings") and not node.warnings()
    print("VOLUME RESULT", case, summary, flush=True)
    if case != "single":
        np.testing.assert_array_equal(labels,np.load(out/"mesh_entity.npy"))
    assert len(g.points()) == len(used) and all(pt.vertices() for pt in g.points())
    np.testing.assert_array_equal(g.pointFloatAttribValues("P"),p.astype(np.float32).ravel())
    hou_t = [[v.point().number() for v in prim.vertices()] for prim in g.prims()]
    np.testing.assert_array_equal(hou_t,t[:,[1,2,3,0]])
    info = analytic(p, t, labels, case)
    info.update(raw_points=len(raw["points"]), retained=len(used), removed=len(raw["points"])-len(used),
                tets=len(t), entities=stats(labels), gmsh_entities=compare_gmsh(raw_path,raw,used,out))
    node.parm("export_polyfem").pressButton()
    exported = out/"mesh_polyfem.msh"
    compare_solver_mesh(exported,p,t,labels,False)
    # Independent original v7 reader extracts the fTetWild color from both encodings.
    v7, = hou.hda.definitionsInFile(str(root/"fTetwildv7.hdanc"))
    hou.hda.installFile(str(root/"fTetwildv7.hdanc"),oplibraries_file=None,force_use_assets=True)
    old = obj.createNode(v7.nodeTypeName(), exact_type_name=True).hdaModule()
    color = np.concatenate(old.read_msh(str(raw_path))[2]["color"])
    np.testing.assert_array_equal(np.concatenate(old.read_msh(str(exported))[2]["color"]),color)
    np.testing.assert_array_equal(g.primFloatAttribValues("quality"),color.astype(np.float32))
    writer = obj.createNode("writeMSH::2",exact_type_name=True)
    writer.setInput(0,node)
    alt = out/"standalone.msh"
    writer.parm("file_to_save").set(str(alt))
    writer.parm("export").pressButton()
    compare_solver_mesh(alt,p,t,labels,True)
    for route in ("file","sop"):
        info[route] = receive(node,exported,out,route,p,t,labels,case)
    print("VERIFIED",case,json.dumps(info),flush=True)
    (out/"verified.json").write_text(json.dumps(info,indent=2)+"\n")

for case in (sys.argv[2:] or ("union","single","last","saved")):
    run(case)
