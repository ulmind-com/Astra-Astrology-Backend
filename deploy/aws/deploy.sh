#!/bin/bash
# Deploy the backend to the AWS server with one command, from your Mac:
#
#   ./deploy/aws/deploy.sh          shows what will change, asks, then deploys
#   ./deploy/aws/deploy.sh --yes    same, without asking
#
# What it ships:
#   - the code of the commit you have checked out (commit your changes first)
#   - deploy/aws/.env from this Mac: the PRODUCTION settings. It is not in
#     git. The first run copies it down from the server; after that, edit
#     this file and run the script to change a value on the server.
#     The repo-root .env is your local development file and is never sent.
#   - the server's firewall and cleanup scripts, when they changed
#
# On the server it builds the new image while the old one keeps serving,
# swaps the API, waits for its health check and checks /health through
# Cloudflare. If the new version is not healthy, it puts the previous image,
# code and .env back. Nothing restarts if neither the image nor .env changed.
set -euo pipefail

HOST=${DEPLOY_HOST:-ubuntu@13.207.171.38}
KEY=${DEPLOY_KEY:-$HOME/.ssh/divinlink-key.pem}
PUBLIC_HEALTH=https://api.divinlink.com/health
SERVER_ENV=/home/ubuntu/backend/deploy/aws/.env

cd "$(dirname "$0")/../.."
PROD_ENV=deploy/aws/.env
DEV_ENV=.env
SSH=(ssh -i "$KEY" -o ConnectTimeout=15 -o ServerAliveInterval=20 "$HOST")
YES=no
[ "${1:-}" = "--yes" ] && YES=yes
export LC_ALL=C

