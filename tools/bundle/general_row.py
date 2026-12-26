"""The general weights of a small shop's own items in the product, beside the
study that found them, and what changes for a shop that gets its fiftieth
customer who bought an own item again (docs/DECISIONS.md, D259 and D260).

usage: general_row.py product WORK OUT --old TREE [--jobs N]
       general_row.py border WORK OUT [--jobs N]
       general_row.py never WORK OUT --data DATA
       general_row.py made-up WORK OUT --old TREE [--jobs N]
       general_row.py days WORK OUT [--jobs N]
       general_row.py fifty WORK OUT [--jobs N]
       general_row.py few WORK OUT --old TREE [--jobs N]

WORK is that of small_shops.py, whose draw --from D214 has run for product, and
--from more and --from cuts too for border. TREE is a worktree at OLD, the commit before the
general weights. product builds ten of D214's small shops, SHOPS, and one
period of each full shop, FULL, with the builder of TREE and with the one of
here, and holds own.npy to small_shops.py's weights, with the mean of all five
shops as the general row in both, and the gateway's lists to the study's.
border asks the small shops with 40 to 60 such customers by the drawn weights
and by their own. never asks a large shop in which nobody can buy an item again,
the reviews of Video_Games in DATA (make data), where any own item takes the
place of a new one. made-up asks for customer 2000 of README.md's made-up shop,
exported at MOMENTS other times. days learns the weights of MERGED's two shops
once more with all that a customer buys on one day as one order (D263), and
says what the general weights would then be. fifty counts what the repurchase
share does over 0.5.0 where 50 or more customers bought an own item again, by
STEPS, on the shops of draw, of its --from larger and of its --from cuts
(D274). few builds product's ten small shops and those with 49 and 50 such
customers by FORMS, and one shop of X5 by the second of them, and holds their
bundles and lists to those of RELEASED, whose worktree TREE then is, and that
shop of X5 by the builder and the gateway of LAND, a worktree at --land, to
them too (D273, D278, D282). OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
import gzip
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import own
import own_auto as oa
import sample_orders
import shape
import short_histories as sh
import small_shops as ss
import together

import numpy as np

OLD = "4c06100"  # the last commit without the general weights
RELEASED, LAND = "12c7fd8", "5a81f93"  # what 0.5.0 is made of, and what will be released as it
GENERAL = np.array(build.OWN_GENERAL)
TEN = 10
FULL = [("uci", 14), ("cosmetics", 1), ("electronics", 5), ("X5-0", 1)]  # the last period of each
WAY = ss.WAYS["drawn to a general row, 10"]
NEAR = (40, 60)


def kind(a):
    """Of D214's shop its (source, group), and 2 if the split takes it, 1 if it does not and the build would, 0 if neither: a build needs GOLDEN_CASES customers in the newest file."""
    path, work = a
    (n, k), name = map(int, path.stem.split("-")), path.parent.name
    cell = name, ss.group_of(ss.again_of(ss.lessons_of(path)))
    if int(np.load(path)["known"]) >= build.GOLDEN_CASES:
        return cell, 2
    _, _, export, _ = ss.shop_of(name, n, k, work)
    return cell, int(len({u for u, _, t in export if t >= ss.split_at(export)}) >= build.GOLDEN_CASES)


def drawn_shops(work, jobs):
    """{(source, group): D214's shops there that can be built, (name, customers, number), in the order of the draw}, and of a cell with some that the split takes these alone."""
    there = set(ss.kept(work))
    paths = [p for name, n, k in ss.SHOPS if (p := work / "drawn" / name / f"{n}-{k}.npz") in there]
    with ProcessPoolExecutor(jobs) as ex:
        kinds = list(ex.map(kind, [(p, work) for p in paths]))
    cells = {}
    for path, (cell, takes) in zip(paths, kinds):
        cells.setdefault(cell, {2: [], 1: [], 0: []})[takes].append((path.parent.name, *map(int, path.stem.split("-"))))
    return {cell: some[2] or some[1] for cell, some in sorted(cells.items()) if some[2] or some[1]}


