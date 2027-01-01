"""mail.py: its file against the answers of a gateway for every contact of a made-up shop, and by a gateway that answers from a script what it reads,
what it passes over and what stops it."""

import collections
import contextlib
import csv
import http.server
import json
import os
import pathlib
import re
import resource
import stat
import threading
import time

import build  # first: it limits BLAS to one thread before numpy loads
import mail
import own
import shop_fixture
import shopify
import split

import pytest

SHOP = "https://example.com"
HEAD = [f"REC{n}_{what}" for n in (1, 2, 3, 4) for what in ("ID", "NAME", "LINK", "IMG")]


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        head, *rows = csv.reader(f)
    return head, rows


HOUR = 3_600_000


@contextlib.contextmanager
def gateway(answer, old=1, files=None):
    """A gateway that gives each customer answer(ID, how often they were asked for before): items, of which it leaves out those excluded and gives as many as
    asked for, or what to change of an answer. Yields the requests. Its newest order is so many hours old, that of its files too if files does not say how
    old it is, and it says of a request whose 14 days before hold none that they are empty."""
    got, times, at = [], collections.Counter(), time.time()

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version, disable_nagle_algorithm = "HTTP/1.1", True

        def send(self, status, body=b""):
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.send(200, f'# TYPE a gauge\nrecserve_bundle_newest_event_timestamp_seconds{{model_version="v"}} {at - 3600 * (files or old):.10e}\n'.encode())

        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            end = q.get("ts", time.time() * 1000)
            empty = {} if end - 14 * 24 * HOUR <= at * 1000 - old * HOUR < end else {"degraded": ["stream_window_empty"]}
            if "ts" in q:  # the program asks how old the orders are
                return self.send(200, json.dumps({"items": [], "degraded": [], "coverage": None, "model_version": "v"} | empty).encode())
            got.append(q)
            a = answer(q["user_id"], times[q["user_id"]])
            times[q["user_id"]] += 1
            a = {"items": a} if isinstance(a, list) else dict(a)
            if a.get("status") == "cut":
                self.close_connection = True
                return
            items = [{"id": i, "score": 1} if isinstance(i, str) else i for i in a.get("items", ())]
            a["items"] = [i for i in items if i["id"] not in q.get("exclude", ())][: q["k"]]
            self.send(a.pop("status", 200), json.dumps({"degraded": [], "coverage": {"shards": 2, "answered": 2}, "model_version": "v"} | empty | a).encode())

        def log_message(self, *_):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, args=(0.01,), daemon=True).start()
    mail.GATEWAY = f"127.0.0.1:{s.server_address[1]}"
    try:
        yield got
    finally:
        s.shutdown()
        s.server_close()


THINGS = [f"t{n}" for n in range(9)]
KNOWN = {"id": "had", "score": 2, "own": True}


