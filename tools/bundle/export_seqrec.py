"""Export the run of seqrec-lab's published study on Video_Games as a bundle (docs/SPEC.md §8, D056, D064).

A model that seqrec-lab trained on a shop's own orders does not come this
way: seqrec export-model writes it and build.py --vectors-from takes it (D120).

usage: export_seqrec.py RUN_DIR ZERO_CORE OUT [--random-weights]

Runs in seqrec-lab's environment at the run's commit, with onnx and
onnxruntime at tools/bundle's versions added (make seqrec-bundle). RUN_DIR
holds the run's best.pt, config.json, manifest.json and summary.json;
ZERO_CORE is the 0-core Video_Games.csv.gz seqrec-lab's registry pins. The
split is rebuilt with seqrec-lab's code and must give the run's training
fingerprint; the weights must have the run's checkpoint hash and reproduce
its validation NDCG@10 on CPU within VALIDATION_TOL. The user encoder is the
network's output at the last position, exported with torch.onnx, and must
match the network within PARITY on every validation input and golden case.
items.npy is the output table, items.ids seqrec-lab's vocabulary in its
internal ID order, and the golden cases come from training sequences.
Events after the split's end T enter only the split's construction, as
seqrec-lab builds it, and no figure of them is printed. Writes OUT/<version>/ and prints the version on
stdout, its checks' figures on stderr. --random-weights
exports the initial weights of the run's configuration instead, without
the run's checks: a dry run of the export path.
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from unittest import mock

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # before onnxruntime loads (D096)

import numpy as np
import onnx
import onnxruntime as ort
import torch

import seqrec.models  # noqa: F401  registers the arms
from seqrec.models import sasrec
from seqrec.data.preprocess import build_log
from seqrec.data.readers import READERS
from seqrec.data.registry import DATASETS
from seqrec.data.store import build_splits
from seqrec.eval.ranking import DeviceSplit, evaluate, model_inputs
from seqrec.runner.config import RunConfig
from seqrec.runner.run import ARMS, max_len_of, seed_everything

ARMS_DOT = ("sasrec-bce", "sasrec-ce", "sasrec-ss", "gsasrec")  # score = encoder output · item vector (D056 point 2)
CUTOFF = 1649219168790  # T of Video_Games' global temporal split (D056 point 1)
OPSET = 17
PARITY = 1e-4  # the service's tolerance on a golden user vector (docs/SPEC.md §8)
VALIDATION_TOL = 1e-4  # GPU and CPU scores differ in low bits; one rank across 10 moves NDCG@10 by ~0.29 / users
GOLDEN_CASES = 20
SEED = 1


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def version_of(sums):
    """As tools/bundle/build.py: the first 12 hex digits of the SHA-256 of every file name and checksum."""
    return hashlib.sha256("".join(f"{name}{sums[name]}" for name in sorted(sums)).encode()).hexdigest()[:12]


def top_k(vecs, user_vec, exclude, k):
    """As tools/bundle/build.py: exact dot-product top-k over IDs >= 1, excluding `exclude`; ties by ID."""
    scores = vecs.astype(np.float64) @ user_vec.astype(np.float64)
    scores[0] = -np.inf
    scores[list(exclude)] = -np.inf
    return [int(i) for i in np.lexsort((np.arange(len(scores)), -scores))[:k]]


class Encoder(torch.nn.Module):
    """The network's output at the last position of a left-padded sequence: the user vector its scores use."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, item_seq):
        return self.net(item_seq)[:, -1]


