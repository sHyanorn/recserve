import datetime

import own

T = datetime.datetime(2010, 6, 1)


def test_clean():
    """Cancellations, rows without a customer and stock codes that are no
    product's are left out, each counted under the first that applies."""
    def row(invoice, code, customer):
        return invoice, code, "a thing", 1, T, 1.0, customer, "France"
    kept, out = own.clean([row(1, 85048, 13085), row(1, "79323P", 13085), row("C2", 85048, 13085), row("C2", "POST", None),
                           row(3, 85048, None), row(4, "POST", 13085), row(4, "M", 13085), row(4, "gift_0001_20", 13085)])
    assert kept == [("13085", "85048", T), ("13085", "79323P", T)]
    assert out == {"cancellations": 2, "no customer": 1, "no product": 3}


def test_table():
    """Two customers, one in two weeks: means over the three rows, hits on
    own and on new items apart, the customers short of own items, and the
    criterion's two ratios. A resample of one customer alone bounds the
    intervals."""
    rows = [("a", 4, [(0, 2, 0), (1, 2, 3), (3, 1, 5), (3, 0, 7), (4, 0, 10)]),
            ("a", 2, [(0, 1, 0), (0, 1, 2), (1, 1, 2), (1, 1, 2), (1, 1, 2)]),
            ("b", 1, [(0, 1, 0), (0, 1, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)])]
    lines = own.table(rows).splitlines()
    assert lines[2] == "| 0 | 0.1333 | 0.1000 to 0.1500 | 0.0000 | 0.1333 | 0.6667 | 0.5000 to 1.0000 | 0 |"
    assert lines[4] == "| 5 | 0.2000 | 0.0000 to 0.3000 | 0.1333 | 0.0667 | 0.6667 | 0.0000 to 1.0000 | 2 |"
    assert lines[-2:] == ["- p@10 at 5 of 10 over that at 0: 1.50, 95% interval 0.00 to 2.00",
                          "- hits on new items at 5 of 10 over those at 0: 0.50"]
