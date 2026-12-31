# Images of the gateway, the annshard replica, the ingest consumer and the
# bundle tools:
#   docker build --target gateway -t recserve/gateway .
# The first three run as the distroless nonroot user (65532), the bundle tools
# as the owner of the directory mounted at /data. The gateway image holds ONNX
# Runtime and names it in its entry point. Paths given to the gateway and to
# the bundle tools are relative to /data (D096).

FROM golang:1.27.5-trixie@sha256:9e90ede802d84ae4c908cea5ebd9751386bd5c925d94e51c45b38844341e4e50 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod go mod download
COPY cmd cmd
COPY internal internal
COPY proto proto
# The gateway and annshard link ONNX Runtime's Go binding, which needs cgo;
# ingest does not, and is built static.
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    go build -trimpath -ldflags='-s -w' -o /out/ ./cmd/gateway ./cmd/annshard && \
    CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o /out/ ./cmd/ingest

FROM golang:1.27.5-trixie@sha256:9e90ede802d84ae4c908cea5ebd9751386bd5c925d94e51c45b38844341e4e50 AS ort
ADD --checksum=sha256:74a6a52994616c4d18b33db1e13c226333a70a6ba07480a5cab9c2a50dff1430 \
    https://files.pythonhosted.org/packages/fc/0a/c887bcb84a9455b2723825381a77af38611a80f996f804e20fde5f671b63/onnxruntime-1.31.1-cp313-cp313-manylinux_2_28_x86_64.whl /ort.whl
RUN apt-get update && apt-get install -y --no-install-recommends unzip && \
    unzip -q -j -d /usr/local/lib /ort.whl onnxruntime/capi/libonnxruntime.so.1.31.1

# glibc and libstdc++, which ONNX Runtime needs.
FROM gcr.io/distroless/cc-debian13:nonroot@sha256:cc66d222f0a7ec996b78a99fe76a969bc80b539a5016ad866c14d1949bc6d0ab AS gateway
COPY --from=ort /usr/local/lib/libonnxruntime.so.1.31.1 /usr/local/lib/
COPY --from=build /out/gateway /usr/local/bin/
WORKDIR /data
ENTRYPOINT ["/usr/local/bin/gateway", "-ort-lib=/usr/local/lib/libonnxruntime.so.1.31.1"]

# glibc only: annshard links the binding but never loads ONNX Runtime.
FROM gcr.io/distroless/base-debian13:nonroot@sha256:7fe4df6a4413adf5889960d345a28b4574aea0872ea47684c7244c8d88027dca AS annshard
COPY --from=build /out/annshard /usr/local/bin/
ENTRYPOINT ["/usr/local/bin/annshard"]

FROM gcr.io/distroless/static-debian13:nonroot@sha256:25ac8f0c3b2334a9eb05452266bd4697864a8c8ef0ef71e5e6480d7f92868329 AS ingest
COPY --from=build /out/ingest /usr/local/bin/
ENTRYPOINT ["/usr/local/bin/ingest"]

# The packages of uv.lock that split.py, build.py and verify.py import, without
# their tests; tokenizers is content.py's.
FROM python:3.13-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS bundle-packages
COPY --from=ghcr.io/astral-sh/uv:0.11.32@sha256:df4cae8f3a96d175e2e5f992e597550000edbe78fdc2594d5cd8de1a217f504c /uv /usr/local/bin/
WORKDIR /src
COPY tools/bundle/pyproject.toml tools/bundle/uv.lock ./
RUN uv export --quiet --frozen --no-dev --prune tokenizers -o requirements.txt && \
    uv pip install --system --no-cache --require-hashes --only-binary :all: --target /packages -r requirements.txt && \
    find /packages -type d \( -name tests -o -path '*/onnx/backend/test' \) -prune -exec rm -r {} + && \
    python -m compileall -q /packages

FROM python:3.13-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS bundle
# implicit needs GCC's OpenMP runtime, which the slim image lacks.
COPY --from=golang:1.27.5-trixie@sha256:9e90ede802d84ae4c908cea5ebd9751386bd5c925d94e51c45b38844341e4e50 /usr/lib/x86_64-linux-gnu/libgomp.so.1 /usr/lib/x86_64-linux-gnu/
COPY --from=bundle-packages /packages /packages
COPY tools/bundle/shopify.py tools/bundle/split.py tools/bundle/build.py tools/bundle/verify.py tools/bundle/fresh.py tools/bundle/compare_bundles.py tools/bundle/hits.py tools/bundle/mail.py tools/bundle/image.sh /opt/recserve/
# The images split.py names in the commands it prints, * standing for each.
ARG IMAGES=recserve/*:dev
ENV PYTHONPATH=/packages PYTHONDONTWRITEBYTECODE=1 RECSERVE_IMAGES=$IMAGES
WORKDIR /data
ENTRYPOINT ["/opt/recserve/image.sh"]

# The faulty replica of the fault runs (docs/BENCHMARK_PROTOCOL.md, F6), built only
# when this target is named; make images does not.
FROM build AS faultshard-build
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    go build -trimpath -ldflags='-s -w' -o /out/ ./cmd/faultshard

FROM gcr.io/distroless/base-debian13:nonroot@sha256:7fe4df6a4413adf5889960d345a28b4574aea0872ea47684c7244c8d88027dca AS faultshard
COPY --from=faultshard-build /out/faultshard /usr/local/bin/
ENTRYPOINT ["/usr/local/bin/faultshard"]
