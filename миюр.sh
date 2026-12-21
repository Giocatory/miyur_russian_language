#!/usr/bin/env sh
set -eu
КАТАЛОГ=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$КАТАЛОГ/bootstrap/main.py" "$@"
