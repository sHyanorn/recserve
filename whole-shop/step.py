"""One step of a trial in the shop's directory: step.py N DIR init | export DAYS [new] | list | send FROM TO | check NAME EXPORTED [SENT] [new]. The times are days ago."""
import json, pickle, sys, time
from pathlib import Path
from shop import Shop, DAY
import checks

n, d, what, *a = sys.argv[1:]
d = Path(d)
if what == 'init':
    s = Shop(int(n))
    (d / 'private').write_text(' '.join(map(str, sorted(s.private))))
else:
    s = pickle.loads((d / 'shop.pickle').read_bytes())
new, days = 'new' in a, [s.now - int(x) * DAY for x in a if x.isdigit()]
if what == 'export':
    s.export(d, days[0], new)
elif what == 'list':  # the products alone: five are gone and the new ones there
    s.off = set(s.kept(False)[:5])
    s.products(d, True)
elif what == 'send':
    evs = s.events(*days, undone=a[0] != '28')
    for k in range(0, len(evs), 500):
        status, got = checks.ask('/v1/events', {'events': evs[k:k + 500]})
        assert status == 202, got
    print('sent', len(evs))
    time.sleep(2)
elif what == 'check':
    kept, buyers = set(map(str, s.kept(new))), s.truth(*days)
    env = dict(line.split('=', 1) for line in (d / '.env').read_text().splitlines())
    ids = (d / env['BUNDLE'] / 'items.ids').read_text().split()
    private = set(map(str, s.private))
    print(f'== {n} customers, {a[0]}: {len(ids)} products, kept out but in the bundle: {len(private & set(ids))}, not yet on the list but there: {len(set(ids) - private - kept)};',
          f'first bought of late: {sum(str(i) in buyers for i in s.private_late)} of those kept out, {sum(str(i) in buyers for i in s.new)} new ones')
    print('   pages', *checks.pages(list(map(str, s.items)), buyers, kept))
    print('   lists', *checks.lists(s, kept, 3000), flush=True)
(d / 'shop.pickle').write_bytes(pickle.dumps(s))