@pytest.fixture(autouse=True)
def shop(tmp_path, monkeypatch):
    """A shop of nine things with all that an e-mail shows, and a contact who is a customer."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mail, "GATEWAY", mail.GATEWAY)
    monkeypatch.setattr(mail, "PAUSE", 0)
    goods([[t, f"Thing {t}", f"/p/{t}", f"/i/{t}.jpg"] for t in [*THINGS, "had"]])
    write("contacts.csv", [["Email"], ["ann@example.com"]])


def goods(rows, head=("item_id", "name", "link", "image")):
    write("products.csv", [head, *rows])


def run(answer=lambda *_: [KNOWN, *THINGS], out="mail.csv", *more):
    """The rows of the file by address, and the requests."""
    with gateway(answer) as got:
        mail.main(["contacts.csv", "products.csv", SHOP, out, *more])
    head, rows = read(out)
    assert head[1:] == ["REC_LIST", *HEAD] and all(len(r) == len(head) and all(r) for r in rows)
    return {r[0]: r[1:] for r in rows}, got


def stopped(match, answer=lambda *_: [KNOWN, *THINGS]):
    """The run ends with the words match and leaves nothing behind."""
    before = sorted(os.listdir())
    with pytest.raises(SystemExit, match=match), gateway(answer):
        mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv"])
    assert sorted(os.listdir()) == before


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
def test_the_file_holds_the_answers_of_the_gateway(tmp_path, capsys):
    """Every contact of a shop whose customers have tastes has the products that a page asks the gateway for, in their order, those without a picture
    left out. strange-0 to strange-9 bought only what nobody else bought: they get the best sellers, and nobody else is shown one of their products."""
    later = int(time.time() * 1000) - shop_fixture.END
    orders = [(shopify.customer(f"{u}@example.com"), i, t + later) for u, i, t in shop_fixture.rows()]
    items, bare = sorted({i for _, i, _ in orders}), {"sku-00", "sku-13", "sku-31"}
    write("orders.csv", [("customer_id", "item_id", "created_at"), *orders])
    split.main(["orders.csv", str(tmp_path)])
    build.main(str(tmp_path), str(tmp_path / "bundle"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
    goods([[i, f"Name of {i}", f"/p/{i}", "" if i in bare else f"/i/{i}.jpg"] for i in items])
    customers = sorted({u for u, *_ in shop_fixture.rows()})
    write("contacts.csv", [["Email"], *([f"{who}@example.com"] for who in [*customers, "stranger", "nobody"])])
    (bundle,) = (tmp_path / "bundle").iterdir()
    with own.gateway(tmp_path, bundle.name, own.preloads(tmp_path)) as c:
        mail.GATEWAY = f"{c.host}:{c.port}"
        mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv"])
        _, rows = read("mail.csv")
        shown = {r[0].removesuffix("@example.com"): r[1:] for r in rows}
        assert list(shown) == [*customers, "stranger", "nobody"]
        for who, (kind, *cells) in shown.items():
            c.request("POST", "/v1/recommend", json.dumps({"user_id": shopify.customer(f"{who}@example.com"), "k": 4, "exclude": sorted(bare)}))
            page = json.loads(c.getresponse().read())
            assert cells == [x for i in page["items"] for x in (i["id"], f"Name of {i['id']}", f"{SHOP}/p/{i['id']}", f"{SHOP}/i/{i['id']}.jpg")], who
            assert kind == ("bestsellers" if page["coverage"] is None else "own"), who
        for own_ in ("auto", 2):
            mail.main(["contacts.csv", "products.csv", SHOP, f"{own_}.csv", "--own", str(own_)])
            for address, kind, *cells in read(f"{own_}.csv")[1]:
                c.request("POST", "/v1/recommend", json.dumps({"user_id": shopify.customer(address), "k": 4, "own": own_, "exclude": sorted(bare)}))
                page = json.loads(c.getresponse().read())
                assert cells[::4] == [i["id"] for i in page["items"]] and kind == ("bestsellers" if address in ("stranger@example.com", "nobody@example.com") else "own"), address
                rare = sum(cell.startswith("rare-") for cell in cells[::4])  # what one customer alone bought: only they may see it, at most in the places asked for
                assert rare == (2 if own_ == 2 else rare) * address.startswith("strange-"), address
    assert len({tuple(cells) for kind, *cells in shown.values() if kind == "own"}) > 100
    assert {who for who, (kind, *_) in shown.items() if kind == "bestsellers"} == {"stranger", "nobody", *(w for w in customers if w.startswith("strange-"))}
    assert not any(cell.startswith("rare-") for cells in shown.values() for cell in cells)
    assert f"mail.csv: {len(rows)} rows. {len(customers)} of the contacts are customers that the gateway knows, 2 are not\n240 rows hold a list of the contact's own, 12 the best sellers" in capsys.readouterr().out


def test_the_first_four_with_all_that_an_email_shows(capsys):
    """A thing without a picture or a name, with an address over 255 bytes, not in the export or not for sale any more is passed over, and the export's marks and line breaks are mended."""
    goods([["t0", "None", "/p/t0", ""], ["t1", " ", "/p/t1", "/i/1.jpg"], ["t2", "Long", "/p/t2", "/i/" + "ü" * 120 + ".jpg"],
           ["t4", "'=Salt &amp;\n Pepper, \"fine\"", "https://other.example.com/t4", "/i/a\\,b.jpg, /i/2.jpg"], ["t5", "'Tis", "/p/t5", "https://i.example.com/w_400,c_fill/5.jpg, https://i.example.com/w_400,c_fill/6.jpg"], ["t6", "x" * 90, "/p/t6", "/i/6.jpg"], ["t7", "-7", "/p/t7", "/i/7.jpg"],
           *([i, i, "/p", ""] for i in ("t8", "had"))])
    rows, got = run()
    assert rows == {"ann@example.com": ["own", "t4", '=Salt & Pepper, "fine"', "https://other.example.com/t4", SHOP + "/i/a,b.jpg", "t5", "'Tis", SHOP + "/p/t5", "https://i.example.com/w_400,c_fill/5.jpg",
                                        "t6", "x" * 80, SHOP + "/p/t6", SHOP + "/i/6.jpg", "t7", "-7", SHOP + "/p/t7", SHOP + "/i/7.jpg"]}
    assert got == [{"user_id": shopify.customer("ann@example.com"), "k": 100, "own": 1}]
    assert "in their places: 5 without a name" in capsys.readouterr().out and stat.S_IMODE(os.stat("mail.csv").st_mode) == 0o600


