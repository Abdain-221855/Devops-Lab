# Project progress report

**Updated:** 2026-12-18

## Capstone modules

- [x] **Module 1 — Git, dataset & separate CI:** monorepo layout (`backend-php/`, `ml-service/`, `frontend/`, `dataset/`, `ansible/`, `paper/`); `backend-ci.yml` and `frontend-ci.yml` are path-filtered and independent. Dataset (`train.csv`, `test.csv`) committed under `dataset/`.
- [x] **Module 2 — Docker & Compose:** per-service Dockerfiles and `.dockerignore`, semantic image tags via `IMAGE_TAG`, `.env.example`, single-command `compose.yaml` with a bridge network and health checks.
- [x] **Module 3 — Integration & E2E:** PHP REST API (auth, catalog, submissions, prediction proxy), CORS allow-list, Angular UI wired to it, and `integration-e2e.yml` gating publish/deploy.
- [ ] **Module 4 — AWS EC2:** scripts are ready (`aws/`); the instance must be launched with the owner's AWS account, then the live URL and Security Group screenshots recorded.
- [x] **Module 5 — Ansible & paper:** idempotent `ansible/install_monitoring.yml`; IEEEtran manuscript and compiled PDF in `paper/`. The AWS metrics table in the paper has marked placeholders to fill after deployment.

## Verified locally

- Python tests: 10 pass (including official `test.csv` evaluation).
- PHPUnit: 8 tests / 30 assertions pass; PHPStan level 6 clean; `php -l` clean.
- Angular: ESLint 0 errors, 4 Karma tests pass, production build succeeds.
- E2E script: 21/21 assertions pass against the real PHP API + Flask service.
- Not verified locally: `docker compose` build/run and the GitHub Actions runs (no Docker daemon in the build sandbox); Ansible playbook was syntax-checked only.

## Earlier research phases (complete)

Audit, EDA, modeling, documentation, static showcase, official test-set evaluation, unseen-travel-group contribution, live prediction UI. See [FINDINGS.md](./FINDINGS.md).
