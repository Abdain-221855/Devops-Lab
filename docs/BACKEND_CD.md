# Backend CI/CD automation (PHP)

Everything the PHP backend needs is automated from a `git push`.

```
git push (backend-php/**)
   │
   ├─ backend-ci.yml  (every branch / PR)   composer install → php -l → PHPStan → PHPUnit → build Docker image → start the container → curl smoke tests
   │
   └─ backend-cd.yml  (push to main)        PHPUnit/PHPStan/lint again → build image → push to GHCR (:latest, :v1.0.0, :v1.0.0.<run>, :sha-<commit>)
                                              └─ restart: the running container is replaced by the new image
```

## The backend is pure PHP

`backend-php/` serves the whole API (auth, catalog CRUD, submissions) **and** the research model: the trained logistic-regression
pipeline is exported to `backend-php/data/model.json` (`python ml-service/export_php_model.py`) and scored by `LogisticModel` in PHP.
PHPUnit proves parity with scikit-learn (25 reference cases to 1e-9; a 2,000-row check matched to 2e-16). The Python Flask service is
now optional (`MODEL_ENGINE=http`, `docker compose --profile python-ml up`).

## How the container restarts on every push

Pick a mode with the repository variable `DEPLOY_MODE` (set it with the GitHub CLI, see below):

| Mode | What restarts the container | Needs |
|---|---|---|
| `watchtower` (default) | Host runs `compose.prod.yaml`; **Watchtower** polls GHCR every 30 s, pulls the new `airline-backend-php:latest` and recreates the container | a Docker host; GHCR package set to public (or `docker login ghcr.io`) |
| `self-hosted` | `restart-self-hosted` job runs on a GitHub self-hosted runner on your machine: `docker compose pull && up -d`, then health check | a self-hosted runner |
| `ssh` | `restart-ssh` job SSHes to a Docker host and does the same | secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY` |

### Demo on a laptop (watchtower)

```bash
export GHCR_OWNER=abdain-221855
docker compose -f compose.prod.yaml up -d        # backend :8000, frontend :80, watchtower
curl localhost:8000/api/health                   # {"status":"ok",...,"engine":"php-native"}
# now push any change under backend-php/ to main: CI tests it, CD publishes the image, Watchtower restarts airline-php
docker logs -f airline-watchtower
```

## GitHub CLI automation (`scripts/gh/`)

```bash
gh auth login                       # once; needs repo + workflow scopes
scripts/gh/setup.sh watchtower      # sets DEPLOY_MODE (use ssh/self-hosted + DEPLOY_* env for those modes), enables workflows
scripts/gh/deploy.sh                # gh workflow run backend-cd.yml + gh run watch --exit-status
scripts/gh/status.sh                # latest run of every pipeline + image name
```

## Local equivalents of the pipeline

```bash
cd backend-php && composer install && composer lint && composer stan && vendor/bin/phpunit
docker build -t airline-backend-php:local backend-php
docker run -d -p 8080:80 airline-backend-php:local && curl localhost:8080/api/health
```

## Deploying to AWS EC2 from AWS CloudShell (no keys to share)

1. AWS Console → open **CloudShell** (terminal icon, top bar). It already has your credentials and the AWS CLI.
2. Run (replace the IP with your own public IP from <https://checkip.amazonaws.com>; it is the only address allowed to SSH):

```bash
git clone https://github.com/Abdain-221855/Devops-Lab.git && cd Devops-Lab
AWS_REGION=$(aws configure get region || echo us-east-1) bash aws/provision_ec2.sh <YOUR-IP>/32
```

3. After ~5–8 minutes open `http://<printed-public-ip>/` (UI) and `http://<printed-public-ip>/api/health`.
4. Ansible proof (from the instance, via SSH or the console's *Connect → EC2 Instance Connect*):

```bash
cd ~/Devops-Lab/ansible && sudo ansible-playbook install_monitoring.yml && sudo ansible-playbook install_monitoring.yml
```
