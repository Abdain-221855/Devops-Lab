# Airline Customer Satisfaction — Multi-Technology DevOps & Reproducible Research Capstone

**Syed Abdain Tariq — Registration ID 221855** · Department of Creative Technologies, Air University · BSSE Semester VII (Fall 2026), DevOps Lab

[![Backend CI](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-ci.yml)
[![Frontend CI](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/frontend-ci.yml)
[![Integration E2E](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/integration-e2e.yml/badge.svg)](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/integration-e2e.yml)
[![Backend CD](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-cd.yml/badge.svg)](https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-cd.yml)

**What this is.** A research project (airline passenger-satisfaction prediction, replicating a published paper) turned into a deployed, automatically tested multi-service system: a **PHP 8.3 REST backend (auth, record catalog, submissions and the research model itself, all in PHP)**, an **Angular** frontend behind **Nginx**, **Docker Compose**, four **GitHub Actions** pipelines, **Ansible**, a live **AWS EC2** deployment and an **IEEEtran** research paper.

## Quick access — everything in one place

### Live system (AWS EC2, region ap-southeast-2)

| What | Link |
|---|---|
| **Web application (Angular UI + PHP API)** | <http://54.153.251.175/> |
| **PHP backend health check** (`"engine":"php-native"`) | <http://54.153.251.175/api/health> |
| PHP API — record catalog (first 5 records) | <http://54.153.251.175/api/catalog?per_page=5> |
| PHP API — one catalog record with its model features | <http://54.153.251.175/api/catalog/1> |
| PHP API — catalog filter example (Business class) | <http://54.153.251.175/api/catalog?class=Business> |
| AWS console — EC2 instance `i-095ebbaee9a03ebb8` (needs AWS login) | <https://ap-southeast-2.console.aws.amazon.com/ec2/home?region=ap-southeast-2#InstanceDetails:instanceId=i-095ebbaee9a03ebb8> |
| AWS console — Security Group `airline-sg` (needs AWS login) | <https://ap-southeast-2.console.aws.amazon.com/ec2/home?region=ap-southeast-2#SecurityGroup:securityGroupId=sg-07a91a280668a7494> |

> The site is plain HTTP and the address is the instance's public IPv4 (no Elastic IP): it stays the same while the instance is running, but changes if the instance is stopped and started again.

### Previously hosted frontend (GitHub Pages)

| What | Link |
|---|---|
| **Research showcase on GitHub Pages** (the earlier static Angular site) | <https://abdain-221855.github.io/Devops-Lab/> |
| Pages deployment workflow runs | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/deploy-pages.yml> |

The GitHub Pages site shows the research findings, charts and models. It is static, so its "Platform" panel (login, catalog, run model) needs the PHP API and only works on the AWS deployment above.

### Source code, CI/CD and images

| What | Link |
|---|---|
| GitHub repository (`main`) | <https://github.com/Abdain-221855/Devops-Lab> |
| All GitHub Actions runs | <https://github.com/Abdain-221855/Devops-Lab/actions> |
| Backend CI — PHP lint, PHPStan, PHPUnit, Docker smoke test | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-ci.yml> |
| Frontend CI — Angular lint, tests, build | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/frontend-ci.yml> |
| Integration E2E — Docker Compose quality gate | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/integration-e2e.yml> |
| Backend CD — build image, publish, restart containers | <https://github.com/Abdain-221855/Devops-Lab/actions/workflows/backend-cd.yml> |
| First green Backend CD run on `main` | <https://github.com/Abdain-221855/Devops-Lab/actions/runs/50231312246> |
| Pull requests (history of the work) | <https://github.com/Abdain-221855/Devops-Lab/pulls?q=is%3Apr> |
| Backend Docker image (GitHub Container Registry) | `ghcr.io/abdain-221855/airline-backend-php:latest` — packages: <https://github.com/Abdain-221855?tab=packages> |
| PHP backend source | <https://github.com/Abdain-221855/Devops-Lab/tree/main/backend-php> |
| Frontend source | <https://github.com/Abdain-221855/Devops-Lab/tree/main/frontend> |
| Ansible playbook + inventory | <https://github.com/Abdain-221855/Devops-Lab/tree/main/ansible> |
| AWS provisioning/deploy scripts | <https://github.com/Abdain-221855/Devops-Lab/tree/main/aws> |
| GitHub CLI automation scripts | <https://github.com/Abdain-221855/Devops-Lab/tree/main/scripts/gh> |

### Paper, data and documentation

| What | Link |
|---|---|
| **Research manuscript (compiled PDF)** | <https://github.com/Abdain-221855/Devops-Lab/blob/main/paper/Journal_Manuscript.pdf> |
| Manuscript LaTeX source | [`paper/main.tex`](paper/main.tex) |
| Dataset (train/test CSV) | <https://github.com/Abdain-221855/Devops-Lab/tree/main/dataset> |
| Baseline paper (Wang, 2023) | <https://doi.org/10.2991/978-94-6463-210-1_43> |
| Source dataset on Kaggle | <https://www.kaggle.com/datasets/teejmahal20/airline-passenger-satisfaction> |
| Backend CI/CD & restart guide | [`docs/BACKEND_CD.md`](docs/BACKEND_CD.md) |
| Findings · Methodology · Data dictionary | [`docs/FINDINGS.md`](docs/FINDINGS.md) · [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) · [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md) |
| Progress report (what is done / left) | [`docs/PROGRESS_REPORT.md`](docs/PROGRESS_REPORT.md) |
| Evidence (screenshots and Ansible log) | [`docs/evidence/`](docs/evidence) |

## Two-minute demo of the PHP backend (live)

Run these against the live server (the address is already filled in; if the demo email is already registered, change it to another one):

```bash
API=http://54.153.251.175/api

curl $API/health                                  # PHP up, engine = php-native (model runs inside PHP)
curl "$API/catalog?per_page=3"                    # record catalog (paging, filters)
curl $API/catalog/1                               # one record with all 22 model features

# user registration + login (session token)
curl -X POST $API/auth/register -H 'Content-Type: application/json' -d '{"name":"Demo","email":"demo@example.com","password":"demo-pass-123"}'
TOKEN=$(curl -s -X POST $API/auth/login -H 'Content-Type: application/json' -d '{"email":"demo@example.com","password":"demo-pass-123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')

# research model through PHP (no login needed)
curl -X POST $API/predict -H 'Content-Type: application/json' -d '{"Gender":"Female","Customer Type":"Loyal Customer","Type of Travel":"Business travel","Class":"Business","Age":35,"Flight Distance":1200,"Departure Delay in Minutes":0,"Arrival Delay in Minutes":0,"Inflight wifi service":4,"Departure/Arrival time convenient":4,"Ease of Online booking":4,"Gate location":4,"Food and drink":4,"Online boarding":4,"Seat comfort":4,"Inflight entertainment":4,"On-board service":4,"Leg room service":4,"Baggage handling":4,"Checkin service":4,"Inflight service":4,"Cleanliness":4}'

# save a result for catalog record 1 (needs the token) and list my saved results
curl -X POST $API/submissions -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"catalog_id":1}'
curl $API/submissions -H "Authorization: Bearer $TOKEN"
```

Or use the browser UI at <http://54.153.251.175/> → **Platform** section: register, sign in, open a record, run the research model and see the saved submission.

### PHP REST API reference

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /api/health` | – | status, PHP version, model engine |
| `POST /api/auth/register` · `POST /api/auth/login` | – | create account · get bearer token (24 h) |
| `GET /api/auth/me` · `POST /api/auth/logout` | token | current user · end session |
| `GET /api/catalog` (`page`, `per_page`, `class`, `type`, `label`) | – | list passenger records |
| `GET /api/catalog/{id}` | – | record with model features |
| `POST /api/catalog` · `PUT /api/catalog/{id}` · `DELETE /api/catalog/{id}` | token | create / relabel / delete **own** records (seeded records are read-only) |
| `POST /api/predict` | – | score one passenger (native PHP model) |
| `POST /api/predict-upload` | – | score a CSV (max 100 rows) |
| `POST /api/submissions` · `GET /api/submissions` · `GET /api/submissions/{id}` | token | save and read my model results |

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

  Unseen-group generalization (leave-one-group-out, pooled 129,880 records, `reports/results/stage4_generalisation.json`): 55.2% (business travel withheld) and 49.5% (personal travel withheld) for the logistic model, against 41.6% / 10.1% for the majority rule. These are not claimed as an exact replication of the baseline paper (see FINDINGS).

## 2. Multi-technology architecture

```
Browser ──► frontend (Angular + Nginx, :80) ──/api──► backend-php (PHP 8.3 + Apache, :8000)
                                                         │  SQLite (users, sessions, catalog, submissions)
                                                         ├─ native PHP model engine (data/model.json, default)
                                                         └─ optional: HTTP ──► ml-service (Flask, --profile python-ml)
                       services share one Docker bridge network: airline-net
```

| Tier | Directory | Responsibility |
|---|---|---|
| Frontend | [`frontend/`](frontend) | Angular UI: research showcase, register/login, catalog, run model, saved submissions. Nginx serves it and proxies `/api` to PHP (so the browser needs no CORS for the same origin; CORS is still allow-listed for direct API use). |
| PHP backend | [`backend-php/`](backend-php) | **Entire backend in PHP, including model scoring** (`LogisticModel`, parity-tested against scikit-learn to 2e-16). Auth/sessions, catalog CRUD, submissions, CSV upload. Composer, PHPUnit (13 tests), PHPStan level 6. |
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
| [`deploy-pages.yml`](.github/workflows/deploy-pages.yml) | push to `main` | builds the Angular site and publishes the static research showcase to GitHub Pages |

GitHub CLI helpers for the pipeline live in [`scripts/gh/`](scripts/gh) (`setup.sh`, `deploy.sh`, `status.sh`). Path filters give strict failure isolation (a backend failure never touches the frontend check, and vice versa). The `publish` and EC2 `deploy` jobs `need: e2e`, so any failed assertion blocks deployment. EC2 deployment from CI runs only when the repository variable `EC2_DEPLOY_ENABLED=true` and secrets `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY` are set.

### Evidence: green CI runs

*Backend CI — independent PHP pipeline*

![Backend CI green runs](docs/evidence/ci-backend.png)

*Frontend CI — independent Angular pipeline*

![Frontend CI green runs](docs/evidence/ci-frontend.png)

*Integration E2E — combined Docker Compose quality gate*

![Integration E2E green runs](docs/evidence/ci-integration-e2e.png)

*Backend CD — build image, publish, restart containers*

![Backend CD green run](docs/evidence/ci-backend-cd.png)

*All workflows overview and the GitHub Pages deploy*

![All workflow runs](docs/evidence/ci-overview.png)

![Pages deploy runs](docs/evidence/ci-pages-deploy.png)

### Evidence: branching, containers and the E2E log

- **Branches:** `main` (production), `develop` (integration), `feature/php-backend` (feature work); the two independent CI workflows also run on `develop` and `feature/**` pushes. See <https://github.com/Abdain-221855/Devops-Lab/branches>.
- **Automatic restart log (Watchtower on EC2):** after a push merged to `main`, CD published a new backend image and Watchtower found it, stopped and recreated `airline-php` with no failures and no manual step: [`docs/evidence/auto_restart_watchtower_log.txt`](docs/evidence/auto_restart_watchtower_log.txt)
- **`docker compose ps` on the EC2 server, initial from-source deployment** (both containers healthy, ports, image tags `v1.0.0`, bridge network `airline-net`): [`docs/evidence/docker_compose_ps.txt`](docs/evidence/docker_compose_ps.txt)

  ```text
  NAME               IMAGE                     SERVICE       STATUS                   PORTS
  airline-frontend   airline/frontend:v1.0.0   frontend      Up (healthy)             0.0.0.0:80->80/tcp
  airline-php        airline/php-backend       backend-php   Up (healthy)             0.0.0.0:8000->80/tcp
  ```

- **`integration-e2e.yml` log** — container start-up and all **29 end-to-end assertions passing** (registration, login, catalog, record management, research-model prediction, result submission, CORS): [`docs/evidence/integration-e2e-log.txt`](docs/evidence/integration-e2e-log.txt) (original run: <https://github.com/Abdain-221855/Devops-Lab/actions/runs/50243024331>)

## 5. AWS EC2 & Ansible

**Deployment facts**

- **Live URL:** <http://54.153.251.175/> · PHP health: <http://54.153.251.175/api/health>
- **Instance:** `i-095ebbaee9a03ebb8`, Ubuntu 24.04 LTS, `t3.small`, 20 GB gp3, region `ap-southeast-2` (Sydney), 3/3 status checks passed.
- **How it was deployed:** [`aws/provision_ec2.sh`](aws/provision_ec2.sh) (run in AWS CloudShell) created the key pair, the Security Group and the instance; the instance's user-data script [`aws/ec2_bootstrap.sh`](aws/ec2_bootstrap.sh) installed Docker, the Compose plugin and Ansible, cloned this repository and ran `docker compose up -d --build`. [`aws/deploy.sh`](aws/deploy.sh) redeploys by hand. **After the first boot the server was switched to [`compose.prod.yaml`](compose.prod.yaml): it now runs the images published to GHCR by `backend-cd.yml` and a Watchtower container replaces a container automatically whenever a new image is published (push → tests → image → live restart).**
- **Security Group `airline-sg` inbound rules:** TCP **22** (SSH, one administrator `/32` only), TCP **80** (HTTP) and TCP **443** (HTTPS) from anywhere — nothing else. Port 8000 and the optional ML port are closed; the browser reaches the API through Nginx on port 80.
- **Remote management:** an IAM role `airline-ssm-role` (AWS-managed policy `AmazonSSMManagedInstanceCore`) is attached so commands such as the Ansible run can be sent through AWS Systems Manager.

**Evidence: AWS**

*Live web application on the EC2 public IP*

![Live site on EC2](docs/evidence/ec2-live-site.png)

*PHP backend health endpoint on EC2 (`"engine":"php-native"`)*

![PHP health on EC2](docs/evidence/ec2-php-health.png)

*EC2 instance running (`t3.small`, 3/3 checks passed)*

![EC2 instance](docs/evidence/ec2-instance.png)

*Security Group inbound rules: 22, 80, 443*

![Security group](docs/evidence/ec2-security-group.png)

**Ansible** ([`ansible/`](ansible)): `inventory.ini` targets the running containers `airline-php` and `airline-frontend` through the `community.docker.docker` connection plugin (`airline-ml` is listed as a comment for the optional Python service). `install_monitoring.yml` installs and verifies `htop`, `curl` and `net-tools` in every container in one execution, using `apt` (Debian PHP container) or `apk` (Alpine Nginx container), and only when something is missing.

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml     # run 1: changed=1 per container (installs what is missing)
ansible-playbook install_monitoring.yml     # run 2: changed=0 (idempotent)
```

**Real execution log from the EC2 instance:** [`docs/evidence/ansible_run_output.txt`](docs/evidence/ansible_run_output.txt) — run 1: `changed=1` for both containers; run 2: `changed=0` for both; all three commands verified in each container.

## 6. Research manuscript & citation

IEEEtran journal manuscript (target journal: **IEEE Access**): LaTeX source [`paper/main.tex`](paper/main.tex), bibliography [`paper/references.bib`](paper/references.bib) (34 references verified against Crossref/DataCite/OpenAlex records; see [`paper/ref_metadata.json`](paper/ref_metadata.json)), figures in [`paper/figures/`](paper/figures), compiled PDF [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf). It contains the section *System Architecture, DevOps Pipeline & Reproducibility* (Section VII-B). Every number in the paper is generated from [`reports/results/`](reports/results) by `python reports/run_experiments.py`, `python paper/make_tables.py` and `python paper/make_figures.py`; build instructions are in [`paper/README.md`](paper/README.md), research decisions in [`reports/decisions.md`](reports/decisions.md), and the project profile and requirement audit in [`reports/project_profile.md`](reports/project_profile.md). The earlier draft is kept in `archive/2026-12-21/paper/`.

Citation (author details to be completed): *[Author], "Reproducing and Stress-Testing Airline Passenger Satisfaction Prediction on 129,880 Survey Records: Held-Out Evaluation, Unseen-Group Generalisation and a Reproducible PHP Delivery System," manuscript prepared for IEEE Access, 2026.*

## Requirement checklist (assignment modules → where to look)

| Module | Requirement | Where |
|---|---|---|
| 1 | Repo with dataset, branching, separate PHP and frontend CI | [`dataset/`](dataset), branches `main` / `develop` / `feature/php-backend`, `backend-ci.yml`, `frontend-ci.yml`, CI screenshots in section 4 |
| 2 | Dockerfiles, `.dockerignore`, semantic tags, single-command Compose with bridge network and `.env` | `backend-php/`, `frontend/`, `ml-service/` Dockerfiles + `.dockerignore`, [`compose.yaml`](compose.yaml), [`.env.example`](.env.example), **[`docker compose ps` output from EC2](docs/evidence/docker_compose_ps.txt)** |
| 3 | REST API + CORS, E2E flows, combined pipeline gating deployment | [`backend-php/src`](backend-php/src), [`tests/e2e/run_e2e.sh`](tests/e2e/run_e2e.sh), `integration-e2e.yml`, **[E2E pipeline log (29 assertions)](docs/evidence/integration-e2e-log.txt)**, live UI at the top |
| 4 | EC2 with Docker/Compose, least-privilege Security Group, public URL | Section 5 and the live links at the top |
| 5 | Idempotent Ansible playbook + LaTeX manuscript and PDF | [`ansible/`](ansible), [`docs/evidence/ansible_run_output.txt`](docs/evidence/ansible_run_output.txt), [`paper/main.tex`](paper/main.tex), [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf) |

## Repository layout

```
backend-php/   PHP API (Composer, PHPUnit, PHPStan, Dockerfile, .dockerignore, native model data/model.json)
ml-service/    Python model training/export + optional Flask inference service
frontend/      Angular UI (Dockerfile, Nginx config, ESLint, Karma tests)
dataset/       train.csv, test.csv, preprocessing scripts
ansible/       inventory.ini, install_monitoring.yml
aws/           EC2 provisioning, bootstrap and deploy scripts
scripts/gh/    GitHub CLI automation (setup, deploy, status)
paper/         LaTeX manuscript (main.tex), bibliography, figures, build scripts, compiled PDF
reports/       experiment script, result files (JSON), decision log, project profile
src/ notebooks/ tests/ docs/   research workflow, Python + E2E tests, methodology, findings, evidence
.github/workflows/   backend-ci, frontend-ci, backend-cd, integration-e2e, deploy-pages
compose.yaml  compose.prod.yaml  .env.example  README.md
```

`docs/RESEARCH_PAPER.*` is the earlier working paper (written before the official test file was available); the submission manuscript is `paper/Journal_Manuscript.pdf`.

## Known limits

- The live site uses plain HTTP and a non-reserved public IP; a domain, TLS and an Elastic IP would be the next production steps.
- SQLite is used for users, sessions and submissions (fine for this demo, not for several backend instances).
- Automatic restart on the live server is done with **Watchtower** (it polls the registry every 30 s). The `restart-self-hosted` and `restart-ssh` jobs in `backend-cd.yml` are alternatives and stay skipped unless `DEPLOY_MODE` is set (see [`docs/BACKEND_CD.md`](docs/BACKEND_CD.md)).
- Review licensing and privacy before publishing derived data.
