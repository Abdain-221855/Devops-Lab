#!/usr/bin/env bash
# Show the latest run of every pipeline plus the published backend image tags.
set -euo pipefail
REPO="${GH_REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
for wf in backend-ci.yml backend-cd.yml frontend-ci.yml integration-e2e.yml; do
  printf '%-22s' "$wf"
  gh run list --workflow "$wf" --repo "$REPO" --limit 1 --json status,conclusion,headBranch,displayTitle \
    -q '.[0] | "\(.status)/\(.conclusion)  [\(.headBranch)] \(.displayTitle)"' 2>/dev/null || echo "no runs"
done
OWNER=$(echo "${REPO%%/*}" | tr '[:upper:]' '[:lower:]')
echo; echo "Image: ghcr.io/$OWNER/airline-backend-php:latest"
