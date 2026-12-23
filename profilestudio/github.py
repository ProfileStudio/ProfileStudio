"""GitHub API: token, requests and the data the cards draw."""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

from .state import ctx


def get_token():
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("No token: set GH_TOKEN or sign in with `gh auth login`.")


def request(url, data=None):
    headers = {"Authorization": f"Bearer {ctx.token}", "User-Agent": "profile-cards", "Accept": "application/vnd.github+json"}
    if data is not None:
        data = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode()), resp.headers
    except urllib.error.HTTPError as e:
        sys.exit(f"Error {e.code} on {url}: {e.read().decode()[:200]}")


def rest(path):
    return request("https://api.github.com" + path)


def rest_all(path):
    """GET every page of a list endpoint."""
    items, page = [], 1
    while True:
        sep = "&" if "?" in path else "?"
        body, _ = rest(f"{path}{sep}per_page=100&page={page}")
        items += body
        if len(body) < 100:
            return items
        page += 1


def graphql(query, variables):
    body, _ = request("https://api.github.com/graphql", {"query": query, "variables": variables})
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


def commit_count(repo):
    body, headers = rest(f"/repos/{repo}/commits?per_page=1")
    m = re.search(r'[?&]page=(\d+)>; rel="last"', headers.get("Link", ""))
    return int(m.group(1)) if m else len(body)


# What fetch_data() returns, for the `data` of each card. Every run asks for all of it.
DATA = {
    "metrics": {
        "description": "Totals of the profile: repos (own ones that are not forks, plus the featured ones), "
                       "contributions and prs of the last year, stars, followers.",
        "api": ["GraphQL user.contributionsCollection", "GraphQL user.followers", "GET /users/{login}/repos"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "calendar": {
        "description": "Contributions of the last year, by week and day.",
        "api": ["GraphQL user.contributionsCollection.contributionCalendar"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "languages": {
        "description": "Bytes of code by language, over the same repositories as metrics.repos.",
        "api": ["GET /users/{login}/repos", "GET /repos/{repo}/languages"],
        "access": "Any token; a private featured repository needs one that can read it.",
    },
    "projects": {
        "description": "By featured repository: commits, pushed_at and languages.",
        "api": ["GET /repos/{repo}", "GET /repos/{repo}/languages", "GET /repos/{repo}/commits"],
        "access": "Any token; a private featured repository needs one that can read it.",
    },
}


def fetch_data(cfg):
    """All the live data of a run: one value for each key of DATA."""
    login = cfg["login"]
    user = graphql(
        """query($login:String!){user(login:$login){followers{totalCount}
            contributionsCollection{totalPullRequestContributions
              contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
        {"login": login},
    )["user"]
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]

    owned = [r for r in rest_all(f"/users/{login}/repos?type=owner") if not r["fork"]]
    repos = {r["full_name"] for r in owned} | {p["repo"] for p in cfg["projects"]}

    languages = {}
    for repo in sorted(repos):
        langs, _ = rest(f"/repos/{repo}/languages")
        for k, v in langs.items():
            languages[k] = languages.get(k, 0) + v

    projects = {}
    for p in cfg["projects"]:
        meta, _ = rest(f"/repos/{p['repo']}")
        langs, _ = rest(f"/repos/{p['repo']}/languages")
        projects[p["repo"]] = {"commits": commit_count(p["repo"]), "pushed_at": meta["pushed_at"], "languages": langs}

    metrics = {
        "repos": len(repos),
        "contributions": calendar["totalContributions"],
        "prs": contrib["totalPullRequestContributions"],
        "stars": sum(r["stargazers_count"] for r in owned),
        "followers": user["followers"]["totalCount"],
    }
    return {"metrics": metrics, "calendar": calendar, "languages": languages, "projects": projects}
