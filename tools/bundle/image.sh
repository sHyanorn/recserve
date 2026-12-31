#!/bin/sh
# The entry point of the image of the bundle tools. It runs shopify.py, split.py,
# build.py, verify.py, compare_bundles.py or mail.py as the owner of /data, the directory mounted
# there, so that the files belong to whoever ran docker (D096).
case ${1:-} in
shopify | split | build | verify | compare-bundles | mail) ;;
*)
  echo 'usage: docker run --rm -v "$PWD:/data" IMAGE shopify ORDERS PRODUCTS OUT | split CSV DATA | build DATA OUT | verify BUNDLE_DIR | compare-bundles DATA A [B] | mail CONTACTS PRODUCTS SHOP OUT; -h after one of them gives its options' >&2
  exit 2
  ;;
esac
tool=$(echo "$1" | tr - _)
shift
set -- python "/opt/recserve/$tool.py" "$@"
if [ "$(id -u)" = 0 ]; then
  set -- setpriv --reuid "$(stat -c %u /data)" --regid "$(stat -c %g /data)" --clear-groups "$@"
fi
exec "$@"