def onnx_attention_mask(real):
    """sasrec.attention_mask with its triangle and diagonal built in float: ONNX Runtime has no boolean EyeLike."""
    length = real.shape[1]
    causal = torch.ones(length, length).tril() > 0
    eye = torch.eye(length) > 0
    return ((causal & real[:, None, :]) | eye)[:, None]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(run_dir, zero_core, out, random_weights):
    cfg = RunConfig(**load_json(f"{run_dir}/config.json"))
    if (cfg.dataset, cfg.split, cfg.shuffle, cfg.phase) != ("video-games", "gts", "none", "final") or cfg.arm not in ARMS_DOT:
        sys.exit(f"{cfg.run_id}: not a final unshuffled Video_Games run on the global temporal split of {ARMS_DOT}")
    if sha256(zero_core) != DATASETS[cfg.dataset].sha256:
        sys.exit(f"{zero_core}: SHA-256 differs from seqrec-lab's registry")
    df, _ = READERS[cfg.dataset](zero_core)
    log = build_log(df)
    del df
    splits, _ = build_splits(log, cfg.split)
    cutoff, n = splits.meta["cutoff"], splits.train.n_items
    print(f"T {cutoff}, vocabulary {n}, training sequences {len(splits.train.seqs.indptr) - 1}, "
          f"validation users {len(splits.validation)}, training fingerprint {splits.train.fingerprint}", file=sys.stderr)
    if cutoff != CUTOFF:
        sys.exit(f"T is {cutoff}, D056 names {CUTOFF}")

    seed_everything(cfg.seed)
    model = ARMS[cfg.arm](cfg, splits.train, torch.device("cpu"))
    run = {"run_id": cfg.run_id, "random_weights": random_weights}
    if not random_weights:
        summary, manifest = load_json(f"{run_dir}/summary.json"), load_json(f"{run_dir}/manifest.json")
        checkpoint = sha256(f"{run_dir}/best.pt")[:16]
        if summary["status"] != "trained" or checkpoint != summary["checkpoint_hash"]:
            sys.exit(f"best.pt hash {checkpoint}, summary.json {summary['checkpoint_hash']}, status {summary['status']}")
        if manifest["train_fingerprint"] != splits.train.fingerprint or manifest["hparams"] != model.hparams:
            sys.exit(f"manifest.json: fingerprint {manifest['train_fingerprint']}, hparams {manifest['hparams']}; "
                     f"rebuilt {splits.train.fingerprint}, {model.hparams}")
        model.load_state_dict(torch.load(f"{run_dir}/best.pt", weights_only=True, map_location="cpu"))  # saved on CUDA
        run |= {"git_commit": manifest["git_commit"], "checkpoint_hash": checkpoint,
                "train_fingerprint": manifest["train_fingerprint"], "validation_ndcg@10": summary["validation"]["ndcg@10"]}
    max_len = max_len_of(cfg)
    ndcg = evaluate(model.score, splits.validation, max_len).metrics["ndcg@10"]  # sets eval mode
    print(f"validation NDCG@10 on CPU {ndcg!r}, recorded {run.get('validation_ndcg@10')!r}", file=sys.stderr)
    run["validation_ndcg@10_cpu"] = ndcg
    if not random_weights and not abs(ndcg - run["validation_ndcg@10"]) <= VALIDATION_TOL:
        sys.exit(f"validation NDCG@10 differs from the run's by more than {VALIDATION_TOL}")

    net = model.net.eval()
    vecs = net.output_table().detach().numpy().astype(np.float32, copy=True)
    vecs[0] = 0
    if vecs.shape[0] != n + 1 or not np.isfinite(vecs).all() or not np.abs(vecs[1:]).max(axis=1).all():
        sys.exit("items.npy must hold a finite, non-zero vector for every item past the padding row (D056 point 4)")
    full = splits.full
    known = (full.items > 0) & (full.ts <= cutoff)  # every vocabulary item has events by T
    ids = np.full(n + 1, "", dtype=object)
    ids[full.items[known]] = log.item_keys[log.item[known]]
    if not (ids[1:] != "").all() or not all(a < b for a, b in zip(ids[1:-1], ids[2:])):
        sys.exit("the vocabulary's raw IDs are not in internal ID order, sorted")

    d = tempfile.mkdtemp(dir=out)
    seq = torch.zeros((1, max_len), dtype=torch.int64)
    # In eval mode before the export: torch.onnx.export leaves every module in the wrapper's mode.
    enc = Encoder(net).eval()
    with mock.patch.object(sasrec, "attention_mask", onnx_attention_mask):  # the parity check below runs the original
        torch.onnx.export(enc, (seq,), f"{d}/user_encoder.onnx", input_names=["item_seq"],
                          output_names=["user_emb"], opset_version=OPSET, dynamo=False)
    onnx.checker.check_model(f"{d}/user_encoder.onnx")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1  # as the service runs it (D015)
    sess = ort.InferenceSession(f"{d}/user_encoder.onnx", opts, providers=["CPUExecutionProvider"])

    def encode(inputs):
        """ONNX Runtime's and the network's user vectors for left-padded rows of max_len items."""
        with torch.no_grad():
            want = enc(inputs).numpy()
        got = np.stack([sess.run(["user_emb"], {"item_seq": row[None]})[0][0] for row in inputs.numpy()])
        return got, float(np.abs(got - want).max())

    ds = DeviceSplit.of(splits.validation, torch.device("cpu"))
    parity = max(encode(model_inputs(ds, a, min(a + 1024, len(splits.validation)), max_len))[1]
                 for a in range(0, len(splits.validation), 1024))

    train = splits.train.seqs
    users = np.arange(len(train.indptr) - 1)
    lengths = np.diff(train.indptr)
    longest = sorted(users, key=lambda u: (-lengths[u], u))[: GOLDEN_CASES // 2]
    rest = np.setdiff1d(users, longest)
    golden = []
    for u in longest + list(np.random.default_rng(SEED).choice(rest, GOLDEN_CASES - len(longest), replace=False)):
        hist = [int(i) for i in train.items[train.indptr[u] : train.indptr[u + 1]]]
        seq = torch.zeros((1, max_len), dtype=torch.int64)
        window = hist[-max_len:]
        seq[0, max_len - len(window) :] = torch.tensor(window)
        got, diff = encode(seq)
        parity = max(parity, diff)
        golden.append({"history": hist, "history_raw": [ids[i] for i in hist], "user_emb": got[0].tolist(),
                       "top10": top_k(vecs, got[0], set(hist), 10)})
    print(f"largest difference between ONNX Runtime and the network: {parity:.3g}", file=sys.stderr)
    if not parity <= PARITY:
        sys.exit(f"user encoder differs from the network by more than {PARITY}")

    with open(f"{d}/items.ids", "w") as f:
        f.writelines(i + "\n" for i in ids[1:])
    np.save(f"{d}/items.npy", vecs)
    with open(f"{d}/golden.jsonl", "w") as f:
        f.writelines(json.dumps(g, allow_nan=False) + "\n" for g in golden)
    sums = {name: sha256(f"{d}/{name}") for name in sorted(os.listdir(d))}
    version = version_of(sums)
    manifest = {
        "format_version": 1,
        "model_version": version,
        "dataset": f"seqrec-lab-{cfg.dataset}-{cfg.split}",
        "train_cutoff_ts": cutoff,  # validation targets, which stopped training, run to T (docs/SPEC.md §8)
        "item_count": n,
        "dim": vecs.shape[1],
        "metric": "dot",
        "normalized": False,
        "max_seq_len": max_len,
        "pad_id": 0,
        "user_encoder": "onnx",
        "build": {"seqrec_lab": run, "torch": torch.__version__, "golden_seed": SEED,
                  "user_encoder": {"graph": "network output at the last position", "opset": OPSET,
                                   "onnx": onnx.__version__, "onnxruntime": ort.__version__, "parity": parity}},
        "sha256": sums,
    }
    with open(f"{d}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    final = os.path.join(out, version)
    if os.path.exists(final):
        sys.exit(f"{final} exists")
    os.chmod(d, 0o755)  # mkdtemp makes it 0700; services read bundles as another user
    os.rename(d, final)
    print(version)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Export a seqrec-lab run as a bundle.")
    p.add_argument("run_dir")
    p.add_argument("zero_core")
    p.add_argument("out")
    p.add_argument("--random-weights", action="store_true", help="the configuration's initial weights, without the run's checks")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    main(a.run_dir, a.zero_core, a.out, a.random_weights)
