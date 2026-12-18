# Airline Customer Satisfaction — Multi-Technology DevOps & Reproducible Research Capstone

**Roll No. 221855 — Syed Abdain Tariq** · BSSE Semester VII (Fall 2026), DevOps Lab

Repository: <https://github.com/Abdain-221855/Devops-Lab> (monorepo, path-filtered workflows; branches `main`, `develop`, `feature/*`)

## Project links

| What | Link |
|---|---|
| GitHub repository (`main`) | <https://github.com/Abdain-221855/Devops-Lab> |
| Merged capstone pull request | <https://github.com/Abdain-221855/Devops-Lab/pull/2> |
| All GitHub Actions runs | <https://github.com/Abdain-221855/Devops-Lab/actions> |
| Backend CI (PHP lint, PHPStan, PHPUnit, Docker smoke test) | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-ci.yml> |
| Backend CD (build image, publish, restart containers) | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-cd.yml> |
| Frontend CI (Angular) | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/frontend-ci.yml> |
| Integration E2E (Compose quality gate) | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/integration-e2e.yml> |
| Latest green Backend CD run on `main` | <https://github.com/Abdain-221855/Devops-Lab/actions/runs/50231312246> |
| Backend Docker image (GHCR) | `ghcr.io/abdain-221855/airline-backend-php:latest` — <https://github.com/Abdain-221855?tab=packages> |
| **Live app on AWS EC2** | <http://54.153.251.175/> (API: <http://54.153.251.175/api/health>) |
| Research showcase (GitHub Pages) | <https://abdain-221855.github.io/Devops-Lab/> |
| Research manuscript PDF | <https://github.com/Abdain-221855/Devops-Lab/blob/main/paper/Journal_Manuscript.pdf> |
| Backend CI/CD guide | <https://github.com/Abdain-221855/Devops-Lab/blob/main/docs/BACKEND_CD.md> |

## 1. Research contribution & dataset

