"""run.py LABEL IMAGE_KIND [--mem 14g] -- docker-args... -- cmd...   runs one container as documented, samples VmHWM/VmRSS of its processes, stamps its output lines."""
import subprocess, sys, time, threading, json, os
S = os.environ["S"]; label, kind = sys.argv[1:3]; rest = sys.argv[3:]
i = rest.index("--"); j = rest.index("--", i + 1); dargs, cmd = rest[i+1:j], rest[j+1:]
name = "m-" + label
log = open(f"{S}/logs/{label}.log", "w"); t0 = time.time()
def out(s): print(f"{time.time()-t0:8.1f} {s}", file=log, flush=True)
p = subprocess.Popen(["docker", "run", "--rm", "--name", name, "--memory", os.environ.get("MEM", "15g"), "-v", f"{os.getcwd()}:/data", *dargs, f"ghcr.io/shyanorn/recserve-{kind}:0.4.0", *cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
done = threading.Event(); peak = [0]
def sample():
    pid = None; f = open(f"{S}/logs/{label}.mem", "w")
    while not done.is_set():
        try:
            if not pid:
                pid = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", name], capture_output=True, text=True).stdout.strip()
                pid = pid if pid not in ("", "0") else None
            st = open(f"/proc/{pid}/status").read()
            g = lambda k: int(st.split(k + ":")[1].split()[0]) // 1024
            peak[0] = max(peak[0], g("VmHWM")); cpu = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
            print(f"{time.time()-t0:.1f} {g('VmRSS')} {peak[0]} {(int(cpu[11])+int(cpu[12]))/100:.1f}", file=f, flush=True)
        except Exception: pass
        done.wait(0.5)
threading.Thread(target=sample, daemon=True).start()
for l in p.stdout: out(l.rstrip())
rc = p.wait(); done.set()
out(f"END exit {rc} wall {time.time()-t0:.1f} s peak {peak[0]} MiB")
