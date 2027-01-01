"""Write a row of products for each contact of a shop's e-mail tool into one CSV, by the lists of a gateway that runs.

usage: mail.py CONTACTS PRODUCTS SHOP OUT [--own auto|N]

CONTACTS is the e-mail tool's export of its subscribers, PRODUCTS Shopify's or WooCommerce's export of products, or a CSV with an item, a name,
a link and an image per row, and SHOP the address of the shop's pages. OUT gets a row for each contact: the address as CONTACTS has it, whose
list it is, and the first PLACES products of the list, each by ID, name, link and picture. The list is that of the shop's pages, which hold
nothing that the customer has: the gateway on GATEWAY is asked for each contact by the SHA-256 of the address in small letters, as docs/SHOPS.md
makes a customer's ID, or by the address itself if no customer has such an ID (D454, D455). --own hands `own` on to the gateway, which then gives
places to what the customer has bought (D461).

No cell of a row is empty, since some e-mail tools keep last week's value then. A product without a name or a picture, or with an address too long
for a field, is passed over, and a contact for whom fewer than PLACES of the products given can be shown has NONE in every cell (D456). What it cannot read ends it, as
an answer does that stays in part, and then there is no OUT. It never overwrites a file.
"""

import argparse
import csv
import html
import http.client
import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import quote, urljoin

import shopify
import split
from compare_bundles import WAIT, ready

GATEWAY = "localhost:8080"  # as in the container of a gateway, whose network docs/SHOPS.md gives this one
PLACES = 4  # products of a row, whose 18 cells leave room among the 30 fields that Mailchimp has for a contact
FIELD = 255  # bytes: Mailchimp cuts what is longer, and half an address leads nowhere
ASKED = 100  # the most items that an answer holds
PAUSE = 1 / 50  # seconds before each request: the gateway of docs/SHELF-SHOPIFY.md takes 100 a second, and the shop's pages keep half of them (D457)
TRIES = 60  # with a second between them, for an answer that the gateway refuses because too many ask, or gives in part
LATE = 8  # days since the newest order in the bundle's files, from which on a week's round was missed
CLOSED = "stream_window_empty"  # what an answer says if the gateway has no order of the STREAM_DAYS before the time asked for
HALF = 1 / 2  # the share of the contacts who are customers under which a note says so (D455)
ODD = r'@\s<>()\[\],;:"\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff'  # what stands in no address, the signs without a width among it
ADDRESS = re.compile(rf"""(?:"[^"@\s]+"|[^{ODD}]+)@[^{ODD}']+""")
LEFT = {"unsubscribed", "unconfirmed", "bounced", "cleaned"}  # what the tools' exports say of contacts who get no e-mails
OWN, BEST, NONE = "own", "bestsellers", "none"  # whose list a row holds
LINKS, IMAGES = ({"link", "url", "producturl", "productlink", "permalink"}, {"image", "images", "imageurl", "imagelink", "picture", "productimageurl"})


def contacts(path):
    """The name of the one column of addresses in the export at path, and each address in it once, as it is first written, by its small letters."""
    (_, head), *rows = split.rows_of(path)
    for n, row in rows:
        if len(row) != len(head):
            sys.exit(f"{path} line {n}: {len(row)} fields; want {len(head)}, as in line 1")
    found = []
    for i, name in enumerate(head):
        cells = [(n, cell) for n, row in rows if (cell := row[i].strip())]
        if 2 * sum(bool(ADDRESS.fullmatch(cell)) for _, cell in cells) > len(cells):
            found.append((name, cells))
    if any(ADDRESS.search(name) for name, _ in found):
        sys.exit(f"{path} line 1: there is an e-mail address where the names of the columns should be. Export the subscribers again with that line, or write one above the others")
    if len(found) != 1:
        sys.exit(f"{path}: want one column of e-mail addresses, and {' and '.join(repr(name) for name, _ in found) or 'none'} of {', '.join(map(repr, head))} "
                 f"{'are such columns; delete all but that of the contacts' if found else 'is such a column; want the export of subscribers from your e-mail tool'}")
    (name, cells), = found
    once = {}
    for cell in filter(ADDRESS.fullmatch, (cell for _, cell in cells)):
        once.setdefault(cell.lower(), cell)
    print(f"{path}: {len(once)} contacts by the column {name!r}, from {len(rows)} rows")
    if odd := [n for n, cell in cells if not ADDRESS.fullmatch(cell)]:
        print(f"note: {len(odd)} cells of {name!r} hold something else than one address, the first in line {odd[0]}, and get no row. Write one address alone into each, as jo@example.com")
    if left := sum(any(cell.strip().lower() in LEFT for cell in row) for _, row in rows):
        print(f"note: {left} rows of {path} say unsubscribed, unconfirmed, bounced or cleaned. This command leaves nobody out, so see that these people may get your e-mails")
    return name, once


