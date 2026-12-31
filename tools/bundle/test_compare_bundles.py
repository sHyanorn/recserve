"""hits.py on an example worked by hand, and compare_bundles.py on two gateways that answer from a script."""

import collections
import contextlib
import gzip
import http.server
import json
import threading

import compare_bundles
import hits

import numpy as np
import pytest

T = 1_700_000_000_000


def test_hits_and_contrast(monkeypatch):
    """Three customers with 2, 0 and 1 right items of A and 1, 0 and 0 of B: a mean of 1 against 1/3, so a difference of 2/3 and
    a ratio of 3. With every draw the first customer three times the interval is that customer's difference."""
    a = hits.hits([["x", "y", "z"], ["x"], ["y", "y"]], [{"x", "y"}, {"y"}, {"y", "z"}])
    b = hits.hits([["x", "w"], [], ["w"]], [{"x", "y"}, {"y"}, {"y", "z"}])
    assert a.tolist() == [2, 0, 1] and b.tolist() == [1, 0, 0]
    c = hits.contrast(a, b)
    assert c["difference"] == pytest.approx(2 / 3) and c["ratio"] == 3
    low, high = c["difference_95"]
    assert low == 0 and high == 1  # the draws of customer 2 alone, 1 in 27, and of customers 1 and 3 alone, 8 in 27
    monkeypatch.setattr(hits, "RESAMPLES", 4)
    monkeypatch.setattr(hits.np.random, "default_rng", lambda seed: type("R", (), {"integers": lambda *_: np.zeros(3, int)}))
    assert hits.contrast(a, b)["difference_95"] == [1, 1] and hits.contrast(a, b)["ratio_95"] == [2, 2]


def shop(d, closed=0, **cutoffs):
    """The bundles one and two have learned up to the test file, or to what cutoffs say. 40 customers: c0 to c29 ordered "old" and then "mid" before the test file, c30 to c39 are new. In the file, which begins
    after closed ms without a sale, each buys "new" at the time T + 5 and "old", "mid" and "late" at T + 9."""
    rows = {"train": [(f"c{n}", "old", T) for n in range(30)], "valid": [(f"c{n}", "mid", T + 1) for n in range(30)],
            "test": [(f"c{n}", i, t + closed) for n in range(40) for i, t in (("new", T + 5), ("old", T + 9), ("mid", T + 9), ("late", T + 9))]}
    for name, events in rows.items():
        with gzip.open(d / f"Shop.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},1,{t}\n" for u, i, t in events)
    for version, cutoff in (("one", T + 1), ("two", T + 1), *cutoffs.items()):
        (d / "bundle" / version).mkdir(parents=True, exist_ok=True)
        (d / "bundle" / version / "manifest.json").write_text(json.dumps({"train_cutoff_ts": cutoff}))
    return rows


@contextlib.contextmanager
def gateway(answer, version="v", held=(), loading=(), best=(), unknown=(), auto=None):
    """The address of a server that answers /v1/recommend with answer(customer), a list of items or what to change of an
    answer, and the requests it got; one with "own":"auto" is answered with auto(customer), if that is given. A user it does not know gets the items best without those excluded, or a 503 for None. It holds the events held, for the places of own items: those bought most first,
    the latest of equals. Its bundle does not know the items unknown: they are in no answer, and /v1/similar answers 404. The first calls of /readyz end as those in
    loading: "cut" without an answer, as docker's proxy does while the gateway does not listen, or with a status."""
    got, first = [], list(loading)

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version, disable_nagle_algorithm = "HTTP/1.1", True

        def do_GET(self):
            status = first.pop(0) if first else 200
            if status == "cut":
                self.close_connection = True
                return
            self.send_response(status if self.path == "/readyz" else 404)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            assert not first, "asked before the gateway was ready"
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/v1/similar":
                self.send_response(404 if q["item_id"] in unknown else 200)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            got.append(q)
            # A user of no file, as the best sellers are asked for.
            if q["user_id"] in CUSTOMERS:
                a = (auto if auto and q.get("own") == "auto" else answer)(q["user_id"])
            elif best is None:
                a = {"status": 503}
            else:
                a = {"items": [i for i in best if i not in q["exclude"]][: q["k"]], "coverage": None}
            if q.get("own") == compare_bundles.PROBE:
                count = collections.Counter()
                last = {}
                for _, i, t in sorted((e for e in held if e[0] == q["user_id"] and e[2] < q["ts"] and e[1] not in unknown), key=lambda e: e[2]):
                    count[i], last[i] = count[i] + 1, t
                a = {"own": sorted(count, key=lambda i: (-count[i], -last[i], i))[: q["own"]]}
            a = {"items": a} if isinstance(a, list) else a
            items = [{"id": i, "score": count[i], "own": True} for i in a.pop("own", ())] + [{"id": i, "score": 1} for i in a.pop("items", [])]
            body = json.dumps({"items": items, "degraded": [], "coverage": {"shards": 2, "answered": 2}, "model_version": version} | a).encode()
            self.send_response(a.pop("status", 200))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, args=(0.01,), daemon=True).start()
    try:
        yield f"127.0.0.1:{s.server_address[1]}", got
    finally:
        s.shutdown()
        s.server_close()