def test_places_for_what_the_customer_has_bought():
    """What the gateway gives for `own` stands as it comes, and what no e-mail can show is asked away, for the next contact too. A row with a product of the
    contact's own is theirs, also if the others are best sellers."""
    write("contacts.csv", [["Email"], ["ann@example.com"], ["bob@example.com"]])
    rows, got = run(lambda *_: {"items": ["gone", {"id": "t7", "score": 1, "own": True}, "t1", "t2", "lost", "t3"], "coverage": None}, "mail.csv", "--own", "2")
    assert [r[:2] + r[5::4] for r in rows.values()] == [["own", "t7", "t1", "t2", "t3"]] * 2
    assert got == [{"user_id": shopify.customer(f"{who}@example.com"), "k": 4, "own": 2, "exclude": e} for who, e in (("ann", []), ("ann", ["gone"]), ("ann", ["gone", "lost"]), ("bob", ["gone", "lost"]))]


@pytest.mark.parametrize("head, rows, link", [
    (["Title", "URL handle", "Status", "SKU", "Published on online store", "Product image URL"],
     [["One", "a", "Active", "", "true", ""], ["", "a", "", "", "", "http://i/a.jpg"], ["", "a", "", "", "", "http://i/other.jpg"], ["Two", "b", "Draft", "", "true", "http://i/b.jpg"],
      *([n, n, "Active", "", "true", f"http://i/{n}.jpg"] for n in "cde")], SHOP + "/products/{}"),
    (["Handle", "Title", "Status", "Variant SKU", "Published", "Image Src"],
     [["a", "One", "active", "", "TRUE", "http://i/a.jpg"], ["b", "Two", "active", "", "FALSE", "http://i/b.jpg"], *([n, n, "active", "", "TRUE", f"http://i/{n}.jpg"] for n in "cde")], SHOP + "/products/{}"),
    (["ID", "Name", "Veröffentlicht", "Kategorien", "Bilder"],
     [["a", "One", "1", "Toys", "http://i/a.jpg, http://i/2.jpg"], ["b", "Two", "-1", "", "http://i/b.jpg"], *([n, n, "1", "", f"http://i/{n}.jpg"] for n in "cde")], SHOP + "/?p={}"),
    (["ID", "Type", "Name", "Published", "Images", "Categories"],
     [["a", "simple", "One", "1", "http://i/a.jpg", ""], ["b", "simple", "Two", "0", "http://i/b.jpg", ""], *([n, "simple", n, "1", f"http://i/{n}.jpg", ""] for n in "cde")], SHOP + "/?p={}"),
    (["item_id", "name", "link", "image", "Published"],
     [["a", "One", "/a", "http://i/a.jpg", "TRUE"], ["b", "Two", "/b", "http://i/b.jpg", "FALSE"], ["a", "", "", "", ""], *([n, n, f"/{n}", f"http://i/{n}.jpg", "1"] for n in "cde")], SHOP + "/{}"),
], ids=["Shopify", "Shopify, as it was", "WooCommerce in German", "WooCommerce", "another with Published"])
def test_the_exports_of_the_shop_systems(head, rows, link):
    """b is a draft, private or not in the online store."""
    goods(rows, head)
    ((kind, *cells),) = run(lambda *_: [KNOWN, "b", "a", "c", "d", "e"])[0].values()
    assert cells == [x for i in "acde" for x in (i, "One" if i == "a" else i, link.format(i), f"http://i/{i}.jpg")]


