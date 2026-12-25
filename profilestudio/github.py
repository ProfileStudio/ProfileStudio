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


def graphql(query, variables, partial=False):
    """The data of a query. partial: GitHub may answer data next to errors (a missing node); then the data is
    returned and the errors are noted, instead of stopping the run."""
    body, _ = request("https://api.github.com/graphql", {"query": query, "variables": variables})
    if "errors" in body:
        if not (partial and body.get("data")):
            sys.exit(f"GraphQL error: {body['errors']}")
        print(f"  note: GraphQL answered with errors for some items: {str(body['errors'])[:200]}")
    return body["data"]


def optional_request(call, *args):
    """What call returns, or None and a note when GitHub refuses or does not answer. For data a run can go without."""
    try:
        return call(*args)
    except (SystemExit, OSError) as error:  # graphql() and rest() stop the run with SystemExit
        print(f"  note: left out of the achievements: {str(error)[:200]}")
        return None


def project_key(p):
    """Where fetch_data() files a featured item: its repository, or "gist:" and the id of its gist."""
    return f"gist:{p['gist']}" if "gist" in p else p["repo"]


def gist_info(gist_id):
    """A public gist's owner, dates, files and languages, from REST. Stars come from featured_gists()."""
    try:
        meta, _ = rest(f"/gists/{gist_id}")
    except SystemExit as error:
        code = str(error.code)
        if code.startswith("Error 404"):
            sys.exit(f"projects: the gist {gist_id} does not exist, or the token cannot see it.")
        if re.match(r"Error 5\d\d", code):
            status = code.split()[1]
            sys.exit(f"projects: GitHub could not deliver the gist {gist_id} (error {status}); try again later.")
        raise
    if not meta["public"]:  # showing a secret gist would publish its link
        sys.exit(f"projects: the gist {gist_id} is secret. Only public gists can be featured.")
    files = [{"name": f["filename"], "language": f.get("language"), "size": f.get("size") or 0}
             for f in meta["files"].values()]
    owner = (meta.get("owner") or {}).get("login")
    return {"owner": owner, "updated_at": meta["updated_at"], "files": files, "languages": gist_languages(files)}


def gist_languages(files):
    """Bytes by language. A file without a language counts for the gist, not for the bar."""
    languages = {}
    for f in files:
        if f["language"]:
            languages[f["language"]] = languages.get(f["language"], 0) + f["size"]
    return languages


GIST_FIELDS = "isPublic updatedAt stargazerCount owner{login} files(limit:300){name size language{name}}"


def gist_from_graphql(gist_id, node):
    """The same data as gist_info(), from one node of the profile's GraphQL query."""
    if not node["isPublic"]:
        sys.exit(f"projects: the gist {gist_id} is secret. Only public gists can be featured.")
    files = [{"name": f["name"], "language": (f.get("language") or {}).get("name"), "size": f.get("size") or 0}
             for f in node["files"]]
    return {"owner": (node.get("owner") or {}).get("login"), "updated_at": node["updatedAt"], "files": files,
            "languages": gist_languages(files), "stars": node["stargazerCount"]}


def gists_of_profile(login, gist_ids):
    """{gist id: node} of the gists of the profile's own query: one request. A gist of another owner is None."""
    fields = " ".join(f"g{gid}: gist(name: {json.dumps(gid)}) {{ {GIST_FIELDS} }}" for gid in gist_ids)
    query = f"query GistsOfLogin($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    try:
        found = graphql(query, {"login": login}, partial=True)
    except (SystemExit, OSError) as error:  # the whole query failed: every gist is asked over REST
        print(f"  note: the gists of {login} are asked one by one: {str(error)[:200]}")
        return {}
    user = (found or {}).get("user") or {}
    return {gid: user.get(f"g{gid}") for gid in gist_ids}


