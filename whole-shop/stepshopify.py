"""One step of the trial of a Shopify shop: stepshopify.py N DIR init | export DAYS [new] | check NAME DAYS [new]"""
import csv, hashlib, hmac, http.client, json, pickle, random, ssl, sys, time
from collections import Counter, defaultdict
from pathlib import Path
from shop import Shop, DAY, PAID
import checks

n, d, what, *a = sys.argv[1:]
d, h = Path(d), 'thing-{}'.format  # a product's handle
if what == 'init':
    s = Shop(int(n))
    (d / 'private').write_text(' '.join(map(h, sorted(s.private))))
    (d / 'shop.pickle').write_bytes(pickle.dumps(s))
    sys.exit()
s = pickle.loads((d / 'shop.pickle').read_bytes())
new, at = 'new' in a, s.now - next(int(x) for x in a if x.isdigit()) * DAY
if what == 'export':
    status_of = {'completed': 'paid', 'processing': 'paid', 'cancelled': 'paid', 'on-hold': 'pending', 'pending': 'pending', 'refunded': 'refunded'}
    with open(d / 'orders_export.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Name', 'Email', 'Financial Status', 'Payment Method', 'Created at', 'Lineitem quantity', 'Lineitem name', 'Lineitem sku', 'Cancelled at'])
        for k, (t, p, typed, items, status) in reversed(list(enumerate(s.orders))):
            when = time.strftime('%Y-%m-%d %H:%M:%S +0000', time.gmtime(t))
            for j, i in enumerate(items if t < at else ()):
                w.writerow([f'#{k}', typed, *(['', ''] if j else [status_of[status], 'Shopify Payments']), when, 1, f'Thing {i}', f'T{i}', when if status == 'cancelled' and not j else ''])
    with open(d / 'products_export.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Title', 'URL handle', 'Status', 'SKU', 'Option1 value', 'Type', 'Tags'])
        w.writerows([f'Thing {i}', h(i), 'Active', f'T{i}', '', f'Kind {s.cat[i]}', f'group-{s.cat[i] % 5}'] for i in s.items if new or i not in s.new)
else:
    kept, key = set(map(h, s.kept(new))), (d / 'shelf.key').read_text().strip().encode()
    env = dict(line.split('=', 1) for line in (d / '.env').read_text().splitlines())
    ids = (d / env['BUNDLE'] / 'items.ids').read_text().split()

    def signed(bought):  # as deploy/recserve-shelf.liquid signs what a customer bought
        return {'bought': bought, 'signature': hmac.new(key, bought.encode(), hashlib.sha256).hexdigest()}
    of = defaultdict(list)
    for t, p, typed, items, status in s.orders:
        if t < at and status in PAID:
            of[p].append((t, items))
    people = sorted(of)
    random.Random(1).shuffle(people)
    ask = {'nobody': [{}], 'categories': [{'category': c} for c in sorted({f'Kind {c}' for c in s.cat.values()} | {f'group-{c % 5}' for c in s.cat.values()})],
           'customers': [signed(''.join(f' {h(i)}:{t}' for t, items in of[p][-50:][::-1] for i in items)) for p in people[:1000]],
           'buyers of one product kept out': [signed(f' {h(i)}:{s.now}') for i in sorted(s.private)]}
    got, bad = {}, Counter()
    for who, qs in ask.items():
        got[who] = checks.many(lambda q: checks.ask('/v1/shelf', q, 443, http.client.HTTPSConnection, context=ssl._create_unverified_context()), qs)
        for q, (status, answer) in zip(qs, got[who]):
            if status != 200:
                bad[f'status {status}'] += 1
                continue
            year = {x.rsplit(':', 1)[0] for x in q.get('bought', '').split() if int(x.rsplit(':', 1)[1]) > time.time() - 364 * DAY}
            bad.update({'not on the list, on a shelf': sum(i not in kept for i in answer['items']), 'bought within a year': sum(i in year for i in answer['items'])})
    other = {who: sum(x != got['nobody'][0] for x in answers) for who, answers in got.items() if who[0] in 'cb' and who != 'categories'}
    print(f"== Shopify, {n} customers, {a[0]}: {len(ids)} products, kept out but in the bundle: {sum(h(i) in ids for i in s.private)}, not yet on the list but there: {sum(h(i) in ids and h(i) not in kept for i in s.new)}")
    print('   shelves', {who: len(x) for who, x in got.items()}, 'WRONG' if +bad else 'none wrong', dict(+bad), 'other than the best sellers:', other)
    items = random.Random(2).sample(list(map(h, s.items)), min(1500, len(s.items)))
    print('   pages', *checks.pages(items, {h(i): ps for i, ps in s.truth(at, waiting=True).items()}, kept), flush=True)
