"""small_lists.py: what it teaches and asks is what small_column.py's replay does, which is held to the gateways, and what stands below a right item is counted by hand."""

import build  # first: it limits BLAS to one thread before numpy loads
import small_column as sc
import small_lists as s
from test_own_auto import the_builder_s_seed  # noqa: F401
from test_small_column import small  # noqa: F401

import numpy as np


def test_the_lists_are_the_replay_s(small):  # noqa: F811
    """The ranker and the weights of own items taught by lessons order what requests gives as small_column.py's do, for the shop's own customers and for others."""
    (_, start, export, who), _ = small
    shop = sc.Shop(export)
    rankers, own, *_ = sc.taught(shop, (build.PARTNERS,))
    queries, taught = s.lessons(shop)
    n = len(s.FEATURES)
    graph, _ = build.train_ranker(queries, n, False)
    score, weights, names = s.p.scorer(graph), build.own_weights(taught, build.unseen_scores(taught, n, False), build.OWN_GENERAL), [None, *shop.ix]
    side = f"{sc.column(build.PARTNERS)}, the share"
    for users, theirs in who.values():
        rows = [r for r in theirs if r[2] < start]
        want = sc.lists(shop, rows, [(u, start) for u in users], rankers, own, (build.PARTNERS,))
        got = list(s.requests(shop, rows, users, start))
        assert len(users) - 1 <= len(got) <= len(users)  # one of the others bought last over a year ago
        for r, ids, x, mine, own_x in got:
            new, auto = want[sc.NEW, sc.column(build.PARTNERS)][r], want[sc.AUTO, side][r]
            marks = np.append(score(x), build.own_scores(weights, own_x))
            assert [names[i] for i in s.p.ten(marks[: len(ids)], ids) if i] == new
            assert {names[i] for i in s.p.ten(marks, np.append(ids, mine)) if i} == set(auto)


def test_what_stands_below_a_right_item():
    """Of four others an item with two lower ones and an equal stands above 2.5, and by a column that says nothing above half."""
    columns = np.array([[3, 1], [1, 1], [3, 1], [2, 1], [9, 1]], float)
    assert s.below(columns, np.array([True, False, False, False, True])).tolist() == [[2.5 / 4, .5], [1, .5]]
    assert s.below(columns, np.zeros(5, bool)).shape == (0, 2)
