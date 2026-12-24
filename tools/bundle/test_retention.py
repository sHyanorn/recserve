"""retention.py on test_build.py's splits over days, with a window of 1 day and a retention of 3."""

import re

import build  # first: it limits BLAS to one thread before numpy loads
import logistic
import numpy as np
import retention
import test_build


def test_retention(tmp_path, capsys, monkeypatch):
    """The users held out are a seeded share of every user with train events and a valid item, drawn before
    either ranker is trained, and are scored in both settings: u95, whose valid item only the retention's
    candidates hold, scores 0 without it. Each ranker trains on its setting's other users."""
    test_build.write_splits(tmp_path, unit=60_000)
    fits = []
    fit = logistic.fit_ranker
    monkeypatch.setattr(logistic, "fit_ranker", lambda queries: fits.append(queries) or fit(queries))
    got = retention.main(str(tmp_path), "T", "onnx", 1, True, 3)
    out = capsys.readouterr().out.splitlines()

    train, valid = (build.read_split(str(tmp_path), split, "T") for split in ("train", "valid"))
    users = sorted({u for u, _, _ in valid} & {u for u, _, _ in train})
    held = sorted(np.random.default_rng(build.SEED).choice(users, size=int(len(users) * logistic.RANKER["held_out_share"]), replace=False).tolist())
    assert (got["users"], got["held"]) == (users, held)
    assert out[1].startswith(f"users with train events and a valid item: {len(users)}; {len(held)} held out of both rankers")
    q = {name: got[name]["queries"] for name in ("without", "with")}
    assert [u for u in held if (u in q["without"]) != (u in q["with"])] == ["u95"]
    k = held.index("u95")
    assert "u95" in q["with"]
    assert got["without"]["ranker"][k] == got["without"]["retrieval"][k] == 0
    for f, name in zip(fits, ("without", "with")):
        assert [id(r) for r in f] == [id(r) for u, r in q[name].items() if u not in held]

    for line, name in zip(out[2:4], ("without", "with")):
        g = got[name]
        assert line == (f"{name} the retention: {sum(u in q[name] for u in held)} held-out users with a valid item among the candidates; "
                        f"ranker recall@10 {g['ranker'].mean():.4f}, retrieval order recall@10 {g['retrieval'].mean():.4f}")
    mean, lo, hi = map(float, re.fullmatch(r"ranker recall@10 with the retention minus without, by user: mean (\S+), "
                                           r"95% interval (\S+) to (\S+) \(10000 resamples of the held-out users, seed 1\)", out[4]).groups())
    assert mean == round(float((got["with"]["ranker"] - got["without"]["ranker"]).mean()), 4)
    assert lo <= mean <= hi
