"""GitHub API: token, requests and the data the cards draw."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

from .level import level_of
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


# ── data that only some profiles use: asked only when a tile or the level needs it ──
def profile_query(wanted):
    """The query of the profile. Some tiles add fields to it, at no extra request."""
    fields = ""
    if "reviews" in wanted:
        fields += " totalPullRequestReviewContributions"
    if "issues" in wanted:
        fields += " totalIssueContributions"
    if "contributed_to" in wanted:
        for kind in REPOSITORY_KINDS:
            fields += f" {kind}(maxRepositories:100){{repository{{nameWithOwner isPrivate owner{{login}}}}}}"
    return f"""query($login:String!){{user(login:$login){{followers{{totalCount}}
            contributionsCollection{{totalPullRequestContributions contributionYears{fields}
              contributionCalendar{{totalContributions weeks{{contributionDays{{date contributionCount}}}}}}}}}}}}"""


REPOSITORY_KINDS = ("commitContributionsByRepository", "issueContributionsByRepository",
                    "pullRequestContributionsByRepository", "pullRequestReviewContributionsByRepository")


def other_repositories(contrib, login):
    """Public repositories of other owners that the user contributed to in the last year."""
    return len({c["repository"]["nameWithOwner"] for kind in REPOSITORY_KINDS for c in contrib[kind]
                if not c["repository"]["isPrivate"] and c["repository"]["owner"]["login"].lower() != login.lower()})


# name: (search type, qualifiers after the login). All of them are limited to public items.
PUBLIC_SEARCHES = {
    "merged": ("ISSUE", "author:{} is:pr is:public is:merged"),
    "unmerged": ("ISSUE", "author:{} is:pr is:public is:unmerged is:closed"),
    "reviews": ("ISSUE", "reviewed-by:{0} -author:{0} is:pr is:public"),
    "issues": ("ISSUE", "author:{} is:issue is:public"),
    "answers": ("DISCUSSION", "answered-by:{} is:public"),
}


def public_counts(login, names):
    """How many public items each search finds, all of them in one query."""
    names = [n for n in PUBLIC_SEARCHES if n in names]
    params = ",".join(f"${n}:String!" for n in names)
    fields = " ".join(f'{n}:search(query:${n},type:{PUBLIC_SEARCHES[n][0]}){{'
                      f'{"discussionCount" if PUBLIC_SEARCHES[n][0] == "DISCUSSION" else "issueCount"}}}' for n in names)
    found = graphql(f"query PublicActivity({params}){{{fields}}}",
                    {n: PUBLIC_SEARCHES[n][1].format(login) for n in names})
    return {n: found[n].get("issueCount", found[n].get("discussionCount")) for n in names}


YEARS_PER_QUERY = 5


def fetch_year_calendars(login, years, until):
    """{year: contribution calendar} for each of the years up to the day until, several years per query."""
    years, calendars = sorted(y for y in years if y <= until.year), {}
    for start in range(0, len(years), YEARS_PER_QUERY):
        group = years[start:start + YEARS_PER_QUERY]
        fields = " ".join(
            f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{min(f"{y}-12-31", until.isoformat())}T23:59:59Z")'
            "{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}"
            for y in group)
        user = graphql(f"query YearCalendars($login:String!){{user(login:$login){{{fields}}}}}", {"login": login})["user"]
        calendars.update({y: user[f"y{y}"]["contributionCalendar"] for y in group})
    return calendars


# What fetch_data() returns, for the `data` of each card.
DATA = {
    "metrics": {
        "description": "Totals of the profile: repos (own ones that are not forks, plus the featured ones), "
                       "contributions and prs of the last year, stars, followers. Only when a tile or the level "
                       "asks for it: reviews, issues and contributed_to (other owners' public repos) of the last "
                       "year, contributions_all_time, discussions_answered and merged_pr_ratio (public, all time; "
                       "a percentage, or null without pull requests) and level (1 to 10, public activity).",
        "api": ["GraphQL user.contributionsCollection", "GraphQL user.followers", "GraphQL search",
                "GET /users/{login}/repos"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "calendar": {
        "description": "Contributions of the last year, by week and day.",
        "api": ["GraphQL user.contributionsCollection.contributionCalendar"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "history": {
        "description": "By year with contributions, its contribution calendar; one request per five years.",
        "api": ["GraphQL user.contributionsCollection.contributionYears",
                "GraphQL user.contributionsCollection.contributionCalendar"],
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
    wanted = set(cfg.get("tiles") or ())
    level = bool(cfg.get("level"))
    user = graphql(profile_query(wanted), {"login": login})["user"]
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    # in a zone behind UTC, the calendar already holds days after today
    last = max((d["date"] for w in calendar["weeks"] for d in w["contributionDays"]), default="")
    until = max(ctx.today, dt.date.fromisoformat(last)) if last else ctx.today
    history = fetch_year_calendars(login, contrib["contributionYears"], until)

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
    if "reviews" in wanted:
        metrics["reviews"] = contrib["totalPullRequestReviewContributions"]
    if "issues" in wanted:
        metrics["issues"] = contrib["totalIssueContributions"]
    if "contributed_to" in wanted:
        metrics["contributed_to"] = other_repositories(contrib, login)
    if "contributions_all_time" in wanted:
        metrics["contributions_all_time"] = sum(c["totalContributions"] for c in history.values())

    names = set()
    if "merged_pr_ratio" in wanted:
        names |= {"merged", "unmerged"}
    if "discussions_answered" in wanted:
        names.add("answers")
    if level:
        names |= set(PUBLIC_SEARCHES)
    counts = public_counts(login, names) if names else {}
    if "merged_pr_ratio" in wanted:
        decided = counts["merged"] + counts["unmerged"]
        metrics["merged_pr_ratio"] = counts["merged"] * 100 // decided if decided else None
    if "discussions_answered" in wanted:
        metrics["discussions_answered"] = counts["answers"]
    if level:
        public = [r for r in owned if not r.get("private")]
        metrics["level"] = level_of({
            "merged_prs": counts["merged"], "reviews": counts["reviews"], "issues": counts["issues"],
            "answers": counts["answers"], "stars": sum(r["stargazers_count"] for r in public), "repos": len(public),
        })
    return {"metrics": metrics, "calendar": calendar, "history": history, "languages": languages, "projects": projects}
