"""Check rejection cases with synthetic metadata. Never fabricate an app binary."""
import datetime
import hashlib
import runpy
import sys
from pathlib import Path

import pytest

ipa = runpy.run_path(str(Path(__file__).resolve().parents[2] / "apps/ios/verify_ipa.py"))


def test_device_and_family():
    info = {
        "CFBundleIdentifier": "com.darkspace.javarchive.privatejournal",
        "CFBundleExecutable": "JavArchiveJournal",
        "CFBundlePackageType": "APPL",
        "DTPlatformName": "iphoneos",
        "CFBundleSupportedPlatforms": ["iPhoneOS"],
        "UIDeviceFamily": [1, 2],
    }
    ipa["check_info"](info)
    for change in [
        {"CFBundleIdentifier": "changed"},
        {"CFBundleExecutable": "other"},
        {"DTPlatformName": "iphonesimulator"},
        {"CFBundleSupportedPlatforms": ["iPhoneSimulator"]},
        {"UIDeviceFamily": [1]},
    ]:
        with pytest.raises(ValueError):
            ipa["check_info"]({**info, **change})


def test_arm64_simulator_is_not_a_device():
    ipa["check_platform"]("cmd LC_BUILD_VERSION\n  platform IOS\n minos 17.0")
    for value in ["IOSSIMULATOR", "IOSMAC", "MACOS", "MACCATALYST", ""]:
        with pytest.raises(ValueError):
            ipa["check_platform"]("  platform " + value)


def test_signed_profile_must_match_and_have_devices():
    now = datetime.datetime(2026, 1, 1)
    identifier = "PREFIX1234.com.darkspace.javarchive.privatejournal"
    profile = {
        "ExpirationDate": now + datetime.timedelta(days=1),
        "ProvisionedDevices": ["test-device"],
        "TeamIdentifier": ["TEAM123456"],
        "ApplicationIdentifierPrefix": ["PREFIX1234"],
        "Entitlements": {"application-identifier": identifier},
    }
    entitlements = {
        "com.apple.developer.team-identifier": "TEAM123456",
        "application-identifier": identifier,
    }
    check = ipa["check_profile"]
    check(profile, entitlements, now)
    for change in [
        {"ExpirationDate": now},
        {"ProvisionedDevices": []},
        {"TeamIdentifier": ["DIFFERENT"]},
        {"ApplicationIdentifierPrefix": ["DIFFERENT"]},
        {"Entitlements": {"application-identifier": "other"}},
    ]:
        with pytest.raises(ValueError):
            check({**profile, **change}, entitlements, now)
    with pytest.raises(ValueError):
        check(profile, {**entitlements, "application-identifier": "other"}, now)


@pytest.mark.parametrize("development,method", [(False, "release-testing"), (True, "debugging")])
def test_match_only_one_registered_apple_identity(monkeypatch, development, method):
    directory = Path(__file__).resolve().parents[2] / "apps/ios"
    monkeypatch.syspath_prepend(str(directory))
    monkeypatch.delitem(sys.modules, "verify_ipa", raising=False)
    plan = runpy.run_path(str(directory / "sign-device.py"))["plan"]
    der = b"synthetic certificate data"
    fingerprint = hashlib.sha1(der, usedforsecurity=False).hexdigest().upper()
    now = datetime.datetime(2026, 1, 1)
    profile = {
        "TeamIdentifier": ["TEAM123456"],
        "ApplicationIdentifierPrefix": ["PREFIX1234"],
        "Platform": ["iOS"],
        "UUID": "30e91d98-d56d-47ce-853e-7e55e5bbcf92",
        "DeveloperCertificates": [der],
        "ExpirationDate": now + datetime.timedelta(days=1),
        "ProvisionedDevices": ["phone", "tablet"],
        "Entitlements": {
            "get-task-allow": development,
            "application-identifier": "PREFIX1234.*",
        },
    }
    opts = plan(profile, fingerprint, now)
    assert opts["method"] == method
    assert opts["signingCertificate"] == fingerprint
    assert opts["provisioningProfiles"][ipa["BUNDLE"]] == profile["UUID"].upper()
    with pytest.raises(ValueError):
        plan(profile, "F" * 40, now)
    with pytest.raises(ValueError):
        plan({**profile, "Platform": ["OSX"]}, fingerprint, now)
