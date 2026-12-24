#!/usr/bin/env bash
# Compile for physical devices. No signing credentials are read by this job.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [[ $(uname -s) != Darwin ]] || ! command -v xcodebuild >/dev/null; then
    echo "Device IPA requires macOS and Xcode with the iPhoneOS SDK." >&2
    exit 2
fi
sha=$(git rev-parse HEAD)
output="$PWD/device-build/$sha/unsigned"
mkdir -p "$output"
work=$(mktemp -d "$output/work.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
{
    echo "commit $sha"
    xcodebuild -version
    xcrun --sdk iphoneos --show-sdk-version
    xcodegen --version
} | tee "$output/environment.txt"
xcodegen generate
xcodebuild -project JavArchiveJournal.xcodeproj -scheme JavArchiveJournal \
    -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
    -derivedDataPath "$work/DerivedData" \
    CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO \
    ARCHS=arm64 ONLY_ACTIVE_ARCH=NO build 2>&1 | tee "$output/build.log" | \
    awk '/: (error|warning):|^error:|^\*\* BUILD|^The following build commands failed/'
app="$work/DerivedData/Build/Products/Release-iphoneos/JavArchiveJournal.app"
test -x "$app/JavArchiveJournal"
mkdir "$work/Payload"
ditto --norsrc "$app" "$work/Payload/JavArchiveJournal.app"
name="JavArchive-$sha-unsigned.ipa"
ditto -c -k --norsrc --keepParent "$work/Payload" "$work/$name"
python3 verify_ipa.py unsigned "$work/$name"
mv "$work/$name" "$output/$name"
(cd "$output" && shasum -a 256 "$name" | tee sha256.txt)
echo "Unsigned device IPA verified. Apple signing is still required for installation."
