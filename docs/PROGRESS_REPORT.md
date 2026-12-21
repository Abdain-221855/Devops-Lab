# Project progress report

**Updated:** 2026-12-18

## Backend sprint (teacher demo)

- [x] Backend fully in PHP, including model scoring (`LogisticModel`; parity with scikit-learn verified to 2e-16 on 2,000 rows).
- [x] `backend-ci.yml` builds the Docker image and smoke-tests the running container on every backend push.
- [x] `backend-cd.yml`: tests → image → GHCR → container restart (Watchtower / self-hosted / SSH). See [BACKEND_CD.md](./BACKEND_CD.md).
- [x] GitHub CLI automation: `scripts/gh/{setup,deploy,status}.sh`.

- [x] Live EC2 server switched to registry images with Watchtower: a new image published by Backend CD is picked up and the container recreated automatically (log in `docs/evidence/auto_restart_watchtower_log.txt`).

## Capstone modules

- [x] **Module 1 — Git, dataset & separate CI:** monorepo layout (`backend-php/`, `ml-service/`, `frontend/`, `dataset/`, `ansible/`, `paper/`); `backend-ci.yml` and `frontend-ci.yml` are path-filtered and independent. Dataset (`train.csv`, `test.csv`) committed under `dataset/`.
- [x] **Module 2 — Docker & Compose:** per-service Dockerfiles and `.dockerignore`, semantic image tags via `IMAGE_TAG`, `.env.example`, single-command `compose.yaml` with a bridge network and health checks.
- [x] **Module 3 — Integration & E2E:** PHP REST API (auth, catalog, submissions, prediction proxy), CORS allow-list, Angular UI wired to it, and `integration-e2e.yml` gating publish/deploy.
- [x] **Module 4 — AWS EC2:** deployed in `ap-southeast-2` (instance `i-095ebbaee9a03ebb8`, t3.small, Ubuntu 24.04). UI at http://54.153.251.175/ and PHP API health at http://54.153.251.175/api/health were both confirmed loading by the owner. Ansible playbook executed on the instance (run 1 changed=1 per container, run 2 changed=0): see `docs/evidence/ansible_run_output.txt`. Remaining: store the screenshots in `docs/evidence/`.
- [x] **Module 5 — Ansible & paper:** idempotent `ansible/install_monitoring.yml`; IEEEtran manuscript and compiled PDF in `paper/`. The AWS metrics table in the paper has marked placeholders to fill after deployment.

## Remaining work (estimate)

| Item | Status | Owner |
|---|---|---|
| Research manuscript (`paper/`) | Complete: 4-page IEEEtran PDF + LaTeX source + bibliography | done |
| Three CI/CD workflows | Green on PR #2 | done |
| Merge PR #2 into `main` | Pending | repo owner |
| Green-check screenshots → `docs/evidence/` | Pending (after merge/PR checks) | repo owner |
| AWS EC2 launch and live URL | Done (live) | done |
| Green CI screenshots → `docs/evidence/` | Done (6 images, embedded in README) | done |
| AWS screenshots (live URL, health, instance, Security Group) | Done (4 images, embedded in README) | done |
| `develop` and `feature/php-backend` branches | Done | done |
| `docker compose ps` output and E2E pipeline log | Done (`docs/evidence/`) | done |
| UI screenshots of the live Platform panel with a PHP + research-model response | Pending | repo owner |
| Live-deployment details in the paper | Added (instance, region, endpoint, rules) | done |

## Verified locally

- Python tests: 10 pass (including official `test.csv` evaluation).
- PHPUnit: 13 tests / 106 assertions pass (incl. scikit-learn parity); PHPStan level 6 clean; `php -l` clean.
- Angular: ESLint 0 errors, 4 Karma tests pass, production build succeeds.
- E2E script: 27/27 assertions (API-only, no frontend) pass against the PHP API alone (native model engine; no Python service).
- Verified in GitHub Actions on PR #2: Backend CI, Frontend CI and Integration E2E (Compose build + 29 assertions) all pass.
- Ansible playbook verified on the live EC2 containers (idempotent second run).

## Earlier research phases (complete)

Audit, EDA, modeling, documentation, static showcase, official test-set evaluation, unseen-travel-group contribution, live prediction UI. See [FINDINGS.md](./FINDINGS.md).