FILL = [f"f{n}" for n in range(9)]
CUSTOMERS = {f"c{n}" for n in range(40)}


@pytest.fixture(autouse=True)
def few_draws(request, monkeypatch):
    if request.node.name != "test_hits_and_contrast":
        monkeypatch.setattr(hits, "RESAMPLES", 500)
        monkeypatch.setattr(compare_bundles.time, "sleep", lambda _: None)


def run(d, a, b, closed=0, lacks=None, later=(), best=(), cutoffs={}, **b_only):
    """Gateway B lacks the file named and has taken the events later besides. The requests of customers at A are returned, but for the first, which asks for the bundle's version."""
    rows = shop(d, closed, **cutoffs)
    held, less = ([e for name, events in rows.items() if name != gone for e in events] for gone in (None, lacks))
    with gateway(a, "one", held, best=best) as (at_a, got), gateway(b, "two", [*less, *later], best=best, **b_only) as (at_b, _):
        compare_bundles.main(str(d), at_a, at_b, "Shop")
    return [q for q in got if "own" not in q and q["user_id"] in CUSTOMERS][1:]


@pytest.mark.parametrize("a, b, words", [
    (FILL + ["old"], FILL + ["new"], "Serve B."),
    (FILL + ["new"], FILL + ["old"], "Keep A."),
    (FILL + ["mid"], FILL + ["new"], "Serve B."),
    (FILL + ["new"], FILL + ["late"], "This file cannot tell the two apart. Keep A, unless B has newer orders or items."),
])
def test_verdict(tmp_path, capsys, a, b, words):
    """Each customer is asked for once, at the time of their first order in the file. What a customer bought before is not right
    when they buy it again, so "old", in the oldest file, and "mid", in the next, count for the ten new customers alone."""
    got = run(tmp_path, lambda _: a, lambda _: b)
    assert sorted((q["user_id"], q["ts"], q["k"]) for q in got) == sorted((f"c{n}", T + 5, 10) for n in range(40))
    out = capsys.readouterr().out
    assert words in out and "bundle one: 40 of 40 customers answered, 0 with fewer than 10 items\n" in out
    had = ("old", "mid")
    share = {"old": "0.2500", "mid": "0.2500", "new": "1.0000", "late": "1.0000"}
    assert f"| all | 40 | {share[a[-1]]} | {share[b[-1]]} |" in out
    assert f"| with orders at two times or more before | 30 | {float(a[-1] not in had):.4f} | {float(b[-1] not in had):.4f} |" in out


def test_the_verdict_is_that_of_all_customers(tmp_path, capsys):
    """B shows the ten new customers more, and the thirty others, who have a row of their own, the same."""
    run(tmp_path, lambda _: FILL + ["other"], lambda u: FILL + ["new" if int(u[1:]) >= 30 else "other"])
    out = capsys.readouterr().out
    assert "| all | 40 | 0.0000 | 0.2500 |" in out and "| 30 | 0.0000 | 0.0000 | +0.0000 (+0.0000 to +0.0000) |" in out and "Serve B." in out


