# estate-doctor 🩺

[![CI](https://github.com/chaofrcode/estate-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/chaofrcode/estate-doctor/actions/workflows/ci.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

> 一条命令检查你的自建服务器健不健康：端口通不通、网站打不打得开、证书还有几天到期、出口 IP 在哪。
>
> One command to check whether your self-hosted stack is healthy: ports, HTTP, TLS expiry and exit IP.

**快速开始 / Quick start**（Python 3.9+，零依赖 / zero dependencies）：

```bash
git clone https://github.com/chaofrcode/estate-doctor.git && cd estate-doctor && cp estate.example.json estate.json && python3 estate_doctor.py
```

---

One-command health check for a small self-hosted stack — the companion
tool to my [150 RMB Digital Real Estate](https://github.com/chaofrcode/150rmb-digital-estate)
setup (Xray + Caddy + Python on a budget VPS).

Zero dependencies: Python 3.9+ standard library only.

## What it checks

- **TCP ports** — is SSH / Xray / Caddy actually listening?
- **HTTP(S) endpoints** — status code and response time
- **TLS certificates** — days until expiry (warns under 14 days)
- **Exit IP** — public IP, location, ISP and ASN, so you can confirm
  your traffic really leaves from where you think it does

## Usage

```bash
git clone https://github.com/chaofrcode/estate-doctor.git
cd estate-doctor
cp estate.example.json estate.json   # edit to your hosts/domains
python3 estate_doctor.py
```

Example output:

```
[OK  ] tcp  ssh: 127.0.0.1:22 open in 3ms
[OK  ] tcp  xray/vless: 127.0.0.1:443 open in 2ms
[OK  ] http homepage: https://example.com -> 200 in 84ms
[OK  ] tls  example.com: cert expires in 61 days (2027-02-12)
[OK  ] ip   exit ip: 203.0.113.7 · United States Los Angeles · Example ISP (ASN 64500)

All checks passed.
```

Exit code is `0` when everything passes and `1` otherwise, so it drops
straight into cron or a systemd timer:

```cron
*/15 * * * * cd /opt/estate-doctor && python3 estate_doctor.py --json >> /var/log/estate-doctor.log
```

## Config

`estate.json` (see `estate.example.json`):

| Key       | Meaning                                            |
|-----------|----------------------------------------------------|
| `tcp`     | list of `{name, host, port}`                       |
| `http`    | list of `{name, url, expect}` (allowed status codes) |
| `tls`     | list of domains to check certificate expiry for    |
| `exit_ip` | `true`/`false` — look up public exit IP via ip.sb  |
| `timeout` | per-check timeout in seconds                       |

## Roadmap

- [ ] Telegram / webhook alert when a check flips to FAIL
- [ ] Service state via `systemctl is-active` for local units
- [ ] Latency history + tiny sparkline report

## License

MIT