def rows_of(path):
    """Of each row of the export of products at path the item, its name, the end of its link, its pictures and whether it is for sale."""
    lines = split.rows_of(path)
    _, head = next(lines)
    names = [split.plain(name) for name in head]
    if {"urlhandle", "handle"} & set(names):  # Shopify's
        for _, r in shopify.table(path, "Products", ["URL handle", "Title", "Status", "SKU"], [shopify.ONLINE, "Product image URL"]):
            yield r["URL handle"], r["Title"], "products/" + quote(r["URL handle"]), r["Product image URL"], shopify.active(r)
        return
    at, title, published, _ = split.list_columns(path, head, None, option=False)
    link, image = (next((i for i, name in enumerate(names) if name in of), None) for of in (LINKS, IMAGES))
    woocommerce = published is not None and names[0] == "id" and link is None  # whose link is made of the number
    if woocommerce and "published" not in names and len(head) == 5:  # whose Images are behind the others and have a name in the shop's language
        image = 4
    if lacking := [what for what, i in (("a name", title), ("a link", 0 if woocommerce else link), ("a picture", image)) if i is None]:
        sys.exit(f"{path} line 1: no column with {' and '.join(lacking)} in {','.join(head)!r}; in WooCommerce choose ID, Name, Published, Categories and Images")
    first = {}
    for n, row in lines:
        if len(row) != len(head):
            sys.exit(f"{path} line {n}: {len(row)} fields; want {len(head)}, as in line 1")
        item = row[at].strip()
        active = published is None or split.on_sale(path, n, head[published], row[published], item, first)
        yield item, row[title], "?p=" + item if woocommerce else row[link].strip(), row[image], active


def products(path, shop):
    """The cells of each product for sale that a row can hold, by its ID, and the IDs of all that the export at path has."""
    cells, sold = {}, set()
    for item, name, link, images, active in rows_of(path):
        image = re.split(r",(?=\s*(?:(?i:https?)://|/))" if "://" in images else r"(?<!\\),", images)[0].replace("\\,", ",").strip()  # an address may have commas of its own
        if item not in cells:
            if active:
                sold.add(item)
            # Names have their marks as WordPress keeps them, &amp; for one, and may have a line break.
            cells[item] = [item, " ".join(html.unescape(split.unmarked(name)).split())[: split.LONG].rstrip(), urljoin(shop, link) if link else "", ""]
        if image and not cells[item][3]:  # Shopify's further lines of a product have its other pictures
            cells[item][3] = urljoin(shop, image)
    held = {item: row for item, row in cells.items() if item in sold and all(0 < len(cell.encode()) <= FIELD for cell in row)}
    print(f"{path}: {len(sold)} products for sale")
    if passed := sorted(sold - held.keys()):
        print(f"passed over, so that the e-mails hold others in their places: {len(passed)} without a name, a link or a picture, or with one longer than {FIELD} bytes, as {', '.join(passed[:3])}")
    return held, cells.keys()