def gist_stars(owner, gist_ids):
    """{gist id: stargazerCount}: one GraphQL query for all the gists of one owner. None where GitHub does not say."""
    stars = {gid: None for gid in gist_ids}
    if owner is None:  # an anonymous gist has no owner to ask
        print("  note: stars of an anonymous gist left out")
        return stars
    fields = " ".join(f"g{gid}: gist(name: {json.dumps(gid)}) {{ stargazerCount }}" for gid in gist_ids)
    query = f"query GistStars($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    try:
        found = graphql(query, {"login": owner})
    except (SystemExit, OSError) as error:  # graphql() stops the run with SystemExit
        print(f"  note: stars of the gists left out: {str(error)[:200]}")
        return stars
    user = (found or {}).get("user") or {}
    for gid in gist_ids:
        node = user.get(f"g{gid}")
        if node and isinstance(node.get("stargazerCount"), int):
            stars[gid] = node["stargazerCount"]
    return stars


def featured_gists(projects, login):
    """{project_key: data} of the gists among the featured items. The profile's own gists come from one GraphQL
    query; the others, and those GraphQL does not give, from REST, with their stars from GraphQL per owner."""
    ids = list(dict.fromkeys(p["gist"] for p in projects if "gist" in p))
    if not ids:  # no request at all
        return {}
    own = gists_of_profile(login, ids)
    found, asked = {}, []
    for gid in ids:
        node = own.get(gid)
        if node:
            found[gid] = gist_from_graphql(gid, node)
        else:
            asked.append(gid)
    infos = {gid: gist_info(gid) for gid in asked}
    for owner in {info["owner"] for info in infos.values()}:
        owned_ids = [gid for gid, info in infos.items() if info["owner"] == owner]
        stars = gist_stars(owner, owned_ids)
        for gid in owned_ids:
            infos[gid]["stars"] = stars[gid]
    found.update(infos)
    return {f"gist:{gid}": info for gid, info in found.items()}


def commit_count(repo):
    body, headers = rest(f"/repos/{repo}/commits?per_page=1")
    m = re.search(r'[?&]page=(\d+)>; rel="last"', headers.get("Link", ""))
    return int(m.group(1)) if m else len(body)


