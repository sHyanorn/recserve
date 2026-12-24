#!/bin/bash
# mon.sh FILE: every second the RSS (MiB) of each container's main process and the sum in the shop cgroup without cache
while :; do l="$(date +%s) $(awk '/^total_rss /{print int($2/1048576)}' /sys/fs/cgroup/memory/shop/memory.stat)"; for c in $(docker ps --format '{{.Names}}'); do p=$(docker inspect -f '{{.State.Pid}}' $c 2>/dev/null); r=$(awk '/VmRSS/{print int($2/1024)}' /proc/$p/status 2>/dev/null); l="$l $c=$r"; done; echo "$l $(df --output=used -m / | tail -1)"; sleep 1; done > $1
