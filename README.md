# Investment outlooks

[Browse the library](https://boyangirginov.github.io/investment-outlooks/) · [Start with 20 readings](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=start) · [Download Excel](downloads/Outlooks-2027.xlsx)

An annual reading list for comparing market forecasts from investment banks, hedge funds, private market investors, ETF issuers, independent researchers and economic institutions. The 2027 edition has 190 entries across 10 catalogues as of 23 December 2026.

## Browse the 2027 catalogues

[AI and industry](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=ai-industry) brings together 16 studies of AI adoption, productivity, business value and investment. The [McKinsey chart](https://www.mckinsey.com/mgi/our-research/business-value-and-disruption-from-ai#:~:text=AI%20value%20at%20stake%20varies%20widely%20by%20industry) compares potential value in 2035 with US industry value added in 2025.

| Investment teams | Markets and research | Other collections |
| --- | --- | --- |
| [Banks and wealth managers](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=banks-wealth) | [Venture and technology](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=venture-technology) | [Public forecasts](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=public-forecasts) |
| [Hedge funds](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=hedge-funds) | [ETF issuers](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=etf-issuers) | [Research and ratings](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=research-ratings) |
| [Private markets](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=private-markets) | [Asset managers](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=asset-managers) | [Commodities and property](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=commodities-property) |

[Latest additions](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=new) · [Direct PDFs](https://boyangirginov.github.io/investment-outlooks/?year=2027&pdf=1) · [Weekly link checks](https://github.com/BoyanGirginov/investment-outlooks/actions/workflows/check-links.yml)

### Daily updates

[Daily outlooks](https://github.com/BoyanGirginov/investment-outlooks/actions/workflows/daily-outlooks.yml) runs at 08:17 Europe/Sofia every day. It checks [publisher sitemaps and research pages](automation/sources.txt) for public, dated 2027 outlooks published in the past 14 days. The run summary lists the sources checked and any access restrictions. Some sites limit requests or publish only PDFs. The automated scan can miss those releases.

The scanner reads the publication date on each article and requires an explicit 2027 outlook title. It checks both primary and secondary links, English regional copies and publisher/title matches. Automated notes describe topics without making investment recommendations. The weekly link checker continues separately.

When new entries qualify, the job updates the catalogue, Excel directory and counts together. It verifies the public JSON and workbook after publishing. Empty runs leave the edition date unchanged. A batch of more than 12 entries, a mismatch between Excel and the catalogue, or fewer than a third of publisher indexes responding stops publication.

Use **Run workflow** on the Actions page with **Preview without publishing** selected for a dry run. To review locally with Python 3.11 or newer, run `python3 automation/test_daily.py` and `python3 automation/refresh.py`. Add `--write` to apply the proposed batch locally. The script does not commit or push on its own. Disable **Daily outlooks** in Actions to pause automated updates.

### Coverage notes

The [ETF issuers catalogue](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=etf-issuers) includes 31 publications. Broad market outlooks, thematic studies, surveys and interviews have separate entries. For example, Global X’s market outlook, its *Charting Disruption* series and the Canadian team’s *Shifting Gears* are distinct publications. Some publishers limit access to professional investors or require registration.

Some entries cover individual topics or interviews. For example, Blackstone’s conversation with Jon Gray is listed as related commentary. Citadel Securities publishes market notes and is distinct from the Citadel hedge fund.

## Using the library

- Pick a catalogue or search for a publisher, topic or title. Select **PDF only** for direct document links.
- Use **Copy link** to share a filtered view. Bookmarks on **My shelf** stay in your browser. Export them as CSV to keep a copy.
- **Newly added** shows recent additions to the library. It includes the full latest update. **Posted** records the publisher’s date. **Added** records when an item entered the catalogue.
- [Suggest a report or flag a broken link](https://github.com/BoyanGirginov/investment-outlooks/issues/new). Include the publisher, edition, title and original URL.

Reports stay on the publishers’ sites. Some publishers limit access or replace their outlook at the same address each year. Publication names may be shortened. The directory distinguishes broad outlooks, thematic reports, short summaries, economic projections and related commentary. Forecasts reflect their authors’ views at publication.

## Maintaining the collection

Serve this directory with any static HTTP server. For example, run `python -m http.server 8080` and open [localhost](http://localhost:8080/). The site uses plain HTML, CSS and JavaScript. GitHub Pages serves the root of `main`.

1. Edit [data/2027.json](data/2027.json). Set each entry’s `added` date to the day it first appears in the library. Change the edition’s `updated` date whenever you revise its contents. Put shortlisted entries first and set `shortlist` to true for those entries.
2. Keep the optional Excel snapshot in `downloads/` in sync. To add an edition, create another year file with the same fields, add its year to the selector in `index.html` and put the latest year first.
3. Run `node check-links.mjs --validate` to check the catalogue offline. Run `node check-links.mjs` to check publisher URLs too. Use Node.js 22 or newer.

The weekly GitHub Actions check reports missing links separately from access restrictions and timeouts. Review the run summary before replacing a link. A successful response alone does not establish that the publisher still serves the same edition.

