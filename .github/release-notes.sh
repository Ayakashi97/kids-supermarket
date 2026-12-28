#!/bin/sh
# release-notes.sh v2.1.0 https://github.com/owner/repo
# Prints version, code and notes for $GITHUB_OUTPUT. The notes are the section of this version in CHANGELOG.md
set -eu
tag=$1 repo=$2
version=${tag#v}; version=${version%%-*}
echo "$version" | grep -Eqx '[0-9]+\.[0-9]{1,2}\.[0-9]{1,2}' || { echo "Not a version: $tag" >&2; exit 1; }

heading=$(grep -F "## [$version]" CHANGELOG.md) || { echo "CHANGELOG.md has no section for $version" >&2; exit 1; }
case $tag in
    *-*) ;;
    *) case $heading in *unveröffentlicht*) echo "CHANGELOG.md still says unveröffentlicht for $version" >&2; exit 1 ;; esac ;;
esac

echo "version=$version"
# Android and iOS only accept a higher number as an update: 2.1.0 becomes 20100
echo "code=$(echo "$version" | awk -F. '{ print $1 * 10000 + $2 * 100 + $3 }')"
echo "notes<<END_OF_NOTES"
awk -v start="## [$version]" 'index($0, "## [") == 1 { on = index($0, start) == 1; next } on' CHANGELOG.md |
    sed "s|](docs/|]($repo/blob/$tag/docs/|g"
echo "END_OF_NOTES"
