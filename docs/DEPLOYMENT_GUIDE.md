# Deployment guide

## Local demo

Set up the Python environment and start Uvicorn on `127.0.0.1:8001` with `start.bat`, `start.ps1`, or the direct command in [README](../README.md). Verify `/health`, `/api/database/health`, and `/api/auth/status` first. Keep the MySQL database local and provision disposable demo accounts before presenting.

## Authorized ngrok configuration

Use the existing registered HTTPS domain and the installed agent's authorized configuration. In the shell that starts Uvicorn, set `KYC_COOKIE_SECURE=1` for an HTTPS-only demo and restart the app. In a second terminal, connect the public domain to Uvicorn using your configured address.

```powershell
ngrok http 8001 --url https://YOUR_CONFIGURED_NGROK_DOMAIN --inspect=false
```

Use your domain from the ngrok dashboard. If your existing setup uses a named tunnel, continue to use its configured start command with request inspection disabled for account traffic. Keep token storage in the authorized ngrok agent configuration. For an HTTPS proxy that connects locally, Uvicorn's loopback proxy trust lets it read the forwarded scheme. Keep proxy trust scoped to the actual proxy. [ngrok CLI reference](https://ngrok.com/docs/gateway/agent/cli)

Open the same public origin for the website, Swagger, and API. To verify a deployment, check HTTPS, health and account readiness, then sign in with a disposable account and submit one request in each module. Set the Postman `base_url` to the same HTTPS origin. Use a fresh browser session and test logout.

The public tunnel forwards the application port only. MySQL, browser debugging ports, credentials and database dumps stay private. Use ngrok access controls for a closed evaluation and restrict administrator use to authorized accounts. Use demo measurements and test identities on public demos. Under heavy concurrent prediction requests, run behind access controls or an edge rate limit sized for the host.

The local review did not open a public tunnel. See [test report](TEST_REPORT.md).
