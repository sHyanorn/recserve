`experiments/replica-return/run.sh` ([how](../../experiments/replica-return/README.md)): the seconds from when a replica that was stopped for four minutes listens again until a gateway has its first answer from it, by `recserve_shard_calls_total{result="answered"}`. A gateway of b47d4fa, before, and of ba72d7c, after, at the same time on the same replicas. The images held binaries built outside Docker, on the base image that the Dockerfile names.

| | before | after |
|---|---|---|
| seconds, three runs | 35.5 / 41.5 / 58.4 | 0.2 / 0.5 / 4.5 |

[runs.txt](runs.txt) is the script's output.