def test_published_in_words_that_it_does_not_know():
    """The split stops at them too. Without a word every product would be one that is not for sale."""
    goods([[t, t, f"/{t}", f"/{t}.jpg", "yes"] for t in THINGS], ("item_id", "name", "link", "image", "published"))
    stopped("^products.csv line 2: 'published' is 'yes'; want 1, 0, -1 or 2, ")


@pytest.mark.parametrize("head", [("ID", "Name", "Published", "Categories"), ("SKU", "Name", "Published", "Images"), ("item_id", "name", "image"), ("item_id", "link", "image"), ("item_id", "name", "link")])
def test_products_that_an_email_cannot_show(head):
    goods([["1"] * len(head)], head)
    stopped("^products.csv line 1: no column with a (picture|link|name|picture) in ")


@pytest.mark.parametrize("second", ["http://i.example.com/w_9,c_fill/2.jpg", "HTTPS://i.example.com/2.jpg", "/i/2.jpg", "//i.example.com/2.jpg"])
@pytest.mark.parametrize("comma", [",", ", "])
def test_the_first_of_several_pictures(comma, second):
    first = "https://i.example.com/w_400,c_fill/1.jpg"
    goods([[t, t, f"/p/{t}", first + comma + second] for t in [*THINGS, "had"]])
    ((_, *cells),) = run()[0].values()
    assert cells[3::4] == [first] * 4


def test_a_fifth_column_that_is_not_of_the_pictures():
    """Known by its place alone. Tags would stand as the picture in each e-mail."""
    goods([[n, f"Thing {n}", 1, "Toys", "" if n == 9 else "sale, new"] for n in range(1, 10)], ("ID", "Name", "Veröffentlicht", "Kategorien", "Schlagwörter"))
    stopped("^products.csv: 'Schlagwörter', the fifth column, holds no addresses of pictures. In WooCommerce choose ID, Name, Published, Categories and Images")


@pytest.mark.parametrize("head, words", [(("number", "name", "link", "image"), "no column for the item in .*; give the column a name such as "),
                                         (("sku", "item_id", "link", "image"), "'sku' and 'item_id' could both be the item; give all but one of them another name")])
def test_products_without_one_column_of_the_item(head, words):
    """This command has no option that names it."""
    goods([["1"] * 4], head)
    stopped(f"^products.csv line 1: {words}[^-]*$")


def test_the_contacts(capsys):
    """An address with a comma and quotes, one in capital letters that is there twice, a phone number alone, and names with a line break: a row for each address, as it is first written."""
    write("contacts.csv", [["Phone", "Email Address", "Name", "Referred by"], ["1", ' "Doe, J"@example.com'.replace(", ", ","), "A\nB", ""], ["2", "Jane@Example.com ", 'O"Hara, Jr.', "a friend"],
                           ["3", "", "", "ann@example.com"], ["4", "jane@example.com", "", "Bob"], ["5", "bob@example.com", "=1+1", "Eve"]])
    rows, got = run()
    assert list(rows) == ['"Doe,J"@example.com', "Jane@Example.com", "bob@example.com"] and read("mail.csv")[0][0] == "Email Address"
    assert [q["user_id"] for q in got] == [shopify.customer(a) for a in ('"doe,j"@example.com', "jane@example.com", "bob@example.com")]
    assert "contacts.csv: 3 contacts by the column 'Email Address', from 5 rows" in capsys.readouterr().out


