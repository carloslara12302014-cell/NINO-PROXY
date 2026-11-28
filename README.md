# NINO Proxy

## Open the app

[Open NINO Proxy](https://carloslara12302014-cell.github.io/NINO-PROXY/)

## GitHub Pages interface

The static interface is available from `index.html`. It includes a search/URL
bar and popular-site tiles inspired by the reference design.

A small forward proxy for HTTP and HTTPS traffic. By default it listens only on
localhost and blocks private, loopback, and link-local destination addresses.

## Run

```powershell
python proxy.py
```

The proxy listens at `http://127.0.0.1:8080`.

## Test

PowerShell:

```powershell
curl.exe --proxy http://127.0.0.1:8080 http://example.com
```

## Options

```powershell
python proxy.py --host 127.0.0.1 --port 8080
```

Keep the host as `127.0.0.1` unless you intentionally want to expose the proxy.