# ── data that only some profiles use: asked only when a tile or the level needs it ──
def profile_query(wanted, habits=False, achievements=False):
    """The query of the profile. Some tiles add fields to it, at no extra request.

    habits: also ask the user id, which the commit history is filtered by.
    achievements: also ask when the account was created.
    """
    fields = ""
    if "reviews" in wanted:
        fields += " totalPullRequestReviewContributions"
    if "issues" in wanted:
        fields += " totalIssueContributions"
    if "contributed_to" in wanted:
        for kind in REPOSITORY_KINDS:
            fields += f" {kind}(maxRepositories:100){{repository{{nameWithOwner isPrivate owner{{login}}}}}}"
    identity = ("id " if habits else "") + ("createdAt " if achievements else "")
    return f"""query($login:String!){{user(login:$login){{{identity}followers{{totalCount}}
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


COMMIT_REPOSITORIES = (" commitContributionsByRepository(maxRepositories:100)"
                       "{repository{nameWithOwner stargazerCount isPrivate owner{login}}}")


def fetch_year_calendars(login, years, until, commit_repos=None):
    """{year: contribution calendar} for each of the years up to the day until, several years per query.

    commit_repos: a list to fill with the repositories committed to in those years, asked in the same queries.
    """
    years, calendars = sorted(y for y in years if y <= until.year), {}
    for start in range(0, len(years), YEARS_PER_QUERY):
        group = years[start:start + YEARS_PER_QUERY]
        fields = " ".join(
            f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{min(f"{y}-12-31", until.isoformat())}T23:59:59Z")'
            "{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
            + (COMMIT_REPOSITORIES if commit_repos is not None else "") + "}"
            for y in group)
        user = graphql(f"query YearCalendars($login:String!){{user(login:$login){{{fields}}}}}", {"login": login})["user"]
        calendars.update({y: user[f"y{y}"]["contributionCalendar"] for y in group})
        if commit_repos is not None:
            for y in group:
                commit_repos += [c["repository"] for c in user[f"y{y}"]["commitContributionsByRepository"]]
    return calendars


SEARCH_LIMIT = 1000  # results GitHub returns for one search, 100 per page
EXTERNAL_PULLS = ("query ExternalPulls($q:String!,$after:String){search(query:$q,type:ISSUE,first:100,after:$after)"
                  "{issueCount pageInfo{hasNextPage endCursor} nodes{... on PullRequest"
                  "{repository{nameWithOwner stargazerCount isPrivate owner{login}}}}}}")


def merged_elsewhere(login):
    """The repository of every merged public pull request of the user outside their account, newest first."""
    query = f"author:{login} is:pr is:public is:merged -user:{login} sort:created-desc"
    repos, after = [], None
    while True:
        found = graphql(EXTERNAL_PULLS, {"q": query, "after": after})["search"]
        repos += [(node or {}).get("repository") for node in found["nodes"]]
        if not found["pageInfo"]["hasNextPage"]:
            break
        after = found["pageInfo"]["endCursor"]
    if found["issueCount"] > SEARCH_LIMIT:
        print(f"  note: {found['issueCount']} merged pull requests elsewhere; GitHub lists only the newest "
              f"{SEARCH_LIMIT}, so their counts are a minimum")
    return repos


def external_repositories(login, merged, committed):
    """Public repositories of other owners, by stars: [{"name", "stars", "prs"}].

    merged: one repository per merged pull request. committed: repositories with commits, repeats allowed.
    A repository that GitHub no longer returns is None.
    """
    found = {}
    for repos, pull in ((merged, 1), (committed, 0)):
        for repo in repos:
            owner = ((repo or {}).get("owner") or {}).get("login")
            if not owner or repo["isPrivate"] or owner.lower() == login.lower():
                continue
            entry = found.setdefault(repo["nameWithOwner"].lower(),
                                     {"name": repo["nameWithOwner"], "stars": repo["stargazerCount"], "prs": 0})
            entry["prs"] += pull
    return sorted(found.values(), key=lambda r: (-r["stars"], -r["prs"], r["name"].lower()))


# ── achievements ──
def full_years(created):
    """Years completed today since an ISO instant, in the user's time zone."""
    first = parse_time(created).astimezone(ctx.zone).date()
    return ctx.today.year - first.year - ((ctx.today.month, ctx.today.day) < (first.month, first.day))


def public_organizations(login):
    """How many organizations show the user as a member. One page: the top level needs far fewer."""
    return len(rest(f"/users/{login}/orgs?per_page=100")[0])


def achievement_counts(login, user, public, languages, committed, counts):
    """{key of ACHIEVEMENTS: number}, from public data. What GitHub did not give is missing, not zero.

    public: the user's public repositories. languages: names found in them. counts: public_counts() or {}.
    """
    found = {
        "stars": sum(r["stargazers_count"] for r in public),
        "followers": user["followers"]["totalCount"],
        "years": full_years(user["createdAt"]) if user.get("createdAt") else None,
        "languages": len(languages),
        "merged_prs": counts.get("merged"),
        "reviews": counts.get("reviews"),
        "contributed_to": len(external_repositories(login, (), committed)),
        "organizations": optional_request(public_organizations, login),
    }
    return {key: n for key, n in found.items() if n is not None}


# ── commit history, for the coding habits card: the only data that costs several queries when it is on ──
HABIT_DAYS = 365  # the period
HABIT_REPOSITORIES = 30  # the most recently pushed ones
HABIT_BATCH = 10  # repositories per query
HABIT_QUERIES = 6  # in all: 3 for the first page of every repository, the rest for older pages
HABIT_COMMITS = 100  # per page, the most GitHub gives


def habit_repositories(owned, since):
    """Names of the public repositories with commits to read: pushed since then, most recent first."""
    found = sorted((r for r in owned if not r.get("private") and (r.get("pushed_at") or "") >= since),
                   key=lambda r: r["full_name"].lower())
    return [r["full_name"] for r in sorted(found, key=lambda r: r["pushed_at"], reverse=True)][:HABIT_REPOSITORIES]


