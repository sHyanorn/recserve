"""Tests of a0.py's parts that decide or guard the gate (D065)."""

import numpy as np
import pytest

import a0
import build


def test_reader_refuses_the_test_split(tmp_path):
    with pytest.raises(ValueError):
        a0.read(str(tmp_path), "Video_Games", "test")

    def every_split(data, category, split):  # broken variant: reads whatever split it is given
        return build.read_split(data, split, category)
    with pytest.raises(FileNotFoundError):  # it gets as far as opening the file
        every_split(str(tmp_path), "Video_Games", "test")


def naive_mmr(m, ids, scores, k, lam=a0.MMR_LAMBDA, redundancy=True):
    lo, hi = scores.min(), scores.max()
    rel = {i: 1.0 if hi == lo else (s - lo) / (hi - lo) for i, s in zip(ids.tolist(), scores)}
    picked = []
    while len(picked) < min(k, len(ids)):
        def value(i):
            red = 0.0
            for p in picked:
                a, b = m[i].astype(np.float64), m[p].astype(np.float64)
                na, nb = np.sqrt(a @ a), np.sqrt(b @ b)
                red = max(red, 0.0 if na == 0 or nb == 0 else (a @ b) / (na * nb))
            return lam * rel[i] - (1 - lam) * (red if redundancy else 0.0)
        rest = [i for i in ids.tolist() if i not in picked]
        picked.append(min(rest, key=lambda i: (-value(i), i)))
    return np.array(picked)


def test_mmr_ties_go_to_the_lower_id():
    m = np.zeros((10, 3), dtype=np.float32)
    ids = np.array([7, 2, 9, 4])
    assert a0.mmr(m, ids, np.ones(4), 4).tolist() == [2, 4, 7, 9]


def test_mmr_equals_its_definition():
    rng = np.random.default_rng(4)
    differs = False
    for _ in range(30):
        m = rng.normal(size=(60, 5)).astype(np.float32)
        m[rng.integers(1, 60, 5)] = 0
        ids = np.sort(rng.choice(np.arange(1, 60), 40, replace=False))
        scores = rng.permutation(40) / 40  # no two values close enough for float32 cosines to reorder them
        assert np.array_equal(a0.mmr(m, ids, scores, 20), naive_mmr(m, ids, scores, 20))
        differs |= not np.array_equal(a0.mmr(m, ids, scores, 20), naive_mmr(m, ids, scores, 20, redundancy=False))
    assert differs  # the broken variant, without redundancy, is caught


def d(mean, lo, hi):
    return {"mean": mean, "lo": lo, "hi": hi}


def result(layer, frozen, layer_frozen):
    return {"diffs": {"S3+L - S3": layer, "S3+F - S3": frozen, "S3+L - S3+F": layer_frozen}}


F = "stage 2 registers S3+F in the layer's place"  # D065 point 7's outcomes, as its table words them
LF = "stage 2 registers S3+L as its primary condition, S3+F as a secondary row"
L = "stage 2 registers S3+L as its primary condition"
B = "option A stops and the work moves to option B"


@pytest.mark.parametrize("vg,mi,want", [
    (result(d(.004, .001, .007), d(.001, -.002, .004), d(.003, 0, .006)),
     result(d(.001, -.002, .004), d(.0, -.003, .003), d(.001, -.002, .004)), L),  # Δ_L passes, Δ_F fails
    (result(d(.004, .001, .007), d(.006, .003, .009), d(-.002, -.004, -.0001)),
     result(d(.001, -.002, .004), d(.002, -.001, .005), d(-.001, -.004, .002)), F),  # Δ_L passes, frozen features win
    (result(d(-.001, -.004, .002), d(.004, .001, .007), d(-.005, -.008, -.002)),
     result(d(.001, -.002, .004), d(.001, -.002, .004), d(0, -.003, .003)), F),  # Δ_L fails, Δ_F passes
    (result(d(.004, .001, .007), d(.004, .001, .007), d(0, -.003, .003)),
     result(d(.001, -.002, .004), d(.001, -.002, .004), d(0, -.003, .003)), LF),  # both pass, no win
    (result(d(.004, .002, .006), d(-.001, -.004, .002), d(.005, .002, .008)),
     result(d(-.0001, -.003, .003), d(.001, -.002, .004), d(-.001, -.004, .002)), B),
    (result(d(.004, 0, .008), d(.004, 0, .008), d(0, -.003, .003)),
     result(d(.004, 0, .008), d(.004, 0, .008), d(0, -.003, .003)), B),  # a bound at 0 does not pass
])
def test_rule(vg, mi, want):
    assert a0.decide([vg, mi])["outcome"] == want


def test_e_is_read_once(tmp_path):
    log = str(tmp_path / "a0" / "e-reads.log")
    a0.open_read(log, "Video_Games", "c1", "h")
    with pytest.raises(SystemExit):  # the other category from another commit
        a0.open_read(log, "Musical_Instruments", "c2", "h")
    a0.open_read(log, "Musical_Instruments", "c1", "h")
    with pytest.raises(SystemExit):
        a0.open_read(log, "Video_Games", "c1", "h")
    note = tmp_path / "note.md"
    note.write_text("a note that quotes no line")
    with pytest.raises(SystemExit):
        a0.open_read(log, "Video_Games", "c1", "h", str(note))
    with open(log) as f:
        first = f.readline().rstrip("\n")
    note.write_text(f"The read logged as\n\n    {first}\n\nstopped before any figure.\n")
    a0.open_read(log, "Video_Games", "c1", "h", str(note))  # a run that stopped before any figure, once
    with pytest.raises(SystemExit):
        a0.open_read(log, "Video_Games", "c1", "h", str(note))
    with open(log) as f:
        lines = [ln.split() for ln in f]
    assert [ln[2] for ln in lines] == ["Video_Games", "Musical_Instruments", "Video_Games"]
    assert lines[2][4] == "rerun"
