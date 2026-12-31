import random

import numpy as np

import build
import pages_people as pp


def test_tables():
    """Each way's rows equal a plain reading of the rule: at least PEOPLE customers with both items, by either count, and PEOPLE more with the
    asked one alone, of which the cap `half` asks as many as have both under SMALL buyers."""
    rng = random.Random(415)
    for users, items in ((40, 9), (150, 12)):  # items with fewer than SMALL buyers and with more
        rows = [(f"u{u}", f"i{min(rng.randrange(items), rng.randrange(items)):02d}", t) for t in range(9 * users) for u in [rng.randrange(users)]]
        ix = {i: n + 1 for n, i in enumerate(sorted({i for _, i, _ in rows}))}
        seqs, got = build.sequences(rows, ix), pp.tables(rows, ix, pp.WAYS["choice"] + pp.WAYS["order"])
        for count, cap, order in pp.WAYS["choice"] + pp.WAYS["order"]:
            way = pp.named((count, cap, order))
            def together(i, j):
                span = len(rows) if count == "whole" else build.COOC_WINDOW
                return sum(any(abs(a - b) <= span for a, x in enumerate(s) for b, y in enumerate(s) if (x, y) == (i, j)) for s in seqs.values())
            for i in ix.values():
                buyers, row = sum(i in s for s in seqs.values()), []
                for j in set(ix.values()) - {i}:
                    both = sum({i, j} <= set(s) for s in seqs.values())
                    if together(i, j) >= pp.PEOPLE and buyers - both >= pp.PEOPLE and (cap == "others" or buyers >= pp.SMALL or 2 * both <= buyers):
                        people, in_all = together(i, j), sum(j in s for s in seqs.values())
                        row.append({"exact": (-people, j), "in fives": (-(people // 5), -in_all, j), "in fives, fewest": (-(people // 5), in_all, j)}[order])
                assert got[way][i][got[way][i] > 0].tolist() == [r[-1] for r in sorted(row)], (way, i)
        for table in (build.similar_table(rows, ix), build.similar_table(rows[::-1], ix, at_once=7)):
            assert np.array_equal(table, got["whole, others"])  # what the build writes is what was measured
        assert (got["whole, half"] != got["whole, others"]).any()


def test_counted(monkeypatch):
    """Who alone bought a rare item shows on its page of 0.5.0 with what else they bought, and no longer without their orders or by the rule."""
    monkeypatch.setattr(pp, "FOLDS", 5)
    rng, day = random.Random(1), pp.DAY
    rows = [(f"u{u:02d}", f"i{rng.randrange(20):02d}", 400 * day + n * day // 8) for n in range(400) for u in [rng.randrange(40)]]
    rows += [("alone", f"rare-{k}", (420 + k) * day) for k in range(4)]
    got = pp.counted(rows, pp.WAYS["attack"])
    page = got[pp.BEFORE, "1"]
    assert page["asks"] == 4 and page["with row hits"] == 12  # the three others, of each of the four
    assert page["without row"] == page["without hits"] == 0
    for way in map(pp.named, pp.WAYS["attack"]):
        assert got[way, "1"]["with row"] == got[way, "1"]["with hits"] == 0


def test_cut():
    """Whole customers, until they have the orders; the lines of one moment are one order."""
    rows = [(f"u{u}", f"i{k}", t) for u in range(30) for t in range(4) for k in range(3)]
    got = pp.cut(rows, 20, 1)
    assert len({u for u, *_ in got}) == 5 and len(got) == 5 * 12
    assert np.isin(got, rows).all() and pp.cut(rows, 20, 2) != got
    assert len({u for u, *_ in pp.cut(rows, 20, 1, until=2)}) == 10