def test_a_draw_of_many_customers(tmp_path, capsys, monkeypatch):
    """Both gateways are asked for the same ones, each time again, and a bundle that has seen the order of one left out is refused."""
    monkeypatch.setattr(compare_bundles, "ASKED", 25)
    asked = []
    for d in (tmp_path / "1", tmp_path / "2"):
        d.mkdir()
        b = []
        a = [q["user_id"] for q in run(d, lambda _: FILL + ["other"], lambda u: b.append(u) or FILL + ["new"])]
        assert len(a) == len(set(a)) == 25 and b[1:26] == a
        asked.append(a)
        out = capsys.readouterr().out
        assert "asked for 25 of the 40 customers" in out and "| all | 25 | 0.0000 | 1.0000 |" in out and "Serve B." in out
    assert asked[0] == asked[1]
    early = next(f"c{n}" for n in range(40) if f"c{n}" not in asked[0])
    read = compare_bundles.build.read_split
    monkeypatch.setattr(compare_bundles.build, "read_split", lambda data, split, c: read(data, split, c) + [(early, "x", T + 3)] * (split == "test"))
    with pytest.raises(SystemExit, match=f"A's bundle one has learned .* --cutoff {T + 3},"):
        run(tmp_path, lambda _: FILL, lambda _: FILL, cutoffs={"one": T + 4})


def test_waits_until_both_gateways_have_loaded_their_files(tmp_path, capsys, monkeypatch):
    run(tmp_path, lambda _: FILL + ["old"], lambda _: FILL + ["new"], loading=("cut", "cut", 503))
    assert "Serve B." in capsys.readouterr().out
    monkeypatch.setattr(compare_bundles, "WAIT", 0)
    with pytest.raises(SystemExit, match=r"no verdict: B, 127\.0\.0\.1:\d+, is not ready after 0 minutes"):
        run(tmp_path, lambda _: FILL + ["old"], lambda _: FILL + ["new"], loading=(503,) * 9)


@pytest.mark.parametrize("lacks", ["train", "valid", "test"])
def test_no_verdict_if_a_gateway_lacks_a_file(tmp_path, lacks):
    """Nothing in the answers says so: the customers are known from another file, and each is asked for before their first
    order of the newest."""
    with pytest.raises(SystemExit, match="no verdict: the gateways hold different events of customer c0. Start both with -preload of the three"):
        run(tmp_path, lambda _: FILL + ["old"], lambda _: FILL + ["new"], lacks=lacks)


def test_events_after_the_files_do_not_matter(tmp_path, capsys):
    run(tmp_path, lambda _: FILL + ["old"], lambda _: FILL + ["new"], later=[("c0", "next", T + 10)])
    assert "Serve B." in capsys.readouterr().out


@pytest.mark.parametrize("closed, words", [(21, "Serve B."), (0, None)])
def test_a_shop_that_was_closed(tmp_path, capsys, closed, words):
    """After three weeks without a sale the first customers find an empty stream window: nothing is wrong. On a day with sales
    before it the gateway lacks a file."""
    def answer(item):
        return lambda _: {"items": FILL + [item], "degraded": ["stream_window_empty"]}
    if words:
        run(tmp_path, answer("old"), answer("new"), closed * compare_bundles.fresh.DAY)
        assert words in capsys.readouterr().out
        return
    with pytest.raises(SystemExit, match="no verdict: every customer needs both answers"):
        run(tmp_path, answer("old"), answer("new"))


@pytest.mark.parametrize("cutoffs, name", [({"one": T + 5}, "A"), ({"two": T + 5}, "B"), ({"two": T + 9}, "B")])
def test_no_verdict_on_a_bundle_that_has_seen_the_file(tmp_path, capsys, cutoffs, name):
    """A build with a ranker and without --cutoff takes in the newest file: B would win here by what it has seen."""
    with pytest.raises(SystemExit) as e:
        run(tmp_path, lambda _: FILL + ["old"], lambda _: FILL + ["new"], cutoffs=cutoffs)
    said = str(e.value)
    assert said.startswith(f"no verdict: {name}'s bundle {next(iter(cutoffs))} has learned from orders of Shop.test.csv.gz")
    assert f"--cutoff {T + 5}, or CUTOFF={T + 5} for make bundle" in said and f"-test-split {tmp_path}/Shop.test.csv.gz" in said
    assert "Serve" not in capsys.readouterr().out


def test_no_verdict_on_a_bundle_it_cannot_find(tmp_path):
    with pytest.raises(SystemExit, match=r"no verdict: .*/bundle/three/manifest\.json does not say up to when B's bundle has learned \(FileNotFoundError\)"):
        with gateway(lambda _: FILL, "one") as (at_a, _), gateway(lambda _: FILL, "three") as (at_b, _):
            shop(tmp_path)
            compare_bundles.main(str(tmp_path), at_a, at_b, "Shop")


