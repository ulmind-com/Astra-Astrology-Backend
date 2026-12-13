# Running the backend on our own server (AWS EC2)

Render keeps using the root `Dockerfile`. Everything in this folder is only for
our own server, so changing it never touches the Render deploy.

## What is here

| File | Purpose |
|---|---|
| `Dockerfile` | Two-stage image: compilers only in the build stage, runs as a non-root user, health check on `/health`, one uvicorn process, 30 s graceful shutdown. |
| `docker-compose.yml` | The API plus Caddy. Only Caddy is published (80/443). Logs rotate at 10 MB × 5 files per container. Memory caps fit a 2 GB server. |
| `Caddyfile` | HTTPS with automatic Let's Encrypt certificates, zstd/gzip compression, 30 MB body cap, and the `X-Real-IP` header the backend trusts. |

## Server set-up (once)

Ubuntu 24.04 on t4g.small (ARM, 2 GB), region ap-south-1 (Mumbai). Security
group: open 22 (your IP only), 80 and 443.

```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker ubuntu   # log out and back in afterwards

# 2 GB swap, so a build or a PDF burst cannot kill the server
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## First start

```bash
git clone <backend repo> backend && cd backend/deploy/aws
cp ../../.env.example .env    # fill in with the same values Render has
docker compose up -d --build
docker compose ps             # api must show "healthy"
```

Leave `CLIENT_IP_HEADER` out of `.env`: compose sets it to `x-real-ip`.

## Moving traffic from Render

1. While both run on the same database, set `RUN_BACKGROUND_JOBS=false` in
   this `.env` (reminders, cleanups and PDF recovery must run on one server).
2. Test the server directly: `curl -k --resolve api.divinlink.com:443:<EC2 IP> https://api.divinlink.com/health`
3. Cloudflare → DNS → `api` record: change it from the Render CNAME to an
   `A` record with the EC2 Elastic IP, **DNS only (grey cloud)**. Caddy needs
   the grey cloud to get its certificate.
4. When traffic has moved: set `RUN_BACKGROUND_JOBS=true` here,
   `docker compose up -d`, then suspend the Render service.

The `api` record can be switched to the orange cloud (Cloudflare proxy).
Caddy already trusts `Cf-Connecting-Ip` from Cloudflare's IP ranges only and
passes the visitor's address on as `X-Real-IP`, so `CLIENT_IP_HEADER` stays
`x-real-ip`. Cloudflare's SSL/TLS mode must be Full or Full (strict). After
switching, allow ports 80/443 in the security group only from Cloudflare's
ranges, so nobody can reach the server around Cloudflare. If Cloudflare
publishes new ranges (https://www.cloudflare.com/ips/), update both the
Caddyfile and the security group.

After changing the Caddyfile, run `docker compose restart caddy`. A deploy
with `tar -x` writes a new file, and a running Caddy keeps reading the old one
until it restarts (`caddy reload` alone is not enough).

## Updating

```bash
cd backend && git pull
cd deploy/aws && docker compose up -d --build
docker image prune -f
```

## Logs

```bash
docker compose logs -f --tail=200 api
```
