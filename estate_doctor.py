#!/usr/bin/env python3
"""estate-doctor — health checks for a small self-hosted stack.

Checks, with zero third-party dependencies (Python 3.9+ stdlib only):
  * TCP reachability of host:port targets (e.g. Xray, Caddy, SSH)
  * HTTP(S) endpoints: status code + response time
  * TLS certificate expiry for domains
  * Public exit IP and basic geo/ASN info (optional, via ip.sb)

Usage:
    python3 estate_doctor.py                # uses ./estate.json if present
    python3 estate_doctor.py -c my.json     # custom config
    python3 estate_doctor.py --json         # machine-readable output
    python3 estate_doctor.py --demo         # fake data, no network

Exit code 0 when every check passes, 1 otherwise — cron/systemd friendly.
"""

from __future__ import annotations

import argparse
import json
import socket
import ssl
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_CONFIG = {
    "tcp": [
        {"name": "ssh", "host": "127.0.0.1", "port": 22},
        {"name": "https/caddy", "host": "127.0.0.1", "port": 443},
    ],
    "http": [
        {"name": "local caddy", "url": "http://127.0.0.1", "expect": [200, 301, 302, 404]},
    ],
    "tls": [],
    "exit_ip": True,
    "timeout": 5,
}


def check_tcp(name: str, host: str, port: int, timeout: float) -> dict:
    start = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            ms = (time.monotonic() - start) * 1000
            return {"name": name, "kind": "tcp", "ok": True,
                    "detail": f"{host}:{port} open in {ms:.0f}ms"}
    except OSError as exc:
        return {"name": name, "kind": "tcp", "ok": False,
                "detail": f"{host}:{port} unreachable ({exc.strerror or exc})"}


def check_http(name: str, url: str, expect: list[int], timeout: float) -> dict:
    start = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "estate-doctor/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code = resp.status
    except urllib.error.HTTPError as exc:
        code = exc.code
    except Exception as exc:  # DNS, TLS, timeout, refused...
        return {"name": name, "kind": "http", "ok": False,
                "detail": f"{url} failed ({exc})"}
    ms = (time.monotonic() - start) * 1000
    ok = code in expect
    return {"name": name, "kind": "http", "ok": ok,
            "detail": f"{url} -> {code} in {ms:.0f}ms" + ("" if ok else f" (expected {expect})")}


def check_tls(domain: str, timeout: float, warn_days: int = 14) -> dict:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((domain, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as tls:
                cert = tls.getpeercert()
        expires = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        expires = expires.replace(tzinfo=timezone.utc)
        days = (expires - datetime.now(timezone.utc)).days
        ok = days > warn_days
        return {"name": domain, "kind": "tls", "ok": ok,
                "detail": f"cert expires in {days} days ({expires.date()})"}
    except Exception as exc:
        return {"name": domain, "kind": "tls", "ok": False,
                "detail": f"cert check failed ({exc})"}


def check_exit_ip(timeout: float) -> dict:
    try:
        req = urllib.request.Request("https://api.ip.sb/geoip",
                                     headers={"User-Agent": "estate-doctor/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        detail = (f"{data.get('ip')} · {data.get('country')} {data.get('city')} · "
                  f"{data.get('isp')} (ASN {data.get('asn')})")
        return {"name": "exit ip", "kind": "ip", "ok": True, "detail": detail}
    except Exception as exc:
        return {"name": "exit ip", "kind": "ip", "ok": False,
                "detail": f"lookup failed ({exc})"}


DEMO_RESULTS = [
    {"name": "ssh", "kind": "tcp", "ok": True,
     "detail": "127.0.0.1:22 open in 3ms"},
    {"name": "xray/vless", "kind": "tcp", "ok": True,
     "detail": "127.0.0.1:443 open in 2ms"},
    {"name": "homepage", "kind": "http", "ok": True,
     "detail": "https://example.com -> 200 in 84ms"},
    {"name": "example.com", "kind": "tls", "ok": True,
     "detail": "cert expires in 61 days (2027-02-12)"},
    {"name": "exit ip", "kind": "ip", "ok": True,
     "detail": "203.0.113.7 · United States Los Angeles · Example ISP (ASN 64500)"},
]


def run(config: dict) -> list[dict]:
    timeout = float(config.get("timeout", 5))
    results: list[dict] = []
    for item in config.get("tcp", []):
        results.append(check_tcp(item["name"], item["host"], int(item["port"]), timeout))
    for item in config.get("http", []):
        results.append(check_http(item["name"], item["url"],
                                  item.get("expect", [200]), timeout))
    for domain in config.get("tls", []):
        results.append(check_tls(domain, timeout))
    if config.get("exit_ip", True):
        results.append(check_exit_ip(timeout))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        epilog="Example: python3 estate_doctor.py -c estate.json --json  "
               "(exit 0 = all checks passed, 1 = something failed)")
    parser.add_argument("-c", "--config", default="estate.json",
                        help="config file (default: estate.json, built-in defaults if absent)")
    parser.add_argument("--json", action="store_true",
                        help="output JSON instead of text (cron/log friendly)")
    parser.add_argument("--demo", action="store_true",
                        help="print fake results, no config or network needed")
    args = parser.parse_args()

    if args.demo:
        results = [dict(r) for r in DEMO_RESULTS]
        if not args.json:
            print("DEMO MODE - fake data, no network")
    else:
        path = Path(args.config)
        config = json.loads(path.read_text(encoding="utf-8")) if path.exists() else DEFAULT_CONFIG
        results = run(config)
    all_ok = all(r["ok"] for r in results)

    if args.json:
        print(json.dumps({"ok": all_ok, "checks": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            mark = "OK  " if r["ok"] else "FAIL"
            print(f"[{mark}] {r['kind']:4} {r['name']}: {r['detail']}")
        print(f"\n{'All checks passed.' if all_ok else 'Some checks FAILED.'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
