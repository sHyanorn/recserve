"""A made-up shop whose customers have tastes, its exports as docs/SHOPS.md asks for them, and what its plugin sends. The truth is kept by person,
whatever way they write their address. usage: shop.py N... prints what the shops of N customers are like"""
import csv, hashlib, itertools, random, sys, time
from collections import Counter, defaultdict

DAY = 86400
SIZES = {200: (120, 8, 11), 5000: (1500, 60, 5), 50000: (8000, 200, 3)}  # customers: products, categories, orders a year
PAID = ('completed', 'processing')
SENT = (*PAID, 'cancelled', 'refunded')  # those that were paid once


class Shop:
    def __init__(self, n, seed=1):
        r = random.Random(seed * 1000 + n)
        self.now = int(time.time())
        m, c, a_year = SIZES[n]
        self.items = [100 + k for k in range(m)]
        self.cat = {i: r.randrange(c) for i in self.items}
        by = defaultdict(list)
        for i in self.items:
            by[self.cat[i]].append(i)
        w = {i: 1 / (1 + r.randrange(len(by[self.cat[i]]) + 3)) ** 1.1 for i in self.items}
        again = {i for i in self.items if r.random() < .3}  # what people buy again
        # private: kept out of the list for sale. private_late: those of them that nobody has bought before the last 8 days. new: on sale since then, and
        # on the next list alone. off: taken off the list later (step.py list).
        pick = r.sample(self.items, max(12, m // 12))
        k = len(pick) // 3
        self.private, self.private_late, self.new, self.off = set(pick[:2 * k]), set(pick[k:2 * k]), set(pick[2 * k:]), set()
        start = {i: self.now - (8 if i in self.private_late or i in self.new else 800) * DAY for i in self.items}
        self.orders, pools = [], {}  # an order: time, person, address as typed, items, status
        for p in range(n):
            taste = r.sample(range(c), min(3, c))
            t, had = self.now - r.random() ** .8 * 730 * DAY, []
            lam = a_year * r.lognormvariate(0, .8) / 1.4
            while t < self.now - 60:
                lines, late = set(), t >= self.now - 8 * DAY
                for _ in range(1 + min(5, int(r.expovariate(1 / 1.3)))):
                    old = [i for i in had if i in again]
                    if old and r.random() < .3:
                        lines.add(r.choice(old))
                        continue
                    k = 'late' if late and r.random() < (.3 if n == 200 else .08) else r.choice(taste) if r.random() < .85 else 'all'
                    if (k, late) not in pools:
                        its = sorted(self.private_late | self.new) if k == 'late' else self.items if k == 'all' else by[k]
                        its = [i for i in its if start[i] <= t] or self.items[:1]
                        pools[k, late] = its, list(itertools.accumulate(w[i] for i in its))
                    its, cum = pools[k, late]
                    lines.add(r.choices(its, cum_weights=cum)[0])
                u, a = r.random(), f'jane{p}@example.com'
                status = next((s for s, to in (('on-hold', .03), ('pending', .05), ('cancelled', .08), ('refunded', .10), ('processing', .30)) if u < to), 'completed')
                typed = a.capitalize() if r.random() < .1 else a + ' ' if r.random() < .05 else a
                self.orders.append((int(t), p, typed, sorted(lines), status))
                had += lines
                t += max(3600, r.expovariate(lam / 365 / DAY))
        self.orders.sort()
        times = set()  # each order has a time of its own
        for k, (t, *rest) in enumerate(self.orders):
            while t in times:
                t += 1
            times.add(t)
            self.orders[k] = (t, *rest)

    def id(self, typed):
        return hashlib.sha256(typed.strip().lower().encode()).hexdigest()

    def kept(self, new):
        """The products that may be shown; new: the list has the new ones too."""
        return [i for i in self.items if i not in self.private and i not in self.off and (new or i not in self.new)]

    def products(self, d, new):
        """WooCommerce's export of products, with those that the shop keeps to itself: the page's line of awk takes them out."""
        with open(d / 'wc-product-export.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['ID', 'Name', 'Published', 'Categories'])
            w.writerows([i, f'Thing {i}, "boxed"', 1, f'Group {self.cat[i] % 5} > Kind {self.cat[i]}'] for i in self.items if i not in self.off and (new or i not in self.new))

    def export(self, d, at, new=False):
        """Both exports as they were at the time at: the orders that are paid, by the page's settings."""
        with open(d / 'orders.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['customer_id', 'item_id', 'created_at'])
            for t, p, typed, items, status in self.orders:
                if t < at and status in PAID:
                    w.writerows([self.id(typed), i, time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t))] for i in items)
        self.products(d, new)

    def events(self, a, b, undone=True):
        """What the plugin has sent of the orders placed from a to b: each once it is paid, so also those undone later, and none on hold or pending. Kafka
        notes now as the time at which it came. So those that were undone before an export are left out, or they would seem to have come after it."""
        return [{'user_id': self.id(typed), 'item_id': str(i), 'ts': t * 1000, 'kind': 'purchase'}
                for t, p, typed, items, status in self.orders if a <= t < b and status in (SENT if undone else PAID) for i in items]

    def truth(self, exported, sent=None, waiting=False):
        """The persons behind each product: of an export made at exported, and of the events after it up to sent. waiting: orders not yet paid count too, as Shopify's do."""
        buyers = defaultdict(set)
        for t, p, typed, items, status in self.orders:
            if t < exported and status in (*PAID, *(['on-hold', 'pending'] if waiting else [])) or sent and exported <= t < sent and status in SENT:
                for i in items:
                    buyers[str(i)].add(p)
        return buyers


if __name__ == '__main__':
    for n in map(int, sys.argv[1:]):
        s = Shop(n)
        b = s.truth(s.now)
        print(n, 'customers:', len(s.orders), 'orders,', sum(o[0] > s.now - 7 * DAY for o in s.orders), 'in the last week,', max(Counter(o[1] for o in s.orders).values()), 'the most by one,', len(b), 'products sold,',
              sum(len(x) < 5 for x in b.values()), 'by under five;', len(s.private), 'kept out,', sum(str(i) in b for i in s.private_late), 'of them first bought in the last 8 days')
