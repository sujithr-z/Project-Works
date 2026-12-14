# Expose Crop Health locally with ngrok

This project uses ngrok Agent Configuration v3 to expose the FastAPI backend on port `8000` and the Farmer App on port `5173`. The Official Dashboard runs on port `5174` and is included as an optional endpoint in `ngrok.yml.example`.

## One-time setup

Install the current ngrok agent for your operating system, obtain an authtoken from the [ngrok dashboard](https://dashboard.ngrok.com/get-started/your-authtoken), and set it in the shell without committing it:

```powershell
$env:NGROK_AUTHTOKEN = "<your-ngrok-authtoken>"
```

On Linux/macOS:

```bash
export NGROK_AUTHTOKEN='<your-ngrok-authtoken>'
```

Copy `ngrok.yml.example` to `ngrok.yml`. Leave the endpoint `url` fields commented to receive temporary HTTPS addresses. If you have reserved domains, uncomment each relevant `url` and replace it with your assigned domain.

## Start the local services

From the repository root:

```bash
docker compose up -d postgres backend farmer-app official-dashboard
```

The local service addresses are:

| Service | Local address | Container port |
|---|---|---:|
| FastAPI | `http://localhost:8000` | `8000` |
| Farmer App | `http://localhost:5173` | `5173` |
| Official Dashboard | `http://localhost:5174` | `5174` |

## Start ngrok

From the repository root, using the example config:

```bash
ngrok start --config ./ngrok.yml.example crophealth-api crophealth-farmer
```

With a copied config:

```bash
ngrok start --config ./ngrok.yml crophealth-api crophealth-farmer
```

Use `ngrok config check --config ./ngrok.yml` before starting if you want to validate the YAML. The agent’s web inspection interface normally runs at `http://127.0.0.1:4040`.

## Remote browser API wiring

A remote browser cannot call `http://localhost:8000` on the developer machine. Set the public FastAPI URL before rebuilding the frontend containers. If your API endpoint is `https://api-your-subdomain.ngrok.app`, run:

```bash
export VITE_API_URL='https://api-your-subdomain.ngrok.app/api/v1'
export MEDIA_BASE_URL='https://api-your-subdomain.ngrok.app'
export CORS_ORIGINS='https://farmer-your-subdomain.ngrok.app,https://dashboard-your-subdomain.ngrok.app'
docker compose up -d --build backend farmer-app official-dashboard
```

For PowerShell:

```powershell
$env:VITE_API_URL = "https://api-your-subdomain.ngrok.app/api/v1"
$env:MEDIA_BASE_URL = "https://api-your-subdomain.ngrok.app"
$env:CORS_ORIGINS = "https://farmer-your-subdomain.ngrok.app,https://dashboard-your-subdomain.ngrok.app"
docker compose up -d --build backend farmer-app official-dashboard
```

`VITE_API_URL` is embedded into the React bundle at build time, so the frontend containers must be rebuilt after changing it. `MEDIA_BASE_URL` ensures persisted observation images returned by FastAPI point to the public API origin.

## Safety notes

Do not commit `ngrok.yml` if it contains a real authtoken. Keep only the placeholder template in version control. Do not expose PostgreSQL (`5432`) or Redis (`6379`) through ngrok. For production use, prefer reserved HTTPS domains, an explicit CORS allowlist, authentication on the backend, and rotated credentials.