def ten_of(cells):
    """The first shop of each cell in turn, then the second, until there are ten."""
    order = [shop for at in range(max(map(len, cells.values()))) for cell in cells.values() for shop in cell[at : at + 1]]
    return order[:TEN]


def study(path):
    """By small_shops.py alone, of a file of draw: how many who taught bought an own item again, and own.npy's row and bias as D259 has them, on the scale of the ranker."""
    taught = ss.lessons_of(path)
    again = ss.again_of(taught)
    w, b, _ = ss.row_by(WAY if again < 50 else None, taught, GENERAL)
    return again, np.append(w, b - taught[3]) / taught[2]


def listed(r, row, items):
    """Each request's ten as the gateway orders them, own items first, [(item, whether own)...], by a row of own.npy with the share, or by none, which shows no own item."""
    score = ss.row_of(oa.Numbers(r, r.file["items"]), row[:-1], row[-1]) if row is not None else np.zeros(len(r.of))
    place, places = r.place(score), r.places(score) if row is not None else np.zeros(r.size, int)
    lists = [[None] * n for n in np.minimum(places, r.d["n_own"])]
    for k in np.flatnonzero(place < places[r.of]):
        lists[r.of[k]][place[k]] = (items[r.d["own"][k]], True)
    for k, i in zip(r.new_of, r.d["new"]):
        if len(lists[k]) < sh.K:
            lists[k].append((items[i], False))
    return lists


def files_of(to, export, T, refused):
    """The three files that split.py makes of an export, or of one that it refuses, for too few customers who came back, those that it would cut."""
    if not refused:
        return ba.split_of(to, export, T)
    data, rows = to / "split", sorted(export, key=lambda r: r[2])
    data.mkdir(parents=True, exist_ok=True)
    first, second = ba.split.cuts([t for *_, t in rows])
    for name, some in (("train", rows[:first]), ("valid", rows[first:second]), ("test", rows[second:])):
        with gzip.open(data / f"Shop.{name}.csv.gz", "wt", newline="") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},1,{t}\n" for u, i, t in some)
    return data


def pair(to, data, seed, old):
    """The directories of the bundles that the builder of old and the one of here make of a shop's three files, and which of their files differ."""
    made = []
    for whose, tree in (("old", old), ("new", sh.ROOT)):
        there = sorted((to / whose / "bundle").glob("*/manifest.json"))
        made.append(there[0].parent if there else to / whose / "bundle" / sh.bundle(tree, data, to / whose / "bundle", "Shop", seed, **sh.SHOP))
    files = [{p.name: p.read_bytes() for p in d.iterdir()} for d in made]
    return made, sorted(f for f in files[0].keys() | files[1].keys() if files[0].get(f) != files[1].get(f))


def alike(to, bundle, data, users, T, lists):
    """What the gateway of here answers a small shop's customers on its bundle, with own "auto", beside the study's lists: how many are asked, how many lists hold the same items, how many in the same order, and the own items shown."""
    same = np.zeros(4, int)
    with own.gateway(to / "new", bundle.name, [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port())) as g:
        for u, theirs in zip(users, lists, strict=True):
            ours = [(i["id"], i.get("own", False)) for i in own.ask(g, bundle.name, "/v1/recommend", user_id=u, k=sh.K, ts=T, own="auto")]
            same += 1, sorted(ours) == sorted(theirs), ours == theirs, sum(o for _, o in ours)
    return same.tolist()


def may_differ(again):
    """The files of a bundle that the general weights may change."""
    return [] if again >= build.ENOUGH else sorted(["golden.jsonl", "manifest.json", "own.npy"] + ["again.npy"] * (again == 0))


