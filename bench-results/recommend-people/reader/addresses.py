"""How newcomer.py's count comes out when somebody opens a product to the rule: so many made-up customers more, each with an order of the product and of
one popular one, that seven have it. And somebody new who orders two products, each with seven buyers or more, that one customer alone has both.

usage: addresses.py SHOP new|old SEED N JOBS [older]    as newcomer.py's

older is for buyers whose order is older than the retention. The gateway does not count them any more, so each product gets one made-up customer more.

Writes WORK/addresses/SHOP.VERSION.SEED.jsonl, or into WORK/addresses-older. The groups are "two" and, by the buyers and the made-up customers of a
product, "1+6", "2+5", "3+4" and "5+2", or with older "1+7" and so on."""

import random
import sys

from common import DAY, histories
from newcomer import count, load


def main(name, which, seed, n, jobs, older):
    r = random.Random(f"{name}{seed}")
    rows = load(name, seed, r)
    had, buyers = histories(rows)
    end = max(t for *_, t in rows)
    asks, made_up, need = [], [], 8 if older else 7
    enough = [i for i, b in buyers.items() if len(b) >= 7]
    popular = sorted(enough, key=lambda i: -len(buyers[i]))[:200]
    some, enough = [u for u in sorted(had) if len(had[u]) >= 4], set(enough)
    for v in r.sample(some, len(some)):
        mine = sorted(had[v].keys() & enough)
        for _ in range(6 if len(mine) > 1 else 0):
            x, y = r.sample(mine, 2)
            if len(buyers[x] & buyers[y]) == 1:
                asks.append(("two", "any", (x, y), v))
                break
        if len(asks) >= (1 if older else n):
            break
    for few in (1, 2, 3, 5):
        some = sorted(i for i, b in buyers.items() if len(b) == few and any(len(had[u]) >= 4 for u in b))
        for i in r.sample(some, min(n // 2, len(some))):
            v = r.choice(sorted(u for u in buyers[i] if len(had[u]) >= 4))
            second = r.choice(popular)
            alone = sum(len(had[u]) == 1 for u in buyers[i])  # a buyer of nothing else does not count for the rule
            asks.append((f"{few}+{need - few}", "any", (i,), v))
            made_up += [(f"helper-{i}-{k}", j, end - DAY + 1000 * k + m) for k in range(need - few + alone) for m, j in enumerate((i, second))]
    count("addresses-older" if older else "addresses", name, which, seed, jobs, r, rows + made_up, had, buyers, asks)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6:] == ["older"])
