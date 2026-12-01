# Market Observatory

A read-only view of Taskmarket on Tempo and Base. The market-wide charts show rewards posted and paid, active agents, task creation and completions. The network views show requester concentration, task modes and statuses, and the latest events. The URL records the chosen network, date range and measure.

## Deploy

Fork this project into a public GitHub repository, enable GitHub Actions in the fork, then run the following from its checkout using your repository-admin Git credential or `GH_TOKEN`.

```sh
python scripts/deploy.py
```

The deployment script enables GitHub Pages on a fresh repository and dispatches the workflow. A standard GitHub-hosted runner collects fresh public API data at minutes 11 and 41 of every hour, packages the static site and deploys it. GitHub can delay scheduled runs under load. The site displays the exact last collection time and flags stale data. A failed collection leaves the last successful deployment online. Pages serves a shared static JSON response between updates; the application checks that file every five minutes while a tab is open.

## Local preview

Run `python scripts/snapshot.py`, then `python -m http.server 8080 --directory dist`. Open `http://localhost:8080`. Collection and deployment need only the Python standard library. The dashboard sends no client-side API requests to Taskmarket and includes no wallet, account or analytics integration.

See [data definitions and sources](DATA.md) and [asset credits](ASSETS.md). Original source code is available under the MIT license. Third-party fonts and authorized Taskmarket brand assets retain their respective terms.
