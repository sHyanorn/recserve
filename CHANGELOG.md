# Changelog

All notable changes to this project are listed here, in the form of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Item pages.** `POST /v1/similar` takes an item and answers with the items that go with it: those customers had close to it, then the nearest by vectors, then the best sellers, each marked with its `source`. It has the token, limits, deadlines, cache and metrics of `/v1/recommend` (D100).
- `recserve_similar_items_total` counts the items it answered by source.

### Changed

- **A customer without a history** gets the best sellers of the bundle's stream window in plain order, where the ranker and the rerank for diversity used to order them. Offline, on a wholesale shop, new customers bought 8.9% of the items so answered, against 5.8% before. `ranking` is `retrieval` in such an answer, in every arm. Answers to customers with a history are the same while it can be read. With Valkey down, a known customer whose request sends no `recent` counts as one without a history and gets the best sellers too, in the new order (D101).
- `recserve_degraded_total` has a second label, `route`, and the alert `AnswersDegraded` takes each route's own share. A query that names the metric without a sum over `route` now gets a series per route. Take the new `alerts.yml` with the new gateway: the old rules still work with it, but count an item page's degradation as a recommendation's, and the new ones stay silent with a 0.1.0 gateway.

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
