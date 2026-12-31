GO      ?= go
DATA    ?= data
CATEGORY ?= Video_Games
ENCODER ?= mean
BUNDLE  ?=
TAG     ?= dev
IMAGES  ?= recserve/*:$(TAG)
VERSION ?=
REF_FILE ?= bench-results/m7/noise-reference.json
COMPOSE := docker compose -f deploy/compose.yaml

.DEFAULT_GOAL := help
BENCH   := DATA=$(abspath $(DATA)) VERSION=$(VERSION) REF_FILE=$(REF_FILE)
.PHONY: synth bench-scale bench-ref bench-sweep bench-profile bench-compare bench-fault bench-hedge bench-swap bench-kind bench-vegeta bench-ann bench-quality bench-bundles bench-exact bench-als-grid valid-reference bench-windows rebuilds bench-read bench-stream bench-r3 bench-retention bench-own bench-own-posthoc bench-pages bench-pages-posthoc bench-pages-people bench-sellers bench-new-items report seqrec-bundle
.PHONY: help build test test-real same-answers e2e lint fmt proto data split bundle compare-bundles images infra-up infra-down up down test-alerts kind-up kind-swap kind-check kind-netpol kind-down

help: ## Show available targets
	@awk -F':.*## ' '/^[a-z0-9-]+:.*## / {printf "  %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build all commands into bin/
	$(GO) build -o bin/ ./cmd/...

test: ## Run all tests with the race detector
	$(GO) test -race ./...

same-answers: ## Ask BUNDLE, the directory of a bundle with a ranker, 4,000 random requests on the real data (make data), with the shards' coarse scan and the ranker's trees in Go and with a full scan and ONNX Runtime, while events come, and require the same answers to the bit (D210, D211); RECSERVE_ORT_LIB
	@test -n "$(BUNDLE)" || { echo "set BUNDLE"; exit 1; }
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(BUNDLE)) $(GO) test -race -count=1 -v -run '^TestRealDataSameAnswers$$' ./internal/recommend/

test-real: ## Run internal/recommend on the real data (make data) and BUNDLE, a directory made by make bundle with its defaults, since some tests hold that bundle's figures and fail on one with ENCODER, RANKER or STREAM; not TestRealDataQuality, a registered test read; with the race detector it runs past go test's 10 minutes
	@test -n "$(BUNDLE)" || { echo "set BUNDLE"; exit 1; }
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(BUNDLE)) $(GO) test -race -count=1 -timeout 50m -skip '^TestRealDataQuality$$' ./internal/recommend/

e2e: ## Run the binaries, most tests against Kafka and Valkey (needs infra-up); pauses and kills Valkey and stops Kafka, so run nothing else on them
	RECSERVE_E2E=1 RECSERVE_VALKEY_ADDR=localhost:6379 RECSERVE_KAFKA_BROKERS=localhost:9094 $(GO) test -race -count=1 ./internal/e2e/

lint: ## Run golangci-lint
	golangci-lint run ./...

fmt: ## Format code
	golangci-lint fmt ./...

proto: ## Lint the proto files and regenerate their Go code (needs buf v1.75.0)
	buf lint
	buf generate

data: ## Download an Amazon 2023 category's three split files into DATA: CATEGORY, Video_Games by default; META=1, and no other value, adds its item metadata, which only tools/bundle/content.py reads
	scripts/data.sh $(DATA) $(CATEGORY) $(if $(filter 1,$(META)),meta)

split: ## Split CSV, one file of your events, by time into CATEGORY's three split files in DATA (needs uv); FOR_SALE, a CSV of the items still for sale, with WHOLE_LIST=1 if it rightly lacks a fifth or more of what sold in the last 30 days; USER_COLUMN, ITEM_COLUMN, TIME_COLUMN and QUANTITY_COLUMN name columns it does not find or finds twice; TIME_FORMAT, as '%m/%d/%Y %H:%M', and TIMEZONE, as Europe/London, read times that are not ISO 8601 or not UTC; prints what it left out and the commands that build and serve
	@test -n "$(CSV)" || { echo "set CSV"; exit 1; }
	@uv run --locked --project tools/bundle python tools/bundle/split.py '$(CSV)' '$(DATA)' --category '$(CATEGORY)' $(if $(filter undefined,$(origin FOR_SALE)),,--for-sale '$(FOR_SALE)') $(if $(WHOLE_LIST),--whole-list) $(if $(USER_COLUMN),--user-column '$(USER_COLUMN)') $(if $(ITEM_COLUMN),--item-column '$(ITEM_COLUMN)') $(if $(TIME_COLUMN),--time-column '$(TIME_COLUMN)') $(if $(QUANTITY_COLUMN),--quantity-column '$(QUANTITY_COLUMN)') $(if $(TIME_FORMAT),--time-format '$(TIME_FORMAT)') $(if $(TIMEZONE),--timezone '$(TIMEZONE)')

bundle: ## Build CATEGORY's bundle into DATA/bundle (needs uv); ENCODER=onnx adds user_encoder.onnx, RANKER=1 a trained ranker.onnx, STREAM=DAYS with RANKER=1 a stream window and a ranker trained on the stream state (RECENCY=1: with the recency features; RETENTION=DAYS: for gateways with that -history-retention), BASELINE=1 b7ff0634dd7b's ALS settings; CUTOFF=T, with RANKER=1, leaves out the events from T on, in ms, as for a gateway with -test-split (D145); VECTORS_FROM=DIR, what seqrec-lab's seqrec export-model wrote from CATEGORY's train file, in place of ALS and ENCODER
	cd tools/bundle && uv run --locked python build.py $(abspath $(DATA)) $(abspath $(DATA))/bundle --category $(CATEGORY) --encoder $(ENCODER) $(if $(RANKER),--ranker) $(if $(STREAM),--stream $(STREAM)) $(if $(RECENCY),--recency) $(if $(RETENTION),--retention $(RETENTION)) $(if $(BASELINE),--baseline) $(if $(CUTOFF),--cutoff $(CUTOFF)) $(if $(VECTORS_FROM),--vectors-from '$(abspath $(VECTORS_FROM))')

compare-bundles: ## Whether the bundle of the gateway A, host:port, shows customers more of what they buy in CATEGORY's newest file in DATA than the best sellers do, and with B, another gateway, which of the two bundles does, A on the one that serves today (D123, D156, tools/bundle/README.md)
	@test -n "$(A)" || { echo "set A, and B for a second bundle"; exit 1; }
	cd tools/bundle && uv run --locked python compare_bundles.py $(abspath $(DATA)) '$(A)' $(if $(B),'$(B)') --category $(CATEGORY)

synth: ## The scale stage's synthetic catalogues (D072) into DATA/synth from SEED: s26k, 25,612 items with a ranker; s1m, 1,000,000 items, and s1m-v2, its vectors from seed 2, both with s26k's ranker; checks each with verify.py and prints its version (needs uv)
	@test -n "$(SEED)" || { echo "set SEED"; exit 1; }
	cd tools/bundle && v=$$(uv run --locked python synth.py $(abspath $(DATA))/synth/s26k --items 25612 --seed $(SEED) --ranker) && \
		uv run --locked python verify.py $(abspath $(DATA))/synth/s26k/bundle/$$v && echo "s26k $$v" && \
		v1=$$(uv run --locked python synth.py $(abspath $(DATA))/synth/s1m --items 1000000 --seed $(SEED) --ranker-from $(abspath $(DATA))/synth/s26k/bundle/$$v) && \
		uv run --locked python verify.py $(abspath $(DATA))/synth/s1m/bundle/$$v1 && echo "s1m $$v1" && \
		v2=$$(uv run --locked python synth.py $(abspath $(DATA))/synth/s1m --items 1000000 --seed $(SEED) --vector-seed 2 --ranker-from $(abspath $(DATA))/synth/s26k/bundle/$$v) && \
		uv run --locked python verify.py $(abspath $(DATA))/synth/s1m/bundle/$$v2 && echo "s1m-v2 $$v2"

bench-scale: ## The scale stage (docs/BENCHMARK_PROTOCOL.md, Scale (G19 R1, D073) and its amendment of 2026-12-12, D074): STEP fit, vg, ref, gate, gatebreak, recall, grid, bol or swap, all for vg to swap but recall, or dry with DRY_OUT; MACHINE, the machine's name as pod-1, for vg, the timed steps and all, and for a machine's gate and gatebreak; WHERE, what the machine is, for its environment record; DATA with make synth's catalogues and Video_Games' bundle; RECSERVE_ORT_LIB
	$(GO) build -o bin/ ./cmd/...
	$(GO) test -c -o bin/recommend.test ./internal/recommend/
	DATA=$(abspath $(DATA)) DRY_OUT=$(if $(DRY_OUT),$(abspath $(DRY_OUT))) scripts/bench-scale.sh $(STEP)

seqrec-bundle: ## For the published study alone, not for a model of your own orders, which make bundle takes as VECTORS_FROM: export seqrec-lab's run RUN, a directory with its best.pt, config.json, manifest.json and summary.json, as a bundle into DATA/bundle and verify it (D064): tools/bundle/export_seqrec.py in SEQREC, a copy of seqrec-lab at the run's commit, on ZERO_CORE, the 0-core Video_Games.csv.gz
	@test -n "$(RUN)" -a -n "$(SEQREC)" -a -n "$(ZERO_CORE)" || { echo "set RUN, SEQREC and ZERO_CORE"; exit 1; }
	v=$$(cd $(SEQREC) && uv run --frozen --extra cpu --with onnx==1.23.2 --with onnxruntime==1.31.1 python $(abspath tools/bundle/export_seqrec.py) $(abspath $(RUN)) $(abspath $(ZERO_CORE)) $(abspath $(DATA))/bundle) && 		cd tools/bundle && uv run --frozen python verify.py $(abspath $(DATA))/bundle/$$v

images: ## Build the gateway, annshard, ingest and bundle images as recserve/<name>:TAG; IMAGES, the names the bundle tools print, * for each; DOCKER_BUILD_FLAGS adds docker build flags
	for t in gateway annshard ingest bundle; do docker build $(DOCKER_BUILD_FLAGS) --build-arg 'IMAGES=$(IMAGES)' --target $$t -t recserve/$$t:$(TAG) . || exit 1; done

infra-up: ## Start Kafka and Valkey (deploy/compose.yaml) and wait until they are healthy
	$(COMPOSE) up -d --wait

infra-down: ## Stop Kafka and Valkey and delete their data
	$(COMPOSE) down -v

up: ## Start the service in Docker on the images of make images and wait until the gateway answers: DATA, CATEGORY, and VERSION, the bundle version to serve
	IMAGE_PREFIX=recserve/ TAG=$(TAG) DATA=$(abspath $(DATA)) BUNDLE=bundle/$(VERSION) RETENTION=0 TEST_SPLIT=$(CATEGORY).test.csv.gz \
		PRELOAD=$(CATEGORY).train.csv.gz,$(CATEGORY).valid.csv.gz TRACES=http://jaeger:4317 \
		SHARD_ADDRS="annshard-0:9090,annshard-1:9090;annshard-2:9090,annshard-3:9090" \
		$(COMPOSE) --profile app --profile monitoring --profile shards up -d --wait
	@curl -fs --retry 120 --retry-delay 1 --retry-all-errors localhost:8080/readyz || { echo "the gateway is not ready after 2 minutes; its log: $(COMPOSE) logs gateway"; exit 1; }

down: ## Stop what make up started and delete its data
	$(COMPOSE) --profile '*' down -v

test-alerts: ## Unit-test the Prometheus alert rules with promtool
	$(COMPOSE) run --rm --no-deps --entrypoint promtool -w /etc/prometheus prometheus test rules alerts_test.yml

kind-up: ## Create the kind cluster "recserve" and deploy deploy/kind on the images of make images and the bundle VERSION of DATA, by default the newest in DATA/bundle (needs kind, kubectl)
	scripts/kind-up.sh $(DATA) $(VERSION)

kind-swap: ## Swap the gateways in kind to bundle VERSION, once the previous swap has ended
	scripts/kind-swap.sh $(VERSION)

kind-check: ## Under load in kind, roll the gateways, then the replicas, then swap to VERSION: no error and nothing degraded
	scripts/kind-check.sh $(DATA) $(VERSION)

kind-netpol: ## Check in kind that only the gateways reach the replicas' port; fails where NetworkPolicy is not enforced
	scripts/kind-netpol.sh

kind-down: ## Delete the kind cluster
	kind delete cluster --name recserve

bench-ref: build ## Take the session's noise reference on an idle machine (docs/BENCHMARK_PROTOCOL.md), before the bench- targets
	mkdir -p $(dir $(REF_FILE)) && taskset -c 1 bin/noisebase -n 10 -cpu 1 -out $(REF_FILE)

bench-sweep: build ## Load sweep in compose (docs/BENCHMARK_PROTOCOL.md): SCENARIO replay, writes, repeats or stream, CACHE on or off, RATES (empty: the grid, to GRID_MAX if set); DATA, VERSION
	$(BENCH) GRID_MAX=$(GRID_MAX) scripts/bench-sweep.sh $(SCENARIO) $(CACHE) $(RATES)

bench-fault: build ## Fault runs in compose (docs/BENCHMARK_PROTOCOL.md): FAULT F1 to F6 (cache off), or none for the breaker's runs (cache on), RATE half the headline rate; DATA, VERSION
	$(BENCH) scripts/bench-fault.sh $(FAULT) $(RATE)

bench-hedge: build ## The hedge delay's default from shard call latencies in compose (docs/BENCHMARK_PROTOCOL.md): RATE half the headline rate; DATA, VERSION
	$(BENCH) scripts/bench-hedge.sh $(RATE)

bench-swap: build ## Bundle swaps under load in compose, with GC on and off (docs/BENCHMARK_PROTOCOL.md): RATE half the headline rate; DATA, VERSION
	$(BENCH) scripts/bench-swap.sh $(RATE)

bench-kind: build ## kind-check's rollouts and swap to VERSION with SPEC §5's budgets, three new clusters (docs/BENCHMARK_PROTOCOL.md); DATA, VERSION
	$(BENCH) scripts/bench-kind.sh

bench-vegeta: build ## loadgen and vegeta at RATE, half the headline rate, three runs each (docs/BENCHMARK_PROTOCOL.md); needs vegeta v12.12.0; DATA, VERSION
	$(BENCH) scripts/bench-vegeta.sh $(RATE)

bench-ann: build ## ANN in docs/BENCHMARK_PROTOCOL.md, STEP profile or table: annbench and faiss on glove and synth in ANN_DATA (DATA/ann); PY, a Python with faiss-cpu 1.15.1, h5py and numpy
	$(BENCH) ANN_DATA=$(ANN_DATA) PY=$(PY) scripts/bench-ann.sh $(STEP)

bench-quality: ## Recommendation quality (docs/BENCHMARK_PROTOCOL.md) into bench-results/m7/quality.md: TestRealDataQuality on DATA and the bundle DATA/bundle/VERSION; RECSERVE_ORT_LIB for its ONNX models
	mkdir -p bench-results/m7
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) RECSERVE_QUALITY_OUT=$(abspath bench-results/m7/quality.md) \
		$(GO) test -count=1 -timeout 60m -run '^TestRealDataQuality$$' ./internal/recommend/

bench-bundles: ## A bundle against the baseline (docs/BENCHMARK_PROTOCOL.md, seqrec-lab's bundle against the baseline) into bench-results/m7/bundles-<B's directory name>.md, a new file: TestRealDataQuality on DATA, the baseline DATA/bundle/VERSION and BUNDLE_B, a bundle directory; RECSERVE_ORT_LIB for their ONNX models
	@test -n "$(VERSION)" -a -n "$(BUNDLE_B)" || { echo "set VERSION and BUNDLE_B"; exit 1; }
	@test ! -e bench-results/m7/bundles-$(notdir $(abspath $(BUNDLE_B))).md || { echo "bench-results/m7/bundles-$(notdir $(abspath $(BUNDLE_B))).md exists"; exit 1; }
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) RECSERVE_BUNDLE_B=$(abspath $(BUNDLE_B)) \
		RECSERVE_COMPARE_OUT=$(abspath bench-results/m7)/bundles-$(notdir $(abspath $(BUNDLE_B))).md \
		$(GO) test -count=1 -timeout 60m -run '^TestRealDataQuality$$' ./internal/recommend/

bench-als-grid: ## The ALS grid on CATEGORY's valid split (docs/registration/m8-freshness.md) into bench-results/m8/CATEGORY: tools/bundle/als_grid.py on DATA, with the items of the bundle DATA/bundle/VERSION
	@test -n "$(VERSION)" || { echo "set VERSION"; exit 1; }
	cd tools/bundle && uv run --locked python als_grid.py $(abspath $(DATA)) $(abspath $(DATA))/bundle/$(VERSION)/items.ids $(abspath bench-results/m8/$(CATEGORY)) --category $(CATEGORY)

valid-reference: ## The reference on the valid split in Go against bench-results/m8/CATEGORY/valid-ranks.txt.gz, on DATA and the bundle DATA/bundle/VERSION built with the selected settings; RECSERVE_ORT_LIB for its encoder
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) RECSERVE_CATEGORY=$(CATEGORY) RECSERVE_VALID_RANKS=$(abspath bench-results/m8/$(CATEGORY)/valid-ranks.txt.gz) \
		$(GO) test -count=1 -timeout 30m -run '^TestRealDataValidReference$$' ./internal/recommend/

bench-windows: ## The popularity reference on CATEGORY's valid split for each window (docs/registration/m8-freshness.md, 6.2) into bench-results/m8/CATEGORY/windows.txt: tools/bundle/fresh.py with the items of the bundle DATA/bundle/VERSION, then the same ranks in Go, which must equal fresh.py's
	@test -n "$(VERSION)" || { echo "set VERSION"; exit 1; }
	mkdir -p bench-results/m8/$(CATEGORY)
	cd tools/bundle && uv run --locked python fresh.py $(abspath $(DATA)) $(abspath $(DATA))/bundle/$(VERSION)/items.ids $(abspath bench-results/m8/$(CATEGORY))/popularity --category $(CATEGORY) > $(abspath bench-results/m8/$(CATEGORY))/windows.txt
	cat bench-results/m8/$(CATEGORY)/windows.txt
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) RECSERVE_CATEGORY=$(CATEGORY) RECSERVE_POPULARITY_DIR=$(abspath bench-results/m8/$(CATEGORY))/popularity \
		$(GO) test -count=1 -timeout 30m -run '^TestRealDataPopularityReference$$' ./internal/recommend/

rebuilds: ## Bundles rebuilt every DAYS days through CATEGORY's test period (docs/registration/m8-freshness.md, section 4) into OUT, from DATA, with the ranker of the bundle FROM; a rerun builds only those missing
	@test -n "$(DAYS)" -a -n "$(FROM)" -a -n "$(OUT)" || { echo "set DAYS, FROM and OUT"; exit 1; }
	cd tools/bundle && uv run --locked python rebuilds.py $(abspath $(DATA)) $(abspath $(OUT)) --days $(DAYS) --ranker-from $(abspath $(FROM)) --category $(CATEGORY)

bench-read: ## Test read READ of CATEGORY (docs/registration/m8-freshness.md, section 9) into bench-results/m8/CATEGORY/read-READ.md: TestRealDataFreshness on DATA and B1, DATA/bundle/VERSION; B0, S6 and S8 the bundles' directories, REBUILT the directory of rebuilds' 7, 30 and 30s8; READ1_RANKS for Video_Games' read 2; RANKS, a new directory outside the repository; RECSERVE_ORT_LIB
	@test -n "$(READ)" -a -n "$(VERSION)" -a -n "$(RANKS)" || { echo "set READ, VERSION and RANKS"; exit 1; }
	mkdir -p bench-results/m8/$(CATEGORY)
	RECSERVE_DATA=$(abspath $(DATA)) RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) RECSERVE_CATEGORY=$(CATEGORY) RECSERVE_READ=$(READ) \
		RECSERVE_BUNDLE_B0=$(if $(B0),$(abspath $(B0))) RECSERVE_BUNDLE_S6=$(if $(S6),$(abspath $(S6))) RECSERVE_BUNDLE_S8=$(if $(S8),$(abspath $(S8))) \
		RECSERVE_REBUILT_7=$(if $(REBUILT),$(abspath $(REBUILT))/7) RECSERVE_REBUILT_30=$(if $(REBUILT),$(abspath $(REBUILT))/30) \
		RECSERVE_REBUILT_30S8=$(if $(REBUILT),$(abspath $(REBUILT))/30s8) RECSERVE_READ1_RANKS=$(if $(READ1_RANKS),$(abspath $(READ1_RANKS))) \
		RECSERVE_FRESHNESS_OUT=$(abspath bench-results/m8/$(CATEGORY))/read-$(READ).md RECSERVE_RANKS_DIR=$(abspath $(RANKS)) \
		$(GO) test -count=1 -timeout 0 -run '^TestRealDataFreshness$$' ./internal/recommend/

bench-stream: images ## The stream state's cost in serving (docs/BENCHMARK_PROTOCOL.md, Stream state in serving): STEP gate, micro, phase1, swap, profile or phase2, in that order, on DATA's bundles; RECSERVE_ORT_LIB for gate and micro
	$(GO) build -buildvcs=false -o bin/ ./cmd/...
	DATA=$(abspath $(DATA)) scripts/bench-stream.sh $(STEP)

bench-r3: images ## Freshness under load and Valkey recovery (docs/BENCHMARK_PROTOCOL.md, R3, D075): STEP bundles (OFF and ON, B1's and B1s8's versions), gate (RECSERVE_ORT_LIB), grid, or f3 (MAIN, the commit before R3's fix; VERSION, the fault runs' bundle), in that order, on DATA's bundles
	$(GO) build -buildvcs=false -o bin/ ./cmd/...
	DATA=$(abspath $(DATA)) OFF=$(OFF) ON=$(ON) MAIN=$(MAIN) VERSION=$(VERSION) scripts/bench-r3.sh $(STEP)

bench-retention: ## What -history-retention costs a stream ranker into bench-results/retention/CATEGORY.txt: tools/bundle/retention.py on DATA, the ranker of make bundle ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1 trained without and with RETENTION days, 365 by default, both scored on one seeded share of the valid split's users with train events, held out of both
	mkdir -p bench-results/retention
	cd tools/bundle && uv run --locked python retention.py $(abspath $(DATA)) --category $(CATEGORY) --encoder onnx --stream 14 --recency --retention $(or $(RETENTION),365) > $(abspath bench-results/retention)/$(CATEGORY).txt
	cat bench-results/retention/$(CATEGORY).txt

bench-own: build ## p@10 and recall@10 of the gateway's answers with 0, 3, 5, 7 and 10 of 10 places for own items (D093) into bench-results/own/result.md, a new file: tools/bundle/own.py on four weeks of 2010 of UCI Online Retail II, which it downloads into DATA/own
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python own.py $(abspath $(DATA))/own $(abspath bench-results/own/result.md) --sheet "Year 2009-2010" --weeks 2010-06-25 2010-08-13 2010-10-01 2010-11-19

bench-own-posthoc: ## What was asked of D093's run after its result into bench-results/own/posthoc.md, a new file, from the answers make bench-own left in DATA/own
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python own_posthoc.py $(abspath $(DATA))/own $(abspath bench-results/own/posthoc.md) --sheet "Year 2009-2010" --weeks 2010-06-25 2010-08-13 2010-10-01 2010-11-19

bench-pages: build ## p@10 of what an item page and a customer without a history are shown, beside the best sellers' (D099), for STEP choice or confirm into bench-results/pages/STEP.md, a new file; STEP=confirm since D101 and D107 gives strangers the best sellers in plain order in every column, the gateway's two by customers and the third by events; STEP=check compares the gateway's answers with those measured by confirm, whose bundles it left in DATA/own: tools/bundle/pages.py on UCI Online Retail II, which it downloads into DATA/own, and on Musical_Instruments in DATA (make data CATEGORY=Musical_Instruments)
	@test -n "$(STEP)" || { echo "set STEP"; exit 1; }
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python pages.py $(abspath $(DATA)) $(abspath $(DATA))/own $(abspath bench-results/pages)/$(STEP).md --step $(STEP)

bench-pages-posthoc: ## What was asked of D099's confirming run after its result into bench-results/pages/posthoc.md, a new file, from the bundles that make bench-pages STEP=confirm left in DATA/own
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python pages_posthoc.py $(abspath $(DATA)) $(abspath $(DATA))/own $(abspath bench-results/pages/posthoc.md)

bench-pages-people: ## What an item page tells about one customer, and what the rule against it costs (D415), for STEP attack, again, rows, choice, order or confirm into bench-results/pages/people-STEP.md, a new file: tools/bundle/pages_people.py, which downloads three shops' orders into DATA/shops; choice and confirm need make data CATEGORY=Musical_Instruments
	@test -n "$(STEP)" || { echo "set STEP"; exit 1; }
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python -I pages_people.py $(STEP) $(if $(filter-out attack again rows,$(STEP)),$(abspath $(DATA))) $(abspath $(DATA))/shops $(abspath bench-results/pages)/people-$(STEP).md

bench-sellers: build ## p@10 of the best sellers counted by events and by customers (D107), for customers without a history on UCI Online Retail II and RetailRocket's clicks, which it downloads into DATA/own, and of returning customers with bundles whose popular.npy counts either, into bench-results/sellers/result.md, a new file: tools/bundle/sellers.py
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python sellers.py $(abspath $(DATA))/own $(abspath bench-results/sellers/result.md)

bench-new-items: ## What places for items without a sale cost, explored on two months of UCI Online Retail II, which it downloads into DATA/own (D114), into bench-results/new-items/explore.md, a new file: tools/bundle/new_items.py
	cd tools/bundle && uv run --locked --with openpyxl==3.1.5 python new_items.py $(abspath $(DATA))/own $(abspath bench-results/new-items/explore.md) --months 2010-04 2010-06

bench-exact: ## Exact search of every item of the bundle DATA/bundle/VERSION on CPU 1 into bench-results/m8/exact-search.txt (README, Scale)
	mkdir -p bench-results/m8
	RECSERVE_BUNDLE=$(abspath $(DATA))/bundle/$(VERSION) taskset -c 1 $(GO) test -count=1 -run '^$$' -bench '^BenchmarkRealExactSearch$$' \
		-benchtime 2000x -count 10 -cpu 1 ./internal/recommend/ | tee bench-results/m8/exact-search.txt

report: ## Charts of docs/BENCHMARKS.md's M6 results into bench-results/m6/figures (needs uv)
	cd tools/report && uv run --locked python report.py $(abspath bench-results/m6) $(abspath bench-results/m6/figures)

bench-profile: build ## CPU profiles of the gateway and a replica under load in compose (docs/BENCHMARK_PROTOCOL.md); DATA, VERSION
	$(BENCH) scripts/bench-profile.sh

bench-compare: build ## Before and after an optimization: BEFORE, a commit; vec's benchmark MICRO (Dot), annbench on the glove graph ANN_GRAPH in ANN_DATA if set, the service at RATES (200 400); DATA, VERSION, DOCKER_BUILD_FLAGS, OUT
	$(BENCH) MICRO=$(MICRO) ANN_GRAPH=$(ANN_GRAPH) ANN_DATA=$(ANN_DATA) OUT=$(OUT) DOCKER_BUILD_FLAGS="$(DOCKER_BUILD_FLAGS)" scripts/bench-compare.sh $(BEFORE)
