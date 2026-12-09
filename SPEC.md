# Work Futures Explorer: specification

An independent, searchable visualisation of the World Economic Forum *Future of Jobs Report 2027* (published December 2026, 345 pages). Modelled on the Jobs and Skills Australia *Jobs and Skills Atlas*: a database you can search and browse, with every value traceable to the report.

## Decisions from the scoping interview

| Topic | Decision |
|---|---|
| Name | **Work Futures Explorer**. Subtitle: "An independent, searchable visualisation of the WEF Future of Jobs Report 2027". |
| Audience | Career practitioners (advisers, coaches, educators). Concise labels, methodology one click away. |
| Hosting | Public website on GitHub Pages from `barnandbee/foj`. |
| Look | Clean, independent data-atlas design. No WEF logo or branding. Clear credit line on every page. |
| Home screen | Search-first atlas: one search box across job roles, skills, trends, economies, regions, industries; every result opens a profile page. |
| Build order | Part I (Introduction + chapters 1–5) first, then Part II (economy, region, industry and industry-cluster profiles). |

## Data integrity rules

1. **Never estimate or adjust WEF data.** No interpolation, smoothing, rebasing, or derived totals that the report does not publish.
2. **Printed values** (numbers that appear as text in the report) are reproduced exactly as printed.
3. **Measured values**: where a chart shows a value only as a bar length or point position, the value is computed from the PDF's vector geometry (the exact shape coordinates, not a visual estimate) against the chart's printed axis. Every measured value is:
   - stored with `"src": "measured"`,
   - shown with a distinct visual style and a tooltip explaining how it was obtained,
   - kept separate from printed values (never mixed in one number).
   Measured values can differ from WEF's underlying figure by up to about 1 percentage point.
4. **Unidentifiable points are excluded.** If a chart point has no label tying it to a role/skill/economy (e.g. most dots in Figure 5.12), it is not attributed to anything.
5. **Partner data** (Coursera, LinkedIn, Indeed, Handshake, ADP, BetterUp, Workhuman, NVIDIA, etc.) is included but always tagged with its partner source, box number and page, and never presented as Future of Jobs Survey data.
6. **Every value carries provenance**: figure/table/box ID, page number, and source line as printed.

## Written content

- Report text is quoted **verbatim** with page references (key findings, per-profile "notable trends", definitions, methodology).
- Any help text written for the site (navigation hints, how-to-read notes) is visually labelled as site text, not WEF text.
- No interpretive "what this means" commentary, except in the Research section below.

## Research section

Added at the site owner's request: a separate tab linking the report to career theories and other research on work, skills and guidance.

- Themes from the report, each quoting the report verbatim (with page links) and citing its figures and profiles, then listing related career theories and papers with a one-line reason for each.
- A crosswalk from report skills to the concepts career theories use for them, with the report's printed values beside each skill.
- Themes the report weighs that the reading list barely covers.
- A page per theory (summary, concepts, strengths, criticisms, reference) and catalogues of all theories and papers.
- Everything in the section apart from quoted report text and printed values is site editorial, and every page says so. Theory rows the owner's notes mark as unconfirmed carry a reading note.
- Only public material is published: no personal notes, unpublished drafts or unverified references.

## Search

- Instant, typo-tolerant results grouped by type (Jobs, Skills, Trends, Economies, Regions, Industries, Report text, then the Research section's themes, theories and papers).
- Full-text search of the report, returning matching passages with page numbers.
- Search inside country data (Part II): e.g. "AI literacy" also lists economies where it ranks as a top core skill.
- No invented synonym/alias list.

## Features

- Profile pages for each job role, skill, trend (Part I), and each economy, region, industry, cluster (Part II).
- Chapter explorer: every Part I figure recreated interactively, with its WEF title, subtitle, source and notes.
- Side-by-side comparison of 2–4 economies/regions/industries (Part II).
- Rank all economies on any metric, with a world map (Part II).
- Shareable deep links for every view (hash-based URLs so they work on GitHub Pages).

## Access

- A sign-in screen with one shared username and password, set as repository secrets, keeps casual visitors out. It is a light barrier, not encryption: the repository and data files stay public.
- Pages ask search engines not to index the site.

## Out of scope

- Export to CSV/PNG (not requested).
- Data from other editions of the report.
- Any data not in the 2027 report.

## Repository layout

```
pipeline/         Python extraction scripts (PDF -> JSON)
site/             Static web app (Vite)
site/public/data/ Generated JSON consumed by the site
```

The source PDF is not committed to the repository.
