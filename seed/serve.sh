#!/bin/bash
# serve.sh BUNDLE PRELOAD [TAG]: README's docker run, and how long until it answers
docker rm -f recserve > /dev/null 2>&1; t=$(date +%s.%N)
docker run -d $EXTRA --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:${3:-0.4.0} -admin-addr :8081 -bundle $1 -history-retention 8760h -preload $2 > /dev/null
until curl -fs localhost:8080/readyz > /dev/null; do sleep 0.2; [ "$(docker inspect -f '{{.State.Running}}' recserve)" = true ] || { echo stopped; docker logs --tail 3 recserve; exit 1; }; done
echo "ready after $(echo "$(date +%s.%N) - $t" | bc) s; $(grep -E 'VmHWM|VmRSS' /proc/$(docker inspect -f '{{.State.Pid}}' recserve)/status | tr -s '\t ' ' ' | tr '\n' ' ')"
