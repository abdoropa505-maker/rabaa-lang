#!/bin/sh
# يجهّز مجلد النشر: sh site/build.sh  (أو: python3 site/build.py)
set -e
exec python3 "$(dirname "$0")/build.py"