@pytest.mark.parametrize("rows, words", [
    ([["Name", "Phone"], ["Ann", "1"]], "none of 'Name', 'Phone' is such a column"),
    ([["Email"]], "none of 'Email' is such a column"),
    ([["Ann", "ann@example.com"], ["Bob", "bob@example.com"]], "^contacts.csv line 1: there is an e-mail address where the names of the columns should be[^@]*$"),
    ([["Email"], *([cell] for cell in ("Jane <jane@example.com>", "mailto:bob@example.com", "eve@example.com"))], "none of 'Email' is such a column"),
    ([["Email", "Manager", "Age"], ["a@example.com", "b@example.com", "3"]], "'Email' and 'Manager' of 'Email', 'Manager', 'Age' are such columns"),
    ([["Email", "Age"], ["a@example.com"]], "line 2: 1 fields; want 2"),
])
def test_a_file_without_one_column_of_addresses(rows, words):
    write("contacts.csv", rows)
    stopped(words)


ODD = ["Jane <jane@example.com>", "a@example.com, b@example.com", "a@example.com;b@example.com", "mailto:jane@example.com", "<jane@example.com>", "jane@example.com\u200b", "jane@example.com,", "'jane@example.com'",
       "(jane@example.com)", "[jane@example.com]", "\u202ajane@example.com\u202c", "jane@example.com\u2069"]


def test_a_head_that_explains_itself():
    """An address in the name of another column is none of a contact, and the file has its first line."""
    write("contacts.csv", [["Email", "I agree that the shop writes to me. Questions to privacy@example.com", "Name"], ["ann@example.com", "yes", "Ann"]])
    assert list(run()[0]) == ["ann@example.com"]


@pytest.mark.parametrize("cell", ODD)
def test_a_cell_with_more_than_an_address(capsys, cell):
    """It gets no row, and a line says where it is and does not show it."""
    write("contacts.csv", [["Email"], ["ann@example.com"], [""], ["o'neil+1@example.com"], [cell], ["bob@example.com"], [cell]])
    assert list(run()[0]) == ["ann@example.com", "o'neil+1@example.com", "bob@example.com"]
    assert "note: 2 cells of 'Email' hold something else than one address, the first in line 5, and get no row. Write" in (out := capsys.readouterr().out) and "jane" not in out


@pytest.mark.parametrize("word, noted", [("Unsubscribed", True), ("bounced", True), ("cleaned", True), ("unconfirmed", True), ("subscribed", False)])
def test_contacts_who_have_left(capsys, word, noted):
    write("contacts.csv", [["Email", "Status"], ["ann@example.com", "subscribed"], ["bob@example.com", word], ["eve@example.com", word]])
    assert len(run()[0]) == 3
    assert ("note: 2 rows of contacts.csv say unsubscribed, unconfirmed, bounced or cleaned. This command leaves nobody out" in capsys.readouterr().out) is noted


def test_a_shop_whose_customers_are_their_addresses(capsys):
    """Both ways are asked for until one finds a customer. Whoever comes before is no customer by either."""
    write("contacts.csv", [["Email"], *([f"{n}@Example.com"] for n in "abc")])
    rows, got = run(lambda who, _: [KNOWN, *THINGS] if who in ("b@example.com", "c@example.com") else {"items": THINGS[4:], "coverage": None})
    assert [r[0] for r in rows.values()] == ["bestsellers", "own", "own"]
    assert [q["user_id"] for q in got] == [way(f"{n}@example.com") for n in "ab" for way in (shopify.customer, str)] + ["c@example.com"]
    assert "2 of the contacts are customers that the gateway knows, 1 are not" in (out := capsys.readouterr().out) and "note:" not in out


def test_most_contacts_are_no_customers(capsys):
    write("contacts.csv", [["Email"], *([f"{n}@example.com"] for n in "abc")])
    run(lambda who, _: [KNOWN, *THINGS] if who == shopify.customer("a@example.com") else {"items": THINGS, "coverage": None})
    assert "note: most of the contacts are no customers" in capsys.readouterr().out


def test_nobody_is_a_customer():
    stopped("^the gateway knows no contact of contacts.csv as a customer", lambda *_: {"items": THINGS, "coverage": None})


