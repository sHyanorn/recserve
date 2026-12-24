"""repeats.py: the figures it takes from the tables, and its rule."""

import repeats
import split


def test_the_gains_are_those_of_the_tables():
    assert repeats.gains() == {"uci": 1.51, "cosmetics": 1.22, "electronics": 1.04, "X5": 1.30, "Ta-Feng": 1.20}


def test_the_line_is_the_least_share_of_the_shops_that_gain():
    gain = {"a": 1.5, "b": 1.1, "c": 1.09}
    assert repeats.line_of({"a": .4, "b": .2599, "c": .1}, gain) == .25
    assert repeats.line_of({"a": .4, "b": .5, "c": .45}, gain) == .4


def test_the_split_says_what_was_counted():
    """Its line and the figures of its sentence are those of repeats.md."""
    rows = [line.split("|")[1:5] for line in (repeats.RESULTS / "repeats.md").read_text().splitlines() if line.endswith(" times |")]
    shares = {name.strip(): float(share.strip(" %")) / 100 for name, _, share, _ in rows}
    assert len(shares) == 5 and split.REPEATS == repeats.line_of(shares, repeats.gains())
    gained = [share for name, share in shares.items() if name != "electronics"]
    assert [f"{share:.1%}" for share in (min(gained), max(gained), shares["electronics"])] == ["5.5%", "45.0%", "18.9%"]


def test_the_share_is_that_of_a_plain_count():
    rows = sorted((t, f"u{t * 7 % 5}", f"i{t * 3 % 4 if t % 3 else t}") for t in [*range(60), *range(50, 60)])
    newest = rows[split.cuts([t for t, *_ in rows])[1]:]
    assert 0 < split.bought_again(rows, newest) == sum(any(r[1:] == n[1:] and r[0] < n[0] for r in rows) for n in newest) / len(newest) < 1