def history_query(pages):
    """One query for the default branch history of several repositories of $owner.

    pages: [(owner/name, cursor of the page, or None for the first)].
    """
    fields = " ".join(
        f"r{i}:repository(owner:$owner,name:{json.dumps(name.split('/', 1)[1])}){{defaultBranchRef{{target{{"
        f"... on Commit{{history(first:{HABIT_COMMITS},after:{json.dumps(after)},since:$since,author:{{id:$author}})"
        "{pageInfo{hasNextPage endCursor} nodes{oid authoredDate parents{totalCount}}}}}}}"
        for i, (name, after) in enumerate(pages))
    return f"query CodingHabits($owner:String!,$author:ID!,$since:GitTimestamp!){{{fields}}}"


def parse_time(iso):
    """An ISO 8601 instant of the API. Python 3.9 does not read the final "Z"."""
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def fetch_commits(login, author, owned):
    """[{"date", "repo"}] of the user's commits of the period, without merges; a commit counts once.

    "date" is when it was authored, as GitHub returns it (UTC). The period is in the user's time zone.
    """
    first = ctx.today - dt.timedelta(days=HABIT_DAYS - 1)
    start = dt.datetime.combine(first, dt.time(), ctx.zone).astimezone(dt.timezone.utc)
    since = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    pages = [(name, None) for name in habit_repositories(owned, since)]  # a queue: older pages go to its end
    commits, seen = [], set()
    for _ in range(HABIT_QUERIES):
        if not pages:
            break
        group, pages = pages[:HABIT_BATCH], pages[HABIT_BATCH:]
        found = graphql(history_query(group), {"owner": login, "author": author, "since": since})
        for i, (name, _) in enumerate(group):
            branch = (found.get(f"r{i}") or {}).get("defaultBranchRef") or {}  # None in an empty repository
            history = (branch.get("target") or {}).get("history") or {}
            page = history.get("pageInfo") or {}
            if page.get("hasNextPage"):
                pages.append((name, page["endCursor"]))
            for node in history.get("nodes") or ():
                if not node or node["oid"] in seen or node["parents"]["totalCount"] > 1:
                    continue
                if first <= parse_time(node["authoredDate"]).astimezone(ctx.zone).date() <= ctx.today:
                    seen.add(node["oid"])
                    commits.append({"date": node["authoredDate"], "repo": name})
    if pages:
        print(f"  note: coding habits reads at most {HABIT_QUERIES} queries of commits; older ones of "
              f"{len(pages)} repositories are left out")
    return commits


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
    "habits": {
        "description": "The user's commits of the last 365 days in the default branch of their 30 most "
                       "recently pushed public repositories (no forks, no merges, at most 6 queries): "
                       "authored date and repository, plus the languages of those repositories. "
                       "Empty unless coding_habits is on.",
        "api": ["GraphQL repository.defaultBranchRef.target.history", "GET /repos/{repo}/languages"],
        "access": "Any token. Only public repositories.",
    },
    "achievements": {
        "description": "Public numbers behind the achievements: stars, followers, full years of the account, "
                       "languages, merged_prs, reviews, contributed_to (other owners' repositories with commits, "
                       "every year) and organizations (public memberships). A number GitHub did not give is "
                       "missing. Empty unless achievements is on.",
        "api": ["GraphQL user.createdAt", "GraphQL search", "GET /users/{login}/orgs",
                "GraphQL user.contributionsCollection.commitContributionsByRepository"],
        "access": "Any token. Only public data; what the token cannot read is left out.",
    },
    "external": {
        "description": "Public repositories of other owners with merged pull requests (all time, the newest "
                       "1000) or commits (every year, 100 repositories each): name, stars and prs, by stars. "
                       "Empty unless notable_contributions is on.",
        "api": ["GraphQL search", "GraphQL user.contributionsCollection.commitContributionsByRepository"],
        "access": "Any personal token. Only public repositories.",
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
        "description": "By featured item. Repository: commits, pushed_at and languages. Gist (by its id): "
                       "owner, updated_at, files (name, language, size), stars and languages; a secret gist stops the run.",
        "api": ["GET /repos/{repo}", "GET /repos/{repo}/languages", "GET /repos/{repo}/commits",
                "GraphQL user.gist (the profile's gists, one query)", "GET /gists/{id} (other owners' gists)",
                "GraphQL user.gist.stargazerCount (other owners' gists, one query per owner)"],
        "access": "Any token; a private featured repository needs one that can read it. Gists need a public one; stars need a token.",
    },
}