@pytest.mark.parametrize("first", [True, False])
def test_a_difference_within_the_interval_decides_nothing(tmp_path, capsys, first):
    """One customer in 40 has a right item more at one gateway: a third of the draws do not hold that customer."""
    one, none = (lambda u: FILL + ["new" if u == "c7" else "other"]), (lambda _: FILL + ["other"])
    run(tmp_path, *((one, none) if first else (none, one)))
    out = capsys.readouterr().out
    assert f"| {-0.025 if first else 0.025:+.4f} (" in out and "This file cannot tell the two apart. Keep A, unless" in out


@pytest.mark.parametrize("n, words", [(5, "This file cannot tell the two apart. Keep A, unless"), (6, "Serve B.")])
def test_five_customers_decide_nothing(tmp_path, capsys, n, words):
    """Nearly every draw of 40 customers holds one of five, so the interval leaves out 0 for five as for six (D187)."""
    run(tmp_path, lambda _: FILL + ["other"], lambda u: FILL + ["new" if int(u[1:]) < n else "other"])
    out = capsys.readouterr().out
    assert f"| all | 40 | 0.0000 | {n / 40:.4f} | +{n / 40:.4f} (+0.0" in out and "(+0.0000" not in out.split("| all |")[1].split("\n")[0]
    assert words in out


@pytest.mark.parametrize("bad, why", [
    ({"items": FILL + ["new"], "degraded": ["encoder_timeout"]}, "degraded: encoder_timeout"),
    ({"status": 503}, "status 503"),
    ({"items": FILL + ["new"], "model_version": "three"}, "another bundle, after a swap"),
])
def test_no_verdict_with_a_failed_request(tmp_path, capsys, bad, why):
    with pytest.raises(SystemExit, match="no verdict: every customer needs both answers"):
        run(tmp_path, lambda _: FILL + ["old"], lambda u: dict(bad) if u == "c7" else FILL + ["new"])
    out = capsys.readouterr().out
    assert f"39 of 40 customers answered, 0 with fewer than 10 items; 1 failed, {why}" in out and "Serve" not in out


def test_no_verdict_without_a_gateway_or_its_histories(tmp_path, monkeypatch):
    shop(tmp_path)
    monkeypatch.setattr(compare_bundles, "WAIT", 0)
    with gateway(lambda _: FILL + ["new"]) as (at, _):
        with pytest.raises(SystemExit, match="no verdict: B, 127.0.0.1:1, is not ready after 0 minutes"):
            compare_bundles.main(str(tmp_path), at, "127.0.0.1:1", "Shop")
    with pytest.raises(SystemExit, match="no verdict: B knows none of the customers"):
        run(tmp_path, lambda _: FILL + ["new"], lambda _: {"items": FILL + ["new"], "coverage": None})


def test_short_answers_are_counted(tmp_path, capsys):
    run(tmp_path, lambda u: ["new"] if u in ("c1", "c2") else FILL + ["new"], lambda _: FILL + ["new"])
    assert "40 of 40 customers answered, 2 with fewer than 10 items\n" in capsys.readouterr().out


TODAY = "What you can do today: the home page "


@pytest.mark.parametrize("a, b, words, beaten", [
    ("old", "new", ["Serve B.", "A does worse than the best sellers.", "B beats the best sellers."], True),
    ("late", "old", ["Keep A.", "A beats the best sellers.", "B does worse than the best sellers."], True),
    ("mid", "old", ["Keep A, unless B has newer orders or items.", "A does worse than the best sellers.", "B does worse than the best sellers."], False),
])
def test_against_the_best_sellers(tmp_path, capsys, a, b, words, beaten):
    """Both bundles against what a stranger is shown at the same times, ten items without those the customer had. The best
    sellers' ten hold "new" alone for the thirty customers who had "old" and "mid", and all three for the ten new ones: 1.5 right
    items on average."""
    shown = {"old": FILL + ["old"], "mid": FILL + ["mid"], "new": [*FILL[:7], "new", "late", "mid"], "late": [*FILL[:6], "new", "late", "mid", "old"]}

    def answer(name):
        return lambda _: shown[name]
    best = ["old", "mid", *(f"g{n}" for n in range(7)), "new", "g7", "g8", "g9", "late"]
    rows = shop(tmp_path)
    held = [e for events in rows.values() for e in events]
    with gateway(answer(a), "one", held, best=best) as (at_a, got), gateway(answer(b), "two", held, best=best) as (at_b, _):
        compare_bundles.main(str(tmp_path), at_a, at_b, "Shop")
    out = capsys.readouterr().out
    strangers = [q for q in got if "own" not in q and q["user_id"] not in CUSTOMERS]
    assert len(strangers) == 40 and {q["ts"] for q in strangers} == {T + 5} and {q["k"] for q in strangers} == {10}
    assert sorted(len(q["exclude"]) for q in strangers) == [0] * 10 + [2] * 30
    right = {"old": 0.25, "mid": 0.25, "new": 2.25, "late": 2.5}
    for name, item in (("A", a), ("B", b)):
        assert f"| {name}, all | 40 | {right[item]:.4f} | 1.5000 | {right[item] - 1.5:+.4f} (" in out
        assert f"| {name}, with orders at two times or more before | 30 |" in out
    assert all(w in out for w in words)
    assert (TODAY in out.splitlines()[-1]) is not beaten


