#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
sha=$(git rev-parse HEAD)
export EVIDENCE="$PWD/apple-results/$sha-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$EVIDENCE"
{
    echo "$sha"
    git status --short --untracked-files=no
    xcodebuild -version
    xcrun --sdk iphonesimulator --show-sdk-version
    swift --version
    xcodegen --version
} | tee "$EVIDENCE/environment.txt"
bash verify-apple.sh 2>&1 | tee "$EVIDENCE/build.log"
bash test-simulators.sh 2>&1 | tee "$EVIDENCE/tests.log"
