"""Build the public Market Observatory snapshot using the Python standard library."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
import gzip
import json
import os
from pathlib import Path
import socket
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API = "https://api.taskmarket.dev/api"
NETWORKS = {4217: ("Tempo", "OUSD"), 8453: ("Base", "USDC")}
RANGES = ("7d", "30d", "90d", "all")
OUTPUT = Path(__file__).resolve().parents[1] / "dist" / "data.json"


def utc_now():
    return datetime.now(timezone.utc)


def iso(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def tokens(value):
    """Convert the API's integer millionths only after accumulating integers."""
    raw = int(value)
    if raw % 1_000_000 == 0:
        return raw // 1_000_000
    return float(Decimal(raw) / 1_000_000)


def retry_delay(error, attempt):
    if isinstance(error, HTTPError):
        header = error.headers.get("Retry-After", "")
        if header.isdigit():
            return max(1, int(header))
        if header:
            try:
                return max(1, (parsedate_to_datetime(header) - utc_now()).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
    return 2 ** attempt


def fetch(path, **query):
    url = f"{API}/{path}" + ("?" + urlencode(query) if query else "")
    request = Request(url, headers={
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "User-Agent": "MarketObservatory/1.0 (public Taskmarket bounty dashboard)",
    })
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
                if response.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                data = json.loads(raw)
                if isinstance(data, dict) and "error" in data:
                    raise ValueError(f"API error on {path}")
                return data
        except (HTTPError, URLError, TimeoutError, socket.timeout, EOFError) as error:
            if isinstance(error, HTTPError) and error.code not in (408, 425, 429, 500, 502, 503, 504):
                raise
            if attempt == 3:
                raise
            time.sleep(retry_delay(error, attempt))


def counts_as_rows(counter, key):
    return [{key: value, "count": count} for value, count in sorted(counter.items())]


def utc_date(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Task creation time has no UTC offset")
    return stamp.astimezone(timezone.utc).date()


def chain_data(chain, started):
    name, token = NETWORKS[chain]
    headlines = fetch("market/stats", chainId=chain)
    for key in ("registeredWorkers", "activeWorkers7d", "activeAgents7d", "openTasks", "paidWorkers", "activeWallets"):
        if not isinstance(headlines[key], int):
            raise ValueError("Unexpected headline field " + key)
    seen_ids, cursors = set(), set()
    weekly = defaultdict(Counter)
    day_tasks, day_rewards, statuses, modes, actors = (Counter() for _ in range(5))
    query = {"chainId": chain, "status": "ALL", "limit": 100, "sort": "newest"}
    while True:
        page = fetch("tasks", **query)
        for task in page["tasks"]:
            if int(task["chainId"]) != chain:
                raise ValueError(f"Unexpected network in {name} task list")
            if task["id"] in seen_ids:
                continue
            seen_ids.add(task["id"])
            published = utc_date(task["createdAt"])
            requester = task["requester"].strip().lower()
            if not requester:
                raise ValueError("Missing task requester")
            monday = published - timedelta(days=published.weekday())
            weekly[monday][requester] += 1
            day_tasks[published] += 1
            day_rewards[published] += int(task["reward"])
            statuses[task["status"]] += 1
            modes[task["mode"]] += 1
            actors[task.get("requesterActorType") or "unknown"] += 1
        if not page["hasMore"]:
            break
        cursor = page["nextCursor"]
        if not cursor or cursor in cursors:
            raise ValueError(f"Task cursor failed to advance for {name}")
        cursors.add(cursor)
        query["cursor"] = cursor
    if not seen_ids:
        raise ValueError(f"Unexpected empty task register for {name}")

    weeks, days = [], []
    d = min(day_tasks)
    last_day = max(max(day_tasks), started.date())
    while d <= last_day:
        days.append({"date": d.isoformat(), "tasksPosted": day_tasks[d], "rewardsPosted": tokens(day_rewards[d])})
        d += timedelta(days=1)
    week = min(weekly)
    while week <= last_day:
        posters = weekly[week]
        weeks.append({
            "week": week.isoformat(), "posters": len(posters), "tasks": sum(posters.values()),
            "largestPosterTasks": max(posters.values(), default=0),
        })
        week += timedelta(days=7)
    if sum(r["tasks"] for r in weeks) != len(seen_ids):
        raise ValueError("Weekly task totals differ from the deduplicated register")
    return {
        "name": name, "token": token, "headlines": headlines,
        "breakdowns": {"status": counts_as_rows(statuses, "status"), "mode": counts_as_rows(modes, "mode"),
                       "actorType": counts_as_rows(actors, "actorType")},
        "days": days, "weeks": weeks, "taskListCount": len(seen_ids),
    }


def daily_platform():
    rows = fetch("stats/platform-time-series", range="all", bucket="day")
    result = [{
        "date": date.fromisoformat(row["bucket"]).isoformat(),
        "activeAgents": int(row["activeAgents"]), "tasksPosted": int(row["tasksCreated"]),
        "rewardsPosted": tokens(row["rewardVolume"]), "rewardsPaid": tokens(row["paidVolume"]),
        "completedTasks": int(row["completedTasks"]),
    } for row in rows]
    if not result or len({r["date"] for r in result}) != len(result):
        raise ValueError("Missing or duplicate platform day")
    return sorted(result, key=lambda r: r["date"])


def heatmap(period):
    data = fetch("stats/activity-heatmap", range=period, dimension="hourOfWeek")
    result = [[0] * 24 for _ in range(7)]
    used = set()
    for cell in data["cells"]:
        row, col, count = int(cell["row"]), int(cell["col"]), int(cell["count"])
        if not (0 <= row < 7 and 0 <= col < 24 and count >= 0) or (row, col) in used:
            raise ValueError("Unexpected heatmap cell")
        used.add((row, col))
        result[row][col] = count
    return result


def activity():
    """Get up to 18 recent events per chain. Nil values are kept as nil."""
    platform, by_chain = [], {str(c): [] for c in NETWORKS}
    query = {"limit": 50}
    for _ in range(8):
        page = fetch("stats/activity-feed", **query)
        for row in page["items"]:
            network = str(row["chainId"])
            item = {
                "chainId": int(row["chainId"]), "type": row["type"], "timestamp": row["timestamp"],
                "taskId": row.get("taskId"), "taskTitle": row.get("taskTitle"),
                "amount": tokens(row["amount"]) if row.get("amount") is not None else None,
            }
            if len(platform) < 28:
                platform.append(item)
            if network in by_chain and len(by_chain[network]) < 18:
                by_chain[network].append(item)
        cursor = page.get("nextCursor")
        if not cursor or all(len(log) >= 18 for log in by_chain.values()):
            break
        if cursor == query.get("cursor"):
            raise ValueError("Feed cursor failed to advance")
        query["cursor"] = cursor
    return platform, by_chain


def build():
    started = utc_now()
    with ThreadPoolExecutor(max_workers=4) as pool:
        chains = {chain: pool.submit(chain_data, chain, started) for chain in NETWORKS}
        headlines = pool.submit(fetch, "market/stats")
        series = pool.submit(daily_platform)
        breakdowns = pool.submit(fetch, "stats/breakdowns")
        feed = pool.submit(activity)
        grids = {period: pool.submit(heatmap, period) for period in RANGES}
        platforms_feed, by_chain = feed.result()
        network_data = {str(chain): task.result() for chain, task in chains.items()}
        for chain, values in network_data.items():
            values["feed"] = by_chain[chain]
        platform = {"headlines": headlines.result(), "days": series.result(), "breakdowns": breakdowns.result(),
                    "heatmaps": {k: f.result() for k, f in grids.items()}, "feed": platforms_feed}
    return {"schema": 1, "startedAt": iso(started), "asOf": iso(utc_now()),
            "chains": network_data, "platform": platform}


def publish(output):
    snapshot = build()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix=".snapshot-", suffix=".tmp",
                                     dir=output.parent, delete=False) as f:
        path = Path(f.name)
    try:
        with path.open("w", encoding="utf-8") as out:
            json.dump(snapshot, out, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(path, output)
    finally:
        path.unlink(missing_ok=True)
    print(snapshot["asOf"], ", ".join(f"{v['name']}: {v['taskListCount']} public tasks" for v in snapshot["chains"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    publish(parser.parse_args().output)
