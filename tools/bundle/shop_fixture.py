"""A made-up shop's three files, from whose oldest seqrec-lab made the export in fixtures/export (fixtures/README.md).

usage: shop_fixture.py DIR    writes Shop.train.csv.gz, Shop.valid.csv.gz and Shop.test.csv.gz into DIR
"""

import gzip
import pathlib
import random
import sys

HOUR, DAY = 3_600_000, 86_400_000
START = 1_704_067_200_000  # 2024-01-01
END = START + 100 * DAY


def rows(seed=16):
    """(customer, item, time), by time; the export is of the seed 16. 240 customers place orders of one to five items at one time, over 100 days, and
    buy again. Customers strange-0 to strange-9 buy only items that nobody else buys, and customer c000 has 200 events
    more on three items, more events than the encoder takes."""
    rng = random.Random(seed)
    out = []
    for c in range(240):
        for _ in range(rng.randint(4, 9)):
            t = START + rng.randrange(100 * 24) * HOUR
            taste = 12 * (c % 5)
            for _ in range(rng.randint(1, 5)):
                out.append((f"c{c:03d}", f"sku-{(taste + min(rng.randrange(60), rng.randrange(60))) % 60:02d}", t))
    for c in range(10):
        out += [(f"strange-{c}", f"rare-{c}{k}", START + (c + 9 * k) * DAY) for k in range(11)]
    out += [("c000", f"sku-{k % 3:02d}", START + 10 * DAY + k * HOUR) for k in range(200)]
    return sorted(set(out), key=lambda r: (r[2], r[0], r[1]))


def write(d, rows, days=(80, 90)):
    """The files in d of rows: train up to the first of days, valid up to the second."""
    cuts = [START + n * DAY for n in days]
    for name, lo, hi in zip(("train", "valid", "test"), (0, *cuts), (*cuts, float("inf"))):
        with gzip.open(d / f"Shop.{name}.csv.gz", "wt", newline="") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},1,{t}\n" for u, i, t in rows if lo <= t < hi)


if __name__ == "__main__":
    write(pathlib.Path(sys.argv[1]), rows())
