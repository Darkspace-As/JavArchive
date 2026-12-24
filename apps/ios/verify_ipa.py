"""Inspect a locally built IPA before offering it as an iPhone/iPad artifact."""
import argparse
import datetime
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path

BUNDLE = "com.darkspace.javarchive.privatejournal"
TARGET = "JavArchiveJournal"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_info(info):
    require(info.get("CFBundleIdentifier") == BUNDLE, "Unexpected app identifier")
    require(info.get("CFBundleExecutable") == TARGET, "Unexpected executable")
    require(info.get("CFBundlePackageType") == "APPL", "Expected an application")
    require(info.get("DTPlatformName") == "iphoneos", "Expected a device SDK")
    require(info.get("CFBundleSupportedPlatforms") == ["iPhoneOS"], "Wrong target platform")
    require(set(info.get("UIDeviceFamily", [])) == {1, 2}, "Both iPhone and iPad required")


def check_platform(build):
    platforms = re.findall(r"(?m)^[ \t]*PLATFORM[ \t]+(\S+)", build.upper())
    require(platforms == ["IOS"], "Expected an arm64 iOS device executable")


def check_profile(profile, entitlements, now):
    require(profile["ExpirationDate"] > now, "Provisioning profile has expired")
    require(profile.get("ProvisionedDevices"), "No registered devices in profile")
    team = entitlements.get("com.apple.developer.team-identifier")
    require(team and team in profile["TeamIdentifier"], "Team mismatch")
    app_id = entitlements.get("application-identifier")
    allowed = profile["Entitlements"]["application-identifier"]
    require(app_id in {prefix + "." + BUNDLE for prefix in profile["ApplicationIdentifierPrefix"]},
            "Signing identifier mismatch")
    require(allowed == app_id or (allowed.endswith(".*") and app_id.startswith(allowed[:-1])),
            "Profile does not cover this application")


def output(*cmd):
    return subprocess.check_output(cmd)


def verify(ipa, signed):
    require(ipa.is_file() and ipa.suffix == ".ipa", "Missing IPA")
    with tempfile.TemporaryDirectory() as directory:
        output("ditto", "-x", "-k", str(ipa), directory)
        payload = Path(directory, "Payload")
        app = payload / (TARGET + ".app")
        require(list(payload.glob("*.app")) == [app], "Expected one JavArchive app")
        check_info(plistlib.loads((app / "Info.plist").read_bytes()))
        binary = str(app / TARGET)
        output("xcrun", "lipo", binary, "-verify_arch", "arm64")
        check_platform(output("xcrun", "vtool", "-arch", "arm64", "-show-build", binary).decode())
        profile = app / "embedded.mobileprovision"
        if signed:
            output("codesign", "--verify", "--deep", "--strict", str(app))
            decoded = plistlib.loads(output("security", "cms", "-D", "-i", str(profile)))
            entitlements = plistlib.loads(output("codesign", "-d", "--entitlements", "-", str(app)))
            check_profile(decoded, entitlements, datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))
        else:
            require(not profile.exists(), "Unexpected profile in unsigned package")
    print("Verified iPhoneOS arm64, bundle identifier, iPhone/iPad support and package type.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("signing", choices=("signed", "unsigned"))
    parser.add_argument("ipa", type=Path)
    args = parser.parse_args()
    verify(args.ipa, args.signing == "signed")