def built(a):
    """Builds a shop with either builder, and says which files differ; of a small one, how far own.npy is from the study's and how many of the gateway's lists are the study's."""
    shop, old, work = a
    small = len(shop) == 3
    if small:
        name, n, k = shop
        path, to, seed = work / "drawn" / name / f"{n}-{k}.npz", work / "general" / name / f"{n}-{k}", k + 1
        c, T, export, who = ss.shop_of(name, n, k, work)
    else:
        (name, at), seed = shop, 1
        c = oa.case(name, work)
        T, to = c.starts[at], work / "general" / name / f"full-{at}"
        export = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    data = files_of(to, export, T, small and int(np.load(path)["known"]) < build.GOLDEN_CASES)
    (_, new), differ = pair(to, data, seed, old)
    out = {"shop": name, "orders": len({(u, t) for u, _, t in export}), "customers": n if small else len({u for u, *_ in export}), "differ": differ}
    if not small:
        return out
    again, want = study(path)
    got, items, users = np.load(new / "own.npy"), [None, *sorted({i for _, i, _ in export})], who.get("inside", ((), []))[0]
    out |= {"again": again, "off": float(np.abs(got - want).max() / np.abs(want).max())}
    return out | dict(zip(("asked", "items", "order", "own"), alike(to, new, data, users, T, listed(oa.Requests(path, "inside"), want, items) if users else [])))


def product(work, out, old, jobs):
    if not sh.head(old).startswith(OLD):
        sys.exit(f"{old} is at {sh.head(old)}, want {OLD}")
    cells = drawn_shops(work, jobs)
    ten = ten_of(cells)
    with ProcessPoolExecutor(jobs) as ex:
        found = list(ex.map(built, [(shop, old, work) for shop in ten + FULL]))
    small, full = found[:TEN], found[TEN:]
    for x in small:
        if x["differ"] != (may := may_differ(x["again"])):
            sys.exit(f"{x}: other files differ than {may}")
    if any(x["differ"] for x in full):
        sys.exit(f"{full}")
    sh.write(out, ["# The general weights in the product, beside the study's", "", f"`general_row.py product` at {sh.head()}, beside the builder of {OLD}, the commit before. Ten small shops of D214, the first of each shop that they are drawn from and each group in turn, by the split where it takes one there and else by its cuts, and the last period of each full shop. The general row is the mean of all five shops in both, as the product has it. The gateway of here is asked for the customers of the small shop who bought in the 28 days from the build.", "",
                   "| drawn from | customers | orders | who bought an own item again | files that differ from the build before | own.npy against the study's, the largest difference over the largest weight | requests | lists with the study's items | in the study's order | own items shown |", "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|",
                   *(f"| {x['shop']} | {x['customers']:,} | {x['orders']:,} | {x['again']} | {', '.join(x['differ']) or 'none'} | {x['off']:.1e} | {x['asked']:,} | {x['items']:,} | {x['order']:,} | {x['own'] / max(x['asked'], 1):.2f} |" for x in small),
                   *(f"| all of {x['shop']} | {x['customers']:,} | {x['orders']:,} | 50 or more | {', '.join(x['differ']) or 'none'} | | | | | |" for x in full)])


# The border


def moved(r, one, other):
    """Of two rows' lists: how many of each request's ten items the first has and the second lacks."""
    out = np.zeros(r.size)
    mine, theirs = (shown(r, row) for row in (one, other))
    for of, a, b in zip((r.of, r.new_of), mine, theirs):
        out += np.bincount(of, a & ~b, r.size)
    return out


def shown(r, row):
    """Which own items and which new ones stand among the ten by a row."""
    score = ss.row_of(oa.Numbers(r, r.file["items"]), row[:-1], row[-1])
    places = np.minimum(r.places(score), r.d["n_own"])
    return r.place(score) < places[r.of], np.arange(len(r.new_of)) - np.searchsorted(r.new_of, r.new_of) < (sh.K - places)[r.new_of]


def rows_of(taught, without=None):
    """The drawn row and the shop's own, on the ranker's scale, by all the lessons or without those of the customer at the place without."""
    numbers, y, slope, bias = taught
    x = numbers.of(ss.AUTO, math.inf, 0)
    if without is not None:
        keep = numbers.r.of != without
        x, y = x[keep], y[keep]
    return [np.append(w, b - bias) / slope for w, b in (ss.drawn_to(x, y, GENERAL, WAY.pull), build.fit_logistic(x, y))]


