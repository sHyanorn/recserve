# 在假 Shopify 店里走一遍（配 ../shopify 的 data.py、setup.sh）

**用法**
1. `export S=<你的空目录>`，shops.sh 和 lib.js 都读它。建 S/{shop,gems,themes,log,shots}；shop2.rb 和 data.py 放 S/shop，其余放 S。gem 照 ../shopify/setup.sh 装进 S/gems。
2. 主题放 S/themes，目录名必须是 mine、dawn、horizon。后两套 `git clone --depth 1` 自 https://github.com/Shopify/dawn 和 https://github.com/Shopify/horizon；mine 只要 sections、snippets、assets 三个目录，加 ../shopify/setup.sh 里那一行 snippets/card-product.liquid。
3. 三套的 sections/ 各放 recserve-shelf.liquid，填 https://localhost 和 key。Horizon 只换 `<li>` 里面的 render，保留 `<li>`。
4. 先起网关和 Caddy，在 S/shop 里生成 data0.json，再作为后台任务跑 `bash shops.sh data0.json`。端口：mine 19000，dawn 19001，horizon 19002。换数据要重启。
5. 在 S 里跑，先 `export NODE_PATH=$(npm root -g)`。逐个顾客核对：`node t6.js`（只查 mine，读 shop/data0.json）。
6. 逛店：`node t7.js`（Horizon）。它会留下购买，再跑前要重启假店。
7. CLS：`node t10.js 1280 800`、`node t10.js 390 844`（下方有占位块）；带 150 ms 延迟：`node t8.js 名字 19001 - 1280 800`，`-` 是访客，也可写邮箱。
8. 后退位置：`node t9.js mem 1280 800`，`net` 是不走浏览器内存；第四个参数是下方占位高度。