def answer(c, said=(), **q):
    """What the gateway answers to the request q, whole but for the reasons said."""
    for _ in range(TRIES):
        time.sleep(PAUSE)
        try:
            c.request("POST", "/v1/recommend", json.dumps(q))
            r = c.getresponse()
            body = r.read()
        except (OSError, http.client.HTTPException) as e:
            sys.exit(f"the gateway has stopped answering ({type(e).__name__}); run this again")
        if r.status not in (200, 503):
            break
        if r.status == 200 and not {*(a := json.loads(body))["degraded"]} - {*said}:
            return a
        time.sleep(1)
    sys.exit(f"the gateway answers {'in part alone: ' + ', '.join(a['degraded']) if r.status == 200 else f'{r.status} {body[:300].decode()}'}")


def newest(c):
    """The time of the newest order in the files of the gateway's bundle, and to the hour that of the newest it has at all, which the shop may have sent since
    (D462). For that it asks with times to come: an answer says if there is no order of STREAM_DAYS before its time. A time that the gateway does not tell is 0."""
    now, days = time.time(), split.STREAM_DAYS
    c.request("GET", "/metrics")
    files = re.search(r"^recserve_bundle_newest_event_timestamp_seconds\S* (\S+)$", c.getresponse().read().decode(), re.M)
    files = float(files[1]) if files else 0

    def none(hours):  # in the days from so many hours ago on
        return CLOSED in answer(c, [CLOSED], user_id="nobody", k=1, ts=int((now + (24 * days - hours) * 3600) * 1000))["degraded"]
    low, high = 0, 24 * days
    if none(high) or files and now - files > days * 86_400:  # one purchase sent today does not make the lists of an old bundle good
        sys.exit(f"the gateway lacks the orders of the last {days} days. Export the orders and the products, do the week's round, and run this again")
    if not none(low):  # an order of tomorrow, or a bundle without such days
        return files, 0
    while high - low > 1:
        half = (low + high) // 2
        low, high = (half, high) if none(half) else (low, half)
    return files, now - high * 3600


def lists(c, once, held, own, offered):
    """The cells behind each address of once, and whether the gateway knows the customer. Into offered goes the ID of each item that it gives. Without own the one
    place for an item of the customer's own says that it knows them, and what follows is what a page gets."""
    ways, versions, bare = [shopify.customer, str], set(), set()
    for address in once:
        for way in ways:
            while True:
                a = answer(c, user_id=way(address), **({"k": PLACES, "own": own, "exclude": sorted(bare)} if own else {"k": ASKED, "own": 1}))
                offered |= (given := {i["id"] for i in a["items"]})
                if not own or given <= held.keys():
                    break
                bare |= given - held.keys()
            versions.add(a["model_version"])
            if len(versions) > 1:
                sys.exit("the gateway has gone over to another bundle; run this again")
            if known := a["coverage"] is not None or any("own" in i for i in a["items"]):
                ways = [way]
                break
        rows = [held[i["id"]] for i in a["items"] if (own or "own" not in i) and i["id"] in held][:PLACES]
        kind = NONE if len(rows) < PLACES else BEST if a["coverage"] is None and not (own and known) else OWN
        yield known, [kind, *(cell for row in rows for cell in row)] if kind != NONE else [NONE] * (1 + 4 * PLACES)