say() { printf '\n==> %s\n' "$*"; }
die() { printf '\nSTOP: %b\n' "$*" >&2; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# Prints "KEY hash" per setting, so values are compared without being shown.
cat > "$TMP/envkeys.py" <<'PY'
import hashlib, sys
out = {}
for raw in open(sys.argv[1], encoding="utf-8"):
    line = raw.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    if line.startswith("export "):
        line = line[7:]
    k, v = line.split("=", 1)
    k, v = k.strip(), v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    else:
        i = v.find(" #")
        if i >= 0:
            v = v[:i].rstrip()
    out[k] = hashlib.sha256(v.encode()).hexdigest()[:16]
for k in sorted(out):
    print(k, out[k])
PY

# The part that runs on the server (as root), sent as a file.
cat > "$TMP/remote.sh" <<'REMOTE'
set -uo pipefail
COMMIT=$1
APP=/home/ubuntu/backend
CD=$APP/deploy/aws
STATE=/var/lib/divinlink-deploy
IMAGE=divinlink-backend
PUBLIC_HEALTH=https://api.divinlink.com/health

exec 9>/run/divinlink-deploy.lock
flock -n 9 || { echo "Another deploy is running on the server."; exit 1; }
trap 'rm -f /tmp/divinlink-release.tgz /tmp/divinlink.env /tmp/divinlink-deploy-remote.sh' EXIT
mkdir -p "$STATE" && chmod 700 "$STATE"   # holds a copy of .env

step() { echo "  -> $*"; }
compose() { docker compose --project-directory "$CD" "$@"; }
started() { docker inspect --format '{{.State.StartedAt}}' "$(compose ps -q api)" 2>/dev/null; }
api_health() {   # the container's own health check, up to ~4 minutes
  local s
  for _ in $(seq 1 48); do
    s=$(docker inspect --format '{{.State.Health.Status}}' "$(compose ps -q api)" 2>/dev/null)
    [ "$s" = healthy ] && return 0
    [ "$s" = unhealthy ] && return 1
    sleep 5
  done
  return 1
}
public_health() {
  for _ in 1 2 3 4 5 6; do
    curl -fsS -o /dev/null --max-time 10 "$PUBLIC_HEALTH" && return 0
    sleep 5
  done
  return 1
}

step "Unpacking $COMMIT"
rm -rf "$STATE/stage" && mkdir -p "$STATE/stage"
tar -xzf /tmp/divinlink-release.tgz -C "$STATE/stage" || { echo "Could not unpack the code."; exit 1; }
[ -s /tmp/divinlink.env ] || { echo "The uploaded .env is empty."; exit 1; }
install -m 600 -o ubuntu -g ubuntu /tmp/divinlink.env "$STATE/stage/deploy/aws/.env"

caddy_changed=no
if ! cmp -s "$STATE/stage/deploy/aws/Caddyfile" "$CD/Caddyfile"; then
  caddy_changed=yes
  step "Caddyfile changed: validating"
  if ! out=$(docker run --rm -e API_DOMAIN=api.divinlink.com \
        -v "$STATE/stage/deploy/aws/Caddyfile:/etc/caddy/Caddyfile:ro" caddy:2-alpine \
        caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile 2>&1); then
    echo "$out" | tail -5; echo "The new Caddyfile is invalid. Nothing was changed."; exit 1
  fi
fi

# What is live now, for a rollback.
rsync -a --delete "$APP/" "$STATE/previous/"
restore_files() { rsync -a --delete "$STATE/previous/" "$APP/"; }

rsync -a --delete --chown=ubuntu:ubuntu "$STATE/stage/" "$APP/" \
  || { restore_files; echo "Could not copy the files. Nothing was changed."; exit 1; }

step "Building the image (the live API keeps serving)"
docker image tag "$IMAGE:latest" "$IMAGE:previous" 2>/dev/null
# No provenance attestation: it carries a build timestamp, so every build would
# get a new image ID and restart the API even when nothing changed.
if ! out=$(BUILDX_NO_DEFAULT_ATTESTATIONS=1 compose build api 2>&1); then
  echo "$out" | tail -30
  restore_files
  echo "The build failed. Nothing was changed; the previous version is still live."
  exit 1
fi

before=$(started)
compose up -d --remove-orphans >/dev/null 2>&1
if [ "$(started)" = "$before" ]; then
  step "Image and .env unchanged: the API was not restarted"
else
  step "API restarted with the new version: waiting for its health check"
fi
if ! api_health || ! public_health; then
  echo "The new version is NOT healthy. Last API logs:"
  compose logs --tail 30 api 2>&1 | sed 's/^/     /'
  step "Putting the previous version back"
  restore_files
  docker image tag "$IMAGE:previous" "$IMAGE:latest"
  compose up -d --no-build --remove-orphans >/dev/null 2>&1
  if api_health && public_health; then
    echo "The previous version is back and healthy. Fix the problem and deploy again."
  else
    echo "WARNING: the previous version did not come back healthy either. Check the server now."
  fi
  exit 1
fi

if [ "$caddy_changed" = yes ]; then
  step "Restarting Caddy for the new Caddyfile"
  compose restart caddy >/dev/null 2>&1
  if ! public_health; then
    cp "$STATE/previous/deploy/aws/Caddyfile" "$CD/Caddyfile"
    compose restart caddy >/dev/null 2>&1
    echo "The API was unreachable with the new Caddyfile; the previous one is back."
    exit 1
  fi
fi

# Server scripts that live outside Docker: install them when they changed.
units_changed=no
put() {   # put <repo file> <installed path> <mode>
  if ! cmp -s "$CD/$1" "$2"; then
    install -m "$3" "$CD/$1" "$2"
    step "Installed $2"
    return 0
  fi
  return 1
}
if put firewall/cloudflare-firewall /usr/local/sbin/cloudflare-firewall 755; then
  /usr/local/sbin/cloudflare-firewall | sed 's/^/     /'
fi
put maintenance/docker-cleanup /usr/local/sbin/docker-cleanup 755 || true
for u in firewall/cloudflare-firewall.service firewall/cloudflare-firewall-refresh.service \
         firewall/cloudflare-firewall-refresh.timer maintenance/docker-cleanup.service \
         maintenance/docker-cleanup.timer; do
  put "$u" "/etc/systemd/system/$(basename "$u")" 644 && units_changed=yes
done
if [ "$units_changed" = yes ]; then
  systemctl daemon-reload
  systemctl enable --now cloudflare-firewall.service cloudflare-firewall-refresh.timer docker-cleanup.timer >/dev/null 2>&1
fi

echo "$COMMIT" > "$STATE/deployed"
step "Live: ${COMMIT:0:7}"
REMOTE

# --- 1. can we reach the server? ----------------------------------------------
say "Connecting to $HOST"
"${SSH[@]}" true || die "cannot SSH to the server. If port 22 is limited to your IP in the AWS security group, your IP may have changed."

# --- 2. code --------------------------------------------------------------------
dirty=$(git status --porcelain -- app pyproject.toml uv.lock deploy)
[ -z "$dirty" ] || die "these files have uncommitted changes:\n$dirty\nCommit them first, then run this again."
commit=$(git rev-parse HEAD)
short=${commit:0:7}
branch=$(git branch --show-current)
subject=$(git log -1 --format=%s)
git fetch -q origin 2>/dev/null || true
if git branch -r --contains HEAD 2>/dev/null | grep -q .; then pushed=yes; else pushed="NO (only on this Mac)"; fi
live=$("${SSH[@]}" 'sudo cat /var/lib/divinlink-deploy/deployed 2>/dev/null || true' | cut -c1-7)

# --- 3. production .env -----------------------------------------------------------
if [ ! -f "$PROD_ENV" ]; then
  say "First run: copying the server's production .env to $PROD_ENV"
  (umask 077; "${SSH[@]}" "cat $SERVER_ENV" > "$TMP/env.down")
  [ -s "$TMP/env.down" ] || die "could not read the server's .env"
  mv "$TMP/env.down" "$PROD_ENV"
fi
chmod 600 "$PROD_ENV"
grep -qE '^MONGODB_URI=.' "$PROD_ENV" || die "$PROD_ENV has no MONGODB_URI; is it the right file?"

python3 "$TMP/envkeys.py" "$PROD_ENV" > "$TMP/local.h"
"${SSH[@]}" "python3 - $SERVER_ENV" < "$TMP/envkeys.py" > "$TMP/server.h"
added=$(join -v1 "$TMP/local.h" "$TMP/server.h" | cut -d' ' -f1 | tr '\n' ' ')
removed=$(join -v2 "$TMP/local.h" "$TMP/server.h" | cut -d' ' -f1 | tr '\n' ' ')
changed=$(join "$TMP/local.h" "$TMP/server.h" | awk '$2!=$3{print $1}' | tr '\n' ' ')
missing=""
if [ -f "$DEV_ENV" ]; then
  python3 "$TMP/envkeys.py" "$DEV_ENV" > "$TMP/dev.h"
  missing=$(join -v1 "$TMP/dev.h" "$TMP/local.h" | cut -d' ' -f1 | grep -v '^FIRST_ADMIN_' | tr '\n' ' ' || true)
fi

# --- 4. summary -------------------------------------------------------------------
say "About to deploy"
echo "  Code:      $branch @ $short  \"$subject\""
echo "  Pushed:    $pushed"
echo "  Live now:  ${live:-unknown}"
if [ -z "$added$removed$changed" ]; then
  echo "  .env:      no change"
else
  echo "  .env:      (names only, values are not shown)"
  [ -n "$added" ]   && echo "    added:   $added"
  [ -n "$changed" ] && echo "    changed: $changed"
  [ -n "$removed" ] && echo "    REMOVED: $removed  <- the server will lose these"
fi
if [ -n "$missing" ]; then
  echo
  echo "  Note: your local .env has settings production does not:"
  echo "    $missing"
  echo "  If the new code needs them, add them to $PROD_ENV with production values."
fi
[ "$live" = "$short" ] && [ -z "$added$removed$changed" ] && echo && echo "  This commit and .env are already live; it will only re-check."

if [ "$YES" != yes ]; then
  printf '\nDeploy? [y/N] '
  read -r answer < /dev/tty
  case "$answer" in y|Y|yes|YES) ;; *) echo "Cancelled."; exit 0 ;; esac
fi

# --- 5. upload ---------------------------------------------------------------------
say "Uploading"
git archive --format=tar.gz HEAD | "${SSH[@]}" 'umask 077; cat > /tmp/divinlink-release.tgz'
"${SSH[@]}" 'umask 077; cat > /tmp/divinlink.env' < "$PROD_ENV"

# --- 6. deploy on the server -------------------------------------------------------
say "Deploying on the server"
"${SSH[@]}" 'umask 077; cat > /tmp/divinlink-deploy-remote.sh' < "$TMP/remote.sh"
if ! "${SSH[@]}" "sudo bash /tmp/divinlink-deploy-remote.sh $commit" < /dev/null; then
  die "the deploy did not finish (see above). The previous version is still serving users."
fi

# --- 7. final check from outside -----------------------------------------------------
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$PUBLIC_HEALTH" || true)
say "Done: $short is live, $PUBLIC_HEALTH answered $code"
