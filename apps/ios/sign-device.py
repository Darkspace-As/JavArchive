"""Manual signing on a disposable GitHub-hosted Apple runner. Never publish to a store."""
import base64
import datetime
import hashlib
import json
import os
import plistlib
import re
import secrets
import shlex
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from verify_ipa import BUNDLE, TARGET, check_profile, require, verify


def plan(profile, identities, now):
    team, = profile["TeamIdentifier"]
    prefix, = profile["ApplicationIdentifierPrefix"]
    require(re.fullmatch("[A-Z0-9]{10}", team), "Invalid Apple team ID")
    app_id = prefix + "." + BUNDLE
    check_profile(profile, {"com.apple.developer.team-identifier": team,
                            "application-identifier": app_id}, now)
    require("iOS" in profile.get("Platform", []), "Not an iOS provisioning profile")
    allowed = {
        hashlib.sha1(der, usedforsecurity=False).hexdigest().upper()
        for der in profile["DeveloperCertificates"]
    }
    usable = allowed & set(re.findall(r"\b[A-F0-9]{40}\b", identities.upper()))
    require(len(usable) == 1, "Expected one valid signing identity matching the profile")
    identity, = usable
    method = "debugging" if profile["Entitlements"].get("get-task-allow") else "release-testing"
    return {
        "method": method,
        "teamID": team,
        "signingCertificate": identity,
        "signingStyle": "manual",
        "destination": "export",
        "provisioningProfiles": {BUNDLE: str(uuid.UUID(profile["UUID"])).upper()},
    }


def run(*command, capture=False, quiet=False):
    # Avoid including arguments (which can contain credentials) in exception messages.
    result = subprocess.run(command, stdout=subprocess.PIPE if capture else
                            (subprocess.DEVNULL if quiet else None),
                            stderr=subprocess.DEVNULL if quiet else None)
    if result.returncode:
        raise ValueError(f"{command[0]} failed with exit code {result.returncode}")
    return result.stdout


def build(directory, chain):
    cert = directory / "identity.p12"
    source = directory / "app.mobileprovision"
    cert.write_bytes(base64.b64decode(os.environ.pop("IOS_P12_BASE64"), validate=True))
    source.write_bytes(base64.b64decode(os.environ.pop("IOS_PROFILE_BASE64"), validate=True))
    password = os.environ.pop("IOS_P12_PASSWORD", "")
    key = secrets.token_hex(32)
    run("security", "create-keychain", "-p", key, chain, quiet=True)
    run("security", "set-keychain-settings", "-lut", "3600", chain, quiet=True)
    run("security", "unlock-keychain", "-p", key, chain, quiet=True)
    run("security", "import", cert, "-k", chain, "-P", password, "-T", "/usr/bin/codesign",
        "-T", "/usr/bin/security", quiet=True)
    cert.unlink()
    run("security", "set-key-partition-list", "-S", "apple-tool:,apple:", "-s", "-k", key,
        chain, quiet=True)
    run("security", "list-keychains", "-d", "user", "-s", chain)
    profile = plistlib.loads(run("security", "cms", "-D", "-i", source, capture=True))
    identities = run("security", "find-identity", "-v", "-p", "codesigning", chain,
                     capture=True).decode()
    options = plan(profile, identities, datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))
    identifier = options["provisioningProfiles"][BUNDLE]
    for value in (identifier, options["teamID"], options["signingCertificate"]):
        print(f"::add-mask::{value}", flush=True)
    path = Path.home() / "Library/Developer/Xcode/UserData/Provisioning Profiles"
    path.mkdir(parents=True, exist_ok=True)
    installed = path / (identifier + ".mobileprovision")
    archive = directory / "JavArchive.xcarchive"
    export = directory / "export"
    config = directory / "ExportOptions.plist"
    config.write_bytes(plistlib.dumps(options))
    # Never replace a pre-installed profile.
    with installed.open("xb") as dest:
        dest.write(source.read_bytes())
    try:
        run("xcodebuild", "-project", TARGET + ".xcodeproj", "-scheme", TARGET,
            "-configuration", "Release", "-destination", "generic/platform=iOS",
            "-archivePath", archive, "-quiet", "CODE_SIGN_STYLE=Manual",
            "DEVELOPMENT_TEAM=" + options["teamID"],
            "CODE_SIGN_IDENTITY=" + options["signingCertificate"],
            "PROVISIONING_PROFILE_SPECIFIER=" + identifier, "archive")
        run("xcodebuild", "-exportArchive", "-archivePath", archive, "-exportPath", export,
            "-exportOptionsPlist", config, "-quiet")
        packages = list(export.glob("*.ipa"))
        require(len(packages) == 1, "Expected a single exported IPA")
        verify(packages[0], signed=True)
        sha = os.environ["GITHUB_SHA"]
        require(re.fullmatch("[a-f0-9]{40}", sha), "Invalid build reference")
        out = Path("device-build", sha, "signed")
        out.mkdir(parents=True, exist_ok=False)
        name = f"JavArchive-{sha}-signed.ipa"
        data = packages[0].read_bytes()
        (out / name).write_bytes(data)
        (out / "sha256.txt").write_text(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        (out / "environment.txt").write_bytes(
            (sha + "\n" + options["method"] + "\n").encode() +
            run("xcodebuild", "-version", capture=True) +
            run("xcrun", "--sdk", "iphoneos", "--show-sdk-version", capture=True)
        )
    finally:
        installed.unlink(missing_ok=True)


def main():
    require(sys.platform == "darwin" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch", "Manual hosted Mac job only")
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parent)
    require(os.getenv("IOS_P12_BASE64") and os.getenv("IOS_PROFILE_BASE64"),
            "Missing signing secrets")
    original = shlex.split(run("security", "list-keychains", "-d", "user", capture=True).decode())
    with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as temp:
        directory = Path(temp)
        chain = directory / "JaBuild.keychain-db"
        try:
            build(directory, chain)
        finally:
            try:
                run("security", "list-keychains", "-d", "user", "-s", *original)
            finally:
                if chain.exists():
                    run("security", "delete-keychain", chain, quiet=True)


def check_local_profile():
    data = json.load(sys.stdin)
    profile = plistlib.loads(base64.b64decode(data["profile"], validate=True))
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    options = plan(profile, data["fingerprint"], now)
    count = len(set(profile["ProvisionedDevices"]))
    print("Profile matches the signing identity and app.")
    print("Export method", options["method"], "registered devices", count,
          "profile expires", profile["ExpirationDate"].date())
    if count < 2:
        print("Both iPhone and iPad cannot be covered by this device list.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-profile"]:
        check_local_profile()
    else:
        main()