def test_a_contact_who_has_all_but_three_products(capsys):
    """No cell is empty, and the row says that it holds no list."""
    rows, _ = run(lambda *_: [KNOWN, *THINGS[:3]])
    assert rows == {"ann@example.com": ["none"] * 17} and "1 hold no list, marked none: under 4 of about 100 products that the gateway has for these contacts can be shown" in capsys.readouterr().out
    os.remove("mail.csv")
    run(lambda *_: THINGS[:3], "mail.csv", "--own", "auto")
    assert "under 4 of the products that the gateway has for these contacts can be shown" in capsys.readouterr().out


@pytest.mark.parametrize("rows", [[], [["t0", "Thing", "/p", "/i.jpg"], *([t, "Thing", "/p", ""] for t in THINGS[1:])]], ids=["none", "one with a picture"])
def test_a_list_for_sale_without_four_products(rows):
    goods(rows)
    stopped(f"^products.csv has {min(len(rows), 1)} products that an e-mail can show; want 4")


@pytest.mark.parametrize("fault", [{"status": 503, "error": "overloaded: retry later"}, {"items": THINGS[4:], "degraded": ["ranker_timeout"]}])
def test_an_answer_that_the_gateway_holds_back_is_asked_for_again(monkeypatch, fault):
    slept = []
    monkeypatch.setattr(mail.time, "sleep", slept.append)
    rows, got = run(lambda _, n: fault if n < 3 else [KNOWN, *THINGS])
    assert len(got) == 4 and slept.count(1) == 3 and rows["ann@example.com"][1] == "t0"
    os.remove("mail.csv")
    stopped("^the gateway answers (503 .*overloaded|in part alone: ranker_timeout)", lambda *_: fault)
    assert slept.count(1) == 3 + mail.TRIES


@pytest.mark.parametrize("hours, days, noted", [(1, 0, False), (70, 3, False), (100, 4, True), (330, 14, True)])
def test_how_old_the_newest_order_is(capsys, hours, days, noted):
    """The date is that of the newest order to the hour, and from three days on a line says to do a round first."""
    with gateway(lambda *_: [KNOWN, *THINGS], hours):
        mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv"])
    out, dates = capsys.readouterr().out, [time.strftime("%F", time.gmtime(time.time() - (hours + k) * 3600)) for k in (0, 1)]
    assert re.search(r"the newest order in the gateway's files is of (\S+) UTC\n", out)[1] in dates
    assert ("note: your shop's newest orders are missing, if it had any since" in out) is noted


@pytest.mark.parametrize("sent, files, noted", [(1, 200, True), (1, 190, False), (200, 200, False)], ids=["over eight days", "a week's round", "no purchase since"])
def test_a_bundle_of_more_than_a_week_ago(capsys, sent, files, noted):
    """Also where the shop sends its purchases a line says to do the round. Where nothing came since, the other note says it."""
    with gateway(lambda *_: [KNOWN, *THINGS], sent, files):
        mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv"])
    out = capsys.readouterr().out
    assert ("note: the last round is over a week old" in out) is noted and ("note: your shop's newest orders are missing" in out) is (sent > 72)


