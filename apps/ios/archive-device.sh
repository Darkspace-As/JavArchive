#!/usr/bin/env bash
# Local development signing only. No App Store upload and no credential imports.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
team=${DEVELOPMENT_TEAM:?Set DEVELOPMENT_TEAM to your Apple team ID}
[[ "$team" =~ ^[A-Z0-9]{10}$ ]] || { echo "Invalid team ID" >&2; exit 2; }
bundle=com.darkspace.javarchive.privatejournal
sha=$(git rev-parse HEAD)
out="$PWD/device-build/$sha-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$out"
exec > >(tee "$out/build.log") 2>&1
echo "$sha"
git status --short --untracked-files=no
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
xcodegen generate
archive="$out/JavArchive.xcarchive"
args=()
if [[ "${ALLOW_PROVISIONING_UPDATES:-0}" == 1 ]]; then
    args+=(-allowProvisioningUpdates)
fi
xcodebuild -project JavArchiveJournal.xcodeproj -scheme JavArchiveJournal \
    -configuration Release -destination 'generic/platform=iOS' \
    -archivePath "$archive" -resultBundlePath "$out/archive.xcresult" \
    DEVELOPMENT_TEAM="$team" CODE_SIGN_STYLE=Automatic ${args[@]+"${args[@]}"} archive
app="$archive/Products/Applications/JavArchiveJournal.app"
[[ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")" == "$bundle" ]]
codesign --verify --deep --strict "$app"
cat > "$out/ExportOptions.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>method</key><string>debugging</string>
<key>destination</key><string>export</string>
<key>teamID</key><string>$team</string>
<key>signingStyle</key><string>automatic</string>
</dict></plist>
EOF
xcodebuild -exportArchive -archivePath "$archive" -exportPath "$out/export" \
    -exportOptionsPlist "$out/ExportOptions.plist" ${args[@]+"${args[@]}"}
ipa=("$out"/export/*.ipa)
[[ ${#ipa[@]} == 1 && -s "${ipa[0]}" ]]
python3 verify_ipa.py signed "${ipa[0]}"
shasum -a 256 "${ipa[0]}" | tee "$out/sha256.txt"
echo "Development IPA exported. No device modified."
