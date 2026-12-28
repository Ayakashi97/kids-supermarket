#!/bin/sh
# release-notes.sh v2.1.0 https://github.com/owner/repo
# Prints the topmost section of CHANGELOG.md, if the tag belongs to it
set -eu
tag=$1 repo=$2
version=$("$(dirname "$0")/version.sh")
case $tag in
    "v$version-"*) ;;
    "v$version") ! grep -F "## [$version]" CHANGELOG.md | grep -q unveröffentlicht || { echo "CHANGELOG.md has no date for $version yet" >&2; exit 1; } ;;
    *) echo "The tag is $tag, but CHANGELOG.md starts with $version" >&2; exit 1 ;;
esac
awk '/^## \[/ { n++; next } n == 1' CHANGELOG.md | sed "s|](docs/|]($repo/blob/$tag/docs/|g"
