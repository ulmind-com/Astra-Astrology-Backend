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

### Firewall: only Cloudflare on 80/443

Installed on the server since 13 Dec 2026 (files in `firewall/`). An iptables
chain in `DOCKER-USER` lets only Cloudflare's ranges reach ports 80/443 on
`ens5`; everything else is dropped, so nobody can reach the API around
Cloudflare. Port 22 is not affected.

- `/usr/local/sbin/cloudflare-firewall` applies or refreshes the rules
  (`cloudflare-firewall off` removes them). If the live list cannot be
  fetched it keeps the current rules, or uses its built-in list at boot.
- `cloudflare-firewall.service` applies them whenever Docker starts, so they
  survive reboots and Docker restarts. Deploys do not touch them.
- `cloudflare-firewall-refresh.timer` refreshes the list once a day.

To install on a new server:

```bash
sudo install -m 755 firewall/cloudflare-firewall /usr/local/sbin/
sudo cp firewall/*.service firewall/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cloudflare-firewall.service cloudflare-firewall-refresh.timer
```

If the API ever stops answering through Cloudflare, `sudo cloudflare-firewall off`
opens 80/443 again at once.

After changing the Caddyfile, run `docker compose restart caddy`. A deploy
with `tar -x` writes a new file, and a running Caddy keeps reading the old one
until it restarts (`caddy reload` alone is not enough). The auto deploy below
does this itself.

### Weekly disk cleanup

Installed on the server since 13 Dec 2026 (files in `maintenance/`). Every
deploy leaves the previous build's cache behind. `docker-cleanup.timer` runs
every Sunday night (about 03:00 IST Monday) and:

- removes untagged old images (never the running ones);
- keeps the newest 4 GB of build cache, so the next deploy stays fast;
- drops all unused build cache if the disk is 80% full or more;
- trims the system journal to 30 days.

Install on a new server:

```bash
sudo install -m 755 maintenance/docker-cleanup /usr/local/sbin/
sudo cp maintenance/docker-cleanup.service maintenance/docker-cleanup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now docker-cleanup.timer
```

Run it by hand with `sudo systemctl start docker-cleanup` and see the result
with `journalctl -u docker-cleanup -n 5`.

## Updating (automatic)

Since 13 Dec 2026 a push to `main` deploys itself within about a minute
(files in `autodeploy/`). `divinlink-deploy.timer` runs every minute; when
`main` on GitHub has a new commit, `divinlink-deploy`:

1. unpacks the commit to a staging folder, and validates a changed Caddyfile;
2. builds the new image while the old one keeps serving (a failed build
   changes nothing);
3. swaps the API container, waits for its health check, and checks
   `https://api.divinlink.com/health` through Cloudflare;
4. puts the previous image and files back if the new version is not healthy;
5. emails `DEPLOY_ALERT_EMAIL` (set in `.env`, sent through Resend) when a
   deploy fails. A failed commit is not retried; push a fix.

The server pulls from GitHub, so no port is opened and GitHub holds no
secret. The repository is public, which is why this is not a self-hosted
GitHub Actions runner: a fork's pull request could run code on it.

While the API container is swapped, requests wait (Caddy holds them for up
to 30 s) for about 10 seconds; none fail. A commit that does not change the
image (docs, deploy files) does not restart the API.

```bash
journalctl -u divinlink-deploy -n 50              # what was deployed
sudo cat /var/lib/divinlink-deploy/deployed       # live commit
sudo systemctl start divinlink-deploy             # check now instead of waiting
sudo systemctl stop divinlink-deploy.timer        # pause auto deploy
```

Firewall, cleanup and deploy units are not installed by a deploy; install
them by hand as shown in their sections. Install on a new server:

```bash
sudo install -m 755 autodeploy/divinlink-deploy /usr/local/sbin/
sudo cp autodeploy/divinlink-deploy.service autodeploy/divinlink-deploy.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now divinlink-deploy.timer
```

## Logs

```bash
docker compose logs -f --tail=200 api
```
