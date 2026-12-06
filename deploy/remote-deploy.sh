#!/usr/bin/env bash
# Runs ON THE SERVER, started by the pipeline. Usage: remote-deploy.sh <image-tag> <owner> <registry-user>
# The registry token arrives on stdin so it never appears in a process list.
set -euo pipefail

TAG="$1"; OWNER="$2"; REGISTRY_USER="$3"
cd "$(dirname "$0")"
[ -f .env ] || { echo "Missing .env in $(pwd). Create it first (see .env.production.example)."; exit 1; }

docker login ghcr.io -u "$REGISTRY_USER" --password-stdin
export TAG OWNER
COMPOSE="docker compose -f docker-compose.prod.yml"

$COMPOSE pull                                                  # 1. fetch the new images
$COMPOSE run --rm backend python manage.py migrate --noinput   # 2. update the database schema
$COMPOSE up -d --remove-orphans                                # 3. restart containers on the new images
docker image prune -f                                          # 4. delete unused old images
$COMPOSE ps