def near(path):
    """Of a small shop near the border what a request finds and shows by either row, how much of its ten the one has and the other lacks, and how much of it a lesson more moves."""
    taught = ss.lessons_of(path)
    again = ss.again_of(taught)
    if not NEAR[0] <= again <= NEAR[1]:
        return None
    drawn, plain = rows_of(taught)
    who = np.unique(taught[0].r.of[taught[1]])
    some = np.random.default_rng(1).choice(who, 5, replace=False)
    less = [rows_of(taught, int(u)) for u in some]
    out = {"source": ss.source_of(path.parent.name), "again": again}
    with np.load(path) as d:
        kinds = [w for w in ss.WHO if f"{w}/user" in d.files]
    for w in kinds:
        r = oa.Requests(path, w)
        numbers = oa.Numbers(r, r.file["items"])

        def right(row):
            score = ss.row_of(numbers, row[:-1], row[-1])
            places = r.places(score)
            return np.append(r.right(r.place(score), places).sum(0), np.minimum(places, r.d["n_own"]).sum())
        moves = moved(r, drawn, plain)
        out[w] = np.array([r.size, *right(drawn), *right(plain), moves.sum(), (moves > 0).sum(), *(np.mean([moved(r, a, x[k]).sum() for x in less]) for k, a in enumerate((drawn, plain)))])
    return out


def border(work, out, jobs):
    with ProcessPoolExecutor(jobs) as ex:
        found = [x for x in ex.map(near, ss.kept(work) + sorted(p for p in (work / "cuts").glob("*/*.npz") if ".half" not in p.name)) if x]
    lines = []
    for source in dict.fromkeys(x["source"] for x in found):
        for w, title in ss.WHO.items():
            some = [x for x in found if x["source"] == source and w in x]
            if not some:
                continue
            n, *s = np.sum([x[w] for x in some], 0)
            a, b = s[0] + s[1], s[3] + s[4]
            cell = [ss.Counted(source, "", 0, 0, True, {w: {"drawn": x[w][[1, 2, 3, 0]], "own": x[w][[4, 5, 6, 0]]}}) for x in some]
            change = oa.span(ss.over_shops([cell], w, "own", "drawn")) if len(some) >= 3 else f"{b / a - 1:+.1%}"
            lines.append(f"| {source} | {len(some)} | {title} | {n:,.0f} | {s[0] / n:.4f} + {s[1] / n:.4f}, {s[2] / n:.2f} | {s[3] / n:.4f} + {s[4] / n:.4f}, {s[5] / n:.2f} | {change} | {s[7] / n:.0%} | {s[6] / n:.2f} | {s[8] / n:.2f} | {s[9] / n:.2f} |")
    sh.write(out, ["# The fiftieth customer who bought an own item again", "", f"`general_row.py border` at {sh.head()}. The small shops of `small_shops.py draw`, and the larger ones that it cuts, which are asked for their own customers alone, where {NEAR[0]} to {NEAR[1]} of the customers who taught bought an own item again, each asked by the weights drawn to the general row, which it has up to 49, and by its own alone, which it has from 50 on, both taught by the same orders. Right items of ten: bought before + new, and own items shown.", "",
                   "The last two columns say how many of the ten change when one such customer fewer teaches the same kind of weights, a mean over five drawn ones: what a customer more does without the border.", "",
                   "| drawn from | shops | asked | requests | drawn to the general row | its own weights | change at the border | lists that change | items of ten that change | one customer fewer, drawn | one fewer, its own |", "|---|---:|---|---:|---|---|---|---:|---:|---:|---:|", *lines])


# Where the general weights end


STEPS = ((50, 99), (100, 199), (200, 10**9))  # who bought an own item again


def with_share(path):
    """Of a small shop with 50 or more what 0.5.0's weights find and what those with the share do, as Counted."""
    taught = ss.lessons_of(path)
    again = ss.again_of(taught)
    if again < build.ENOUGH:
        return None
    who = {}
    with np.load(path) as d:
        kinds, orders = [w for w in ss.WHO if f"{w}/user" in d.files], int(d["orders"])
    for w in kinds:
        r = oa.Requests(path, w)
        who[w] = {way: np.append(x.sum(0), r.size) for way, x in ((ss.TODAY, ss.by_050(r)), ("share", ss.shown_by(r, oa.Numbers(r, r.file["items"]), ss.row_by(None, taught, None), *taught[2:])))}
    lo, hi = next(s for s in STEPS if s[0] <= again <= s[1])
    return ss.Counted(ss.source_of(path.parent.name), f"{lo} to {hi}" if hi < 10**9 else f"{lo} or more", 0, orders, True, who)


