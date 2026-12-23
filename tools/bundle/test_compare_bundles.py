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


def shop(d):
    """40 customers: c0 to c29 ordered "old" twice before the test file, c30 to c39 are new. In the file each buys "new" at the
    time T + 5 and "old" and "late" at T + 9."""
    rows = {"train": [(f"c{n}", "old", T) for n in range(30)], "valid": [(f"c{n}", "old", T + 1) for n in range(30)],
            "test": [(f"c{n}", i, t) for n in range(40) for i, t in (("new", T + 5), ("old", T + 9), ("late", T + 9))]}
    for name, events in rows.items():
        with gzip.open(d / f"Shop.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},1,{t}\n" for u, i, t in events)


@contextlib.contextmanager
def gateway(answer, version="v"):
    """The address of a server that answers /v1/recommend with answer(customer), a list of items or what to change of an
    answer, and the requests it got."""
    got = []

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            got.append(q)
            a = answer(q["user_id"])
            a = {"items": a} if isinstance(a, list) else a
            items = [{"id": i, "score": 1} for i in a.pop("items", [])]
            body = json.dumps({"items": items, "degraded": [], "coverage": {"shards": 2, "answered": 2}, "model_version": version} | a).encode()
            self.send_response(a.pop("status", 200))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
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


def run(d, a, b):
    shop(d)
    with gateway(a, "one") as (at_a, got), gateway(b, "two") as (at_b, _):
        compare_bundles.main(str(d), at_a, at_b, "Shop")
    return got


@pytest.mark.parametrize("a, b, words", [
    (FILL + ["old"], FILL + ["new"], "Serve B."),
    (FILL + ["new"], FILL + ["old"], "Keep A."),
    (FILL + ["new"], FILL + ["late"], "This file cannot tell the two apart. Keep A, the bundle you serve now."),
])
def test_verdict(tmp_path, capsys, a, b, words):
    """Each customer is asked for once, at the time of their first order in the file. What a customer bought before is not right
    when they buy it again, so "old" counts for the ten new customers alone."""
    got = run(tmp_path, lambda _: a, lambda _: b)
    assert sorted((q["user_id"], q["ts"], q["k"]) for q in got) == sorted((f"c{n}", T + 5, 10) for n in range(40))
    out = capsys.readouterr().out
    assert words in out and "bundle one: 40 of 40 customers answered, 0 with fewer than 10 items\n" in out
    share = {"old": "0.2500", "new": "1.0000", "late": "1.0000"}
    assert f"| all | 40 | {share[a[-1]]} | {share[b[-1]]} |" in out
    assert f"| with orders at two times or more before | 30 | {float(a[-1] != 'old'):.4f} | {float(b[-1] != 'old'):.4f} |" in out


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


def test_no_verdict_without_a_gateway_or_its_histories(tmp_path, capsys):
    shop(tmp_path)
    with gateway(lambda _: FILL + ["new"]) as (at, _):
        with pytest.raises(SystemExit, match="no verdict: every customer"):
            compare_bundles.main(str(tmp_path), at, "127.0.0.1:1", "Shop")
    assert "0 of 40 customers answered, 0 with fewer than 10 items; 1 failed, ConnectionRefusedError" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="no verdict: B knows none of the customers"):
        run(tmp_path, lambda _: FILL + ["new"], lambda _: {"items": FILL + ["new"], "coverage": None})


def test_short_answers_are_counted(tmp_path, capsys):
    run(tmp_path, lambda u: ["new"] if u in ("c1", "c2") else FILL + ["new"], lambda _: FILL + ["new"])
    assert "40 of 40 customers answered, 2 with fewer than 10 items\n" in capsys.readouterr().out
