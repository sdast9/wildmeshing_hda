"""Inspect package/scene and compare raw, Gmsh, and cooked topology."""
import os, sys, json, shutil, subprocess
from pathlib import Path
from collections import Counter
import hou
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'polyfem_handoff'
FABLE=ROOT.parent/'fable_polyfem/houdini_HDAs'
sys.path.insert(0,str(FABLE/'src'))
from common.msh_parser import read_msh

def audit(n):
    m=n.hdaModule()
    p,t,c=m.read_msh(m._output_path(n))
    t=np.vstack(t)
    g=n.geometry()
    print("GEOMETRY",n.path(),n.errors(),len(g.points()),len(g.prims()),
          "attribs",[[a.name() for a in aa] for aa in (g.pointAttribs(),g.primAttribs())],
          "orphans",sum(not pt.vertices() for pt in g.points()),
          "Entity",Counter(g.primIntAttribValues("Entity")))
    print("RAW", len(p),len(t),"orphans",len(p)-len(np.unique(t)),"fields",list(c),
          "tet bounds", p[np.unique(t)].min(0), p[np.unique(t)].max(0))
    raw=Path(m._output_path(n))
    dst=raw.with_name(raw.stem+'-gmsh41.msh')
    subprocess.run(['/opt/homebrew/bin/gmsh',str(raw),'-0','-format','msh41','-o',str(dst)],check=True)
    model=read_msh(dst)
    cells=model['cells']['tet']
    print("GMSH",len(model['points']),len(cells['entity']),Counter(cells['entity']), 'unused',len(model['points'])-len(np.unique(cells['corners'])))
    print("HOU",hou.Geometry.createTetrahedronInPlace.__doc__)
    
def main():
    case=Path(sys.argv[1]).resolve()
    case.mkdir(parents=True, exist_ok=False)
    for path in (ROOT/'test_case').glob('*'):
        if path.suffix in ('.hipnc','.npy','.msh','.obj') and path.is_file(): shutil.copy(path,case)
    hou.hipFile.load(str(case/'untitled.hipnc'),suppress_save_prompt=True,ignore_load_warnings=True)
    asset=ROOT/'fTetwildv7.hdanc'
    hou.hda.installFile(str(asset),oplibraries_file=None,force_use_assets=True)
    d,=hou.hda.definitionsInFile(str(asset))
    print('PACKED',d.nodeTypeName(),d.libraryFilePath(),d.isCurrent(),[s for s in ('PythonModule','PythonCook','DialogScript') if d.sections()[s].contents()!=(ROOT/'hda_v7/Sop_1fTetwild'/s).read_text()])
    for n in hou.node('/obj').allSubChildren():
        print('NODE',n.path(), n.type().name())
        if n.type().name()==d.nodeTypeName():
            print('PARAMS',{p.name():p.evalAsString() for p in n.parms() if p.name() in ('work_dir','basename','load_what','compute_entity','entity_priority','ideal_edge_length','tetwild_bin','csg_mode','additional_options')})
            n.parm('work_dir').set(str(case))
            n.parm('reload').pressButton()
            if n.geometry() is None:
                print("SAVED COOK",n.errors(),[(i.path(), i.errors()) for i in n.inputs() if i])
                for i,source in enumerate(n.inputs()):
                    if source:
                        obj=n.parent().createNode("file","saved_export")
                        obj.parm("file").set(str(case/("fTetwild1_in%d.obj" % i)))
                        n.setInput(i,obj)
            audit(n)
    obj=hou.node('/obj').createNode('geo','box_cases', run_init_scripts=False)
    a=obj.createNode('box','box_a')
    b=obj.createNode('box','box_b')
    b.parm('tx').set(0.5)
    for name in ('single','union'):
        n=obj.createNode('fTetwild',name,exact_type_name=True)
        n.setInput(0,a)
        if name=='union': n.setInput(1,b)
        n.setParms({'background':0,'work_dir':str(case/name),'basename':'test','ideal_edge_length':0.22,'max_threads':2})
        n.parm('run').pressButton()
        audit(n)
if __name__=='__main__': main()
