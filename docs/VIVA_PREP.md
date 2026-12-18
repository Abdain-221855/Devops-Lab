# Viva preparation sheet — PHP backend first, then DevOps and research

**Student:** Syed Abdain Tariq (221855) · **Live app:** <http://54.153.251.175/> · **Repo:** <https://github.com/Abdain-221855/Devops-Lab>

How to use: read section 1 aloud once (30 seconds), memorise section 3, rehearse the demo in section 8, then skim the Q&A. Answers are written the way you can say them.

---

## 1. The project in 30 seconds

"I took a research paper on airline passenger satisfaction, replicated it, added my own experiment on how well the model works for a passenger group it has never seen, and then turned the result into a real deployed system. The **backend is written entirely in PHP**: it handles accounts and sessions, a catalog of passenger records, saved results, and it even runs the trained model itself. An Angular site talks to it through Nginx. Everything is in Docker, tested automatically by GitHub Actions on every push, deployed on AWS EC2, configured with Ansible, and written up as an IEEE-style paper."

---

## 2. What is done (by assignment module)

| Module | Requirement | Done | Proof |
|---|---|---|---|
| 1 | Repo, dataset, separate CI for PHP and frontend | Yes | `backend-ci.yml`, `frontend-ci.yml`, `dataset/`, CI screenshots in README |
| 2 | Dockerfiles, `.dockerignore`, semantic tags, one-command Compose, bridge network, `.env` | Yes | `compose.yaml`, `.env.example`, tags `v1.0.0` / `latest` / `sha-…` |
| 3 | REST API + CORS, E2E flows, third pipeline that gates deployment | Yes | `integration-e2e.yml`, `tests/e2e/run_e2e.sh` (29 assertions) |
| 4 | EC2 with Docker, strict Security Group, public URL | Yes | Live URL, Security Group screenshot (22 admin-only, 80, 443) |
| 5 | Idempotent Ansible + LaTeX paper and PDF | Yes | `docs/evidence/ansible_run_output.txt` (run 1 changed, run 2 `changed=0`), `paper/Journal_Manuscript.pdf` |
| Extra | Push-triggered backend build/publish/restart, GitHub CLI scripts | Yes | `backend-cd.yml`, `scripts/gh/`, `docs/BACKEND_CD.md` |

---

## 3. Numbers to memorise

| Item | Value |
|---|---|
| Dataset | Kaggle airline passenger satisfaction: 103,904 train rows, 25,976 test rows, 22 predictors |
| Primary model | Logistic regression, **87.19 % accuracy, ROC-AUC 0.9256** on the official test set |
| PCA model | 84.07 % accuracy (10 components) |
| Baseline paper | Wang (2023): 87.5 % (original variables), 85.0 % (10 factors) |
| My experiment | Unseen travel group: **56.44 %** (business held out), **49.38 %** (personal held out) vs majority baselines 41.74 % / 10.17 % |
| PHP tests | **13 PHPUnit tests, 106 assertions**, PHPStan level 6, `php -l` |
| Other tests | 10 Python, 4 Angular (Karma), **29 end-to-end assertions** |
| PHP model parity | PHP probabilities match scikit-learn to **2×10⁻¹⁶** on 2,000 rows |
| Catalog | 60 records sampled from the test file |
| Token lifetime | 24 hours (86,400 s) |
| Upload limit | 100 CSV rows per request |
| AWS | `ap-southeast-2` (Sydney), `t3.small`, Ubuntu 24.04, ports 22 (one admin IP), 80, 443 |
| Pipelines | Backend CI, Frontend CI, Integration E2E, Backend CD (+ Pages deploy) |

---

## 4. PHP backend — how it works

**Location:** `backend-php/` · plain PHP 8.3, no framework · ~930 lines in `src/`.

### Request lifecycle (say this when asked "walk me through a request")
1. Apache sends every request to `public/index.php` (rewrite rule in `.htaccess`).
2. `index.php` opens the SQLite database, creates the tables if missing, seeds the catalog once, chooses the model engine from `MODEL_ENGINE`, and builds the `App`.
3. `Request::fromGlobals()` turns the HTTP request into an object (method, path, headers, JSON body, uploaded files).
4. `App::handle()` routes by method and path. For protected routes it calls `authenticate()` (looks up the bearer token).
5. The handler returns a `Response` (status, JSON body, headers). `withCors()` adds the CORS headers if the browser origin is allowed. `send()` prints it.
6. Any unexpected exception is caught, logged, and returned as a generic 500 so internals never leak.

