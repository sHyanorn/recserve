"""The one count in the period as numbers, from the logs of once2.py; nothing is counted again. argv: out.tsv, logs."""
import re, sys
N, P = r"([+-]?\d+\.\d+)", r"([+-]\d+\.\d)% \(([+-]\d+\.\d)% to ([+-]\d+\.\d)%\)"
with open(sys.argv[1], "w") as f:
    f.write("\t".join(["set", "way", "of_100", "change", "low", "high", "change_without_next", "low", "high"]) + "\n")
    for path in sys.argv[2:]:
        for l in open(path):
            if l.startswith("=="): name = l.split()[1]; continue
            if m := re.match(rf"(.+?)\s+{N} \| over the mix {P} \| w/o next {P}", l): f.write("\t".join([name, *m.groups()]) + "\n")
            elif m := re.match(rf"(.+?): joined .*? \| over the registered mix {P} \| over the category's list {P}", l):
                g = m.groups(); f.write("\t".join([name, g[0] + ": joined, over the registered mix", "-", *g[1:4], "-", "-", "-"]) + "\n"); f.write("\t".join([name, g[0] + ": joined, over the category of 14 days", "-", *g[4:7], "-", "-", "-"]) + "\n")
            elif m := re.match(rf"(sellers \S+ \S+)\s+(\S+) days {N} against {N} of (\d+) days: {P}", l):
                g = m.groups(); f.write("\t".join([name, f"best {g[0]}, {g[1]} days over {g[4]}", g[2], *g[5:8], "-", "-", "-"]) + "\n")
            else: raise SystemExit("not read: " + l)
