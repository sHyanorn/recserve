"""The models and golden cases the Go tests read from internal/onnx/onnxtest/testdata are what testdata.py
writes."""

import pathlib

import testdata

COMMITTED = pathlib.Path(__file__).resolve().parents[2] / "internal" / "onnx" / "onnxtest" / "testdata"


def test_committed_files_are_testdata_py_s(tmp_path):
    testdata.main(str(tmp_path))
    written = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    committed = {p.name: p.read_bytes() for p in COMMITTED.iterdir()}
    assert sorted(committed) == sorted(written)
    for name, data in sorted(written.items()):
        if name.endswith(".jsonl"):
            assert committed[name].decode().splitlines() == data.decode().splitlines(), name
        else:
            assert committed[name] == data, name
