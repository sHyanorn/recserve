import numpy as np

import arrivals
from fresh import DAY


def test_a_week_is_counted_by_what_was_bought_before_it():
    """Against a plain loop: a purchase of the week itself makes an item no older, but for the count by days, and a customer who comes for the first time in the week is asked nothing."""
    rng = np.random.default_rng(3)
    t = np.sort(rng.integers(0, 70 * DAY, 3000))
    u, i = rng.integers(0, 900, 3000), (rng.pareto(1, 3000) * 9 + t // (2 * DAY)).astype(int) % 900
    starts = [42 * DAY + k * arrivals.WEEK for k in range(4)]
    want = np.zeros((4, 10), int)
    rows = list(zip(u.tolist(), i.tolist(), t.tolist()))
    for n, (who, item, ts) in enumerate(rows):
        k = (ts - starts[0]) // arrivals.WEEK
        if k < 0:
            continue
        sold = [r for r in rows[:n] if r[1] == item]
        old = sum(r[2] < starts[k] for r in sold)
        kinds = [1, old == 0, 1 <= old <= 4, not any(r[2] < ts // DAY * DAY for r in sold), not sold]
        want[k, :5] += np.array(kinds, int)
        if any(r[0] == who and r[2] < starts[k] for r in rows) and not any(r[0] == who and r[2] < starts[k] for r in sold):
            want[k, 5:] += np.array(kinds, int)
    assert (want[:, [1, 2, 3, 4, 6, 7]].sum(0) > 20).all()  # each kind is there
    np.testing.assert_array_equal(arrivals.counted(u, i, t, starts), want)


def test_the_day_from_which_an_item_was_there():
    assert arrivals.there({"Date First Available": "April 3, 2022"}) == 1648944000000
    assert arrivals.there({"Publisher": "Little, Brown and Company; 1st edition (May 8, 2012)"}) == 1336435200000
    assert arrivals.there({"Publisher": "Heinemann"}) is None
