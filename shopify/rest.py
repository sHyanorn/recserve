import hashlib, hmac, json, socket, ssl, subprocess, time, urllib.request, urllib.error, threading
C = ssl._create_unverified_context()
def post(body, path="/v1/shelf"):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://localhost" + path, body), context=C, timeout=10) as r: return r.status, r.read()[:90], r.headers.get("Access-Control-Allow-Origin")
    except urllib.error.HTTPError as e: return e.code, e.read()[:140], e.headers.get("Access-Control-Allow-Origin")
KEY = open("shelf.key").read().strip().encode()
def signed(text, key=KEY): return json.dumps({"bought": text, "signature": hmac.new(key, text.encode(), hashlib.sha256).hexdigest()}).encode()
now = int(time.time()); nobodys = post(b"{}")[1]
print("signed by the shop, another answer than nobody's:", post(signed(f"thing-07:{now}"))[1] != nobodys)
print("another key, nobody's answer:", post(signed(f"thing-07:{now}", b"no"))[1] == nobodys, " no signature:", post(b'{"bought":"thing-07:%d"}' % now)[1] == nobodys)
print("over 128 KiB", post(b'{"bought":"' + b" " * (128 << 10) + b'"}'))
print("2,500 signed lines", post(signed(f"thing-07:{now} " * 2500))[0], " 2,501", post(signed(f"thing-07:{now} " * 2501)))
print("nested", post(b'{"bought":' + b"[" * 100000))
print("path tricks", [post(b"{}", p)[0] for p in ("/v1/shelf/../recommend", "//v1/recommend", "/v1/shelf%2f..%2frecommend", "/v1/shelf/", "/V1/shelf")])
# a body that is held back
def count(): return sum(int(x.split()[-1]) for x in urllib.request.urlopen("http://localhost:8080/metrics").read().decode().splitlines() if x.startswith('recserve_http_requests_total{') and 'route="shelf"' in x and '"400"' in x)
before = count(); held = []
for _ in range(20):
    s = C.wrap_socket(socket.create_connection(("localhost", 443)), server_hostname="localhost"); s.sendall(b'POST /v1/shelf HTTP/1.1\r\nHost: localhost\r\nContent-Length: 100\r\n\r\n{"bou'); held.append(s)
time.sleep(1); mid = count(), post(b"{}")[0]; time.sleep(5.5); print("20 bodies held back: the gateway let go of", mid[0] - before, "after 1 s and", count() - before, "after 6.5 s; another request meanwhile", mid[1])
# a flood
n = {}; stop = time.time() + 4
def flood():
    while time.time() < stop:
        k = post(b"{}")[0]; n[k] = n.get(k, 0) + 1
ts = [threading.Thread(target=flood) for _ in range(12)]; [x.start() for x in ts]; [x.join() for x in ts]; print("a flood of 4 s", n)
# a round starts the gateway again
t = time.time(); down = []; done = threading.Event()
def watch():
    while not done.is_set(): down.append((round(time.time() - t, 1), post(b"{}")[0])); time.sleep(.1)
w = threading.Thread(target=watch); w.start(); subprocess.run(["docker", "compose", "up", "-d", "--no-deps", "--force-recreate", "gateway"], capture_output=True, check=True); time.sleep(6); done.set(); w.join()
print("a new gateway container:", {c: (min(a for a, x in down if x == c), max(a for a, x in down if x == c)) for c in {x for _, x in down}})
subprocess.run(["docker", "compose", "stop", "-t", "1", "gateway"], capture_output=True); print("stopped", post(b"{}"))
subprocess.run(["docker", "compose", "start", "gateway"], capture_output=True)