def fetch_data(cfg):
    """All the live data of a run: one value for each key of DATA."""
    login = cfg["login"]
    wanted = set(cfg.get("tiles") or ())
    level = bool(cfg.get("level"))
    habits = bool(cfg.get("coding_habits"))
    notable = cfg.get("notable_contributions") not in (None, False)  # {} turns a card on too
    achievements = cfg.get("achievements") not in (None, False)
    user = graphql(profile_query(wanted, habits, achievements), {"login": login})["user"]
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    # in a zone behind UTC, the calendar already holds days after today
    last = max((d["date"] for w in calendar["weeks"] for d in w["contributionDays"]), default="")
    until = max(ctx.today, dt.date.fromisoformat(last)) if last else ctx.today
    committed = [] if notable or achievements else None
    history = fetch_year_calendars(login, contrib["contributionYears"], until, committed)
    external = external_repositories(login, merged_elsewhere(login), committed) if notable else []

    owned = [r for r in rest_all(f"/users/{login}/repos?type=owner") if not r["fork"]]
    public = [r for r in owned if not r.get("private")]
    repos = {r["full_name"] for r in owned} | {p["repo"] for p in cfg["projects"] if "repo" in p}

    languages, by_repo = {}, {}
    for repo in sorted(repos):
        langs, _ = rest(f"/repos/{repo}/languages")
        by_repo[repo] = langs
        for k, v in langs.items():
            languages[k] = languages.get(k, 0) + v

    projects = {}
    for p in cfg["projects"]:
        if "repo" not in p:
            continue
        meta, _ = rest(f"/repos/{p['repo']}")
        langs, _ = rest(f"/repos/{p['repo']}/languages")
        projects[p["repo"]] = {"commits": commit_count(p["repo"]), "pushed_at": meta["pushed_at"], "languages": langs}
    projects.update(featured_gists(cfg["projects"], login))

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
    asked = {"merged", "reviews"} if achievements else set()
    if names:  # a tile or the level cannot go without them
        counts = public_counts(login, names | asked)
    else:
        counts = optional_request(public_counts, login, asked) or {} if asked else {}
    if "merged_pr_ratio" in wanted:
        decided = counts["merged"] + counts["unmerged"]
        metrics["merged_pr_ratio"] = counts["merged"] * 100 // decided if decided else None
    if "discussions_answered" in wanted:
        metrics["discussions_answered"] = counts["answers"]
    if level:
        metrics["level"] = level_of({
            "merged_prs": counts["merged"], "reviews": counts["reviews"], "issues": counts["issues"],
            "answers": counts["answers"], "stars": sum(r["stargazers_count"] for r in public), "repos": len(public),
        })
    commits = fetch_commits(login, user["id"], owned) if habits else []
    habit_data = {"commits": commits, "languages": {c["repo"]: by_repo[c["repo"]] for c in commits}}

    reached = {}
    if achievements:
        used = {name for r in public for name in by_repo[r["full_name"]]} - set(cfg.get("languages_ignore") or ())
        reached = achievement_counts(login, user, public, used, committed, counts)

    return {"metrics": metrics, "calendar": calendar, "history": history, "languages": languages, "projects": projects,
            "external": external, "habits": habit_data, "achievements": reached}
