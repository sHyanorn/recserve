# A replica that comes back

How long after a stopped replica's start a gateway uses it again, before and after D177. Two gateways, one of each side, share two shards of two replicas in compose; one replica is stopped for four minutes and started. The records are in [`bench-results/replica-return`](../../bench-results/replica-return). From the repository's root:

```bash
docker build --target gateway -t recserve/gateway:after . && docker build --target annshard -t recserve/annshard:after .
git worktree add /tmp/before b47d4fa && docker build --target gateway -t recserve/gateway:before /tmp/before
export DATA=<the directory of a shop's three files and bundle/> VERSION=<the bundle's version>     # as experiments/big-swap's small shop
experiments/replica-return/run.sh bench-results/replica-return/runs.txt
docker compose -f experiments/replica-return/compose.yaml down
```
