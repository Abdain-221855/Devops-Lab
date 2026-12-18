#!/usr/bin/env bash
# Run ON the EC2 host (after cloning the repo): builds and starts the whole stack.
set -euo pipefail
[ -f .env ] || cp .env.example .env
PUBLIC_IP=$(curl -fs http://169.254.169.254/latest/meta-data/public-ipv4 || true)
[ -n "$PUBLIC_IP" ] && sed -i "s#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=http://$PUBLIC_IP,http://localhost#" .env
docker compose up -d --build
docker compose ps
for i in $(seq 1 30); do curl -fs http://localhost/api/health && break; sleep 4; done
echo; echo "Live at: http://${PUBLIC_IP:-<public-ip>}/"