def fifty(work, out, jobs):
    with ProcessPoolExecutor(jobs) as ex:
        found = [x for x in ex.map(with_share, ss.kept(work) + sorted(p for p in (work / "cuts").glob("*/*.npz") if ".half" not in p.name)) if x]
    lines = []
    for (source, group), cell in sorted(ss.cells_of(found, 1).items(), key=lambda x: (x[0][0], int(x[0][1].split()[0]))):
        for w, title in ss.WHO.items():
            if some := [x for x in cell if w in x.who]:
                a, b = (ss.per_request(some, w, way) for way in (ss.TODAY, "share"))
                change = oa.span(ss.over_shops([some], w, "share")) if len(some) >= 3 else f"{b[:2].sum() / a[:2].sum() - 1:+.1%}"
                lines.append(f"| {source} | {group} | {len(some)} | {np.median([x.orders for x in some]):,.0f} | {title} | {sum(x.who[w]['share'][3] for x in some):,.0f} | {ss.cell_text(a)} | {ss.cell_text(b)} | {change} | {b[1] / a[1] - 1:+.1%} |")
    sh.write(out, ["# The repurchase share over 0.5.0 where 50 or more customers bought an own item again", "", f"`general_row.py fifty` at {sh.head()}. The small shops of `small_shops.py draw` and the larger ones that it cuts, which are asked for their own customers alone. Both by weights that the shop's own orders teach, 0.5.0's without the share. Right items of ten: bought before + new, and own items shown. 95% intervals over {sh.RESAMPLES:,} draws of the shops, from three shops on.", "",
                   "| drawn from | who bought an own item again | shops | orders, the median | asked | requests | 0.5.0 | with the share | change | right new items |", "|---|---|---:|---:|---|---:|---|---|---|---:|", *lines])


