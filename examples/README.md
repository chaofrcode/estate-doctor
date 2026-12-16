# Examples / 示例

`demo.json` checks one public endpoint, so it runs anywhere:

```bash
python3 estate_doctor.py -c examples/demo.json
```

Real output (2026-12-15, timings will differ):

```
[OK  ] tcp  https: example.com:443 open in 4ms
[OK  ] http homepage: https://example.com -> 200 in 254ms

All checks passed.
```

Same run as JSON, for cron logs:

```bash
python3 estate_doctor.py -c examples/demo.json --json
```

```json
{
  "ok": true,
  "checks": [
    {
      "name": "https",
      "kind": "tcp",
      "ok": true,
      "detail": "example.com:443 open in 3ms"
    },
    {
      "name": "homepage",
      "kind": "http",
      "ok": true,
      "detail": "https://example.com -> 200 in 220ms"
    }
  ]
}
```

For your own stack, copy `../estate.example.json` to `estate.json`,
fill in your hosts/domains, and add `"tls": ["your-domain"]` plus
`"exit_ip": true` to also watch certificate expiry and exit IP.
