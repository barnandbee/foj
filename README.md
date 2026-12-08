# Work Futures Explorer

An independent, searchable visualisation of the World Economic Forum *Future of Jobs Report 2027*. It is not produced or endorsed by the World Economic Forum. See [SPEC.md](SPEC.md) for the scope and the data rules.

## Layout

```
pipeline/         Python extraction scripts (PDF -> JSON)
site/             Static web app (Vite, no framework)
site/public/data/ Generated JSON the site reads (committed)
```

## Regenerating the data

The source PDF is not in the repository. Place it at `data/raw/report.pdf`, then:

```
cd pipeline
python3 build.py        # add --qa to print every figure's title, source and value counts
```

This writes `site/public/data/`: one JSON file per figure, `figures.json` (all figures), `entities.json` (jobs, skills, trends, industries, regions and their figure references and passage mentions) and `report/passages.json` (report text with page numbers).

## Running the site

```
cd site
npm install
npm run dev             # local server
npm run build           # static build in site/dist
```

`npx vite build --mode preview` makes a build that loads fonts from Google Fonts instead of bundling them.

## Deploying

`.github/workflows/pages.yml` builds `site/` and deploys it with GitHub Pages on every push to `main` that touches `site/`, or when run by hand from the Actions tab. In the repository settings, set **Pages → Source** to **GitHub Actions**.
