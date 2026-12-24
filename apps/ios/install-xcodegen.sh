#!/usr/bin/env bash
# Upstream universal binary for the two macOS runner architectures.
set -euo pipefail
version=2.49.1
sha256=ff0f326038509375ba0406181d6c3c395250c0a451e0a4cf4e7f918a6ee27529
root=$(mktemp -d "${RUNNER_TEMP:?}/ja-xcodegen.XXXXXXXX")
cd "$root"
curl --fail --location --silent --show-error --retry 2 --max-time 120 \
    "https://github.com/yonaskolb/XcodeGen/releases/download/$version/xcodegen.artifactbundle.zip" \
    -o bundle.zip
echo "$sha256  bundle.zip" | shasum -a 256 -c -
ditto -x -k bundle.zip .
bin="$root/xcodegen.artifactbundle/xcodegen-$version-macosx/bin"
chmod +x "$bin/xcodegen"
"$bin/xcodegen" --version
echo "$bin" >> "$GITHUB_PATH"