### File by file

| File | Job |
|---|---|
| `public/index.php` | Entry point / wiring (the "composition root") |
| `src/App.php` | Router and all handlers: auth, catalog CRUD, predict, submissions, CORS |
| `src/Request.php`, `src/Response.php` | Small value objects, so the app is testable without a web server |
| `src/Database.php` | PDO SQLite connection, schema creation, catalog seeding |
| `src/FeatureValidator.php` | Validates one passenger record (required keys, allowed categories, numeric ranges, integer ratings 0–5) |
| `src/LogisticModel.php` | **The research model in PHP**: standardise, one-hot, dot product, sigmoid, top-5 explanation |
| `src/MlClient.php` | Interface: `predict`, `predictUpload`, `isHealthy` |
| `src/PhpMlClient.php` | Engine 1 (default): scores inside PHP using `LogisticModel` |
| `src/HttpMlClient.php` | Engine 2 (optional): calls the Python Flask service over HTTP with cURL |
| `data/model.json` | Exported coefficients, means, scales, categories |
| `data/catalog_seed.json` | The 60 catalog records |
| `tests/` | `AppTest` (9), `ModelParityTest` (4), `FakeMl` (test double) |

### Database (SQLite, via PDO)
`users` (name, unique email, password hash) · `sessions` (token hash, user, expiry) · `catalog` (features JSON, class, travel type, label, owner) · `submissions` (user, optional catalog id, features, prediction, probability, time).

### Security design (a favourite viva topic)
- **Passwords:** `password_hash()` with the default algorithm (bcrypt) and `password_verify()`; never stored in plain text.
- **Sessions:** login creates a random 32-byte token (`random_bytes`) shown to the client once. The database stores only its **SHA-256 hash**, so a database leak does not leak usable tokens. Tokens expire after 24 h and logout deletes them.
- **SQL injection:** every query uses PDO **prepared statements** with bound parameters.
- **Authorisation:** users can read only their own submissions and change only catalog records they created; the 60 seeded records are read-only (403).
- **Input validation:** server-side, strict types and ranges; unknown or missing fields are rejected with 400.
- **CORS:** allow-list from `CORS_ALLOWED_ORIGINS`; an unlisted origin gets no CORS header; preflight (`OPTIONS`) is handled.
- **Errors:** generic 500 message, details only in the server log.
- **Secrets:** none in the repo; configuration comes from environment variables (`.env.example` documents them).

### The model inside PHP (say this confidently)
"The trained scikit-learn pipeline is: numeric columns standardised as (x − mean) / scale, categorical columns one-hot encoded, then logistic regression. I export those parameters to `model.json`. PHP computes z = intercept + Σ wᵢ·xᵢ and the probability p = 1 / (1 + e^(−z)); at 0.5 or above it predicts 'satisfied'. There are 27 inputs: 18 numeric (4 numeric + 14 ratings) plus 9 one-hot columns. The explanation returned is the five features with the largest |xᵢ·wᵢ|. A PHPUnit parity test compares 25 reference predictions from scikit-learn, and a 2,000-row check agreed to 2×10⁻¹⁶."

