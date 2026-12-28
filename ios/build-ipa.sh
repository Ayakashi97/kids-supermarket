#!/bin/sh
# Builds ios/kinder-supermarkt.ipa without a signature. Whoever installs it signs it
# The release passes the version: build-ipa.sh MARKETING_VERSION=2.1.0 CURRENT_PROJECT_VERSION=20100
set -e
cd "$(dirname "$0")"
rm -rf build
xcodebuild -quiet -project Supermarkt.xcodeproj -scheme Supermarkt -configuration Release -destination 'generic/platform=iOS' \
    -derivedDataPath build/derived CODE_SIGNING_ALLOWED=NO "$@" build 2>&1 | { grep "error:" || true; }
mkdir -p build/Payload
cp -R build/derived/Build/Products/Release-iphoneos/Supermarkt.app build/Payload/
rm -f kinder-supermarkt.ipa
(cd build && zip -qry -X ../kinder-supermarkt.ipa Payload)
rm -rf build
ls -l kinder-supermarkt.ipa
