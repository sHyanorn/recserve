#!/bin/bash
# one request a second, its code and time
while :; do echo "$(date +%T) $(curl -s -m 10 -o /dev/null -w '%{http_code} %{time_total}' localhost:8080/v1/recommend -d '{"user_id":"C0345786","k":10}')"; sleep 1; done > $1
