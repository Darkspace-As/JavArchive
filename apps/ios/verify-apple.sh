#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
xcodebuild -version
swift test
xcodegen generate
xcodebuild -project JavArchiveJournal.xcodeproj -scheme JavArchiveJournal \
  -destination 'generic/platform=iOS Simulator' -configuration Debug \
  CODE_SIGNING_ALLOWED=NO build
