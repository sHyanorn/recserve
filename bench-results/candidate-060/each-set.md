# What 0.6.0 changes at each set of orders

What goes in over 0.5.0, for each set of [the run](confirm.md) by itself, as section 8 of [the registration](../../docs/registration/candidate-060-2.md) asks of README.md, CHANGELOG.md and docs/RUNNING.md. **The rule judged small shops by the mean of the two marketplaces,** in the last three rows. These and the rows of X5 and Amazon have the figures of confirm.md. The marketplaces apart were counted after the result, in no rule.

Right items among ten, offline. A bold change is a loss for certain. 1 to 9, 10 to 49 and 50 or more are the customers of a small shop who teach and bought an own item again. For new items the shop's own customers and those who come after the build weigh alike, and all right items are those of its own customers. The 95% intervals are over 10,000 draws of the customers, or of each marketplace's shops. For the new items of X5 and Amazon they have the luck of a ranker taught anew in them.

| | new items, without `own` | all items, `own` "auto" | new items, `own` "auto" |
|---|---|---|---|
| X5 | +6.02% (+5.57% to +6.48%) | +1.95% (+1.87% to +2.02%) | **-1.32% (-2.34% to -0.30%)** |
| Health_and_Household | +7.21% (+4.75% to +9.69%) |  |  |
| Sports_and_Outdoors | +11.75% (+8.60% to +14.93%) |  |  |
| Pet_Supplies | +9.98% (+7.37% to +12.61%) |  |  |
| Grocery_and_Gourmet_Food | +11.22% (+8.45% to +14.04%) |  |  |
| the mean | +10.04% (+8.65% to +11.43%) |  |  |
| marketplace, 1 to 9, 203 shops | **-1.25% (-2.42% to -0.22%)** | +6.08% (+4.51% to +7.71%) | **-5.89% (-7.08% to -4.74%)** |
| marketplace, 10 to 49, 466 shops | **-0.68% (-1.04% to -0.31%)** | +2.20% (+1.65% to +2.78%) | **-3.71% (-4.24% to -3.18%)** |
| marketplace, 50 or more, 39 shops | +0.09% (-0.44% to +0.62%) | -0.03% (-0.49% to +0.38%) | +0.25% (-0.32% to +0.82%) |
| megamarket, 1 to 9, 177 shops | -0.72% (-4.77% to +3.14%) | +9.25% (+7.03% to +11.73%) | **-6.97% (-10.63% to -3.36%)** |
| megamarket, 10 to 49, 474 shops | +1.84% (+0.67% to +3.06%) | +1.37% (+1.02% to +1.72%) | **-2.16% (-3.69% to -0.53%)** |
| megamarket, 50 or more, 40 shops | +3.93% (+1.82% to +6.10%) | -0.31% (-0.76% to +0.12%) | +6.37% (+2.73% to +10.23%) |
| both, as judged, 1 to 9, 380 shops | -0.99% (-3.03% to +1.00%) | +7.67% (+6.29% to +9.13%) | **-6.43% (-8.39% to -4.53%)** |
| both, as judged, 10 to 49, 940 shops | +0.58% (-0.05% to +1.23%) | +1.78% (+1.46% to +2.12%) | **-2.93% (-3.74% to -2.08%)** |
| both, as judged, 50 or more, 79 shops | +2.01% (+0.94% to +3.17%) | -0.17% (-0.48% to +0.13%) | +3.31% (+1.46% to +5.28%) |

`marketplace` and `megamarket` differ. At `marketplace` small shops where fewer than 50 bought again lose new items without `own` for certain. At `megamarket` those with 10 or more win some, but a new item is hard to hit there: in the shops with 1 to 9 0.6.0 has 111 right ones for 11,248 requests of own customers, and 0.5.0 113.

```python
# uv run --project tools/bundle --locked --with openpyxl==3.1.5 --with pyarrow==22.0.0 python -I THIS, from the repository's root
import pathlib, sys
sys.path.insert(0, "tools/bundle")
import candidate as c, short_histories as sh, small_shops as ss
import numpy as np

parts = [c.read_part(pathlib.Path(f"bench-results/candidate-060/{p}.json.gz")) for p in ("x5", "health", "pet", "small")]
full, categories = ({n: c.judged_by(x, 10) for d in parts for n, x in d[kind].items()} for kind in ("full", "categories"))
shops = [ss.Counted(x["set"], x["group"], 0, x["orders"], True, {w: {k: np.array(y) for k, y in some.items()} for w, some in x["who"].items()}, x["same"]) for y in parts[-1]["small"] for x in [c.judged_by(y, 10)]]
new, auto = c.column_changes(full, categories, []), c.over_released(full, [], c.OURS)


def row(name, *some):
    print(f"| {name} | " + " | ".join(c.finer(x[:3]).join(("**", "**") if x[2] < 0 else ("", "")) if x else "" for x in some) + " |")


row("X5", new["X5", c.START], auto["X5", "all"], auto["X5", c.NEW])
for name in (*categories, c.MEAN):
    row(name, new["Amazon", name], None, None)
cells = ss.cells_of(shops)
for source in ("marketplace", "megamarket", "both, as judged"):
    for group in map(ss.group_of, (1, 10, 50)):
        some = [cell for (s, g), cell in cells.items() if g == group and source in (s, "both, as judged")]
        three = [c.news(np.random.default_rng(sh.SEED), [c.pairs_of(x, f"{how}/{c.THEIRS}", f"{how}/{c.OURS}") for x in some], ss.FOR_EACH, sh.RESAMPLES) for how in ("without own", "own auto")]
        row(f"{source}, {group}, {sum(map(len, some))} shops", three[0], ss.over_shops(some, "inside", f"own auto/{c.OURS}", f"own auto/{c.THEIRS}"), three[1])
```
