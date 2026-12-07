# Local and ngrok demonstration

1. Start the local server from the project directory with `.\start.ps1`. Check `http://127.0.0.1:8001/health` and the storage message after a prediction.
2. In a second PowerShell terminal, use your existing authorized ngrok configuration. Replace the domain below with your assigned domain.

```powershell
ngrok http 8001 --url https://YOUR_CONFIGURED_NGROK_DOMAIN --inspect=false
```

3. Open the public HTTPS origin. Both forms, the catalogue, Insights, histories and Swagger use the same host. Set the Postman collection's base_url to that origin.
4. Stop the tunnel with Ctrl+C when the demonstration ends. The tunnel forwards port 8001. Keep MySQL bound to loopback. See [MySQL setup](MYSQL_SETUP.md) for the serving user's grants.
