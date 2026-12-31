"""Asks a running gateway about a whole shop, and holds what it says to the shop's truth. Every count of what is wrong has to be empty."""
import concurrent.futures as cf, http.client, json, random, threading, time
from collections import Counter, defaultdict

local = threading.local()


def ask(path, body, port=8080, connect=http.client.HTTPConnection, **options):
    """Status and answer. A 503 is the limit of requests a second in the compose.yaml of docs/SHELF-SHOPIFY.md: it asks again."""
    for _ in range(300):
        try:
            c = getattr(local, f'c{port}', None) or connect('localhost', port, timeout=20, **options)
            setattr(local, f'c{port}', c)
            c.request('POST', path, json.dumps(body))
            r = c.getresponse()
            got = r.read()
            if r.status != 503:
                return r.status, json.loads(got) if got[:1] in b'{[' else got.decode()
            time.sleep(.2)
        except (http.client.HTTPException, OSError):
            setattr(local, f'c{port}', None)
    raise SystemExit('no answer')


def many(f, xs):
    with cf.ThreadPoolExecutor(8) as ex:
        return list(ex.map(f, xs))


def pages(items, buyers, kept):
    """Every item page of items against rows counted here by persons. kept: the products that may be shown."""
    of, bad, first, out = defaultdict(set), Counter(), {}, Counter()
    for i, ps in buyers.items():
        for p in ps if i in kept else ():
            of[p].add(i)

    def page(i):
        status, got = ask('/v1/similar', {'item_id': i, 'k': 100})
        if status != 200:
            return 0, [('no page', i)]
        both = Counter(j for p in buyers[i] for j in of[p] if j != i)
        want = {j for j, n in both.items() if n >= 5 and len(buyers[i]) - n >= 5}
        row = [x['id'] for x in got['items'] if x['source'] == 'cooc']
        wrong = [('under five persons', f'{j} on the page of {i}: {both[j]} of {len(buyers[i])}') for j in row if j not in want]
        wrong += [('not on the list, on a page', x['id']) for x in got['items'] if x['id'] not in kept]
        if len(row) != min(50, len(want)) or [both[j] for j in row] != sorted((both[j] for j in row), reverse=True):
            wrong.append(('another row', f'{i}: {len(row)} for {len(want)}'))
        return len(row), wrong
    for n, wrong in many(page, [i for i in items if i in kept and buyers.get(i)]):
        out.update({'pages': 1, 'with a row': n > 0, 'pairs': n})
        for what, which in wrong:
            bad[what] += 1
            first.setdefault(what, which)
    return dict(out), 'WRONG' if bad else 'none wrong', dict(bad), first


def lists(shop, kept, most):
    """The lists of most customers, and those of a stranger and of 20 customers for each category: none may hold a product that is not in kept."""
    ids = sorted({shop.id(o[2]) for o in shop.orders})
    random.Random(1).shuffle(ids)
    cats = sorted({f'Group {c % 5} > Kind {c}' for c in shop.cat.values()} | {f'Group {c % 5}' for c in shop.cat.values()})
    qs = [{'user_id': u, 'k': 20, **more} for u in ids[:most] for more in ({}, {'own': 'auto'}, {'own': 5})]
    qs += [{'user_id': 'visitor', 'k': 100}] + [{'user_id': u, 'k': 100 if u == 'visitor' else 20, 'category': c} for u in ('visitor', *ids[:20]) for c in cats]
    bad, out = Counter(), Counter()
    for q, (status, got) in zip(qs, many(lambda q: ask('/v1/recommend', q), qs)):
        if status != 200:
            bad[f'status {status}'] += 1
            continue
        out.update({'lists': 1, 'of customers it knows': got['coverage'] is not None, 'degraded': bool(got['degraded'])})
        bad['not on the list, in a list'] += sum(x['id'] not in kept for x in got['items'])
    bad = +bad
    return dict(out), 'WRONG' if bad else 'none wrong', dict(bad)
