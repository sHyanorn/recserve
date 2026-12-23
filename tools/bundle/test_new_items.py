"""new_items.py on a shop of a few customers, counted by hand."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

import new_items

DAY = new_items.DAY


def test_month(monkeypatch):
    """Two customers buy in the one week: one of them the new item whose description is that of an item they have. A
    plain answer holds what they buy of the known items and never a new one, which leaves the new to the last places."""
    monkeypatch.setattr(new_items, "K", 2)
    names = ["red cup", "blue plate", "green vase", "red cup large", "steel fork"]  # the last two are new
    start = 100 * DAY
    events = [(start - 40 * DAY, 0, 0), (start - 39 * DAY, 1, 1), (start - 38 * DAY, 2, 0), (start - 37 * DAY, 2, 2), (start - 3 * DAY, 2, 1),
              (start + DAY, 0, 3), (start + DAY, 0, 2), (start + 2 * DAY, 1, 1), (start + 2 * DAY, 1, 0), (start + 6 * DAY, 3, 4)]
    t, u, i = (np.array(c) for c in zip(*events))
    first = np.array([t[i == n].min() for n in range(len(names))])
    text = TfidfVectorizer(sublinear_tf=True).fit_transform(names)
    asked, places, given, news, bought = new_items.month(t, u, i, text, first, (4, len(names)), start, start + 7 * DAY)
    assert (asked, news) == (2, [2])  # the fourth customer has bought nothing before
    assert places.sum() == 2  # the vase of the first, the cup of the second
    assert list(bought) == [3, 1]  # the plate that the second buys again is not new to them
    assert list(given["text"]) == [1, 1]
    assert list(given["chance"]) == [0.5, 1]
