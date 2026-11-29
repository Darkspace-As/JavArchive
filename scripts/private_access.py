"""Validate the explicit private HTTPS profile without deploying or printing secrets."""
import ipaddress
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NETWORKS = tuple(ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10",
))


def settings(env):
    host = env.get("PRIVATE_TLS_HOST", "")
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2 or
            any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p)
                for p in labels) or not re.search(r"[a-z]", labels[-1])):
        raise ValueError("PRIVATE_TLS_HOST must be an exact lowercase DNS name")
    ip = ipaddress.IPv4Address(env.get("PRIVATE_TLS_BIND", "127.0.0.1"))
    if not any(ip in n for n in NETWORKS):
        raise ValueError("Bind only to loopback, RFC1918 or authorized CGNAT/VPN IPv4")
    port = int(env.get("PRIVATE_TLS_PORT", "8443"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid TLS port")
    directory = Path(env.get("PRIVATE_TLS_DIR", ""))
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError("Use an existing absolute certificate directory")
    cert, key = directory / "cert.pem", directory / "key.pem"
    if any(p.is_symlink() or not p.is_file() for p in (cert, key)):
        raise ValueError("Require regular cert.pem and key.pem")
    if key.stat().st_mode & 0o077:
        raise ValueError("Private key must not be readable by group or others")
    return host, str(ip), port, cert, key


def check(env=os.environ):
    host, bind, port, cert, key = settings(env)
    def command(*args):
        return subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=15)
    command("openssl", "x509", "-in", str(cert), "-noout", "-checkend", "86400")
    # OpenSSL -checkhost can print a mismatch with exit code zero: check output.
    if b"does match certificate" not in command(
            "openssl", "x509", "-in", str(cert), "-noout", "-checkhost", host):
        raise ValueError("Certificate hostname does not match")
    cert_pub = command("openssl", "x509", "-in", str(cert), "-noout", "-pubkey")
    key_pub = command("openssl", "pkey", "-in", str(key), "-passin", "pass:", "-pubout")
    if cert_pub != key_pub:
        raise ValueError("Certificate and key do not match")
    subprocess.run(["docker", "compose", "-f", "compose.yaml", "-f",
                    "compose.private-https.yaml", "config", "--quiet"], cwd=ROOT,
                   env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   check=True, timeout=30)
    print(f"Configuration validated: https://{host}:{port} via {bind}")
    print("No service deployed. Verify firewall, VPN membership and client certificate trust separately.")


if __name__ == "__main__":
    try:
        check()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit("Private HTTPS preflight failed: " + type(exc).__name__) from None
