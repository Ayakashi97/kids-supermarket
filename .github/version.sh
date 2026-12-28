#!/bin/sh
# The version of everything here is the topmost one in CHANGELOG.md. "version.sh code" prints it as the number
# by which Android and iOS recognise an update: 2.1.0 becomes 20100
set -eu
version=$(sed -nE 's/^## \[([0-9]+\.[0-9]{1,2}\.[0-9]{1,2})\].*/\1/p' "$(dirname "$0")/../CHANGELOG.md" | head -1)
[ -n "$version" ] || { echo "No version in CHANGELOG.md" >&2; exit 1; }
if [ "${1:-}" = code ]; then echo "$version" | awk -F. '{ print $1 * 10000 + $2 * 100 + $3 }'; else echo "$version"; fi
