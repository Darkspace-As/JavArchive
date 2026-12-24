#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Create only disposable devices. Never select or erase an existing simulator.
runtime=$(xcrun simctl list runtimes -j | python3 -c '
import json, sys
ios = [r for r in json.load(sys.stdin)["runtimes"] if r["isAvailable"]
       and r["name"].startswith("iOS ") and int(r["version"].split(".")[0]) >= 17]
if not ios:
    raise SystemExit("Install an iOS simulator runtime in Xcode first")
print(max(ios, key=lambda r: tuple(map(int,r["version"].split("."))))["identifier"])')
for family in iPhone iPad; do
    kind=$(xcrun simctl list devicetypes -j | python3 -c '
import json, sys
devices = [d for d in json.load(sys.stdin)["devicetypes"] if d.get("productFamily") == sys.argv[1]]
version = tuple(map(int, sys.argv[2].split("iOS-")[-1].split("-")))
number = (version[0] << 16) + ((version[1] if len(version)>1 else 0) << 8)
print(next(d["identifier"] for d in devices
           if d.get("minRuntimeVersion",0) <= number <= d.get("maxRuntimeVersion",4294967295)))
' "$family" "$runtime")
    device=$(xcrun simctl create "JavArchive-$family-$$" "$kind" "$runtime")
    [[ "$device" =~ ^[A-Fa-f0-9-]{36}$ ]] || exit 1
    trap 'xcrun simctl delete "$device"' EXIT
    result=()
    if [[ -n "${EVIDENCE:-}" ]]; then
        result+=(-resultBundlePath "$EVIDENCE/$family.xcresult")
    fi
    xcodebuild test -project JavArchiveJournal.xcodeproj -scheme JavArchiveJournal \
        -destination "platform=iOS Simulator,id=$device" -parallel-testing-enabled NO ${result[@]+"${result[@]}"}
    xcrun simctl delete "$device"
    trap - EXIT
done
