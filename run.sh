#!/bin/sh
set -eu
module="$1"
shift
exec python3 -m "src.$module" "$@"
