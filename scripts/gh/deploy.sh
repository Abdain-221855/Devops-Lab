#!/usr/bin/env bash
# Trigger the backend CD pipeline from the terminal and follow it to completion.
# Usage: scripts/gh/deploy.sh [branch]      (default: main)
set -euo pipefail
REF="${1:-main}"
REPO="${GH_REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"

gh workflow run backend-cd.yml --ref "$REF" --repo "$REPO"
sleep 5
RUN_ID=$(gh run list --workflow backend-cd.yml --repo "$REPO" --limit 1 --json databaseId -q '.[0].databaseId')
echo "Watching run $RUN_ID ..."
gh run watch "$RUN_ID" --repo "$REPO" --exit-status
gh run view "$RUN_ID" --repo "$REPO" --json jobs -q '.jobs[] | "\(.conclusion)\t\(.name)"'
