# How the made-up Shopify shop was built

**搭法**
- 数据：`python3 tools/bundle/sample_shops.py DIR`，再按 SHOPS.md 做 shopify、split、build。假店的商品和订单从同一份导出读，handle 才对得上
- 假店：Ruby 的 `liquid` 加 `webrick`，补一个 `hmac_sha256`。一页里放这个节；`/search?section_id=…` 只回这个节，`section.id` 是文件名；`/de/` 前缀换语言和货币；cookie 记谁登录
- 卡片：Dawn、Horizon 的原文件，放在仓库外；自己写一行也够用
- 网关：按 SHOPS.md 的第二份 `compose.yaml`，把域名换成 `localhost`，Caddy 用自己的证书
- 浏览器：完整的 Chromium，Playwright 要去掉 `--disable-back-forward-cache`，否则后退总是重新加载，看不出毛病

**四个坑**
- 全局对象要放进 `static_environments`，否则卡片片段看不到 `settings`，图和价格会错，像是主题文件的毛病
- 后退回来的页面没有 `load` 事件，等 `commit`
- 用 `route.fulfill` 造的页面，Chromium 不让它访问 localhost 的网关。缓存错给的页面要由假店自己发
- Dawn 的卡片靠 `layout/theme.liquid` 里的 CSS 变量，缺了图宽是 0

**我的结果**
| 做什么 | 看到什么 |
|---|---|
| 没签、签错、改过的购买 | 200，和空请求逐字节相同 |
| 带 `user_id`、`own`、`k` | 400 |
| 签对但超过 2,500 行，或时间越界 | 400 |
| 正文超 128 KiB | 413 |
| 其余路由，经 Caddy | 404 |
| 别的网站 `fetch` 购买记录，带 cookie | 浏览器拒绝 |
| 顾客的页面给访客，访客的页面给顾客 | 都是访客的货架 |
| 退出后按后退；货架在路上时退出 | 先空，再是访客的 |
| 搜索词里塞标签和脚本 | 不回显，不执行 |
| 网关回 HTML 当 ID、别的服务、503 | 没有货架，编辑器说原因 |
| 网关不出声 | 页面照常，3 秒后放弃 |
| 20 个不发完的请求 | 5 秒后放掉，期间照常回答（签名之前测的） |
| 4 秒洪水，`-max-rate=100` | 499 个 200，2,832 个 503（签名之前测的） |
