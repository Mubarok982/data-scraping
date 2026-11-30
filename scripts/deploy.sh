#!/usr/bin/env bash
set -euo pipefail

: "${SSH_HOST:?SSH_HOST is required}"
: "${SSH_USER:?SSH_USER is required}"
: "${SSH_PRIVATE_KEY:?SSH_PRIVATE_KEY is required}"
: "${GHCR_USERNAME:?GHCR_USERNAME is required}"
: "${GHCR_TOKEN:?GHCR_TOKEN is required}"
: "${IMAGE_TAG:?IMAGE_TAG is required}"
: "${ENV_FILE:?ENV_FILE is required}"

KEY_FILE="${RUNNER_TEMP:-/tmp}/data-warehouse-key"
SSH_OPTS=(-i "$KEY_FILE" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o BatchMode=yes -o ConnectTimeout=10)

umask 077
printf '%s\n' "${SSH_PRIVATE_KEY//$'\r'/}" > "$KEY_FILE"
ssh-keygen -y -f "$KEY_FILE" >/dev/null

ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" 'mkdir -p /opt/data-warehouse /srv/data-warehouse/data'
ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" 'cat > /opt/data-warehouse/docker-compose.yml' < docker-compose.yml
cat "$ENV_FILE" | ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" 'cat > /opt/data-warehouse/.env && chmod 600 /opt/data-warehouse/.env'
printf '%s' "$GHCR_TOKEN" | ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" "docker login ghcr.io -u '$GHCR_USERNAME' --password-stdin"
ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" "cd /opt/data-warehouse && IMAGE_TAG='$IMAGE_TAG' docker compose pull && IMAGE_TAG='$IMAGE_TAG' docker compose up -d --force-recreate --remove-orphans && docker compose ps && docker logout ghcr.io"

ssh "${SSH_OPTS[@]}" "$SSH_USER@$SSH_HOST" 'for attempt in 1 2 3 4 5 6 7 8 9 10; do curl --fail --silent --show-error http://127.0.0.1:7860/docs >/dev/null && exit 0; sleep 3; done; docker compose -f /opt/data-warehouse/docker-compose.yml logs --tail=100 ddc-app; exit 1'
rm -f "$KEY_FILE"
