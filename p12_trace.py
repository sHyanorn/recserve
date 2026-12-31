"""Every number of the three pages that comes from judged.md, held against it. usage: p12_trace.py TREE"""
import re, sys, pathlib
T = pathlib.Path("/tmp/claude-0/s/786738954646/scratchpad") / sys.argv[1]
def blocks(text):
    out, name = {}, None
    for l in text.splitlines():
        if l.startswith("### "): name = l[4:]
        elif l.startswith("| ") and name and not l.startswith(("| list", "| this", "| set")):
            c = [x.strip() for x in l.strip("|").split("|")]; out.setdefault(name, {})[c[0]] = c[1:]
        if m := re.match(r"(\d+) (shops|periods), ([\d,]+) asked", l): out.setdefault(name, {})["n"] = (int(m[1]), m[3])
    return out
J = blocks((T / "bench-results/recommend-people/judged.md").read_text())
def key(label):
    label = label.replace("`", "").replace("Amazon ", "")
    if m := re.match(r"(marketplace|megamarket), (\d+) shops of ([\d,]+) customers", label): return f"{m[1]}, shops of {m[3].replace(',', '')} customers", int(m[2])
    if label.startswith("X5"): return "X5", None
    if re.fullmatch(r"\d+", label): return f"X5, the customers of remainder {label}", None
    return (label, None) if label in J else (None, None)
clean = lambda s: s.replace("*", "").strip(); bad = n = 0
def check(where, want, got):
    global bad, n
    if not got: return
    n += 1
    if clean(got) != clean(want): bad += 1; print("DIFFERS", where, "| page:", got, "| judged:", want)
    m = re.search(r"\(([-+][\d.]+)% to ([-+][\d.]+)%\)", want)
    if m and "%" in got and ("**" in got) != (float(m[2]) < 0): print("BOLD", where, got)
def rows(text, head):
    at = text.index(head); out = []
    for l in text[at:].splitlines()[2:]:
        if not l.startswith("|"): break
        out.append([x.strip() for x in l.strip().strip("|").split("|")])
    return out
R, B = (T / "docs/RUNNING.md").read_text(), (T / "docs/BENCHMARKS.md").read_text()
P = {"none": "without own, new ones", "auto": "own auto, all right products", "autonew": "own auto, new ones", "ten": "own 10, over 0.6.0's own auto, all right products", "best": "without own, over the best sellers"}
for c in rows(R, "| | new items, without `own` | all items, `\"own\":\"auto\"` | new items, `\"own\":\"auto\"` | all items"):
    k, m = key(c[0]); 
    if m: check(c[0] + " shops", str(J[k]["n"][0]), str(m))
    for x, w in zip(c[1:], ("none", "auto", "autonew", "ten")): check("RUNNING " + c[0], J[k].get(P[w], ["", "", "nothing"])[2], x)
for c in rows(B, "| | Requests | 0.6.0 | 0.6.1 | 0.6.1 over 0.6.0 | over the best sellers |"):
    k, m = key(c[0]); j = J[k]
    for x, w in zip(c[1:], (j["n"][1], j[P["none"]][1], j[P["none"]][0], j[P["none"]][2], j.get(P["best"], ["", "", "nothing"])[2])): check("BENCH new " + c[0], w, x)
for c in rows(B, "| | 0.6.0, \"auto\" | 0.6.1, \"auto\""):
    k, m = key(c[0]); j = J[k]; ten = j.get(P["ten"], ["nothing"] * 3)
    for x, w in zip(c[1:], (j[P["auto"]][1], j[P["auto"]][0], j[P["auto"]][2], j[P["autonew"]][2], j["own 5, all right products"][0], ten[0], ten[2])): check("BENCH auto " + c[0], w, x)
for c in rows(B, "| X5's part | Requests"):
    k, m = key(c[0]); j = J[k]
    for x, w in zip(c[1:], (j["n"][1], j[P["none"]][2], j[P["auto"]][2], j[P["autonew"]][2])): check("BENCH part " + c[0], w, x)
print(n, "cells,", bad, "differ"); print({k: v["n"] for k, v in J.items() if "n" in v})
for k, a in (("Health_and_Household", 0.0203), ("Pet_Supplies", 0.0285), ("Grocery_and_Gourmet_Food", 0.0292), ("Sports_and_Outdoors", 0.0225)): print(k, J[k][P["none"]], f"over {a}: {float(J[k][P['none']][0]) / a - 1:+.1%}")
