"""Enable workflow-based Pages hosting and dispatch the snapshot workflow on your fork."""
import json
import os
import re
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data, text=True).strip()


def main():
    origin = git("remote", "get-url", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?/?", origin)
    if not match:
        sys.exit("Run inside a public GitHub fork of this repository.")
    repo = match[1]
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        cred = dict(line.split("=", 1) for line in git("credential", "fill", data="protocol=https\nhost=github.com\n\n").splitlines() if "=" in line)
        token = cred["password"]
    def api(method, route="", body=None):
        req = Request("https://api.github.com/repos/" + repo + route, method=method,
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                     "User-Agent": "market-observatory-deploy", "Content-Type": "application/json"},
            data=None if body is None else json.dumps(body).encode())
        with urlopen(req, timeout=30) as r:
            data = r.read()
            return json.loads(data) if data else {}
    project = api("GET")
    if project["private"]:
        sys.exit("Use a public repository for this public, free hosting workflow.")
    try:
        config = api("GET", "/pages")
    except HTTPError as err:
        if err.code != 404:
            raise
        config = api("POST", "/pages", {"build_type": "workflow"})
    if config.get("build_type") != "workflow":
        sys.exit("This repository already uses another Pages configuration. Use a fresh fork.")
    api("POST", "/actions/workflows/pages.yml/dispatches", {"ref": project["default_branch"]})
    print("Deployment requested for", config.get("html_url") or repo)


if __name__ == "__main__":
    main()
