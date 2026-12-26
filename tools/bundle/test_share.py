"""share.py: the replay that the gateway's lists are held against gives the builder's weights and shares, and its lists are a plain sort."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import own_auto as o
import share
import short_histories as sh
from test_own_auto import T, orders, the_builder_s_seed, world  # noqa: F401

import numpy as np


def test_the_replay_s_row_and_shares_are_the_builder_s(tmp_path, monkeypatch, capsys):
    start = T + 10_000 * fresh.DAY  # split.py takes no times of 1971
    rows, als = [(u, i, t + start - T) for u, i, t in orders()], build.BASELINE_ALS | {"factors": 8}
    monkeypatch.setattr(o, "case", lambda *_: ba.Case(rows, [start], True, als))
    o.read(("uci", 0, 1, tmp_path))
    path = tmp_path / "read/uci/1-0.npz"
    monkeypatch.setattr(build, "BASELINE_ALS", als)
    monkeypatch.setattr(build, "PARTNERS", 0)  # the replay is of before the table (D283)
    monkeypatch.setattr(build, "ENOUGH", 0)  # the replay's row is that of a shop which teaches its own (D259)
    ba.split_of(tmp_path, rows, start)
    build.main(str(tmp_path / "split"), str(tmp_path / "b"), "onnx", True, "Shop", **sh.SHOP)
    b = tmp_path / "b" / capsys.readouterr().out.split()[-1]
    r, (numbers, y, slope, bias) = o.Requests(path), o.newest_lessons(path)
    way = o.WAYS[share.SHARE]
    _, w, b0 = o.fitted(way, numbers, y)
    assert y.any() and np.allclose(np.load(b / "own.npy"), np.append(w, b0 - bias) / slope, rtol=1e-4, atol=1e-5)
    asked, again = o.Numbers(r, r.file["items"]), np.load(b / "again.npy")
    assert np.allclose(again[r.d["own"]], asked.share, atol=1e-6)
    late = o.Numbers(r, r.file["items"][::-1])  # the shares of other items
    assert not np.allclose(again[r.d["own"]], late.share, atol=1e-3)


def test_the_replay_s_lists_are_a_plain_sort(world, monkeypatch):  # noqa: F811
    rows, path, _ = world
    work = path.parents[2]
    monkeypatch.setattr(o, "case", lambda _, work: ba.Case(rows, [T], True, build.BASELINE_ALS))
    lists, r = share.replayed("uci", 0, 1, work), o.Requests(path)
    score, _ = o.scores_of(o.WAYS[share.SHARE], o.Numbers(r, r.file["items"]), *o.newest_lessons(path))
    names = [None, *sorted({i for _, i, t in rows if t < T})]
    assert len(lists) == r.size > 80
    for k, u in enumerate(r.d["user"].tolist()):
        own = [(-s, i, True) for s, i, of in zip(score, r.d["own"], r.of) if of == k]
        new = [(-float(s), i, False) for s, i, of in zip(r.d["new_score"], r.d["new"], r.new_of) if of == k]
        best = sorted(sorted(own + new)[: sh.K], key=lambda x: not x[2])
        assert [(names[i], mine) for _, i, mine in best] == [(i, mine) for i, _, mine in lists[u]]
