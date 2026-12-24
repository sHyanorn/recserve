"""hits.py on an example worked by hand, and compare_bundles.py on two gateways that answer from a script."""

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
def gateway(answer, version="v", held=(), loading=()):
    """The address of a server that answers /v1/recommend with answer(customer), a list of items or what to change of an
    answer, and the requests it got. It holds the events held, for the places of own items. The first calls of /readyz end as those in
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
            got.append(q)
            a = answer(q["user_id"])
            if q.get("own"):
                a = {"own": [i for u, i, t in held if u == q["user_id"] and t < q["ts"]]}
            a = {"items": a} if isinstance(a, list) else a
            items = [{"id": i, "score": 1, "own": True} for i in a.pop("own", ())] + [{"id": i, "score": 1} for i in a.pop("items", [])]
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


@pytest.fixture(autouse=True)
def few_draws(request, monkeypatch):
    if request.node.name != "test_hits_and_contrast":
        monkeypatch.setattr(hits, "RESAMPLES", 500)
        monkeypatch.setattr(compare_bundles.time, "sleep", lambda _: None)


def run(d, a, b, closed=0, lacks=None, later=(), cutoffs={}, **b_only):
    """What A was asked but for the bundle's version. Gateway B lacks the file named and has taken the events later besides."""
    rows = shop(d, closed, **cutoffs)
    held, less = ([e for name, events in rows.items() if name != gone for e in events] for gone in (None, lacks))
    with gateway(a, "one", held) as (at_a, got), gateway(b, "two", [*less, *later], **b_only) as (at_b, _):
        compare_bundles.main(str(d), at_a, at_b, "Shop")
    return [q for q in got if "own" not in q][1:]


@pytest.mark.parametrize("a, b, words", [
    (FILL + ["old"], FILL + ["new"], "Serve B."),
    (FILL + ["new"], FILL + ["old"], "Keep A."),
    (FILL + ["mid"], FILL + ["new"], "Serve B."),
    (FILL + ["new"], FILL + ["late"], "This file cannot tell the two apart. Keep A, the bundle you serve now."),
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
    assert f"| {-0.025 if first else 0.025:+.4f} (" in out and "This file cannot tell the two apart. Keep A" in out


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
