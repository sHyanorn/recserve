"""general_row.py: what it holds the product against is the study's, and how much of two lists differs is a plain count."""

import build  # first: it limits BLAS to one thread before numpy loads
import general_row as g
import own_auto as oa
import small_shops as ss
from test_small_shops import shop, small, the_builder_s_seed  # noqa: F401

import numpy as np


def test_what_moves_between_two_rows_is_a_plain_count(shop):  # noqa: F811
    path = shop[1]
    r, taught = oa.Requests(path, "inside"), ss.lessons_of(path)
    items = [None, *(f"item {k}" for k in range(1, len(r.file["items"])))]
    drawn, plain = g.rows_of(taught)
    a, b = (g.listed(r, row, items) for row in (drawn, plain))
    assert g.moved(r, drawn, plain).tolist() == [len(set(x) - set(y)) for x, y in zip(a, b)] and g.moved(r, drawn, drawn).sum() == 0
    assert g.moved(r, drawn, g.GENERAL[::-1].tolist() + [9.]).sum() > 0
    assert all(len({i for i, _ in x}) == len(x) for x in a)


def test_a_customer_fewer_teaches_as_the_others_alone(shop):  # noqa: F811
    """rows_of without a customer gives the rows that the other lessons teach, and the study's weights are the product's side of ENOUGH."""
    taught = ss.lessons_of(shop[1])
    numbers, y, *line = taught
    who = int(np.unique(numbers.r.of[y])[0])
    x, keep = numbers.of(ss.AUTO, np.inf, 0), numbers.r.of != who
    w, b = build.fit_logistic(x[keep], y[keep])
    assert np.allclose(g.rows_of(taught, who)[1], np.append(w, b - line[1]) / line[0]) and not np.allclose(g.rows_of(taught)[1], g.rows_of(taught, who)[1])
    again, row = g.study(shop[1])
    assert 0 < again < build.ENOUGH and np.allclose(row, g.rows_of(taught)[0])
