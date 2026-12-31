"""How many of the products that a shop keeps out are in the bundle that the gateway serves, and in the lists of 200 customers. usage: outside.py DIR WHAT"""
import glob, pickle, re, sys, urllib.request
from pathlib import Path
import checks

d, what = Path(sys.argv[1]), sys.argv[2]
s = pickle.loads((d / 'shop.pickle').read_bytes())
version = re.search(r'recserve_bundle_info{model_version="([^"]*)"', urllib.request.urlopen('http://localhost:8080/metrics').read().decode())[1]
ids = Path(glob.glob(f'{d}/*/bundle/{version}')[0], 'items.ids').read_text().split()
out = set(map(str, s.private))
print(f'{what:42} {version}, kept out but in the bundle: {len(out & set(ids))}, in lists: {checks.lists(s, set(map(str, s.items)) - out, 200)[2].get("not on the list, in a list", 0)}', flush=True)
