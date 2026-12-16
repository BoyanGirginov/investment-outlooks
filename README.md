# Investment outlooks

[Browse the library](https://boyangirginov.github.io/investment-outlooks/) · [Start with 20 readings](https://boyangirginov.github.io/investment-outlooks/?year=2027&catalogue=start) · [Download Excel](downloads/Outlooks-2027.xlsx)

An annual reading list for comparing market forecasts from investment banks, hedge funds, private market investors, ETF issuers, independent researchers and economic institutions. The 2027 edition opened on 16 December 2026 with 134 entries.

## Using the library

- Pick a catalogue or search for a publisher, topic or title. Select **PDF only** for direct document links.
- Use **Copy link** to share a filtered view. Bookmarks on **My shelf** stay in your browser. Export them as CSV to keep a copy.
- **Newly added** shows recent additions to the library. Those dates record when items entered the catalogue.
- [Suggest a report or flag a broken link](https://github.com/BoyanGirginov/investment-outlooks/issues/new). Include the publisher, edition, title and original URL.

Reports stay on the publishers’ sites. Some publishers limit access or replace their outlook at the same address each year. Publication names may be shortened. The directory distinguishes broad outlooks, thematic reports, short summaries, economic projections and related commentary. Forecasts reflect their authors’ views at publication.

## Maintaining the collection

Serve this directory with any static HTTP server. For example, run `python -m http.server 8080` and open [localhost](http://localhost:8080/). The site uses plain HTML, CSS and JavaScript. GitHub Pages serves the root of `main`.

1. Edit [data/2027.json](data/2027.json). Set each entry’s `added` date to the day it first appears in the library. Change the edition’s `updated` date whenever you revise its contents. Put shortlisted entries first and set `shortlist` to true for those entries.
2. Keep the optional Excel snapshot in `downloads/` in sync. To add an edition, create another year file with the same fields, add its year to the selector in `index.html` and put the latest year first.
3. Run `node check-links.mjs --validate` to check the catalogue offline. Run `node check-links.mjs` to check publisher URLs too. Use Node.js 22 or newer.

The weekly GitHub Actions check reports missing links separately from access restrictions and timeouts. Review the run summary before replacing a link. A successful response alone does not establish that the publisher still serves the same edition.