@pytest.mark.parametrize("sent, files", [(337, 337), (1, 337), (337, 1)], ids=["none", "one sent today", "not loaded"])
def test_a_gateway_without_the_orders_of_two_weeks(monkeypatch, sent, files):
    """Its lists can be worse than best sellers, also once a shop has sent it the first purchase of today."""
    monkeypatch.setattr(mail.time, "sleep", lambda _: None)
    before = sorted(os.listdir())
    with pytest.raises(SystemExit, match="^the gateway lacks the orders of the last 14 days. Export the orders and the products, do the week's round, and run this again"), gateway(lambda *_: [KNOWN, *THINGS], sent, files):
        mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv"])
    assert sorted(os.listdir()) == before


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
@pytest.mark.parametrize("gone", ["for-sale.sha256", "left-out.json", "train.csv.gz"])
def test_no_product_that_is_not_for_sale(tmp_path, gone):
    """The shop keeps what everybody buys out of its list for sale, and out of sight. Its export of products has it all the same. In the week after, somebody
    has deleted a part of the last round's files, and the round names no list. Whatever it does, no e-mail shows the product, new or bought before (D431)."""
    later = int(time.time() * 1000) - shop_fixture.END
    rows = [(shopify.customer(f"{u}@example.com"), "secret" if i == "sku-01" else i, t + later) for u, i, t in shop_fixture.rows()]
    items = {i for _, i, _ in rows}
    goods([[i, i, "/p", "/i.jpg"] for i in items])
    write("for-sale.csv", [["item_id"], *([i] for i in items - {"secret"})])
    write("contacts.csv", [["Email"], *([f"c{n:03d}@example.com"] for n in range(0, 240, 5))])

    def week(name, until, *more):
        write(f"{name}.csv", [("customer_id", "item_id", "created_at"), *(r for r in rows if r[2] < until)])
        split.main([f"{name}.csv", name, *more])
        build.main(name, f"{name}/bundle", "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
    now = shop_fixture.END + later
    week("day1", now - 7 * 24 * HOUR, "--for-sale", "for-sale.csv")
    for file in (["for-sale.sha256", "left-out.json", "categories.json"] if gone == "train.csv.gz" else []) + [gone]:
        pathlib.Path(f"day1/Shop.{file}").unlink(missing_ok=True)
    served = "day2"
    try:
        week("day2", now + 1, "--last", "day1")
    except SystemExit:  # and weekly.sh leaves the gateway on the bundle that it serves
        served = "day1"
    (bundle,) = pathlib.Path(served, "bundle").iterdir()
    with own.gateway(tmp_path / served, bundle.name, [f for f in own.preloads(tmp_path / served) if f.exists()]) as c:
        mail.GATEWAY = f"{c.host}:{c.port}"
        for more in ([], ["--own", "auto"]):
            mail.main(["contacts.csv", "products.csv", SHOP, f"{len(more)}.csv", *more])
            assert "secret" not in pathlib.Path(f"{len(more)}.csv").read_text(), (served, more)


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
def test_a_shop_that_sends_its_purchases(tmp_path, capsys):
    """Its bundle may be five days old: once a purchase has come today the gateway knows today's orders, and nothing is noted."""
    later = int(time.time() * 1000) - shop_fixture.END - 5 * 24 * HOUR
    write("orders.csv", [("customer_id", "item_id", "created_at"), *((shopify.customer(f"{u}@example.com"), i, t + later) for u, i, t in shop_fixture.rows())])
    split.main(["orders.csv", str(tmp_path)])
    build.main(str(tmp_path), str(tmp_path / "bundle"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
    goods([[i, i, "/p", "/i.jpg"] for i in {i for _, i, _ in shop_fixture.rows()}])
    write("contacts.csv", [["Email"], ["c001@example.com"]])
    (bundle,) = (tmp_path / "bundle").iterdir()
    with own.gateway(tmp_path, bundle.name, own.preloads(tmp_path)) as c:
        mail.GATEWAY = f"{c.host}:{c.port}"
        for days, out in ((5, "old.csv"), (0, "new.csv")):
            if not days:
                c.request("POST", "/v1/events", json.dumps({"events": [{"user_id": "v", "item_id": "sku-01", "ts": int(time.time() * 1000), "kind": "purchase"}]}))
                assert c.getresponse().read() and c.sock
            capsys.readouterr()
            mail.main(["contacts.csv", "products.csv", SHOP, out])
            said = capsys.readouterr().out
            assert ("note: your shop's newest orders are missing" in said) is (days > 0)
            old, new = ([time.strftime("%F", time.gmtime(time.time() - d * 86400 - k)) for k in (0, 3600)] for d in (5, 0))
            assert re.search(r"files is of (\S+) UTC", said)[1] in old
            assert days or re.search(r"UTC, and that of the purchases sent since of (\S+) UTC\n", said)[1] in new


@pytest.mark.parametrize("change, words", [({"status": 401, "error": "token"}, "^the gateway answers 401 .*token"), ({"items": THINGS, "model_version": "w"}, "another bundle"), ({"status": "cut"}, "stopped answering")])
def test_what_ends_the_run_half_way(change, words):
    write("contacts.csv", [["Email"], ["ann@example.com"], ["bob@example.com"]])
    stopped(words, lambda who, _: change if who == shopify.customer("bob@example.com") else [KNOWN, *THINGS])


@pytest.mark.parametrize("more", [(), ("--own", "auto")], ids=["new ones alone", "with own"])
def test_a_part_of_the_products_or_an_old_export_of_them(capsys, more):
    """The gateway offers 20 products. Without a row for a fifth of them there is no file, and without one for fewer a line says so. One that has a row
    and no picture is no such product."""
    offered = [f"p{n:02d}" for n in range(20)]
    write("contacts.csv", [["Email"], *([f"{n}@example.com"] for n in range(5))])
    each = {shopify.customer(f"{n}@example.com"): offered[4 * n : 4 * n + 4] + offered for n in range(5)}
    for lacking in (4, 3):
        goods([[i, f"Thing {i}", f"/p/{i}", f"/i/{i}.jpg" if i != "p10" else ""] for i in offered[lacking:]])
        with gateway(lambda who, _: list(dict.fromkeys(each[who]))):
            if lacking == 4:
                with pytest.raises(SystemExit, match="^4 of the 20 products that the gateway offers have no row in products.csv, as p00, p01, p02: it is most likely a part of your products or an old export"):
                    mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv", *more])
                assert sorted(os.listdir()) == ["contacts.csv", "products.csv"]
            else:
                mail.main(["contacts.csv", "products.csv", SHOP, "mail.csv", *more])
    assert "note: 3 of the 20 products that the gateway offers have no row in products.csv, as p00, p01, p02" in capsys.readouterr().out


@pytest.mark.parametrize("more", [(), ("--own", "auto")], ids=["new ones alone", "with own"])
@pytest.mark.parametrize("coverage, words", [(None, "the best sellers in it"), ({"shards": 2, "answered": 2}, "the first list in it")])
def test_the_products_of_another_shop(capsys, more, coverage, words):
    """Numbers that both shops have give the other shop's names. The last line shows four of them, and no address."""
    goods([[t, f"Other {t}", f"/p/{t}", f"/i/{t}.jpg"] for t in THINGS])
    write("contacts.csv", [["Email"], ["ann@example.com"], ["bob@example.com"]])
    run(lambda who, _: [KNOWN, *THINGS] if who == shopify.customer("ann@example.com") else {"items": THINGS[1:], "coverage": coverage}, "mail.csv", *more)
    *_, before, last = capsys.readouterr().out.splitlines()
    n = 1 if coverage is None else 0
    assert before == f"a product in mail.csv has the link {SHOP}/p/t{n} and the picture {SHOP}/i/t{n}.jpg. Open both in a browser before you send: if one is wrong, most likely all are"
    names = ["Other t1", "Other t2", "Other t3", "Other t4"] if coverage is None else ["Other t0", "Other t1", "Other t2", "Other t3"]
    assert last == f"{words}: {'; '.join(names)}. If your shop does not sell these, products.csv is another shop's" and "@" not in last


def test_a_full_disk():
    """The room ends within the first block of the file."""
    write("contacts.csv", [["Email"], *([f"c{n}@example.com"] for n in range(200))])
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (10_000, hard))
        stopped("^mail.csv cannot be written: ")
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))


def test_a_second_run_on_the_same_day():
    run()
    was = pathlib.Path("mail.csv").read_text()
    stopped("^mail.csv exists, and nothing is overwritten", lambda *_: [KNOWN, *THINGS[::-1]])
    assert pathlib.Path("mail.csv").read_text() == was


def test_the_rows_that_the_page_shows():
    """docs/SHOPS.md shows the first product of two rows, whose columns are those of the file."""
    page = (own.HERE / "../../docs/SHOPS.md").read_text()
    head, *rows = csv.reader(re.search(r"\n```\n(Email Address,.*?)```\n", page, re.S)[1].splitlines())
    run()
    assert head == ["Email Address", *read("mail.csv")[0][1:6]] and [r[1] for r in rows] == [mail.OWN, mail.BEST] and {len(r) for r in rows} == {6}


def test_an_address_of_the_shop_without_its_beginning():
    with pytest.raises(SystemExit, match="^example.com: want the address of the shop's pages, as https://example.com"):
        mail.main(["contacts.csv", "products.csv", "example.com", "mail.csv"])
