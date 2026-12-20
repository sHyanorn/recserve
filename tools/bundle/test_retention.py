"""retention.py on test_build.py's splits over days, with a window of 1 day and a retention of 3."""

import json

import build  # first: it limits BLAS to one thread before numpy loads
import retention
import test_build


def test_retention(tmp_path, capsys):
    """Every user with a request without the retention has one with it, so the users held out are those
    build.py holds out, and the ranker trained without the retention scores what its manifest records."""
    test_build.write_splits(tmp_path, unit=60_000)
    retention.main(str(tmp_path), "T", "onnx", 1, True, 3)
    out = capsys.readouterr().out.splitlines()
    assert out[1].startswith("users with a request: 113 without the retention, 119 with it, 113 both; 22 of those held out")
    assert out[3].startswith("with the retention: ranker recall@10 ")
    build.main(str(tmp_path), str(tmp_path / "s"), "onnx", True, "T", stream_days=1, recency=True)
    (d,) = (tmp_path / "s").iterdir()
    s = json.loads((d / "manifest.json").read_text())["build"]["ranker"]["held_out"]
    assert out[2] == (f"without the retention: ranker recall@10 {s['ranker']['recall_at_10']:.4f} AUC {s['ranker']['auc']:.4f}; "
                      f"retrieval order recall@10 {s['retrieval']['recall_at_10']:.4f} AUC {s['retrieval']['auc']:.4f}")
