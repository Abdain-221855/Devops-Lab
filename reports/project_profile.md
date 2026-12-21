# Project profile (written 2026-12-21 before any paper work)

**Topic.** Factors behind airline passenger satisfaction; replication of Wang (2023), ECIT 2023, pp. 344-362 (`docs/Factors_Affect_Airline_Customers_Satisfaction_Data_Mining.pdf`), plus a new evaluation of generalisation to passenger groups that are absent from training, delivered as a deployed system.
**Task type.** Binary tabular classification (`satisfied` versus `neutral or dissatisfied`), positive class `satisfied`; metric accuracy (also macro-F1, ROC-AUC).
**Data.** Kaggle "Airline Passenger Satisfaction" (teejmahal20): `dataset/train.csv` 103,904 rows, `dataset/test.csv` 25,976 rows; pooled 129,880 rows = the baseline's case count; 22 predictors (4 categorical, 4 numeric, 14 ordinal 0-5 ratings); 393 missing `Arrival Delay in Minutes`; positive rate 43.45 percent; `id` is unique per row (rows are independent respondents; no time field).
**Models.** Logistic regression (deployed, scored natively in PHP from exported coefficients), logistic regression with `TOTAL`, PCA(10)+logistic regression, histogram gradient boosting (reference only), two reference rules.
**Stack.** PHP 8.3 backend (Composer, PHPUnit 11, PHPStan level 6, SQLite), Angular 20 frontend served by Nginx, optional Flask service (profile `python-ml`), Docker Compose with bridge network `airline-net`, four workflows, Ansible (`community.docker.docker`, raw module), AWS EC2 t3.small (ap-southeast-2), Watchtower auto-update.

## Requirement table (assignment modules)

| Module | Status | Evidence checked |
|---|---|---|
| 1. Git, dataset, separate CI | **Met** (one small gap) | Branches `main`, `develop`, `feature/php-backend`, `feature/paper`. `backend-ci.yml` (composer install, `php -l`, PHPStan, PHPUnit, artifact upload) and `frontend-ci.yml` (npm ci, ESLint, tsc, Karma headless, build, artifact) both have `on.push.paths` and `on.pull_request.paths` for their own folder. Isolation observed: pull request 13 changed only `frontend/`; only Frontend CI and Integration E2E ran (no Backend CI). Green runs on main: backend https://github.com/Abdain-221855/Devops-Lab/actions/runs/50231312466, frontend https://github.com/Abdain-221855/Devops-Lab/actions/runs/50250475543. Gap: no `composer validate` step. |
| 2. Docker and Compose | **Met** | Dockerfile and `.dockerignore` for `backend-php`, `frontend`, `ml-service`; Compose network `airline-net` (bridge); healthchecks on both default services; `depends_on: condition: service_healthy`; tags `airline/<svc>:${IMAGE_TAG:-latest}` (v1.0.0), CI pushes `v1.0.0`, `v1.0.0.<run>`, `latest`, `sha-<7>` to GHCR; `.env.example` present and not ignored. Image sizes observed on the instance on 2026-12-18: frontend 75.7 MB, backend 747 MB. |
| 3. Integration and combined E2E | **Partly met** | `integration-e2e.yml` runs Python tests, `docker compose up -d --build`, waits for health, runs `tests/e2e/run_e2e.sh` (29 assertions: register, login, catalog list/detail/CRUD, prediction, submission, CORS) and gates `publish` and `deploy` with `needs`; green run https://github.com/Abdain-221855/Devops-Lab/actions/runs/50250475488. Gaps: no browser tests (Playwright/Cypress); Ansible is not run inside the pipeline; the workflow has no `concurrency` block; the EC2 deploy job exists but has never run (variable `EC2_DEPLOY_ENABLED` unset, SSH secrets absent). |
| 4. AWS EC2 | **Met** | Instance i-095ebbaee9a03ebb8, t3.small, Ubuntu 24.04, ap-southeast-2b, state running, status checks ok/ok (read through the AWS API on 2026-12-21). Security group `airline-sg`: 22 from one /32 address, 80 and 443 from anywhere. App reachable at http://54.153.251.175/ (owner screenshots in `docs/evidence/`; my sandbox cannot reach the public address). Deployment is by instance user-data plus Watchtower, not by the pipeline's SSH deploy job. |
| 5. Ansible and paper | **Ansible met; paper written in this task** | `ansible/inventory.ini`, `ansible/install_monitoring.yml`; real log `docs/evidence/ansible_run_output.txt` (run 1 changed=1 per container, run 2 changed=0). |

Observed test counts: PHPUnit 13 tests / 106 assertions (as recorded during the build), Python 10 (rerun today: OK), Karma 4, end-to-end 29.

## Adaptations of the handover prompt

| Prompt says | What I did | Why |
|---|---|---|
| PHP backend, Node frontend, Python model service | The deployed model runs inside PHP; Python is the training/export tool and an optional service | That is how the repository is built. |
| `paper/main.tex`, `reports/` | New `paper/main.tex`; old draft copied to `archive/2026-12-21/paper/`; `Journal_Manuscript.tex` kept as the archived earlier draft only | The prompt requires `main.tex` and no overwriting. |
| Four stages | Four stages (reproduction; comparison; improvement experiment; generalisation) | The work has four distinct purposes (D15). |
| "Improvement experiment" for a new method | Stage 3 compares each alternative with the baseline's model under the pre-set rule; the project's own contribution is Stage 4, not a better classifier | The repository's contribution is an evaluation protocol and a deployed system, not a new classifier. |
| Feature table of 10 named features | 22 named inputs exist; top 10 shown | Applies directly. |
| Browser tests and Ansible inside the combined pipeline, deploy-job timing, live latency | Not present or not measurable; reported as gaps | Verify-and-report rule (prompt section 3). |
| Crossref verification | Hosts (Crossref, DataCite, OpenAlex, doi.org) allowed by the owner during this task | Needed for reference and abstract checks. |
| "PCA is not a replication of factor analysis" (decision D8) | Corrected after review: the baseline's factors come from principal components plus orthogonal rotation | See `reports/decisions.md`, post-review corrections. |
| Combined workflow gates deployment | True for the frontend image and the SSH job only; the PHP image is published by `backend-cd.yml` after its own tests | Verified in `.github/workflows/backend-cd.yml`; reported as a gap, workflow not changed. |
