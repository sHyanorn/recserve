# How to run the whole-shop trial of recserve 0.7.0

1. 九个文件放进仓库外的同一个目录，每个以一个换行结尾，`chmod +x *.sh`。仓库默认在 /home/user/recserve，别处用 `ROOT=`；证书默认 /root/.ccr/ca-bundle.crt，别处用 `CA=`。
2. 要 Docker、jq、python3、sudo，空着的 80、443、8080、8081 端口，本地有 v0.5.0、v0.6.0 标签和提交 913a33e。一次只跑一个：端口和镜像名是共用的。
3. 先 `./prepare.sh`（1.5 分钟），做出 dev、before 和 pub 的 0.5.0、0.6.0 镜像。合并后要重跑它，dev 才是新的。
4. 再按顺序（4 vCPU 上的用时）：
`run.sh 200 before` 1 分，`run.sh 200 dev` 1 分，`run.sh 200 dev list` 40 秒
`upgrade.sh 0.6.0 dev`、`upgrade.sh 0.5.0 dev` 各 1 分 20 秒，`runshopify.sh 200 dev` 35 秒
`run.sh 5000 dev` 2 分 20 秒，`run.sh 5000 dev list` 1 分 40 秒，`runshopify.sh 5000 dev` 2 分 20 秒
`run.sh 50000 dev` 7 分 10 秒，`runshopify.sh 50000 dev` 5 分 20 秒
5. 对的结果：dev 每一行都是 `none wrong`，`kept out but in the bundle: 0`，`not yet on the list but there: 0`；没有 WRONG，退出 0。
6. `run.sh 200 before` 必须红：不带导出的两轮里，去掉的商品各进来 3 个，没上清单的新商品 1 个、2 个。它不红，就是检查坏了。
7. upgrade.sh 每一步都是 0；只有 0.6.0 的最后一行 `the same line on 0.6.0` 是 7，那是已发布的 0.6.0 忘写清单的错。
8. 店由固定种子造，时间取当时的钟，页数和对数会差一点。参考：200 人 108 页、88 页有行；50,000 人 7,327 页、4,310 页有行。
9. 开头那步的列表全是 degraded，正常：导出是 21 天前的。之后有几个，是机器忙。
10. `buyers of one product kept out` 必须是 0；`customers` 这一项 pm-rs-r31 合进来后会变小，不算错。
11. 没覆盖：真的 Shopify 店；真的 WooCommerce（用 11.4.2 试过插件，程序不在这里）；订单导出插件的界面；真实的几周（事件一次补发）；compare-bundles 和小店两个货架（试过，程序没有重写）；`docker run` 的升级；50,000 人只给清单的一轮。
12. 抽样：列表最多 3,000 位顾客，Shopify 签名请求 1,000 位，Shopify 的 item page 1,500 页。