def answers_of(to, tree, version, data, users, T):
    """What the gateway of tree answers users with a bundle in to, items and scores, without own, with 5 and with \"auto\"."""
    with own.gateway(to, version, [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as g:
        return [own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **more) for more in ({}, {"own": 5}, {"own": "auto"}) for u in users]


# How build.py is set where the registration refuses the general weights, and where it refuses the share too.
FORMS = {"the share from 50 on": {"FEW_ARE_DRAWN": False}, "neither": {"FEW_ARE_DRAWN": False, "ENOUGH": math.inf}}


def as_released(a):
    """A shop's bundle by the builder of one tree and by that of another, with sets there, in a directory of its form, asked by each one's gateway for the shop's own customers: which files differ, and how many answers there are and are the same."""
    shop, trees, form, read = a
    work, sets = read / "few" / form.replace(" ", "-"), FORMS.get(form)
    if len(shop) == 3:
        name, n, k = shop
        to, seed = work / name / f"{n}-{k}", k + 1
        c, T, export, who = ss.shop_of(name, n, k, read)
        users, refused = who.get("inside", ((), []))[0], int(np.load(read / "drawn" / name / f"{n}-{k}.npz")["known"]) < build.GOLDEN_CASES
    else:
        (name, at), seed, refused = shop, 1, False
        c = oa.case(name, read)
        T, to, users = c.starts[at], work / name / f"full-{at}", oa.customers_of(c.rows, c.starts[at])
        export = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    data, files, got = files_of(to, export, T, refused), [], []
    for k, tree in enumerate(trees):
        there = sorted((to / str(k) / "bundle").glob("*/manifest.json"))
        version = there[0].parent.name if there else sh.bundle(tree, data, to / str(k) / "bundle", "Shop", seed, **({"sets": sets} if k and sets else {}), **sh.SHOP)
        files.append({p.name: p.read_bytes() for p in (to / str(k) / "bundle" / version).iterdir()})
        got.append(answers_of(to / str(k), tree, version, data, users, T))
    manifests = [json.loads(f["manifest.json"]) for f in files]
    fields = sorted(k for k in manifests[0].keys() | manifests[1].keys() if manifests[0].get(k) != manifests[1].get(k))
    differ = [f if f != "manifest.json" else f"manifest.json in {', '.join(fields)}" for f in sorted(files[0].keys() | files[1].keys()) if files[0].get(f) != files[1].get(f)]
    return name, len({(u, t) for u, _, t in export}), differ, len(got[0]), sum(x == y for x, y in zip(*got, strict=True))


def few(work, out, old, land, jobs):
    for tree, want in ((old, RELEASED), (land, LAND)):
        if not sh.head(tree).startswith(want):
            sys.exit(f"{tree} is at {sh.head(tree)}, want {want}")
    taught = {shop: ss.again_of(ss.lessons_of(p)) for shop in ss.SHOPS if (p := work / "drawn" / shop[0] / f"{shop[1]}-{shop[2]}.npz").exists() and "taught/ts" in np.load(p).files}
    shops_ = dict.fromkeys(ten_of(drawn_shops(work, jobs)) + [next(shop for shop, n in taught.items() if n == want) for want in (49, 50)])
    with ProcessPoolExecutor(jobs) as ex:
        todo = [(shop, (old, sh.ROOT), form, work) for form in FORMS for shop in shops_] + [(("X5-0", 1), (old, sh.ROOT), "neither", work), (("X5-0", 1), (old, land), LAND, work)]
        lines = []
        for (shop, _, form, _), (name, orders, differ, n, same) in zip(todo, ex.map(as_released, todo)):
            if (differ or same < n) and not (form == "the share from 50 on" and taught[shop] >= build.ENOUGH):
                sys.exit(f"{shop}: {differ}, {same} of {n} answers")
            lines.append(f"| {name} | {orders:,} | {taught.get(shop, '50 or more')} | {form} | {', '.join(differ) or 'none'} | {n:,} | {same:,} |")
    sh.write(out, ["# A small shop without the general weights, and the two commits of 0.5.0", "", f"`general_row.py few` at {sh.head()}, beside the builder and the gateway of {RELEASED}, which 0.5.0 is made of. Beside them the builder and the gateway of this commit with `FEW_ARE_DRAWN` False, by which a shop has the share from 50 customers on who bought an item again, and with `ENOUGH` `math.inf` too, by which none has it. They are counted on the ten small shops of [product.md](product.md) and on one with 49 customers who bought an own item again and one with 50, and neither on a shop of X5. {LAND} is what will be released as 0.5.0. The answers are those for the shop's own customers who bought in the 28 days from the build, without `own`, with 5 and with \"auto\", item by item with the scores.", "",
                   f"| shop | orders | who bought an own item again | built as | files of the bundle that differ from {RELEASED}'s | answers | the same |", "|---|---:|---:|---|---|---:|---:|", *lines])


# README.md's made-up shop


MOMENTS, EXPORTED = 14, 1_766_692_000_000  # how many, and the first, in December 2025


def moment(a):
    """The own items among customer 2000's ten in the made-up shop exported at the moment k, asked a minute later, by the builder before and by that of here, and how many who teach bought an item again."""
    k, old, work = a
    to, now = work / "made-up" / str(k), EXPORTED + k * 7_919_311  # over two hours further each time, to the millisecond
    to.mkdir(parents=True, exist_ok=True)
    sample_orders.write_orders(to, now)
    if not (to / "split").exists():
        with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
            ba.split.main([str(to / "orders.csv"), str(to / "split"), "--category", "Shop", "--for-sale", str(to / "for-sale.csv")])
    out = []
    for whose, bundle in zip(("old", "new"), pair(to, to / "split", 1, old)[0]):
        with own.gateway(to / whose, bundle.name, [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port())) as g:
            out.append(sum(i.get("own", False) for i in own.ask(g, bundle.name, "/v1/recommend", user_id="2000", k=sh.K, ts=now + 60_000, own="auto")))
    return out


def made_up(work, out, old, jobs):
    if not sh.head(old).startswith(OLD):
        sys.exit(f"{old} is at {sh.head(old)}, want {OLD}")
    with ProcessPoolExecutor(jobs) as ex:
        found = list(ex.map(moment, [(k, old, work) for k in range(MOMENTS)]))
    sh.write(out, ["# Own items for customer 2000 of README.md's made-up shop", "", f"`general_row.py made-up` at {sh.head()}, beside the builder of {OLD}. The shop of `sample_orders.py`, whose orders are the same each time and end at {MOMENTS} other moments. Of the ten items with `own` \"auto\" those that the customer had bought.", "",
                   "| export | before | with the general weights |", "|---:|---:|---:|", *(f"| {k + 1} | {a} | {b} |" for k, (a, b) in enumerate(found)), "", "Before {} to {}, now {} to {}.".format(*(f([x[c] for x in found]) for c in (0, 1) for f in (min, max)))])


# A customer's day as one order


MERGED = ("electronics", "cosmetics")
NAMES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES, "ln(1 + times bought)", "ln(repurchase share)"]


