#!/usr/bin/env bash
# One-time GitHub CLI automation: configure how the backend CD pipeline restarts containers.
# Usage: scripts/gh/setup.sh [watchtower|self-hosted|ssh]   (needs `gh auth login` with repo + workflow scopes)
set -euo pipefail
MODE="${1:-watchtower}"
REPO="${GH_REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"

gh variable set DEPLOY_MODE --body "$MODE" --repo "$REPO"
echo "DEPLOY_MODE=$MODE set on $REPO"

if [ "$MODE" = "ssh" ]; then
  : "${DEPLOY_HOST:?export DEPLOY_HOST}" "${DEPLOY_USER:?export DEPLOY_USER}" "${DEPLOY_SSH_KEY_FILE:?export DEPLOY_SSH_KEY_FILE=path/to/key.pem}"
  gh secret set DEPLOY_HOST --body "$DEPLOY_HOST" --repo "$REPO"
  gh secret set DEPLOY_USER --body "$DEPLOY_USER" --repo "$REPO"
  gh secret set DEPLOY_SSH_KEY < "$DEPLOY_SSH_KEY_FILE" --repo "$REPO"
fi

gh workflow enable backend-ci.yml --repo "$REPO" || true
gh workflow enable backend-cd.yml --repo "$REPO" || true
echo "Workflows enabled. Next: scripts/gh/deploy.sh"
