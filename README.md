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

This writes `site/public/data/`: one JSON file per figure, `figures.json` (all figures), `entities.json` (jobs, skills, trends, economies, industries, regions and their figure references and passage mentions), `profiles.json` (the 109 Part II profiles, pp.119–339) and `report/passages.json` (report text with page numbers).

`build.py` stops if any Part II check fails: every profile must follow the same two-page template, ranks and track counts must agree, measured bars must match the printed net values, and the global benchmark must be identical across all profiles. `python3 part2.py <start page>` prints one profile as JSON, with any problems on stderr.

### Research section

The Research tab links the report to career theories and other research. Its data is built from three files in `pipeline/` and does not need the PDF:

- `research/theories.json`: the theory library, imported from the site owner's spreadsheets with `python3 -I research_import.py <MARCR summary.xlsx> <reference.xlsx>`. The spreadsheets are not committed.
- `research_papers.py`: the reading list (bibliographic details and public links only).
- `research_links.py`: the editorial themes, the skills crosswalk and the gaps, each citing report passage, figure and entity ids.

`python3 research.py` checks every id against the report data and writes `site/public/data/research.json`; `build.py` runs it at the end.

Only public material goes into these files: theory summaries, concepts, strengths, criticisms and references, and the bibliographic details of published work. Personal notes, unpublished drafts and any DOI or reference marked as unverified stay out.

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

### Sign-in

The deployed site opens with a sign-in screen. Its username and password are two repository secrets, `SITE_USERNAME` and `SITE_PASSWORD` (**Settings → Secrets and variables → Actions**). The workflow stops without deploying if either is missing. To change them, update the secrets and re-run the workflow from the Actions tab; everyone then signs in again. The username is not case-sensitive.

Only a SHA-256 hash of the two goes into the build. The sign-in keeps casual visitors out; it is not encryption. The repository is public, so the data files can still be read on GitHub and fetched by anyone who knows their addresses. The site also asks search engines not to index it.

Local builds have no sign-in screen unless you set the same two variables: `SITE_USERNAME=… SITE_PASSWORD=… npm run build`.
