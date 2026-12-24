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
# Host baseline only. Simulator/device footprint requires Instruments separately.
for shape in '100 0' '1000 16000' '100 200000' '200 200000'; do
    set -- $shape
    JA_CAPACITY_COUNT=$1 JA_COVER_BYTES=$2 swift test -c release --filter CapacityTests 2>&1 |
        tee -a "$EVIDENCE/mac-capacity.log"
done
bash test-simulators.sh 2>&1 | tee "$EVIDENCE/tests.log"
