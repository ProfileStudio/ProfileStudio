"""A profile with long names and labels, still within what configuration.md and GitHub allow."""
import json

from tests import support

LOGIN = "fixture-handle-with-the-longest-allowed"  # 39 characters, GitHub's limit

NAME = "Maximiliana Fixture-Ravensworth"
ROLE = "Senior Staff Platform Engineer · Fixture Laboratories"
BIO = ("I design internal platforms and developer tools that other teams can run without calling me at night. "
       "Interested in observability, incident reviews and documentation that people read.")
LANGUAGES = ("Jupyter Notebook", "Game Maker Language", "Objective-C++", "TypeScript", "Vim Script", "Python")


def data(lang="en"):
    large = support.load_fixture("large")
    d = json.loads(json.dumps(large).replace("fixture-large-user", LOGIN))
    cfg = d["config"]
    cfg.update(
        lang=lang, name=NAME, role=ROLE, bio=BIO, languages_ignore=[],
        pills=["Distributed systems", "Developer experience", "Observability", "Incident response",
               "Technical writing", "Open source maintainer"],
        fetch=[["os", "Arch Linux x86_64"], ["editor", "Visual Studio Code"], ["shell", "zsh with starship"],
               ["uptime", "12 years, 4 months"], ["focus", "platform engineering"]],
        tiles=["repos", "contributions", "prs", "followers"],
    )
    for i, p in enumerate(cfg["projects"]):
        p.update(
            title="Deployment Control Room", label="INTERNAL PLATFORM · MULTI-TENANT",
            desc="Follows the deployments of several teams: live status, history, alerts and permissions by role, "
                 "with a dark mode that is comfortable to use at night.",
            stack=["TypeScript", "PostgreSQL", "Kubernetes", "Terraform"],
            status="In production · Google Cloud",  # 28 characters, the documented limit
        )
        d["commits"][p["repo"]] = 48213 + i
    # a repository name longer than usual, renamed everywhere it appears
    old = cfg["projects"][0]["repo"]
    new = f"{LOGIN}/deployment-control-room-web"
    d = json.loads(json.dumps(d).replace(old, new))
    d["rest"][f"/repos/{new}/languages"] = {name: 60000 - i * 7000 for i, name in enumerate(LANGUAGES)}
    d["config"]["toolkit"] = [
        {"label": "Infrastructure & Cloud", "items": ["Google Cloud Platform", "Amazon Web Services",
                                                     "GitHub Actions", "Elasticsearch", "OpenTelemetry"]},
        {"label": "Observability", "items": ["Prometheus", "Grafana Loki", "Jaeger", "Sentry"]},
        {"label": "Backend", "items": ["Spring Boot", "ASP.NET Core", "Django REST framework"]},
    ]
    user = d["graphql"]["user"]
    user["followers"]["totalCount"] = 128400
    user["contributionsCollection"]["totalPullRequestContributions"] = 4310
    return d
