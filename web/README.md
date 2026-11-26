# Web dashboard

Phase 2 dashboard. It is a static page with no build step and no Python runtime at serve time: it reads `web/data/dashboard.json`, produced by `python pipeline.py publish-web`.

## Run locally

From the repository root:

```powershell
python pipeline.py publish-web
python -m http.server 8000
```

Open `http://localhost:8000/web/`. Open the page over HTTP rather than by double-clicking `index.html`, because browsers block `fetch()` from `file://`.

## Deploy

`.github/workflows/dashboard.yml` runs the pipeline on pushes to `main` and deploys the `web/` folder with GitHub Pages. In the repository settings, set **Pages → Build and deployment → Source** to **GitHub Actions**. Raw downloads are cached between runs.

## What it shows

- Major roads coloured by congestion index, with an hour-of-day selector
- Matched trip counts, match rate and mean congestion index
- Top corridors by congestion index
- Data sources, assumptions and limitations from `outputs/analysis_summary.json`

The dashboard deliberately shows no budgets, savings or unverified impact claims.
