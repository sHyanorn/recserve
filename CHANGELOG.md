# Changelog

All notable changes to this project are listed here, in the form of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-23

- **From a CSV to an answer with Docker alone.** A fourth image, `recserve-bundle`, splits an export and builds and verifies a bundle, without a network and as the owner of the mounted directory. The gateway's image finds its ONNX Runtime without `-ort-lib` and reads relative paths from `/data`. The 0.1.0 image read them from `/home/nonroot`: if your flags hold relative paths, make them absolute or mount the directory at `/data`. [README.md](https://github.com/sHyanorn/recserve#your-own-data) goes this way first; the way from source is in docs/RUNNING.md.
- **Item pages.** `POST /v1/similar` takes an item and answers with the items that go with it: those customers had close to it, then the nearest by vectors, then the best sellers, each marked with its `source`. It has the token, limits, deadlines, cache and metrics of `/v1/recommend` (D100). `recserve_similar_items_total` counts the items it answered by source.
- **A customer without a history** gets the best sellers of the bundle's stream window in plain order, where the ranker and the rerank for diversity used to order them. Offline, on a wholesale shop, new customers bought 8.9% of the items so answered, against 5.8% before. `ranking` is `retrieval` in such an answer, in every arm. Answers to customers with a history are the same while it can be read. With Valkey down, a known customer whose request sends no `recent` counts as one without a history and gets the best sellers too, in the new order (D101).
- **A faster build.** With the same bundle as its result, `make bundle` with `STREAM` takes 47 s where it took 105 s, for 1,000,000 rows, and it names its steps on stderr.
- **No telemetry.** A gateway of 0.1.0 started with `-ort-lib` connects to `mobile.events.data.microsoft.com`, Microsoft's telemetry service, about ten seconds after its start and again while it runs, and so does a build of a bundle: ONNX Runtime's official builds do this by default, and the published images hold one. 0.2.0 turns it off in the gateway, in the build and in the other tools of `tools/bundle`, in the images and from source. For the 0.1.0 image, `docker run -e ORT_DISABLE_TELEMETRY=1` turns it off.
- **The next export.** `POST /v1/admin/preload` on the admin API loads the files of a new export into the histories while the gateway serves. A swap leaves the histories as they are, so without it customers were recommended what they had bought since the export before. The answer to a swap and the log at start now warn when the gateway holds fewer events of the last 7 days of the bundle's export than the bundle was built from, for bundles built with this version.
- **A start without Valkey.** A gateway that is restarted while Valkey is down or loads its snapshot serves degraded answers, as a running one does, where it exited before. When Valkey is back it checks the retention, loads its `-preload` files and reads the histories again. Another retention than ingest's and a server that asks for a password still stop it; a wrong address no longer does and shows in a warning. With `-kafka-brokers`, a Valkey user of the gateway's own must be allowed to read the key `history-retention`, or the answers stay degraded.
- **A date in the future is refused.** A row of a split file with a time more than a day after the clock stops the build, a start with the file in `-preload` and a preload, with the file and the line. With `-history-retention` one such row made a gateway drop every customer's history.
- **Ingest after a crash.** An ingest that was killed and started again takes events after about 10 seconds, where it took 46: `-session-timeout` is 10 s by default. `make up` returns once the gateway answers `/readyz`.
- **A label more on a metric.** `recserve_degraded_total` has a second label, `route`, and the alert `AnswersDegraded` takes each route's own share. A query that names the metric without a sum over `route` now gets a series per route. Take the new `alerts.yml` with the new gateway: the old rules still work with it, but count an item page's degradation as a recommendation's, and the new ones stay silent with a 0.1.0 gateway.

## [0.1.0] - 2026-12-23

The first release of recserve, a recommendation server in Go. You build a bundle, the model files, from your users' past events. The gateway serves it over HTTP: send a user ID and get items back, ranked from that user's latest events. [README.md](https://github.com/sHyanorn/recserve#your-own-data) takes a shop from one CSV of its events to recommendations.

- **Recommendations.** `POST /v1/recommend` runs a request through retrieval (co-occurrence, popularity and item vectors), features, an ONNX ranker and MMR rerank, each stage within its own deadline. A stage that fails or runs out of time is skipped or falls back, and the answer names it in `degraded`. [docs/openapi.yaml](https://github.com/sHyanorn/recserve/blob/main/docs/openapi.yaml) describes the HTTP API.
- **Events.** `POST /v1/events` adds what users do to their histories, in the gateway's memory, in Valkey, or through Kafka and the ingest consumer into Valkey. A repeated event changes nothing.
- **Bundles from your own events.** `make split` cuts one CSV into the files `make bundle` builds from, with an ONNX user encoder and a ranker if you ask for them. A row they cannot read is refused with the file and the line.
- **Ranking that follows the events.** A gateway whose bundle was built with `STREAM=DAYS` keeps counts of the last days' events, reads them back from Kafka after a restart, and ranks with them.
- **Swaps without a restart.** The gateway and its replicas prepare a new bundle while the old one serves, and the old one stays if the new one fails its checks.
- **Items to buy again.** An answer leaves out what the customer already has. `own` in a request gives that many of its places to those items, marked.
- **Replicas.** `annshard` processes hold the item vectors in shards, searched exactly or by HNSW over gRPC. A search goes on to the shard's next replica when one fails, and to a second one when the first is slow.
- **Retention.** `-history-retention` bounds the histories, in Valkey and in the gateway, to the span you name. Without it every event is kept.
- **Under load.** A result cache in Valkey that every gateway shares, a circuit breaker in front of Valkey, and limits on rate and requests in flight that answer 503 at once.
- **In operation.** Prometheus metrics and four alert rules, tracing over OpenTelemetry, A/B arms with an exposure log, and a bearer token on the API (`-api-token-file`).
- **Images** for linux/amd64 of the gateway, the replica and the ingest consumer, run as a non-root user. [deploy/compose.yaml](https://github.com/sHyanorn/recserve/blob/main/deploy/compose.yaml) runs the three services, built from source, with Kafka, Valkey, Prometheus, Grafana and Jaeger, and deploy/kind the gateways and the replicas.
- **Measured** on 4-vCPU cloud VMs that also held the load generator: 550 requests a second with p99 of 4.59 to 5.07 ms, and 50 a second when an event follows each request and the bundle has `STREAM`. [docs/BENCHMARKS.md](https://github.com/sHyanorn/recserve/blob/main/docs/BENCHMARKS.md) has every run.

There is no TLS, and no authentication on the admin API or the replicas: keep both inside your network. [docs/RUNNING.md](https://github.com/sHyanorn/recserve/blob/main/docs/RUNNING.md#limits-in-detail) gives every limit.

[0.1.0]: https://github.com/sHyanorn/recserve/releases/tag/v0.1.0