- **Problem.** Which factors drive airline passenger satisfaction, and can a simple, transparent model predict it — including for passenger groups it never saw?
- **Baseline paper.** Yifei Wang, *Factors Affect Airline Customers' Satisfaction: Data Mining* (2023), [DOI 10.2991/978-94-6463-210-1_43](https://doi.org/10.2991/978-94-6463-210-1_43). It reports 87.5% accuracy (original variables) and 85.0% (10-factor model).
- **Approved novel contribution.** Evaluation of **generalization to an unseen travel-purpose group** (train without Business or Personal travel, test on the held-out group), compared with majority-class and travel-type-only baselines — plus a leakage-safe reproduction pipeline and a deployable prediction system.
- **Dataset** (`dataset/`): Kaggle [airline-passenger-satisfaction](https://www.kaggle.com/datasets/teejmahal20/airline-passenger-satisfaction) — `train.csv` (103,904 rows) and `test.csv` (25,976 rows), 22 predictors + target. Data dictionary: [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md). Preprocessing/catalog script: [`dataset/scripts/make_catalog_seed.py`](dataset/scripts/make_catalog_seed.py). Download helper:

  ```python
  import kagglehub
  print(kagglehub.dataset_download("teejmahal20/airline-passenger-satisfaction"))
  ```

- **Empirical evaluation (official test set, 25,976 rows)** — details in [`docs/FINDINGS.md`](docs/FINDINGS.md):

  | Model | Accuracy | Macro F1 | ROC-AUC |
  |---|---:|---:|---:|
  | Original-feature logistic regression (primary) | 87.19% | 86.93% | 0.9256 |
  | 10-component PCA + logistic regression | 84.07% | 83.76% | 0.9035 |
  | Paper-table covariates incl. `TOTAL` (sensitivity) | 87.15% | 86.89% | 0.9256 |

  Unseen-group generalization: 56.44% (Business held out) and 49.38% (Personal held out) accuracy vs. 41.74% / 10.17% majority baselines. These are not claimed as an exact replication of the baseline paper (see FINDINGS).

## 2. Multi-technology architecture

```
Browser ──► frontend (Angular + Nginx, :80) ──/api──► backend-php (PHP 8.3 + Apache, :8000)
                                                         │  SQLite (users, sessions, catalog, submissions)
                                                         ├─ native PHP model engine (model.json, default)
                                                         └─ optional: HTTP ──► ml-service (Flask, --profile python-ml)
                       services share one Docker bridge network: airline-net
```

| Tier | Directory | Responsibility |
|---|---|---|
| Frontend | [`frontend/`](frontend) | Angular UI: research showcase, register/login, catalog, run model, saved submissions. Nginx proxies `/api` to PHP. |
| PHP backend | [`backend-php/`](backend-php) | **Entire backend in PHP, including model scoring** (`LogisticModel`, parity-tested against scikit-learn). REST API (`/api/auth/*`, `/api/catalog` (list, details, create/update/delete own records), `/api/predict`, `/api/submissions`, `/api/health`), bearer-token sessions, CORS allow-list, optional Python-service orchestration. Composer, PHPUnit, PHPStan. |
| ML service (optional) | [`ml-service/`](ml-service) | Training/export tooling and an optional Flask inference service (`MODEL_ENGINE=http`). |
| Research code | [`src/`](src), [`notebooks/`](notebooks), [`tests/`](tests) | Reproducible analysis workflow and Python tests. |

## 3. Local & Docker Compose guide

**Docker Compose (single command)**

```bash
cp .env.example .env          # review values; no secrets are committed
docker compose up -d --build  # builds & starts backend-php (pure PHP) and frontend
docker compose ps
open http://localhost/        # UI;  API: http://localhost/api/health
```

**Run each tier locally without Docker**

```bash
# (optional) Python ML service
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r ml-service/requirements.txt
PORT=5000 python ml-service/app.py

# PHP API (needs PHP 8.2+ and Composer); native model engine, no Python needed
cd backend-php && composer install
CORS_ALLOWED_ORIGINS=http://localhost:4200 php -S 127.0.0.1:8000 -t public public/index.php

# Angular UI (dev server on :4200; point /api at PHP via a proxy or use Docker Compose)
cd frontend && npm ci && npm start
```

**Tests**

```bash
python -m unittest discover -s tests -v          # Python research + ML service (10)
cd backend-php && composer lint && composer stan && vendor/bin/phpunit   # PHP (13 tests)
cd frontend && npm run lint && npm test && npm run build                 # Angular (4 tests)
bash tests/e2e/run_e2e.sh http://localhost       # full-stack E2E (29 assertions)
```

Environment variables are documented in [`.env.example`](.env.example) (image tag, ports, ML service URL, CORS origins, model paths). Images are tagged `airline/<service>:${IMAGE_TAG}` (default `v1.0.0`); CI also pushes `:latest` to GHCR.

## 4. Decoupled & combined CI/CD

| Workflow | Trigger | What it does |
|---|---|---|
| [`backend-ci.yml`](.github/workflows/backend-ci.yml) | only `backend-php/**` changes | `composer install`, `php -l`, PHPStan, PHPUnit, archives artifact, **builds the Docker image and smoke-tests the running container** |
| [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | only `frontend/**` changes | `npm ci`, ESLint, type check, Karma unit tests, production build |
| [`backend-cd.yml`](.github/workflows/backend-cd.yml) | push to `main` touching `backend-php/**` | tests → build Docker image → publish to GHCR (`:latest`, `:v1.0.0`, `:sha-…`) → containers restart with the new image (Watchtower / self-hosted runner / SSH). See [`docs/BACKEND_CD.md`](docs/BACKEND_CD.md) |
| [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | push/PR to `main` | Python tests → `docker compose up -d --build` → 29 E2E assertions → **only then** publish images and deploy to EC2 |

GitHub CLI helpers for the pipeline live in [`scripts/gh/`](scripts/gh) (`setup.sh`, `deploy.sh`, `status.sh`). Path filters give strict failure isolation (a backend failure never touches the frontend check, and vice versa). `deploy` and `publish` jobs `need: e2e`, so any failed assertion blocks deployment. Deployment to EC2 runs only when the repository variable `EC2_DEPLOY_ENABLED=true` and secrets `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY` are set.

**Evidence (green-check screenshots of GitHub Actions):**

*Backend CI — independent PHP pipeline (`backend-ci.yml`)*

![Backend CI green runs](docs/evidence/ci-backend.png)

*Frontend CI — independent Angular pipeline (`frontend-ci.yml`)*

![Frontend CI green runs](docs/evidence/ci-frontend.png)

*Integration E2E — combined Docker Compose quality gate (`integration-e2e.yml`)*

![Integration E2E green runs](docs/evidence/ci-integration-e2e.png)

*Backend CD — build image, publish, restart containers (`backend-cd.yml`)*

![Backend CD green run](docs/evidence/ci-backend-cd.png)

*All workflows overview, and the GitHub Pages deploy*

![All workflow runs](docs/evidence/ci-overview.png)

![Pages deploy runs](docs/evidence/ci-pages-deploy.png)

`deploy-pages.yml` additionally publishes the static research showcase (not the PHP/ML backend) to GitHub Pages: <https://abdain-221855.github.io/Devops-Lab/>.

## 5. AWS EC2 & Ansible

Infrastructure scripts: [`aws/provision_ec2.sh`](aws/provision_ec2.sh) (key pair, least-privilege Security Group, Ubuntu 24.04 instance), [`aws/ec2_bootstrap.sh`](aws/ec2_bootstrap.sh) (Docker Engine + Compose plugin + Ansible), [`aws/deploy.sh`](aws/deploy.sh) (build and start on the host).

Security Group inbound rules: **22** (SSH, admin IP `/32` only), **80** and **443** (public). Port 8000 and the ML port 5000 are not opened; the browser reaches the API through Nginx on :80.

**Ansible** ([`ansible/`](ansible)): `inventory.ini` targets the running containers `airline-ml`, `airline-php`, `airline-frontend` via `community.docker.docker`; `install_monitoring.yml` installs and verifies `htop`, `curl`, `net-tools` in every container in one execution (apt or apk, idempotent).

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml     # run 1: changed=3  (installs where missing)
ansible-playbook install_monitoring.yml     # run 2: changed=0  (idempotent)
```

**Ansible execution log (real run on the EC2 instance):** [`docs/evidence/ansible_run_output.txt`](docs/evidence/ansible_run_output.txt) — run 1: `changed=1` per container (packages installed); run 2: `changed=0` (idempotent). Containers targeted: `airline-php` (Debian) and `airline-frontend` (Alpine).

**Proof-of-work screenshots** (EC2 instance, Security Group rules, live URL, Ansible terminal output) → `docs/evidence/`.

- **Live public URL (AWS EC2):** <http://54.153.251.175/> — PHP backend health: <http://54.153.251.175/api/health>
- **EC2 instance:** `i-095ebbaee9a03ebb8`, Ubuntu 24.04 LTS, `t3.small`, 20 GB gp3, region `ap-southeast-2` (Sydney), Docker Compose stack started automatically by the instance's user-data script (`aws/ec2_bootstrap.sh`).
- **Security Group `airline-sg` inbound rules:** TCP 22 from a single admin `/32`, TCP 80 and TCP 443 from `0.0.0.0/0`; nothing else (the API port 8000 and the optional ML port are closed).

## 6. Research manuscript & citation

IEEEtran journal-format manuscript: LaTeX source [`paper/Journal_Manuscript.tex`](paper/Journal_Manuscript.tex), bibliography [`paper/references.bib`](paper/references.bib), compiled PDF [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf). It includes the *System Architecture, DevOps Pipeline & Reproducibility* section. Rebuild: `cd paper && latexmk -pdf Journal_Manuscript.tex` (or upload `paper/` to Overleaf).

Cite as: S. A. Tariq, "Reproducible Airline Passenger-Satisfaction Prediction: A Replication, an Unseen-Travel-Group Evaluation, and a Containerized PHP/Angular/ML DevOps Delivery Pipeline," DevOps Lab Capstone, 2026.

## Repository layout

```
backend-php/  ml-service/  frontend/  dataset/  ansible/  aws/  paper/
src/ notebooks/ tests/ docs/            # research workflow, Python + E2E tests, methodology & findings
.github/workflows/{backend-ci,frontend-ci,integration-e2e,deploy-pages}.yml
compose.yaml  .env.example  README.md
```

`docs/RESEARCH_PAPER.*` is the earlier working paper (written before the official test file was available); the submission manuscript is `paper/Journal_Manuscript.pdf`.

More: [methodology](docs/METHODOLOGY.md) · [findings](docs/FINDINGS.md) · [audit](docs/PROJECT_AUDIT.md) · [progress report](docs/PROGRESS_REPORT.md). Review licensing and privacy before publishing derived data.
