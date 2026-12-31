# The made-up shop on http://127.0.0.1:19000 and the gateway behind Caddy on https://localhost, as docs/SHELF-SHOPIFY.md has them.
# usage: R=<the repository> S=<an empty directory> bash setup.sh    needs docker, ruby, go, uv, and nothing on the ports 80, 443, 8080, 8081 and 19000
set -euo pipefail
K=$(cd "$(dirname "$0")" && pwd); T=$R/tools/bundle; mkdir -p "$S"/{export,run,img,gems,theme/sections,theme/snippets,theme/assets}
(cd "$T" && uv sync --frozen -q); PY=$T/.venv/bin/python
"$PY" "$T/sample_shops.py" "$S/export"; cd "$S/export/shopify"
"$PY" "$T/shopify.py" orders_export.csv products_export.csv "$S/run/day1" --without parcel-protection > /dev/null
cd "$S/run"; "$PY" "$T/split.py" day1/orders.csv day1 --for-sale day1/for-sale.csv > /dev/null
"$PY" "$T/build.py" day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 2> /dev/null
chmod -R a+rX "$S/run"
printf 'TAG=0.6.0\nBUNDLE=day1/bundle/%s\nPRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz\n' "$(ls day1/bundle)" > .env
# The gateway of this checkout under the name that the page gives. `make images` and a docker tag do the same.
(cd "$R" && go build -o "$S/img/gateway" ./cmd/gateway); cp "$T"/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 "$S/img/"
{ grep -m1 -o 'FROM gcr.io/distroless/cc-debian13:nonroot@sha256:[0-9a-f]*' "$R/Dockerfile"; printf 'COPY libonnxruntime.so.1.31.1 /usr/local/lib/\nCOPY gateway /usr/local/bin/\nWORKDIR /data\nENTRYPOINT ["/usr/local/bin/gateway", "-ort-lib=/usr/local/lib/libonnxruntime.so.1.31.1"]\n'; } > "$S/img/Dockerfile"
docker build -q -t ghcr.io/shyanorn/recserve-gateway:0.6.0 "$S/img"
# The page's key and its second compose.yaml, for localhost, where Caddy makes a certificate of its own.
(umask 077 && openssl rand -hex 32 > shelf.key); key=$(cat shelf.key); chmod 644 shelf.key
awk '$0 == "```" { on = 0 } on { print } $0 == "```yaml" { on = 1 }' "$R/docs/SHELF-SHOPIFY.md" | sed 's/shelf\.example\.com/localhost/' > compose.yaml
docker compose up -d
gem install --no-document -i "$S/gems" webrick > /dev/null; gem install --no-document -i "$S/gems" liquid -v 5.14.1 > /dev/null
# A card of our own. For a theme's own, copy its snippets/ and assets/ over these; Dawn's images need the variables of its layout/theme.liquid.
echo '<a href="{{ card_product.url }}">{{ card_product.title }}</a><img src="{{ card_product.featured_media | image_url }}" width="80">{{ card_product.price | money }}' > "$S/theme/snippets/card-product.liquid"
sed "s#assign key = ''#assign key = '$key'#; s#https://shelf.example.com#https://localhost#" "$R/deploy/recserve-shelf.liquid" > "$S/theme/sections/recserve-shelf.liquid"
"$PY" "$K/data.py" "$S/export/shopify" "$S/data.json"
echo "Now, and again after a change of the section or before each run of walk.js:  GEMS=$S/gems ruby $K/shop.rb $S/theme $S/data.json 19000"
echo "S=$S node $K/walk.js; node $K/attack.js; cd $S/run && python3 $K/rest.py"
