"""Check final VTKHDF body membership, basis counts and displacement from the two paths.
On the validation Mac use /opt/homebrew/bin/python3.13 -B check_solution.py CHECK_DIRECTORY.
"""
import re
import sys
import tempfile
import zipfile
from pathlib import Path
import numpy as np

base = Path(__file__).resolve().parent
checks = Path(sys.argv[1]).resolve()

def check(h5py):
    solutions = []
    for key in ("union/file", "union/sop", "single/sop"):
        directory = checks / key
        expected = np.loadtxt(directory/"input/volumes1.txt", dtype=int)
        with h5py.File(directory/"output/step_1.hdf") as frame:
            vtk = frame["VTKHDF"]
            samples = vtk["Connectivity"][...].reshape(-1,4)
            bodies = vtk["PointData/body_ids"][...][samples]
            np.testing.assert_array_equal(bodies,np.repeat(expected[:,None],4,axis=1))
            u = vtk["PointData/solution"][...]
            assert np.isfinite(u).all()
            np.testing.assert_allclose([u[:,2].min(),u[:,2].max()],[-0.01,0],atol=1e-9)
            if key.startswith("union"):
                with h5py.File(directory/"output/step_0.hdf") as reference:
                    xyz = reference["VTKHDF/Points"][...][samples]
                solutions.append((xyz,u[samples]))
        log = (directory/"output/log.txt").read_text()
        n = int(re.search(r"n_bases (\d+)",log)[1])
        import json
        assert n == json.loads((directory.parent/"verified.json").read_text())["retained"]
        assert "flipped elements 0" in log
        print(key, len(expected), "cellwise body IDs verified", n, "basis functions, zero flipped elements, z displacement range",u[:,2].min(),u[:,2].max())
    (x_file,u_file),(x_sop,u_sop) = solutions
    distances = np.linalg.norm(x_file[:,:,None,:] - x_sop[:,None,:,:],axis=3)
    match = distances.argmin(axis=2)
    assert np.all(np.sort(match,axis=1) == np.arange(4))
    assert distances.min(axis=2).max() < 1.e-7
    delta = np.max(np.abs(u_file-np.take_along_axis(u_sop,match[:,:,None],axis=1)))
    assert delta < 1.e-7, delta
    print("maximum absolute file/SOP displacement difference", delta)

try:
    import h5py
except ImportError:
    # The installed Mac project includes this reader. Use a temporary import.
    wheel = next((base.parent.parent/"fable_polyfem/houdini_HDAs/src/readpvd/vendor").glob("*cp313*arm64.whl"))
    with tempfile.TemporaryDirectory() as folder:
        zipfile.ZipFile(wheel).extractall(folder)
        sys.path.insert(0,folder)
        import h5py
        check(h5py)
else:
    check(h5py)
