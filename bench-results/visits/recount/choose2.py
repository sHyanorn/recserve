"""Rule 7 (rules.md), the choice: on the 28 days before the period alone. argv: r_SET_28.pkl, chosen_SET.json, processes."""
import sys, json, itertools, multiprocessing as mp; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
s = Set(sys.argv[1]); assert s.traits["back"] == 28; DAYS = (1, 2, 3, 7, 14, 28)
def value(way): return s.value(**way)
def pick(ways, pool):
    got = pool.map(value, ways, chunksize=4); k = int(np.argmax(got)); return ways[k], got[k], got  # argmax takes the first of equals
def edge(way, best, pool):
    for at, more in ((1, .5), (28, 56)):
        if way["days"] == at:
            w = dict(way, days=more); v = value(w)
            if v > best: return w, v
    return way, best
if __name__ == "__main__":
    value({}); out = {}
    with mp.get_context("fork").Pool(int(sys.argv[3])) as pool:
        ways = [dict(L=L, wc=c, ws=w, days=d) for L, c, w, d in itertools.product((1, 3, 10, 20), (0, .25, .5, 1, 2), (0, .1, .25, .5), DAYS)]
        w, v, got = pick(ways, pool); w, v = edge(w, v, pool); top = sorted(zip(got, map(str, ways)), reverse=True)[:3]
        out["mix"] = w, v; print(s.traits["set"], "mix", w, round(v, 4), "| registered setting", round(value(dict(L=10, wc=.5)), 4), "| by window, the best of each", {d: round(max(g for g, x in zip(got, ways) if x["days"] == d), 3) for d in DAYS}, "| next", [(round(g, 4), x) for g, x in top[1:]], flush=True)
        for rows in (k for k in ("views alone", "views and baskets", "all events") if k in s.R):
            j, v, got = pick([dict(w, views=rows, wv=x) for x in (FIRST, .5, 1, 2, 4, 8)], pool); out[rows] = j, v
            print("   joined,", rows, "wv", j["wv"], round(v, 4), "| rows first, 1/2, 1, 2, 4, 8:", [round(x, 4) for x in got], "| the rows, 14 days and the chosen window", round(value(dict(views=rows, wv=1)), 4), round(value(dict(views=rows, wv=1, days=w["days"])), 4), flush=True)
        for nightly, base in ((True, 30), (False, 14)):
            for cat in (False, True):
                j, v, got = pick([dict(fill_cat=cat, nightly=nightly, days=d) for d in DAYS], pool); j, v = edge(j, v, pool); out[f"sellers {'nightly' if nightly else 'live'} {'category' if cat else 'shop'}"] = j, v
                print("   best sellers", "nightly" if nightly else "live", "category" if cat else "shop", j["days"], round(v, 4), dict(zip(DAYS, (round(x, 4) for x in got))), f"| {base} days", round(value(dict(j, days=base)), 4), flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