def main(argv):
    p = argparse.ArgumentParser(description="Write a row of products for each contact of CONTACTS into OUT, by the lists of the gateway that runs.")
    p.add_argument("contacts", metavar="CONTACTS", help="the export of subscribers from the e-mail tool")
    p.add_argument("products", metavar="PRODUCTS", help="the shop's export of products")
    p.add_argument("shop", metavar="SHOP", help="the address of the shop's pages, as https://example.com")
    p.add_argument("out", metavar="OUT", help="the file for the e-mail tool")
    p.add_argument("--own", metavar="auto|N", type=lambda v: v if v == "auto" else int(v), help=f"give places to products that the customer has bought: N of the {PLACES}, or as many as are likelier to be bought than new ones; without it no list holds one")
    a = p.parse_args(argv)
    if not re.match("https?://.", a.shop):
        sys.exit(f"{a.shop}: want the address of the shop's pages, as https://example.com")
    if os.path.lexists(a.out):
        sys.exit(f"{a.out} exists, and nothing is overwritten; delete it or name another file")
    column, once = contacts(a.contacts)
    held, listed = products(a.products, a.shop.rstrip("/") + "/")
    if len(held) < PLACES:
        sys.exit(f"{a.products} has {len(held)} products that an e-mail can show; want {PLACES}")
    if not ready(GATEWAY, time.monotonic() + WAIT):
        sys.exit(f"no gateway answers at {GATEWAY}")
    c = http.client.HTTPConnection(GATEWAY, timeout=30)
    files, sent = newest(c)
    if at := max(files, sent):
        dates = dict.fromkeys(time.strftime("%F UTC", time.gmtime(t)) for t in (files, at) if t)
        print("the newest order in the gateway's files is of " + ", and that of the purchases sent since of ".join(dates))
        if time.time() - at > split.SHORT * 86_400:
            print("note: your shop's newest orders are missing, if it had any since. Export the orders and the products, do the week's round, and make the file again")
        elif files and time.time() - files > LATE * 86_400:
            print("note: the last round is over a week old. The lists are made with its bundle, also if your shop sends its purchases: do the week's round, and make the file again")
    print(f"asking the gateway for each, which takes up to {len(once) * PAUSE // 45 + 1:.0f} min", flush=True)  # the pauses are three quarters of it or more
    known, kinds, first, offered = 0, [], {}, set()
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=os.path.dirname(a.out) or ".", prefix=os.path.basename(a.out) + ".") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow([column, "REC_LIST", *(f"REC{n}_{what}" for n in range(1, PLACES + 1) for what in ("ID", "NAME", "LINK", "IMG"))])
            for address, (knows, cells) in zip(once.values(), lists(c, once, held, a.own, offered)):
                w.writerow([address, *cells])
                known += knows
                kinds.append(cells[0])
                first.setdefault(cells[0], cells[1:])
            if not known:
                sys.exit(f"the gateway knows no contact of {a.contacts} as a customer. Is it the file of your subscribers, and does the gateway serve this shop's orders?")
            if lacking := sorted(offered - listed):  # its bundle was built from products that this export does not have
                lacks = f"{len(lacking)} of the {len(offered)} products that the gateway offers have no row in {a.products}, as {', '.join(lacking[:3])}"
                if len(offered) >= split.SOLD and len(lacking) / len(offered) >= split.LACKS:
                    sys.exit(f"{lacks}: it is most likely a part of your products or an old export, and no e-mail would show the others. Export all products again, and if "
                             "they come in several files, join them. If you have deleted these products, do the week's round first")
            f.flush()
            os.rename(f.name, a.out)
    except OSError as e:
        sys.exit(f"{a.out} cannot be written: {e.strerror}")
    n = len(kinds)
    print(f"{a.out}: {n} rows. {known} of the contacts are customers that the gateway knows, {n - known} are not\n"
          f"{kinds.count(OWN)} rows hold a list of the contact's own, {kinds.count(BEST)} the best sellers, marked {BEST}")
    if short := kinds.count(NONE):
        print(f"{short} hold no list, marked {NONE}: under {PLACES} of {'the' if a.own else f'about {ASKED}'} products that the gateway has for these contacts can be shown. Leave them out of the mailing")
    if known < HALF * n:
        print("note: most of the contacts are no customers that the gateway knows, so most e-mails show the same best sellers. If most of your subscribers have ordered in the last "
              "year, the orders hold other addresses than this file")
    if lacking:
        print(f"note: {lacks}. If you still sell these, export the products again")
    if best := first.get(BEST, first.get(OWN)):  # numbers that two shops have would put the names of one into the e-mails of the other
        print(f"a product in {a.out} has the link {best[2]} and the picture {best[3]}. Open both in a browser before you send: if one is wrong, most likely all are")
        print(f"{'the best sellers in it' if BEST in first else 'the first list in it'}: {'; '.join(best[1::4])}. If your shop does not sell these, {a.products} is another shop's")


if __name__ == "__main__":
    main(sys.argv[1:])