### Tooling
- **Composer:** dependencies and autoloading (PSR-4 namespace `App\`); scripts `composer lint`, `composer stan`, `composer test`.
- **`php -l`:** syntax check of every file. **PHPStan level 6:** static type analysis. **PHPUnit 11:** unit tests.

---

## 5. PHP viva questions and answers

**Q1. Why did you use plain PHP instead of Laravel or Slim?**
The assignment needs a PHP API with clear logic I can explain end to end. The app is small (about 930 lines), so a framework would add weight without adding understanding. The structure still follows good practice: separate request/response objects, a router, an interface for the model engine, and tests.

**Q2. How does routing work?**
`App::route()` compares the HTTP method and path. Fixed paths use direct checks; paths with an id (for example `/api/catalog/5`) use a regular expression `#^/api/catalog/(\d+)$#`. Unknown routes return 404.

**Q3. How is authentication implemented?**
Register stores a bcrypt hash. Login verifies it and issues a random bearer token. The client sends `Authorization: Bearer <token>`. The server hashes the token and looks it up in `sessions`, checking it has not expired.

**Q4. Why bearer tokens and not PHP `$_SESSION` cookies?**
The frontend and API can be on different origins, and the API is meant to be stateless and usable from curl or other clients. Cookies would need extra CSRF and cookie-domain handling. A bearer token is simple, and storing only its hash keeps it safe if the database leaks.

**Q5. Why store a hash of the token?**
Same reason as passwords: if someone reads the database they still cannot use the tokens. Tokens are random and high entropy, so a fast hash (SHA-256) is enough; slow password hashing is only needed for low-entropy passwords.

**Q6. How do you prevent SQL injection?**
Only prepared statements with bound parameters through PDO. No query is built by concatenating user input.

**Q7. What validation do you do, and where?**
`FeatureValidator` checks: all 22 fields present, no unknown fields, categories from a fixed set, numeric values within dataset ranges, ratings integers from 0 to 5 (baggage 1 to 5). Registration checks name length, email format and password length (at least 8). Errors return 400 or 422 with a clear message.

**Q8. Explain the MlClient interface.**
It defines what the app needs from a model: predict one record, predict a CSV, report health. Two classes implement it: `PhpMlClient` (default, in-process) and `HttpMlClient` (calls the Flask service). The app does not care which one is used, so I can switch with an environment variable (`MODEL_ENGINE`), and tests use a fake. This is dependency inversion.

**Q9. Why move the model into PHP?**
The brief says the backend should be PHP and the system should not depend on a second runtime. Scoring a logistic regression only needs arithmetic, so PHP can do it exactly. Fewer containers, fewer network hops, and the same results (proved by the parity test). The Python service is still available as an optional engine.

**Q10. How do you know the PHP model is correct?**
`ModelParityTest` compares PHP output with scikit-learn probabilities for 25 fixed records (tolerance 10⁻⁹). I also ran 2,000 random test rows and the maximum difference was 2.2×10⁻¹⁶, which is floating-point rounding.

**Q11. What happens with a bad prediction request?**
The validator throws; `PhpMlClient` converts it to `status 400` with the message. For a saved submission, an invalid payload is rejected and nothing is stored.

**Q12. How is the catalog managed (CRUD)?**
List and details are public (with paging and filters on class, travel type, label). Create, update (label) and delete require a token and apply only to records the user created. Create validates the features through the same model validator.

**Q13. What does CORS do and how did you configure it?**
Browsers block cross-origin API calls unless the server allows the origin. `withCors()` compares the request `Origin` header with the allow-list from `CORS_ALLOWED_ORIGINS` and adds `Access-Control-Allow-*` headers; for `OPTIONS` preflight it returns 204. In production Nginx proxies `/api` so the browser sees one origin anyway.

**Q14. How is the CSV upload handled?**
`PhpMlClient::predictUpload` opens the file with `fgetcsv`, checks the header contains all 22 required columns, validates and scores row by row, and enforces a 100-row limit. It reports the failing row number in the error message.

**Q15. Why SQLite?**
Zero setup, file-based, perfect for a single-container demo, and PDO makes moving to MySQL or PostgreSQL a change of DSN. Limit: it does not suit several backend instances writing at once.

**Q16. How do you test the PHP code?**
PHPUnit, no web server needed: the `App` takes a `Request` and returns a `Response`. Tests use an in-memory SQLite database and the `FakeMl` double. They cover registration rules, duplicate emails, login/logout, catalog paging/filter/detail, CRUD ownership rules, auth-protected submissions, error passthrough, CORS, 404, and model parity.

**Q17. What do PHPStan and `php -l` add?**
`php -l` catches syntax errors. PHPStan (level 6) catches type errors without running the code, such as wrong argument types, undefined methods and missing return types.

**Q18. What does Composer give you?**
Dependency management (PHPUnit, PHPStan), `composer.lock` for reproducible installs, PSR-4 autoloading so I never write `require` for classes, and scripts for lint/stan/test.

**Q19. How is the PHP app packaged?**
A multi-stage Dockerfile: a Composer stage installs production dependencies; the final stage is `php:8.3-apache` with `mod_rewrite`/`mod_headers`, document root set to `public/`, a volume for the SQLite file, and a health check calling `/api/health`.

**Q20. What is `/api/health` for?**
Docker health checks, CI smoke tests, the load-balancer-style readiness check, and a quick demo: it returns PHP version and `"engine":"php-native"`.

**Q21. What would you improve next?**
A real database (MySQL/PostgreSQL), rate limiting on login, password reset, TLS with a domain, refresh tokens, and a proper migration tool.

**Q22. What is the difference between 400, 401, 403, 404, 409, 422 in your API?**
400 bad request or invalid features · 401 missing or invalid token · 403 authenticated but not allowed (changing someone else's or seeded record) · 404 not found · 409 email already registered · 422 well-formed but invalid data (for example weak password).

**Q23. Is the API idempotent / RESTful?**
It uses resource URLs and HTTP verbs: GET reads, POST creates, PUT updates, DELETE deletes, JSON bodies, and meaningful status codes. Deleting an already deleted record returns 404.

**Q24. How would a second developer run it?**
`cd backend-php && composer install && php -S 127.0.0.1:8000 -t public public/index.php`, or `docker compose up -d --build` from the repo root.

---

## 6. DevOps viva questions and answers

**Q25. Explain your pipelines.**
- **Backend CI** runs only on changes to `backend-php/**`: composer install, `php -l`, PHPStan, PHPUnit, uploads artifacts, then builds the Docker image, starts the container and smoke-tests it with curl.
- **Frontend CI** runs only on `frontend/**`: `npm ci`, ESLint, type check, Karma tests, production build.
- **Integration E2E** runs on pushes and pull requests to `main`: Python tests, then `docker compose up -d --build`, then 29 end-to-end assertions. Image publishing and the EC2 deploy job `need` this job, so a failing assertion blocks deployment.
- **Backend CD** runs on pushes to `main` touching the backend: tests, build the image, publish to GitHub Container Registry with tags `latest`, `v1.0.0`, `v1.0.0.<run>`, `sha-<commit>`, then restart containers using the chosen mode.

**Q26. What is "failure isolation"?**
Path filters mean a backend change triggers only the backend pipeline, and a frontend change only the frontend one. A failure in one never marks the other as passed or failed.

**Q27. How does a push restart the backend container?**
Backend CD publishes a new image. The host runs `compose.prod.yaml` with **Watchtower**, which polls the registry and recreates the container when the image changes. Alternatives built into the workflow: a self-hosted runner or SSH, chosen by the `DEPLOY_MODE` repository variable. *Honest note:* the restart jobs were skipped in CI (no mode configured), and the live EC2 stack runs images built from source at boot.

**Q28. What do the GitHub CLI scripts do?**
`scripts/gh/setup.sh` sets the `DEPLOY_MODE` variable (and secrets for SSH mode) and enables the workflows; `deploy.sh` triggers the CD workflow and follows it with `gh run watch`; `status.sh` prints the latest result of every pipeline.

**Q29. Why Docker Compose and what is in it?**
One command builds and starts everything reproducibly. Services: `backend-php`, `frontend` (and optional `ml-service` under a profile), all on the custom bridge network `airline-net`, with health checks, a named volume for the database, and configuration from `.env`.

**Q30. What are the image tags for?**
Semantic version `v1.0.0` identifies a release, `latest` is the moving pointer, `sha-<commit>` ties an image to an exact commit.

**Q31. What does the E2E script prove?**
Through the real stack and Nginx proxy: the frontend is served; health; register, duplicate register, bad password, login, `/me` with and without token; catalog list/filter/detail/404; catalog create/update/delete and permissions; prediction and invalid input; submissions with and without auth; CORS for an allowed and a blocked origin.

**Q32. Walk me through the AWS deployment.**
In AWS CloudShell, `provision_ec2.sh` creates a key pair, the Security Group `airline-sg` (22 from one admin address, 80 and 443 public) and an Ubuntu 24.04 `t3.small`. The user-data script runs at first boot: installs Docker, Compose and Ansible, clones the repo and runs `docker compose up -d --build`. No SSH was needed to deploy.

**Q33. Why that Security Group?**
Least privilege: only SSH from one address and web ports. The PHP port 8000 and any ML port are closed; the browser reaches the API through Nginx on port 80.

**Q34. Why did you attach an IAM role?**
`airline-ssm-role` with the AWS-managed `AmazonSSMManagedInstanceCore` policy lets me send commands (the Ansible run, the redeploy) through Systems Manager without opening SSH to my changing university IP.

**Q35. Explain your Ansible playbook.**
The inventory lists the running containers and uses the `community.docker.docker` connection plugin. The images differ (Debian for PHP, Alpine for Nginx) and may lack Python, so the tasks use the `raw` module with the right package manager. The install task first checks whether `htop`, `curl` and `netstat` exist and installs only what is missing; `changed_when` reports a change only when something was installed. Result: run 1 `changed=1` per container, run 2 `changed=0`.

**Q36. Why is idempotence important?**
Running automation repeatedly must be safe and predictable; Ansible should describe a desired state, not repeat actions blindly.

**Q37. Problems you hit and how you fixed them (good to volunteer).**
1. First Compose E2E run failed because my Dockerfile tried to compile PHP extensions the official image already contains; the gate blocked publishing, I removed that step, and it passed.
2. The university network changes my IP every minute, so SSH-based deployment was fragile; I moved deployment into the instance's user-data and used Systems Manager for commands.
3. A recreated container loses installed packages, which is why I re-ran Ansible after rebuilding the frontend.

---

## 7. Research viva questions and answers

**Q38. What is the research contribution?**
A leakage-safe replication of Wang (2023) plus my own experiment: train without one travel-purpose group (business or personal) and test on that unseen group. Result: 56.44 % and 49.38 % accuracy, better than the trivial baselines (41.74 % / 10.17 %) but far below the 87 % on the usual split, so strong in-distribution accuracy does not mean the model transfers.

**Q39. Why is the primary model without `TOTAL`?**
`TOTAL` is the sum of the rating columns, so it is redundant and close to the target. A sensitivity model including it reached almost the same accuracy (87.15 %), so it adds nothing.

**Q40. What does "leakage-safe" mean here?**
All preprocessing (imputation, scaling, encoding, PCA) is inside pipelines fitted on training data only.

**Q41. How did you compare with the paper?**
Holdout 87.66 % and test 87.19 % versus the paper's 87.5 %; PCA 84.55 % / 84.07 % versus 85.0 %. I do **not** claim an exact replication: the paper's protocol and factor extraction are not fully documented and my ten-factor `FactorAnalysis` fit did not converge.

**Q42. Why is accuracy lower on the unseen group?**
When business travel is held out, the model sees only personal travelers (10 % satisfied), learns a strong "dissatisfied" prior, and under-predicts. When personal travel is held out, the opposite happens. The travel-type-only baseline equals the majority class because that feature is constant after removing the group.

**Q43. What does the logistic regression tell you?**
The largest standardised coefficient is negative for personal travel; online boarding is a strong positive term. These are associations, not causal effects.

---

## 8. Live demo script (5 minutes)

1. **Show the site:** open <http://54.153.251.175/> (say "this is on AWS EC2, Sydney").
2. **Health check:** open `/api/health` → point at `"engine":"php-native"`: "the model runs inside PHP".
3. **Platform panel:** register → sign in → open a catalog record → *Run research model* → show the saved submission.
4. **Terminal (optional):** from the README "Two-minute demo" run `curl $API/health`, `curl $API/catalog?per_page=3`, one `POST /predict`.
5. **GitHub Actions:** show the four green workflows; open one **Integration E2E** run and point at the jobs.
6. **Push-triggered flow:** explain "a push under `backend-php/` triggers Backend CI (tests + container smoke test); on `main` Backend CD builds and publishes the image".
7. **AWS console:** Instance (running, 3/3 checks) and Security Group (22, 80, 443).
8. **Ansible log:** open `docs/evidence/ansible_run_output.txt` → run 1 changed, run 2 `changed=0`.
9. **Paper:** open `paper/Journal_Manuscript.pdf`.

If the live site is slow or down: show the screenshots in `docs/evidence/` and run the stack locally with `docker compose up -d --build`.

---

## 9. Tough questions and honest answers

- **"Is the restart-on-push really working?"** — "The pipeline builds and publishes the image and the restart mechanism is implemented (Watchtower, self-hosted runner or SSH). On the live server the stack was started from source at boot; I did not configure the restart secrets, so the restart jobs are skipped by design until `DEPLOY_MODE` is set."
- **"Why no HTTPS?"** — "Port 443 is open in the Security Group, but there is no domain or certificate yet; that is the next step (Elastic IP, domain, Let's Encrypt)."
- **"Did you write all of this yourself?"** — Be truthful about using an AI assistant for implementation, and be ready to explain every file in section 4; that is why this sheet exists.
- **"What if two users submit at the same time?"** — SQLite serialises writes; for real concurrency I would move to PostgreSQL/MySQL.
- **"Is the model good enough?"** — "87 % accuracy on the official test set, matching the paper; the unseen-group experiment shows its limits honestly."
- **"The IP address changes if you restart the instance?"** — "Yes, I did not allocate an Elastic IP."

---

## 10. Where things are (open these if asked)

- Backend code: `backend-php/src/App.php`, `LogisticModel.php`, `FeatureValidator.php`, tests in `backend-php/tests/`
- Pipelines: `.github/workflows/` · Compose: `compose.yaml`, `compose.prod.yaml`
- Ansible: `ansible/install_monitoring.yml` · AWS: `aws/`
- Paper: `paper/Journal_Manuscript.pdf` · Evidence: `docs/evidence/`
