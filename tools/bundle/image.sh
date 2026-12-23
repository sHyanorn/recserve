#!/bin/sh
# The entry point of the image of the bundle tools. It runs split.py, build.py
# or verify.py as the owner of /data, the directory mounted there, so that the
# files belong to whoever ran docker (D096).
case ${1:-} in
split | build | verify) ;;
*)
  echo 'usage: docker run --rm -v "$PWD:/data" IMAGE split CSV DATA | build DATA OUT | verify BUNDLE_DIR; -h after one of them gives its options' >&2
  exit 2
  ;;
esac
tool=$1
shift
set -- python "/opt/recserve/$tool.py" "$@"
if [ "$(id -u)" = 0 ]; then
  set -- setpriv --reuid "$(stat -c %u /data)" --regid "$(stat -c %g /data)" --clear-groups "$@"
fi
exec "$@"
