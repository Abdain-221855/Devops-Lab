# Angular research showcase

This is a single-page Angular application. It reads aggregate analysis JSON and generated figures from `src/assets/` (no passenger-level rows) and calls the PHP REST API under `/api` for login, the record catalog, and research-model predictions; Nginx proxies `/api` to the `backend-php` container (see the root `compose.yaml`). If generated assets are absent, the app presents a clear not-generated state.

## Local setup and build

From the repository root, first generate outputs:

```powershell
python -m pip install -r requirements.txt
python src/airline_satisfaction/analysis.py
```

Then install and build the site:

```powershell
Set-Location frontend
npm ci
npm run build
npm run lint
npm test
```

For a local development server, run `npm start` from `frontend`. Production output is `frontend/dist/airline-satisfaction/browser/`.

## GitHub Pages

The Angular build sets a relative base URL (`./`) and uses in-page anchor navigation rather than client-side routes. This avoids assuming a repository slug or custom domain and supports publishing the static output from a project subpath.

The repository's deployment workflow builds the site and publishes `dist/airline-satisfaction/browser/` on pushes to `main`. The live project URL is [https://abdain-221855.github.io/Devops-Lab/](https://abdain-221855.github.io/Devops-Lab/). The production build and deployment completed successfully in [GitHub Actions](https://github.com/Abdain-221855/Devops-Lab/actions/runs/39912297817).

Before publishing, run the Python workflow and verify the generated data and figures are aggregate-only. No raw CSV is copied into the web application.

## Output provenance

`src/assets/data/analysis.json` is produced from `reports/tables/site_data.json`; `src/assets/figures/` receives the generated plots. Both are generated when the analysis script runs. Paper numbers are labeled as paper-reported in the UI and remain separate from computed metrics. The missing official test CSV is not reconstructed or substituted.
