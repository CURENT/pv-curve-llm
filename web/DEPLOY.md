# Minimal Deploy: Cloudflare + AWS Lightsail

This guide deploys the existing Docker stack with the least moving parts.

## 1) Buy domain and create Cloudflare zone

1. Buy a new domain in Cloudflare Registrar.
2. Make sure the domain uses Cloudflare nameservers.

## 2) Create AWS Lightsail instance (us-east-1)

1. Create a Linux instance in `us-east-1` (Virginia).
2. Choose a plan with at least `2 GB RAM`.
3. Open ports: `22` (SSH), `80` (HTTP), `443` (HTTPS).

## 3) Install Docker on Lightsail

SSH into the instance and run:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

## 4) Clone repo and configure env

```bash
git clone <YOUR_REPO_URL>
cd pv-curve-llm
cp web/backend/.env.example web/backend/.env
```

Edit `web/backend/.env` and set:

- `ENCRYPTION_KEY`

Generate a secure value:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 5) Start the app

From repo root:

```bash
docker compose -f web/docker-compose.yml up --build -d
```

This starts Postgres (`db`) and the web app. Compose sets `DATABASE_URL` to the `db` service.

## 6) Point Cloudflare DNS to Lightsail

1. In Cloudflare DNS, create an `A` record for your host (for example `@`) to your Lightsail public IP.
2. Keep proxy enabled (orange cloud).
3. In SSL/TLS mode, set `Flexible` (Cloudflare HTTPS to visitor, HTTP to origin on port 80).

## 7) Verify deployment

```bash
curl https://YOUR_DOMAIN/health
```

Expected response includes `"status":"ok"`.

Then test in browser:

1. Open `https://YOUR_DOMAIN`
2. Connect and run one chat request that generates a PV curve
3. Confirm plot appears
4. Refresh and confirm history remains

## 8) Back up data

- Postgres data: Docker volume `pg_data`
- Plots: Docker volume `pv_data` (`/data/plots` inside the web container)

Use one of these:

- Lightsail snapshot (recommended)
- `docker compose -f web/docker-compose.yml exec db pg_dump -U pv pvcurve > backup.sql`

### Optional: import an old SQLite `web_app.db` once

```bash
DATABASE_URL=postgresql+psycopg2://pv:pv@localhost:5432/pvcurve \
  python -m web.backend.scripts.migrate_sqlite_to_postgres web_app.db
```

On Lightsail, tunnel first if you want a GUI on your laptop:

```bash
ssh -L 5432:localhost:5432 ubuntu@YOUR_LIGHTSAIL_IP
```

Then connect TablePlus/DBeaver to `localhost:5432` (user/pass/db: `pv` / `pv` / `pvcurve`).

## 9) Manual update flow

```bash
cd pv-curve-llm
git pull
docker compose -f web/docker-compose.yml up --build -d
```

## Notes

- You can change domain name later by buying a new domain and pointing its DNS to the same Lightsail IP.
- On the public site, Ollama at `http://localhost:11434` will not work unless Ollama runs on the server itself.