@pytest.mark.parametrize("item, tenth, words", [
    ("new", "mid", "The bundle beats the best sellers."),
    ("old", "late", "The bundle does worse than the best sellers."),
    ("old", "mid", "This file cannot tell the bundle from the best sellers."),
])
def test_one_bundle(tmp_path, capsys, item, tenth, words):
    """A shop's first bundle has no other to compare with: one address is enough."""
    held = [e for events in shop(tmp_path).values() for e in events]
    with gateway(lambda _: FILL + [item], "one", held, best=[*FILL, tenth]) as (at, _):
        compare_bundles.main(str(tmp_path), at, None, "Shop")
    out = capsys.readouterr().out
    assert "A: 127.0.0.1" in out and "| the bundle, all | 40 |" in out and words in out and "Serve" not in out and "Keep" not in out
    last = {"beats": None, "worse": "should show the best sellers", "tell": "can as well show the best sellers"}
    assert out.splitlines()[-1].startswith(next(TODAY + v if v else "A right item is" for k, v in last.items() if k in words))


def test_the_best_sellers_fill_ten_places(tmp_path, capsys):
    """The two items that thirty customers had are replaced by the best sellers that follow, "new" the last of them and
    twelfth in the list. The ten new customers see the first ten. A list that stays short is said to be."""
    held = [e for events in shop(tmp_path).values() for e in events]
    for best, right, short in ((["old", "mid", *FILL, "new"], "| 1.2500 |", False), (["old", "mid", *FILL[:7], "new"], "| 1.5000 |", True)):
        with gateway(lambda _: FILL + ["x"], "one", held, best=best) as (at, _):
            compare_bundles.main(str(tmp_path), at, None, "Shop")
        out = capsys.readouterr().out
        assert right in next(line for line in out.splitlines() if line.startswith("| the bundle, all"))
        assert ("A: 30 of the 40 lists of best sellers hold fewer than 10 items" in out) is short


def test_no_verdict_if_the_best_sellers_fail(tmp_path):
    shop(tmp_path)
    with gateway(lambda _: FILL + ["new"], "one", best=None) as (at, _):
        with pytest.raises(SystemExit, match="no verdict: every customer needs an answer"):
            compare_bundles.main(str(tmp_path), at, None, "Shop")


@pytest.mark.parametrize("many", [0, 120], ids=["", "with a customer of more items than an answer holds"])
@pytest.mark.parametrize("lacks", [None, "train", "valid", "test"])
def test_an_item_that_one_bundle_does_not_know_is_no_lost_event(tmp_path, capsys, lacks, many):
    """Items first sold since the bundle that serves are in no answer of its gateway, while the other counts them. That is no
    difference of the events held. A file that one gateway lacks is one still, though the others hold only items that both know."""
    rows = shop(tmp_path)
    held = {name: [*events, *(("c0", f"{name}{k}", T - 9999 + k) for k in range(many))] for name, events in rows.items()}
    a, b = ([e for name, events in held.items() if name != gone for e in events] for gone in (None, lacks))
    new = {"new", "late", "test3", "test119"}
    with gateway(lambda _: FILL + ["x"], "one", a, unknown=new) as (at_a, _), gateway(lambda _: FILL + ["new"], "two", b) as (at_b, _):
        for order in ((at_a, at_b), (at_b, at_a)):
            if lacks:
                with pytest.raises(SystemExit, match="no verdict: the gateways hold different events of customer c0"):
                    compare_bundles.main(str(tmp_path), *order, "Shop")
            else:
                compare_bundles.main(str(tmp_path), *order, "Shop")
                assert "more of what they buy next" in capsys.readouterr().out


