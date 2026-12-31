"""How often G and NEW would show a product of this visit if the page knew its own product alone. argv: folder of r_*.pkl, w."""
import sys, copy; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
for x in ("events", "retailrocket", "cosmetics", "marketplace", "yoochoose"):
    s = Set(f"{sys.argv[1]}/r_{x}_0.pkl"); a = copy.copy(s); a.ctx = s.ctx[s.cptr[:-1]]; a.cptr = np.arange(len(a.ctx) + 1); more = np.diff(s.cptr) > 1; line = []
    for name, w in (("NEW", NEW), ("G", G(float(sys.argv[2])))):
        o = way(a, **w)[:, :4]; hit = np.array([len(np.intersect1d(o[p], s.ctx[s.cptr[p] + 1:s.cptr[p + 1]])) for p in range(len(o))]); line.append(f"{name}: a seen product at {(hit > 0).mean():.0%} of pages, {hit.mean():.2f} of the first four places")
    print(f"{x}: pages after the first product of a visit {more.mean():.0%} | " + " | ".join(line), flush=True)
