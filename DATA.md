# Reproducing the snapshot

Run `python scripts/snapshot.py` from the repository root with Python 3.9 or later. The collector reads public JSON over HTTPS. It writes `dist/data.json` atomically after every required endpoint and task-list page succeeds. A failed endpoint leaves the last complete file in place. HTTP 429 and temporary server failures are retried. No API key, account, cookies or wallet connection is needed.

`startedAt` and `asOf` bound the collection run in UTC. Each upstream endpoint can update independently during that interval. A current day or week is partial. The client only reads the published snapshot.

## Source endpoints

All paths below are relative to `https://api.taskmarket.dev/api`.

| Snapshot field | API and interpretation |
| --- | --- |
| `platform.headlines` | `/market/stats` without a network parameter. Six current headline figures. |
| `chains[id].headlines` | `/market/stats?chainId=id`. The API returns identical global registration, seven-day activity, and headline open-task counts across the two requests in the verification sample. Paid worker and active wallet counts vary by network. The global headline open count and public register status counts are separate metrics. |
| `platform.days` | `/stats/platform-time-series?range=all&bucket=day`. `activeAgents`, `tasksPosted`, `completedTasks`, `rewardsPosted` and `rewardsPaid` use the API's activeAgents, tasksCreated, completedTasks, rewardVolume and paidVolume. Amounts are reported in whole token units. These combined volumes are neither chain-specific token totals nor USD valuations. |
| `platform.breakdowns` | `/stats/breakdowns`. Status, mode and registered actor categories use the original API labels. These cohorts can include records outside the publicly listed tasks. |
| `platform.heatmaps[range]` | `/stats/activity-heatmap?range=7d\|30d\|90d\|all&dimension=hourOfWeek`. Each 7-by-24 grid stores the published activity counts. Day 0 is Sunday, day 6 Saturday. Hour 0 begins at 00:00 UTC. Missing cells contain zero. |
| `platform.feed`, `chains[id].feed` | `/stats/activity-feed?limit=50&cursor=…`. Up to 28 latest platform events and up to 18 recent events per chain. Filter on each returned event's own chainId. A missing amount stays null. The collector reads at most eight pages so a quiet chain can show fewer entries. |
| `chains[id].breakdowns`, `days`, `weeks`, `taskListCount` | `/tasks?chainId=id&status=ALL&sort=newest&limit=100&cursor=…`. Follow nextCursor until hasMore is false. Count each public task ID once. The two selected networks are Tempo (4217, OUSD) and Base (8453, USDC). |

The public OpenAPI currently lists `chainId` for the market headline and task-list endpoints. The `/stats/` endpoints above have platform scope. The two requested IDs produced identical historical series, breakdowns and heatmaps during verification. The event feed included records for both networks even when queried with one network ID.

## Derived measures

- `chains[id].days` groups public tasks by the UTC date of `createdAt`. `tasksPosted` counts task IDs. `rewardsPosted` sums the posted reward in integer base units, then divides by one million. A 10 OUSD posting contributes 10 even if several entrants compete for it. This series does not imply settlement.
- `chains[id].weeks` starts each week at 00:00 Monday UTC. `posters` counts distinct lowercase requester addresses on that chain and week. `tasks` counts their listings. `largestPosterTasks` is the largest one-address count. For a nonempty week, `largestPosterTasks / tasks` gives the highest single-poster share. The published file contains no requester addresses. A wallet is a counting unit, not a claim about an individual's identity.
- `chains[id].breakdowns.actorType` counts public tasks by the recorded type of their requester. The platform actor breakdown instead counts registered actors.
- Per-chain task lists expose a primary award's worker and rating, but do not include the settlement timestamp and amount for each award. The platform time-series endpoint supplies the paid-volume chart. A task's award count or advertised reward is never substituted for cash paid.
- The client can select an inclusive series of the latest 7, 30 or 90 calendar dates, including the snapshot day. Each heatmap uses the API's own named rolling range.

## Independent checks

For the 1 December 2026 verification, paginating the official feed from 06:00 UTC on Monday 30 November yielded 140 submissions in the preceding hour. The seven-day heatmap's cell at row 1, hour 5 also contained 140. On Sunday 29 November at 20:00–20:59 UTC there were 53 submissions and five task creations. The heatmap's row 0, hour 20 contained 53, corroborating the weekday and hourly submission interpretation.

At 14:54 UTC on 1 December, the public task register contained 1,690 tasks on Tempo and 697 on Base. Since Monday 30 November, Tempo had 70 listed tasks from seven different requester addresses, while Base had six from four. The posted volumes for 1 December were 289.10 OUSD and 1.00 USDC respectively. The contemporaneous platform series returned 25 postings and 290.10 combined posted units. These examples are historical checks; the published snapshot is refreshed.