def test_a_list_that_is_the_start_of_the_other_lacks_events(tmp_path):
    """One gateway lacks the two items that a customer bought least and longest ago, and both bundles know them: the shorter list agrees
    as far as it goes, and it is short of an answer's most items, so it is whole and the events differ."""
    held = [e for events in shop(tmp_path).values() for e in events]
    more = [("c0", "tail1", T - 5), ("c0", "tail2", T - 6)]
    with gateway(lambda _: FILL + ["x"], "one", held + more) as (at_a, _), gateway(lambda _: FILL + ["new"], "two", held) as (at_b, _):
        for order in ((at_a, at_b), (at_b, at_a)):
            with pytest.raises(SystemExit, match="no verdict: the gateways hold different events of customer c0"):
                compare_bundles.main(str(tmp_path), *order, "Shop")


@pytest.mark.parametrize("gone, words", [
    ({"old", "mid"}, "no verdict: the bundle of A, 127.0.0.1:\\d+, does not hold 2 of 2 items taken from the files. They write the item IDs another way"),
    ({"old"}, None),
])
def test_items_written_another_way(tmp_path, gone, words):
    """After a change of the item IDs the bundle that serves knows none of them, which looks like a gateway without its files: the
    message names the reason. With half of the items known it is another matter."""
    held = [e for events in shop(tmp_path).values() for e in events]

    def empty(_):
        return {"items": [], "degraded": ["stream_window_empty"], "coverage": None}
    with gateway(empty, "one", held, unknown=gone) as (at_a, _), gateway(lambda _: FILL + ["new"], "two", held) as (at_b, _):
        with pytest.raises(SystemExit, match=words or "no verdict: every customer needs both answers"):
            compare_bundles.main(str(tmp_path), at_a, at_b, "Shop")


@pytest.mark.parametrize("known, new, words", [
    (2, (2, 2), 'The bundle with "own":"auto" beats the simple list.'),
    (1, (1, 1), 'The bundle with "own":"auto" does worse than the simple list.'),
    (2, (0, 2), 'This file cannot tell the bundle with "own":"auto" from the simple list.'),
])
def test_against_the_simple_list(tmp_path, capsys, monkeypatch, known, new, words):
    """Items bought before count here. The simple list has two places: the thirty customers of the older files had "old" twice and "mid" once and get both, and the ten new
    ones the first two best sellers, of which they buy "new"."""
    monkeypatch.setattr(compare_bundles, "K", 2)
    rows = shop(tmp_path)
    twice = [(f"c{n}", "old", T - 5) for n in range(30)]
    read = compare_bundles.build.read_split
    monkeypatch.setattr(compare_bundles.build, "read_split", lambda data, split, c: read(data, split, c) + twice * (split == "train"))
    held = [e for events in rows.values() for e in events] + twice

    def auto(user):
        """As many right items as the customer's kind gets, known for one of the older files and new for the first five and the last five others."""
        n = int(user[1:])
        return ["mid", "old"][: known if n < 30 else new[n >= 35]]
    with gateway(lambda _: ["x", "y"], "one", held, best=["new", "f0"], auto=auto) as (at, got):
        compare_bundles.main(str(tmp_path), at, None, "Shop")
    out = capsys.readouterr().out
    assert sum(q.get("own") == "auto" for q in got) == 40 and words in out
    mean = (30 * known + 5 * sum(new)) / 40
    assert f"| the bundle, all | 40 | {mean:.4f} | 1.7500 | {mean - 1.75:+.4f} (" in out and f"| 30 | {known:.4f} | 2.0000 |" in out


def test_the_simple_list():
    """The items bought most often, of equals the one that sold more in the 14 days before the request, and then the best sellers."""
    day = compare_bundles.fresh.DAY
    sold = {"often": [0], "one": [9 * day, 15 * day], "two": [15 * day, 16 * day], "three": [day, day + 1, day + 2, 20 * day, 20 * day + 1]}
    times = collections.Counter({"one": 1, "two": 1, "three": 1, "often": 2})
    assert compare_bundles.simple_list(times, 20 * day, sold, [f"b{n}" for n in range(10)]) == ["often", "one", "two", "three", *(f"b{n}" for n in range(6))]
    assert compare_bundles.simple_list(times, 24 * day, sold, ["b0"]) == ["often", "three", "two", "one", "b0"]
