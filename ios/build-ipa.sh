#!/bin/sh
# Builds ios/kinder-supermarkt.ipa without a signature. Whoever installs it signs it
set -e
cd "$(dirname "$0")"
rm -rf build
version=$(../.github/version.sh)
xcodebuild -quiet -project Supermarkt.xcodeproj -scheme Supermarkt -configuration Release -destination 'generic/platform=iOS' \
    -derivedDataPath build/derived CODE_SIGNING_ALLOWED=NO \
    MARKETING_VERSION="$version" CURRENT_PROJECT_VERSION="$(../.github/version.sh code)" build 2>&1 | { grep "error:" || true; }
mkdir -p build/Payload
cp -R build/derived/Build/Products/Release-iphoneos/Supermarkt.app build/Payload/
rm -f kinder-supermarkt.ipa
(cd build && zip -qry -X ../kinder-supermarkt.ipa Payload)
rm -rf build
ls -l kinder-supermarkt.ipa