def learned(a):
    """The own items' weights that a full shop's bundle teaches, as own_auto.py's read makes it, with its lines as they are or with a customer's day as one order."""
    name, at, seed, merged, work = a
    path = work / "days" / ("merged" if merged else "as-it-is") / name / f"{seed}-{at}.npz"
    if not path.exists():
        build.SEED, c = seed, oa.case(name, work)
        known = [r for r in c.rows if c.starts[at] - ba.EXPORT <= r[2] < c.starts[at]]
        if merged:
            x = shape.by_day(shape.lines_of(known))[0]
            known = sorted(zip(x.users[x.u].tolist(), x.items[x.i].tolist(), x.t.tolist()), key=lambda r: r[2])
        ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
        together.save(path, **oa.bundle_of(known, ix, c, fresh.State(known, ix, c.retention))[2])
        print(name, at, seed, "merged" if merged else "as it is", flush=True)
    return ss.row_taught(path)


def of_the_record():
    """{shop: its weights} by the table that ends check.md."""
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (sh.ROOT / "bench-results/small-shops/check.md").read_text().split("## The general row")[1].splitlines() if line.startswith("| ")]
    return {r[0]: np.array(list(map(float, r[1:]))) for r in rows if r[0] in oa.SETS}


def with_general(a):
    """Of a small shop's own customers with the general weights and with others: the right items by either, and how many of the ten differ."""
    path, other = a
    taught, r = ss.lessons_of(path), oa.Requests(path, "inside")
    if ss.again_of(taught) >= build.ENOUGH:
        return None
    numbers, rows = oa.Numbers(r, r.file["items"]), [ss.row_by(WAY, taught, general) for general in (GENERAL, other)]
    right = [ss.shown_by(r, numbers, row, *taught[2:]).sum(0) for row in rows]
    return path.parent.name, np.array([r.size, right[0][:2].sum(), right[1][:2].sum(), moved(r, *(np.append(w, b - taught[3]) / taught[2] for w, b, _ in rows)).sum()], float)


