"""How long a big shop's split, build and comparison take and how much memory, one after the other and alone on the machine
(docs/DECISIONS.md D195).

usage: run.py TREE SHOP OUT NAME [STEP...]     with the Python of tools/bundle/.venv, and bin/gateway in this tree

TREE holds the tools to measure and SHOP the orders.csv and for-sale.csv of experiments/big-swap/gen.py. Each STEP (split, build,
bundles, compare; without one all four) is run in SHOP/NAME, and written to OUT/NAME.json when it has ended: a step that is there is
not run again. split and build are those of README.md's Your own data. bundles, not measured, builds the two that compare-bundles
asks, with --cutoff, the second without --recency, unless SHOP/a and SHOP/b name them. compare starts a gateway on each. So does
draws, which runs draws.py in place of compare-bundles.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import time
import urllib.request

tree, shop, out = (pathlib.Path(p).resolve() for p in sys.argv[1:4])
name, steps = sys.argv[4], sys.argv[5:] or ["split", "build", "bundles", "compare"]
here = pathlib.Path(__file__).resolve().parents[2]
work, record = shop / name, out / f"{name}.json"
done = json.loads(record.read_text()) if record.exists() else {}
OPTIONS = ["--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", "14", "--retention", "365"]


def status(pid, key):
    try:
        return int(re.search(rf"{key}:\s+(\d+)", pathlib.Path(f"/proc/{pid}/status").read_text())[1]) / 2**20
    except (OSError, TypeError):  # it has ended
        return 0


def tool(what, *args):
    """Runs a tool of TREE: what it printed, and its seconds and most GiB, for the whole and from each line of stderr to the next."""
    with open(work / f"{what}.out", "w") as f:
        start = time.time()
        p = subprocess.Popen([sys.executable, here / "experiments/big-build/draws.py" if what == "draws" else tree / f"tools/bundle/{what}.py", *map(str, args)], cwd=shop,
                             env=os.environ | {"PYTHONPATH": str(tree / "tools/bundle")}, stdout=f, stderr=subprocess.PIPE, text=True,
                             preexec_fn=lambda: pathlib.Path("/proc/self/oom_score_adj").write_text("1000"))  # it goes first if memory runs out
        parts = [["start", start, 0]]

        def watch():
            while p.returncode is None:
                parts[-1][2] = max(parts[-1][2], status(p.pid, "VmRSS"))
                time.sleep(0.1)
        threading.Thread(target=watch, daemon=True).start()
        for line in p.stderr:
            print(line, end="", flush=True)
            parts.append([line.strip(), time.time(), 0])
        _, code, used = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(code)
        end = time.time()
    ends = [t for _, t, _ in parts[1:]] + [end]
    figures = {
        "seconds": round(end - start, 1), "gib": round(used.ru_maxrss / 2**20, 2), "cpu_seconds": round(used.ru_utime + used.ru_stime, 1),
        "parts": [[line, round(e - t, 1), round(gib, 2)] for (line, t, gib), e in zip(parts, ends)]}
    if p.returncode:  # -9 if memory ran out
        keep(what, figures | {"ended_with": p.returncode})
        sys.exit(f"{what} ended with {p.returncode}")
    return (work / f"{what}.out").read_text(), figures


def keep(step, figures):
    done[step] = figures
    record.write_text(json.dumps(done, indent=1) + "\n")


work.mkdir(exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
for step in [s for s in steps if s not in done]:
    if step == "split":
        said, figures = tool("split", "orders.csv", f"{name}/day1", "--for-sale", "for-sale.csv")
        (work / "cutoff").write_text(re.search(r"--cutoff (\d+)", said)[1])
        keep(step, figures)
    elif step == "build":
        said, figures = tool("build", f"{name}/day1", f"{name}/day1/bundle", *OPTIONS, "--recency")
        keep(step, figures | {"bundle": said.split()[-1]})
    elif step == "bundles":
        cutoff = ["--cutoff", (work / "cutoff").read_text()]
        for side, more in (("a", ["--recency"]), ("b", [])):
            if not (shop / side).exists():
                (shop / side).write_text(tool("build", f"{name}/day1", "bundles", *OPTIONS, *cutoff, *more)[0].split()[-1])
        (work / "day1/bundle").mkdir(exist_ok=True)
        for side in "ab":
            link = work / "day1/bundle" / (shop / side).read_text()
            link.is_symlink() or link.symlink_to(shop / "bundles" / link.name)
    elif step in ("compare", "draws"):
        files = [f"{name}/day1/Shop.{split}.csv.gz" for split in ("train", "valid", "test")]
        lib, = (here / "tools/bundle/.venv").glob("lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.*")
        gateways = []
        try:
            for side, port in (("a", 8090), ("b", 8091)):
                with open(work / f"gateway-{side}.log", "w") as log:
                    gateways.append(subprocess.Popen(
                        [here / "bin/gateway", "-ort-lib", lib, "-addr", f"127.0.0.1:{port}", "-admin-addr", f"127.0.0.1:{port + 100}", "-bundle", f"bundles/{(shop / side).read_text()}",
                         "-history-retention", "8760h", "-test-split", files[2], "-preload", ",".join(files),
                         *(f"-budget-{b}=0" for b in ("history", "encoder", "retrieval", "shard", "ranker"))], cwd=shop, stderr=log, stdout=log))
            for port, g in zip((8090, 8091), gateways):  # the tool is measured from when they are ready
                while True:
                    try:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}/readyz")
                        break
                    except OSError:
                        if g.poll() is not None:
                            sys.exit(f"the gateway at {port} ended: see {work}")
                        time.sleep(0.5)
            asked = f"{name}/day1", "localhost:8090", "localhost:8091"
            said, figures = tool("draws", *asked) if step == "draws" else tool("compare_bundles", *asked, "--category", "Shop")
            keep(step, figures | {"gateways_gib": [round(status(g.pid, "VmHWM"), 2) for g in gateways], "said": said.splitlines()})
        finally:
            for g in gateways:
                g.terminate()
                g.wait()
print(json.dumps({k: {x: v[x] for x in ("seconds", "gib")} for k, v in done.items()}))
