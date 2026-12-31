# The long run, as recorded in bench-results/weekly/whole.md

Two programs, Python's standard library alone. `long.py` makes the shop, loads it, runs the rounds, kills, checks and measures. `table.py` turns its logs into tables and says whether the run was right.

| what | where |
|---|---|
| the shop: 12,000 customers, 1,500 items, 110,000 orders over 400 days | `first`, `customer`, `item`, `export` |
| requests, 20 a second | `visitor`, four threads |
| orders, one every 1.6 s, a third sent again until taken | `shopper`, `order` |
| a round every ten minutes, the 1st, 9th, 17th ... with a new export | `rounds`, `a_round` |
| SIGKILL every 7 to 25 minutes: gateway 40%, Kafka 40%, Valkey 20% | `killer` |
| after each good round: files against the book, the gateway's count of 300 | `check` |
| memory, open files, threads, disk, heap, answers, every 30 s | `meter` |
| tables and the verdict | `table.py` |

## Needs

- Linux and root on the machine that runs dockerd: it kills by process ID and reads /proc and the volumes
- Docker with compose, bash, curl, Python 3.12 or later (tried on 3.13). 16 GB and 4 CPUs are plenty, and 2 GB of disk besides the images
- The ports 8080, 8081, 9094 and 6379 of localhost, free
- No compose project `recserve` with volumes from before: `docker volume ls` must not show `recserve_kafka` or `recserve_valkey`
- The images gateway, ingest and bundle of the tree to try, by the names in `IMAGE_PREFIX` and `TAG`, `recserve/` and `dev` by default. `make images` in that tree builds them. For released ones: `IMAGE_PREFIX=ghcr.io/shyanorn/recserve- TAG=0.7.0`
- `compose.yaml` and `weekly.sh` are copied from REPO/deploy at the start, so REPO has to stand at the same commit as the images

In a cloud container whose proxy signs TLS itself, the build stages need its certificate. Make `ca/golang` and `ca/python` from the two bases that the Dockerfile names, each with /root/.ccr/ca-bundle.crt copied to /etc/ssl/certs/ca-certificates.crt and `SSL_CERT_FILE` naming it, and build a copy of the Dockerfile in which `AS build`, `AS ort` and `AS bundle-packages` start from them, with `--network host --build-arg HTTPS_PROXY="$HTTPS_PROXY"`. The images that run stay as they are.

## Two hours

```sh
python3 long.py /work/run /path/to/recserve 2      # ends by itself after 110 minutes
python3 long.py /work/run /path/to/recserve 2      # the same again: the last ten minutes
python3 table.py /work/run                         # tables, then the verdict; status 0 if right
```

- As a background task give it a limit of 120 minutes. It ends after 110, and up to two minutes more for a round that is still running. After a restart of the machine start dockerd and the same command: it goes on where it stopped. What the time since the last clean end had counts again, so such a run gets a little longer
- If the very first start fails, `main.log` says why. Then `docker compose down -v` in `/work/run/srv`, delete `/work/run` and start anew
- Two hours give 12 rounds, 2 of them with an export, about 7 kills and 140,000 requests

Each round starts the gateway again, so this shows nothing of a gateway that runs on. For that, afterwards on the same shop, ten times the load without rounds or kills:

```sh
python3 long.py /work/run /path/to/recserve 0.5 alone
docker restart recserve-gateway-1
python3 long.py /work/run /path/to/recserve 0.7 alone   # 0.2 hours more, on the gateway started anew
python3 table.py /work/run/alone
```

The memory grows with the order lines, about 600 bytes each. It is right if the gateway started anew comes to the same within ten minutes. More than that before the restart is a leak. `table.py` does not judge this. The run has a book of its own, so before another round on the same shop: `cat /work/run/alone/ledger.csv >> /work/run/ledger.csv`. Without it the check calls these lines strange.

At the end: `docker compose down -v` in `/work/run/srv`.

## What is right

The last line of `table.py` is `Right: ...` and its status 0. It says WRONG, with the lines, if

- an order line that the gateway took is not in Kafka, or the files of a round lack one, have one twice or have one that nobody sent
- the gateway's count of one of the newest 300 purchases is not that of the book
- an answer has fewer than ten items or another status than 200
- a request had no answer though no round and no kill was near
- a round stopped though nothing was killed during it, or a good round was not checked

What is no fault, with the figures of the ten hours:

| | ten hours |
|---|---|
| no answer as a round starts the gateway again | about 28 a round, 1.4 s |
| `history_unavailable` | 199 of 701,147, most after a kill of Valkey |
| `stranger` | 297, the few customers without an order |
| rounds stopped with status 56 as the gateway was killed | 3 of 60; the next one goes through |
| order lines that never came, from the sender that tries once | 226 of 44,738 |
| a round | 53 to 81 s |
| gateway | 223 to 294 MB, growing with the orders |
| ingest | 20 to 23 MB |
| Kafka | rises to 957 MB and stays; its heap may take 1 GB |
| Valkey | 22 to 33 MB; its file on disk 10 to 74 MB, written anew at 64 |
| 99% of the answers | under 7 ms in the median half minute |

Look by eye at `strangers` too: many of them at once mean that histories went.

## To see that the check can fail

Put a line into the book that nobody sent, and wait for the next round:

```sh
now=$(date +%s); echo "taken,k00001,p0001,${now}000,${now}000" >> /work/run/ledger.csv
```

`check.log` then says `lost 1` and a wrong count, and `table.py` says WRONG for that and for a line that is not in Kafka.

## What differs from the ten hours of 2026-12-31

- An export round compared the files with all orders up to the second in which the export ended, and so called one lost that was made later in that second. It now takes the rows of the export itself
- Valkey's memory was that of `INFO memory`, and is now that of its process. The process looked at before was tini
- The logs have the year, the settings of the images are arguments, and the run without rounds is a mode of the same program
