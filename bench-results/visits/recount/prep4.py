"""Adds the table of rule 11's step 1 to a small file of prep2.py, from the raw purchases, for every product looked at in a visit (E and F read the last ten). argv: npz, r_*.pkl ..."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
z = np.load(sys.argv[1]); yoo = "cs" in z.files; u, t, i = (z["bs"], z["bt"], z["bi"]) if yoo else (z[k][z["k"] == 2] for k in "uti")
for path in sys.argv[2:]:
    d, R = pickle.load(open(path, "rb")); m = t < d["start"]; wanted = np.unique(d["ctx"]); wanted = wanted[d["bought"][wanted]]; R["together"] = together(u[m], i[m], d["n"], wanted); pickle.dump((d, R), open(path, "wb"), protocol=5)
    it = d["ctx"][d["cptr"][:-1]]; print(path.split("/")[-1], "products", len(wanted), "with a row", int((np.diff(R["together"][0]) > 0).sum()), "pairs", len(R["together"][1]), "| pages whose product has one", round(float((np.diff(R["together"][0])[it] > 0).mean()), 4), "with rule9's", round(float((np.diff(R["orders"][0])[it] > 0).mean()), 4), flush=True)
