"""synth.py on small catalogues (D072): the same seed gives the same bytes; the events follow the
settings; the numpy co-occurrence table equals build.py's loop; the bundles pass verify.py and the splits
are in time order. Each check also runs against a deliberately broken variant, which it must catch."""

import gzip
import json
from collections import Counter, defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
import synth
import verify

import numpy as np
import pytest

ITEMS, USERS = 5_000, 20_000


def make(out, **kw):
    v = synth.main(str(out), ITEMS, n_users=USERS, **kw)
    return out / "bundle" / v


def digest(out, bundle):
    return [build.sha256(out / f"Synth.{s}.csv.gz") for s in ("train", "valid", "test")], bundle.name


def test_same_seed_same_bytes(tmp_path):
    a, b = make(tmp_path / "a"), make(tmp_path / "b")
    assert digest(tmp_path / "a", a) == digest(tmp_path / "b", b)
    c = make(tmp_path / "c", seed=2)
    assert digest(tmp_path / "c", c)[0] != digest(tmp_path / "a", a)[0]


def test_one_unseeded_draw_changes_the_bytes(tmp_path, monkeypatch):
    rvs = synth.stats.powerlaw.rvs
    monkeypatch.setattr(synth.stats.powerlaw, "rvs", lambda *a, random_state=None, **kw: rvs(*a, **kw))
    a, b = make(tmp_path / "a"), make(tmp_path / "b")
    assert digest(tmp_path / "a", a) != digest(tmp_path / "b", b)


def test_distribution():
    d = synth.distribution(synth.Catalogue(ITEMS, 1, 1, USERS))
    synth.check_distribution(d)
    assert d["min_events"] >= synth.MIN_EVENTS and abs(d["home_share_expected"] - synth.HOME) < 0.01


def test_distribution_without_home_clusters_fails(monkeypatch):
    draw = synth.draw_items
    monkeypatch.setattr(synth, "draw_items", lambda cluster, weight, home, at_home, u: draw(cluster, weight, home, at_home & False, u))
    with pytest.raises(SystemExit, match="home share"):
        synth.check_distribution(synth.distribution(synth.Catalogue(ITEMS, 1, 1, USERS)))


def event_sets():
    """20 sets of events over few items and times, so counts tie often."""
    rng = np.random.default_rng(5)
    for _ in range(20):
        n = int(rng.integers(50, 400))
        user = rng.integers(0, int(rng.integers(3, 30)), size=n)
        item = rng.integers(1, int(rng.integers(3, 25)), size=n)
        ts = rng.integers(0, int(rng.integers(5, 50)), size=n)
        yield user, item, ts


def loop_table(user, item, ts, n):
    rows = [(f"u{u}", f"i{i:03d}", int(t)) for u, i, t in zip(user, item, ts)]
    item_ix = {f"i{i:03d}": i for i in range(1, n)}
    return build.cooc_table(build.sequences(rows, item_ix), n)


def test_cooc_equals_build_loop():
    for user, item, ts in event_sets():
        n = 26
        want = loop_table(user, item, ts, n)
        got = synth.cooc_table((user, item, ts), n)
        assert np.array_equal(got[0], want[0]) and np.array_equal(got[1], want[1])


def arrival_ties(train, n):
    """A broken table: partners of equal count in the order their first pair arrived."""
    user, item, ts = train
    seqs = defaultdict(list)
    for k in np.lexsort((item, ts, user)):
        seqs[user[k]].append(int(item[k]))
    pair = defaultdict(Counter)
    for seq in seqs.values():
        for a in range(len(seq)):
            for b in range(a + 1, min(a + 1 + build.COOC_WINDOW, len(seq))):
                if seq[a] != seq[b]:
                    pair[seq[a]][seq[b]] += 1
                    pair[seq[b]][seq[a]] += 1
    ids = np.zeros((n, build.COOC_TOP), dtype=np.int64)
    for i, c in pair.items():
        top = sorted(c.items(), key=lambda kv: -kv[1])[: build.COOC_TOP]
        ids[i, : len(top)] = [j for j, _ in top]
    return ids


def test_cooc_check_catches_ties_by_arrival():
    assert any(not np.array_equal(arrival_ties((u, i, t), 26), loop_table(u, i, t, 26)[0]) for u, i, t in event_sets())


def test_bundles_verify(tmp_path, capsys):
    s = make(tmp_path, ranker=True)
    verify.main(str(s))
    v2 = make(tmp_path, vector_seed=2, ranker_from=str(s))
    verify.main(str(v2))
    m1, m2 = (json.loads((d / "manifest.json").read_text()) for d in (s, v2))
    assert m1["sha256"]["items.ids"] == m2["sha256"]["items.ids"] and m1["sha256"]["items.npy"] != m2["sha256"]["items.npy"]
    assert m1["sha256"]["ranker.onnx"] == m2["sha256"]["ranker.onnx"] and m2["build"]["ranker"]["from"] == m1["model_version"]
    assert m1["sha256"]["cooc_ids.npy"] == m2["sha256"]["cooc_ids.npy"] and m1["train_cutoff_ts"] == m2["train_cutoff_ts"]
    assert m1["item_count"] == ITEMS and capsys.readouterr().out.count("ok:") == 2


def test_verify_catches_a_golden_history_reordered(tmp_path):
    s = make(tmp_path, ranker=True)
    cases = [json.loads(line) for line in (s / "golden.jsonl").read_text().splitlines()]
    h = cases[0]["history"]
    k = next(k for k in range(len(h) - 1, 0, -1) if h[k] != h[k - 1])
    h[k], h[k - 1] = h[k - 1], h[k]
    (s / "golden.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases))
    m = json.loads((s / "manifest.json").read_text())
    m["sha256"]["golden.jsonl"] = build.sha256(s / "golden.jsonl")
    m["model_version"] = build.version_of(m["sha256"])
    moved = s.parent / m["model_version"]
    s.rename(moved)
    (moved / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(SystemExit, match="features differ"):
        verify.main(str(moved))


def read_split(path):
    with gzip.open(path, "rt") as f:
        head = f.readline()
        return head, [line.rstrip("\n").split(",") for line in f]


def test_splits_in_time_order(tmp_path):
    make(tmp_path)
    parts = {}
    for s in ("train", "valid", "test"):
        head, rows = read_split(tmp_path / f"Synth.{s}.csv.gz")
        assert head == "user_id,parent_asin,rating,timestamp\n"
        parts[s] = [int(r[3]) for r in rows]
    assert max(parts["train"]) < min(parts["valid"]) and max(parts["valid"]) < min(parts["test"])
    n = sum(len(p) for p in parts.values())
    assert abs(len(parts["test"]) / n - synth.SPLIT_EVENTS[2] / synth.EVENTS) < 1e-4


def test_split_check_catches_valid_after_test():
    c = synth.Catalogue(ITEMS, 1, 1, USERS)
    train, valid, test = synth.splits(c)
    synth.check_splits(train, valid, test)
    late = (valid[0], valid[1], valid[2] + (test[2].max() - valid[2].min()))
    with pytest.raises(SystemExit, match="train < valid < test"):
        synth.check_splits(train, late, test)