def days(work, out, jobs):
    todo = [(name, at, seed, merged, work) for merged in (False, True) for name in MERGED for at in range(len(oa.case(name, work).starts)) for seed in oa.SEEDS]
    record, got = of_the_record(), {}
    with ProcessPoolExecutor(jobs) as ex:
        for (name, _, _, merged, _), w in zip(todo, ex.map(learned, todo)):
            got.setdefault((name, merged), []).append(w)
        got = {k: np.mean(w, 0) for k, w in got.items()}
        for name in MERGED:
            if (off := np.abs(got[name, False] - record[name]).max()) > .0006:
                sys.exit(f"{name}: the weights as it is differ from check.md's by {off}")
        other = np.mean([got[name, True] if name in MERGED else w for name, w in record.items()], 0)
        some = [x for x in ex.map(with_general, [(p, other) for p in ss.kept(work) if "inside/user" in np.load(p).files]) if x]
    rows = [(name, got[name, False], got[name, True]) for name in MERGED] + [("**the mean of the five**", GENERAL, other)]
    lines = [f"| {name}, {what} | " + " | ".join(f"{x:.3f}" for x in w) + " |" for name, a, b in rows for what, w in (("as it is", a), ("a day is one order", b), ("the difference", b - a))]
    small = []
    for source in dict.fromkeys(name for name, _ in some):
        x = np.sum([x for name, x in some if name == source], 0)
        small.append(f"| {source} | {sum(name == source for name, _ in some)} | {x[0]:,.0f} | {x[1] / x[0]:.4f} | {x[2] / x[0]:.4f} | {x[2] / x[1] - 1:+.2%} | {x[3] / x[0]:.2f} |")
    sh.write(out, ["# The general weights if a customer's day is one order", "", f"`general_row.py days` at {sh.head()}. The weights that `electronics` and `cosmetics` teach, a mean over their bundles, each of three seeds of ALS, learned once more with all that a customer buys on one day at the moment of the first of it (D263). As it is they are check.md's, or the program ends. X5, Ta-Feng and `uci` stay as they are.", "",
                   "| shop | " + " | ".join(NAMES) + " |", "|---|" + "---:|" * len(NAMES), *lines, "", "What the difference of the mean does to the small shops that were read and have fewer than 50 customers who bought an own item again, asked for their own customers, whose lines stay as they are:", "",
                   "| drawn from | shops | requests | right of ten with the product's general weights | with the others | change | items of ten that differ |", "|---|---:|---:|---:|---:|---:|---:|", *small])


# Where nobody buys again


def never(work, out, data):
    c = ba.case("Video_Games", data, HERE, work)
    T = c.starts[0]
    known, path = [r for r in c.rows if T - ba.EXPORT <= r[2] < T], work / "never.npz"
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    if not path.exists():
        rows = known + [r for r in c.rows if T <= r[2] < T + ba.SPAN]
        ss.keep(path, 1, c, T, known, {"inside": (oa.customers_of(rows, T), rows)})
    taught, r = ss.lessons_of(path), oa.Requests(path, "inside")
    again, numbers = ss.again_of(taught), oa.Numbers(r, r.file["items"])
    before, after = (ss.shown_by(r, numbers, ss.row_by(way, taught, GENERAL), *taught[2:]) for way in (None, WAY))
    sh.write(out, ["# The general weights where nobody can buy an item again", "", f"`general_row.py never` at {sh.head()}, on the reviews of Video_Games, which hold no customer and item twice: a bundle of the three years before {np.datetime64(T, 'ms').astype('datetime64[D]')}, asked with `own` \"auto\" for the {r.size:,} customers who came back in the 28 days from it. {again} of {taught[0].r.size:,} customers who teach bought an item again. Before there was no own item in any list. Each one shown now takes the place of a new one.", "",
                   f"- Own items shown: {int(after[:, 2].sum()):,} in {(after[:, 2] > 0).sum():,} of {r.size:,} lists, {after[:, 2].sum() / 10 / r.size:.2%} of the places", f"- Right new items: {int(before[:, 1].sum()):,} before, {int(after[:, 1].sum()):,} now", f"- Requests that teach: {int(r.file['teach']):,}"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The general weights of a small shop's own items (D259, D260).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("product", "border", "never", "made-up", "days", "fifty", "few"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step in ("product", "made-up", "few"):
            s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
        if step == "few":
            s.add_argument("--land", type=pathlib.Path, required=True, metavar="TREE")
        if step == "never":
            s.add_argument("--data", type=pathlib.Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "product":
        product(a.work.resolve(), a.out, a.old.resolve(), a.jobs)
    elif a.step == "made-up":
        made_up(a.work.resolve(), a.out, a.old.resolve(), a.jobs)
    elif a.step == "fifty":
        fifty(a.work.resolve(), a.out, a.jobs)
    elif a.step == "few":
        few(a.work.resolve(), a.out, a.old.resolve(), a.land.resolve(), a.jobs)
    elif a.step == "days":
        days(a.work.resolve(), a.out, a.jobs)
    elif a.step == "never":
        never(a.work.resolve(), a.out, a.data.resolve())
    else:
        border(a.work.resolve(), a.out, a.jobs)
