# Visual assets

The Taskmarket mark and lockup are distributed under the brand kit's permission for entries to Taskmarket bounties. Both PNGs are exact copies from the supplied revision. The embedded lockup in the share card retains these terms. [Taskmarket brand kit](https://gist.github.com/ponderingdemocritus/05b7371bb286ab09c9f3f26bc2af9636/af55554d77b0627ff96b52a82a2f3b94b9cab387)

Instrument Serif Regular and Italic, Inter Tight Variable and Departure Mono are licensed under the SIL Open Font License 1.1. The font files and their original license notices are in `dist/assets/`. Instrument Serif and Inter Tight are WOFF2 web encodings of the kit's original fonts, with their glyph sets, copyright information and weights preserved. Departure Mono is the WOFF2 provided in the kit. The project's MIT license covers its own code.

The 1200 × 630 share card, `dist/assets/og.png`, plots Taskmarket's platform-wide daily `tasksCreated` field for the full UTC month of November 2026. Its 30 daily observations sum to 1,803 tasks, with a peak of 396 on November 26. A December 1 cross-check found all 30 values identical when the request omitted `chainId`, specified Tempo (4217), or specified Base (8453). This dated share image accompanies the dashboard's refreshed data. [Taskmarket platform time series](https://api.taskmarket.dev/api/stats/platform-time-series?range=all&bucket=day)
