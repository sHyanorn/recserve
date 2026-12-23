"""Item text codes for the new-item layer (D066, D067): each catalog item's
metadata text encoded by all-MiniLM-L6-v2 through ONNX Runtime, a row per
internal ID of a bundle's items.ids, row 0 and items without metadata zero.

usage: python content.py META_JSONL_GZ ITEMS_IDS MODEL_DIR OUT_NPY

META_JSONL_GZ is a category's metadata, which `make data META=1` downloads.
"""

import argparse
import gzip
import hashlib
import json
import os
import sys

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # before onnxruntime loads (D096)

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL_SHA256 = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"  # onnx/model.onnx at 1110a243 (D067)
MAX_TOKENS = 256  # the model's sentence_bert_config.json max_seq_length
DIM = 384
BATCH = 32
# Fields read, in order; average_rating, rating_number, bought_together and
# details can carry information from after the test period, and price,
# images and videos are not text (D067).
FIELDS = ("title", "store", "categories", "features", "description")


def item_text(meta):
    """The text of one metadata record: the fields of FIELDS, lists joined by
    spaces (categories by " > "), parts joined by newlines, empty ones left out."""
    parts = []
    for f in FIELDS:
        v = meta.get(f)
        if isinstance(v, list):
            v = (" > " if f == "categories" else " ").join(str(x).strip() for x in v if str(x).strip())
        v = (v or "").strip() if isinstance(v, str) else ""
        if v:
            parts.append(v)
    return "\n".join(parts)


def read_texts(path, wanted):
    """parent_asin -> text for the records of the gzipped JSON lines at path
    whose parent_asin is in wanted; a repeated parent_asin is an error."""
    out = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            a = r["parent_asin"]
            if a not in wanted:
                continue
            if a in out:
                raise ValueError(f"{path}: parent_asin {a} appears twice")
            out[a] = item_text(r)
    return out


class Encoder:
    """all-MiniLM-L6-v2: word pieces truncated to MAX_TOKENS, the model's
    token embeddings mean-pooled over the attention mask, L2-normalized, as
    its 1_Pooling config and modules.json give."""

    def __init__(self, model_dir, threads=2):
        path = f"{model_dir}/onnx/model.onnx"
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        if digest != MODEL_SHA256:
            raise ValueError(f"{path}: SHA-256 {digest}, want {MODEL_SHA256}")
        self.tok = Tokenizer.from_file(f"{model_dir}/tokenizer.json")
        self.tok.enable_truncation(max_length=MAX_TOKENS)
        self.tok.enable_padding()
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(path, opt, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}

    def __call__(self, texts):
        enc = self.tok.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        tokens = self.sess.run(None, feed)[0].astype(np.float64)  # [B, L, DIM], last_hidden_state
        m = mask[:, :, None].astype(np.float64)
        pooled = (tokens * m).sum(axis=1) / np.maximum(m.sum(axis=1), 1e-9)
        return (pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)).astype(np.float32)


def codes(texts_by_row, n, encode):
    """An (n, DIM) float32 array: row r the code of texts_by_row[r], zero for
    rows without one. Texts are encoded in batches of similar length, in a
    fixed order, so a rerun gives the same bytes."""
    out = np.zeros((n, DIM), dtype=np.float32)
    rows = sorted(texts_by_row, key=lambda r: (len(texts_by_row[r]), r))
    for lo in range(0, len(rows), BATCH):
        batch = rows[lo : lo + BATCH]
        out[batch] = encode([texts_by_row[r] for r in batch])
    return out


def main(meta, ids_path, model_dir, out, threads):
    with open(ids_path, encoding="utf-8") as f:
        ids = f.read().split("\n")
    if ids and ids[-1] == "":
        ids.pop()
    texts = read_texts(meta, set(ids))
    by_row = {r: texts[a] for r, a in enumerate(ids, start=1) if texts.get(a)}
    c = codes(by_row, len(ids) + 1, Encoder(model_dir, threads))
    np.save(out, c)
    print(json.dumps({"items": len(ids), "with_text": len(by_row), "without_metadata": len(ids) - len(texts),
                      "empty_text": len(texts) - len(by_row), "out": out}), file=sys.stderr)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("meta")
    p.add_argument("items_ids")
    p.add_argument("model_dir")
    p.add_argument("out")
    p.add_argument("--threads", type=int, default=2, help="ONNX Runtime's intra-op threads")
    a = p.parse_args()
    main(a.meta, a.items_ids, a.model_dir, a.out, a.threads)
