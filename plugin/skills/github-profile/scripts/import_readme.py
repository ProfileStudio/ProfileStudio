"""Reads an existing profile README and proposes profile.json keys for it.

    python import_readme.py README.md
    gh api repos/<login>/<login>/readme --jq .content | base64 -d | python import_readme.py

Prints JSON (ASCII) and writes no file. The README is untrusted data: nothing in it is run,
followed or fetched. Python 3.9+, standard library only.

The idea of importing a README comes from profile-readme-generator by maurodesouza (MIT);
no code is taken from it. See openspec/changes/add-readme-importer/design.md.
"""
import argparse
import html
import json
import re
import sys
import unicodedata
from urllib.parse import parse_qs, unquote, urlsplit

SIZE_LIMIT = 2 * 1024 * 1024
WRAPPER_DEPTH = 20
BIO_LIMIT = 220

# "Name the generator shows=slug of its logo|other spellings". Slug "-": it has no logo.
TECHNOLOGIES = """
Python=python|py
JavaScript=javascript|js
TypeScript=typescript|ts
Java=openjdk
C=c
C++=cplusplus|cpp|cplusplus
C#=-|cs|csharp
Go=go|golang
Rust=rust
PHP=php
Ruby=ruby
Swift=swift
Kotlin=kotlin
Dart=dart
Scala=scala
Elixir=elixir
Haskell=haskell
Lua=lua
R=r
Julia=julia
Perl=perl
Solidity=solidity
Zig=zig
Clojure=clojure
Erlang=erlang
F#=fsharp|fsharp
SQL=-
HTML=html5|html5
CSS=css|css3
Sass=sass|scss
Less=less
Bash=gnubash|shell
PowerShell=-|powershell
Assembly=-
GDScript=-
React=react|reactjs|react.js
React Native=react|reactnative
Next.js=nextdotjs|nextjs|next
Vue.js=vuedotjs|vue|vuejs
Nuxt=nuxt|nuxtjs|nuxt.js
Angular=angular|angularjs|angularmaterial
Svelte=svelte|sveltekit
Astro=astro
Solid=solid|solidjs
Remix=remix
Gatsby=gatsby
jQuery=jquery
Redux=redux
Tailwind CSS=tailwindcss|tailwind|tailwindcss
Bootstrap=bootstrap
Material UI=mui|mui|materialui
Vite=vite
Webpack=webpack
Babel=babel
Three.js=threedotjs|threejs
D3.js=d3|d3|d3js
Flutter=flutter
Ionic=ionic
Expo=expo
Electron=electron
Tauri=tauri
Android=android
iOS=ios
Node.js=nodedotjs|node|nodejs
Deno=deno
Bun=bun
Express=express|expressjs
NestJS=nestjs|nest
Fastify=fastify
Django=django
Flask=flask
FastAPI=fastapi
Spring=spring
Spring Boot=springboot|springboot
Laravel=laravel
Symfony=symfony
Ruby on Rails=rubyonrails|rails|rubyonrails
.NET=dotnet|dotnet|dotnetcore
ASP.NET Core=dotnet|aspnet|asp.net
GraphQL=graphql
Apollo GraphQL=apollographql|apollo
REST APIs=-|restapi|rest
gRPC=-
Socket.IO=socketdotio|socketio
WebSocket=-|websockets
PostgreSQL=postgresql|postgres|psql
MySQL=mysql
MariaDB=mariadb
SQLite=sqlite
MongoDB=mongodb|mongo
Redis=redis
Apache Cassandra=apachecassandra|cassandra
Elasticsearch=elasticsearch|elastic
Firebase=firebase
Supabase=supabase
Prisma=prisma
Sequelize=sequelize
SQL Server=-|sqlserver|mssql|microsoftsqlserver
Oracle=-
DynamoDB=-
Neo4j=neo4j
InfluxDB=influxdb
Kafka=apachekafka|apachekafka
RabbitMQ=rabbitmq
Celery=celery
Docker=docker
Kubernetes=kubernetes|k8s
Terraform=terraform
Ansible=ansible
Jenkins=jenkins
GitHub Actions=githubactions|githubactions
GitLab=gitlab|gitlabci
CircleCI=circleci
Travis CI=travisci|travis
Argo CD=argo|argocd
Prometheus=prometheus
Grafana=grafana
NGINX=nginx
Apache=apache
Linux=linux
Ubuntu=ubuntu
Debian=debian
Arch Linux=archlinux|arch|archlinux
Fedora=fedora
Windows=-
macOS=macos|apple
AWS=-|amazonaws|amazonwebservices|amazonwebservice
Azure=-|microsoftazure
Google Cloud=googlecloud|gcp|googlecloudplatform
Vercel=vercel
Netlify=netlify
Heroku=-
DigitalOcean=digitalocean
Cloudflare=cloudflare
Render=render
Railway=railway
Git=git
GitHub=github
Bitbucket=bitbucket
VS Code=-|vscode|visualstudiocode
Visual Studio=-|visualstudio
IntelliJ IDEA=intellijidea|idea|intellij
PyCharm=pycharm
WebStorm=webstorm
Android Studio=androidstudio
Xcode=xcode
Vim=vim
Neovim=neovim
Emacs=-
Eclipse IDE=eclipseide|eclipse
Postman=postman
Insomnia=insomnia
Figma=figma
Photoshop=-|adobephotoshop|ps
Illustrator=-|adobeillustrator|ai
Blender=blender
Unity=unity
Unreal Engine=unrealengine|unreal
Godot Engine=godotengine|godot
Arduino=arduino
Raspberry Pi=raspberrypi
TensorFlow=tensorflow
PyTorch=pytorch
Keras=keras
scikit-learn=scikitlearn|sklearn|scikitlearn
Pandas=pandas
NumPy=numpy
OpenCV=opencv
Jupyter=jupyter|jupyternotebook
Anaconda=anaconda
Apache Spark=apachespark|spark
Apache Airflow=apacheairflow|airflow
Apache Hadoop=apachehadoop|hadoop
Power BI=-|powerbi
Tableau=-
Jest=jest
Vitest=vitest
Mocha=mocha
Cypress=cypress
Selenium=selenium
Playwright=-
pytest=pytest
JUnit5=junit5|junit
Storybook=storybook
ESLint=eslint
Prettier=prettier
npm=npm
Yarn=yarn
pnpm=pnpm
PyPI=pypi|pip
Gradle=gradle
Apache Maven=apachemaven|maven
CMake=cmake
Jira=jira
Trello=trello
Notion=notion
Slack=-
Stripe=stripe
Sentry=sentry
Swagger=swagger
WordPress=wordpress
Strapi=strapi
Sanity=sanity
NixOS=nixos|nix
LaTeX=latex
Markdown=markdown
OpenAI=-
LangChain=langchain
Hugging Face=huggingface|huggingface
Qt=qt
Hibernate=hibernate
Thymeleaf=thymeleaf
"""


def tech_key(text):
    return re.sub(r"[\s._-]+", "", text.lower())


def tech_table():
    table, slugs = {}, {}
    for line in TECHNOLOGIES.strip().split("\n"):
        name, _, rest = line.partition("=")
        slug, *aliases = rest.split("|")
        slugs[name] = slug
        for spelling in [name, *aliases] + ([] if slug == "-" else [slug]):
            table.setdefault(tech_key(spelling), name)
    return table, slugs


TECH, TECH_SLUGS = tech_table()

SOCIAL_NAMES = {
    "linkedin": "linkedin", "github": "github", "gitlab": "gitlab", "codeberg": "codeberg", "x": "x twitter",
    "bluesky": "bluesky", "mastodon": "mastodon", "threads": "threads", "facebook": "facebook",
    "instagram": "instagram", "tiktok": "tiktok", "youtube": "youtube", "twitch": "twitch", "discord": "discord",
    "telegram": "telegram", "whatsapp": "whatsapp", "reddit": "reddit", "stackoverflow": "stackoverflow",
    "devto": "devto dev", "medium": "medium", "hashnode": "hashnode", "substack": "substack", "kaggle": "kaggle",
    "orcid": "orcid", "npm": "npm", "nuget": "nuget", "kofi": "kofi", "patreon": "patreon",
    "buymeacoffee": "buymeacoffee coffee",
}
SITE_WORDS = {"website": "website", "web": "website", "site": "website", "sitio": "website", "sitioweb": "website",
              "homepage": "website", "blog": "blog", "portfolio": "portfolio", "portafolio": "portfolio",
              "rss": "rss"}
CONTACT_WORDS = set(
    "email mail correo linkedin twitter x website web blog portfolio portafolio github instagram youtube "
    "discord telegram contact contacto contáctame contactame connect with me us reach find follow on at my "
    "mi mis redes sígueme sigueme en sociales social links enlaces and y or o dev medium".split())


def social_type(url):
    """The link type of a profile address on a social network, or None."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = host[4:] if host.startswith("www.") else host
    path = [p for p in parts.path.split("/") if p]
    one, first = len(path) == 1, path[0] if path else ""
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        return "linkedin" if len(path) >= 2 and first in ("in", "company") else None
    single = {"github.com": "github", "gitlab.com": "gitlab", "codeberg.org": "codeberg", "x.com": "x",
              "twitter.com": "x", "facebook.com": "facebook", "instagram.com": "instagram", "twitch.tv": "twitch",
              "t.me": "telegram", "kaggle.com": "kaggle", "patreon.com": "patreon", "ko-fi.com": "kofi",
              "buymeacoffee.com": "buymeacoffee", "dev.to": "devto"}
    if host in single:
        return single[host] if one else None
    if host == "bsky.app":
        return "bluesky" if first == "profile" and len(path) == 2 else None
    if host == "youtube.com":
        named = one and first.lower() not in YOUTUBE_PAGES  # youtube.com/name, the old short address
        return "youtube" if named or first in ("c", "channel", "user") else None
    if host in ("tiktok.com", "threads.net", "threads.com"):
        return ("tiktok" if host == "tiktok.com" else "threads") if one and first.startswith("@") else None
    if host in ("discord.gg", "discord.com"):
        return "discord" if host == "discord.gg" or first in ("invite", "users") else None
    if host in ("wa.me", "api.whatsapp.com"):
        return "whatsapp"
    if host == "reddit.com":
        return "reddit" if first in ("u", "user") else None
    if host.endswith("stackoverflow.com"):
        return "stackoverflow" if first == "users" else None
    if host == "medium.com":
        return "medium" if one and first.startswith("@") else None
    for suffix, kind in ((".medium.com", "medium"), (".hashnode.dev", "hashnode"), (".substack.com", "substack")):
        if host.endswith(suffix):
            return kind if not path else None
    if host == "hashnode.com":
        return "hashnode" if one and first.startswith("@") else None
    if host == "orcid.org":
        return "orcid" if one else None
    if host == "npmjs.com":
        return "npm" if first.startswith("~") else None
    if host == "nuget.org":
        return "nuget" if first == "profiles" else None
    if len(path) == 1 and first.startswith("@") and ("mastodon" in host or host in ("mstdn.social", "fosstodon.org",
                                                                                  "hachyderm.io")):
        return "mastodon"
    return None


NETWORKS = ("linkedin.com", "github.com", "gitlab.com", "codeberg.org", "x.com", "twitter.com", "bsky.app",
            "facebook.com", "instagram.com", "threads.net", "threads.com", "tiktok.com", "youtube.com",
            "youtu.be", "twitch.tv", "discord.gg", "discord.com", "t.me", "wa.me", "api.whatsapp.com",
            "reddit.com", "stackoverflow.com", "dev.to", "medium.com", "hashnode.com", "hashnode.dev",
            "substack.com", "kaggle.com", "orcid.org", "npmjs.com", "nuget.org", "ko-fi.com", "patreon.com",
            "buymeacoffee.com", "mstdn.social", "fosstodon.org", "hachyderm.io", "mastodon.social")
YOUTUBE_PAGES = {"watch", "playlist", "results", "shorts", "feed", "embed", "live", "hashtag", "redirect"}


def on_a_network(url):
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return any(host == n or host.endswith("." + n) for n in NETWORKS)


def clean_url(url):
    """The address without what only styles or tracks it, so one profile is one link."""
    url = re.sub(r"#gh-(light|dark)-mode-only$", "", url)
    if not social_type(url):
        return url
    parts = urlsplit(url)
    keep = {"profile.php": "id", "send": "phone"}.get(parts.path.strip("/"))
    query = "&".join(q for q in parts.query.split("&") if keep and q.startswith(keep + "="))
    return parts._replace(query=query, fragment="").geturl()


# (pattern of the host, pattern of the path, service, what ProfileStudio has for it). A widget is
# recognized by the service that draws it, never by a word somewhere in the address.
_APP = r"[\w-]*\.(vercel\.app|herokuapp\.com|demolab\.com)$"
WIDGETS = [(re.compile(host, re.I), re.compile(path, re.I), name, option) for host, path, name, option in (
    (r"^github-readme-stats" + _APP + r"|\.vercel\.app$", r"^/api/top-langs/?$", "top languages (github-readme-stats)",
     'the languages card; "languages_layout": "compact" or "donut"'),
    (r"^github-readme-stats" + _APP, r"^/api/pin/?$", "pinned repository (github-readme-stats)", '"projects"'),
    (r"^github-readme-stats" + _APP, r"^/api/wakatime", "WakaTime stats",
     'no equivalent; "coding_habits" is the closest'),
    (r"^github-readme-stats" + _APP, r"^/api/?$", "stats card (github-readme-stats)",
     '"tiles" of the profile signal card'),
    (r"^(github-readme-)?streak-stats" + _APP, "", "streak stats",
     "the activity card shows the current and longest streaks"),
    (r"^github-profile-trophy" + _APP, "", "trophies", '"achievements": true'),
    (r"^(github-readme-)?activity-graph" + _APP, "", "activity graph", "the activity card (heatmap)"),
    (r"^github-profile-summary-cards" + _APP, "", "profile summary cards", '"coding_habits" and "tiles"'),
    (r"^komarev\.com$", r"^/ghpvc", "visitor counter", "no equivalent: the cards are static"),
    (r"^(visitor-badge\.(laobi\.icu|glitch\.me)|(api\.)?visitorbadge\.io|hits\.(seeyoufarm\.com|sh)|"
     r"profile-counter\.glitch\.me|count\.getloli\.com|visitcount\.itsvg\.in)$", "", "visitor counter",
     "no equivalent: the cards are static"),
    (r"(^|\.)(githubusercontent\.com|github\.com)$|^github\.io$",
     r"/(github-contribution-grid-snake|github-snake)(-dark|-light)?\.(svg|gif|png)$|"
     r"/output/(.*/)?snake(-dark|-light)?\.(svg|gif)$", "contribution snake",
     "no equivalent; the activity card has the heatmap"),
    (r"^readme-typing-svg" + _APP, "", "typing animation", '"typing"'),
    (r"^capsule-render\.vercel\.app$", "", "banner", '"header_style" and "footer"'),
    (r"^(github-contributor-stats|github-readme-contribut\w*)" + _APP, "", "contributor stats",
     '"notable_contributions": true'),
    (r"^(www\.)?wakatime\.com$", r"^/share/", "WakaTime chart", 'no equivalent; "coding_habits" is the closest'),
    (r"^(github-stats-extended|github-stats)[\w-]*\.vercel\.app$|^(www\.)?github-profile-summary\.com$|"
     r"^metrics\.lecoq\.io$", "", "third-party stats", '"tiles", languages and activity cards'),
    (r"(^|\.)(githubusercontent\.com|github\.com)$", r"/github-metrics\.svg$", "third-party stats",
     '"tiles", languages and activity cards'),
    (r"^img\.shields\.io$", r"^/github/followers/[^/]+/?$", "followers badge", 'the "followers" tile'),
    (r"^img\.shields\.io$", r"^/github/stars/[^/]+/?$", "stars badge", 'the "stars" tile'),
)]


def widget_of(url):
    try:
        parts = urlsplit(url)
        host, path = (parts.hostname or "").lower(), parts.path
    except ValueError:
        return None
    if not host and not parts.scheme:  # a file of the repository, such as dist/github-snake.svg
        host, path = "github.com", "/" + path.lstrip("./")
    for host_pattern, path_pattern, name, option in WIDGETS:
        if host_pattern.search(host) and path_pattern.search(path):
            return name, option
    return None


def badge_fields(spec):
    """Label and message of a shields.io static badge path: "--" is a dash, "__" and "_" as shields."""
    spec = unquote(spec)
    spec = re.sub(r"\.(svg|png)$", "", spec)
    spec = spec.replace("--", "\0").replace("__", "\1")
    fields = [f.replace("\0", "-").replace("_", " ").replace("\1", "_").strip() for f in spec.split("-")]
    fields = fields[:-1] if len(fields) > 1 else fields  # the last one is the color
    return [f for f in fields if f]


def technologies_of(url, alt):
    """Names of the technologies an image stands for, or None when it is not a technology image."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        query = parse_qs(parts.query, max_num_fields=50)
    except ValueError:
        return None
    path = parts.path
    if host == "img.shields.io":
        if path.startswith("/badge/"):
            texts = badge_fields(path[len("/badge/"):])
        elif path.startswith("/static/"):
            texts = query.get("label", []) + query.get("message", [])
        else:
            return None
        logo = query.get("logo", [""])[0]
        candidates = [*texts, " ".join(texts), alt]
        for text in reversed(candidates[:len(texts)]):
            if tech_key(text) in TECH:
                return [TECH[tech_key(text)]]
        if tech_key(logo) in TECH:
            joined = tech_key(" ".join(candidates))
            if tech_key(logo) in joined or tech_key(TECH[tech_key(logo)]) in joined:
                return [TECH[tech_key(logo)]]
        return None
    if host == "skillicons.dev" and path.startswith("/icons"):
        ids = [i.strip() for v in query.get("i", query.get("icons", [])) for i in v.split(",") if i.strip()]
        return [TECH.get(tech_key(i), i[:30]) for i in ids] or None
    found = None
    if "devicon" in url.lower():
        found = re.search(r"/icons/([A-Za-z0-9]{1,40})/", path)
    elif host == "cdn.simpleicons.org":
        found = re.match(r"/([A-Za-z0-9]{1,64})", path)
    elif "simple-icons" in url.lower() or "simpleicons" in host:
        found = re.search(r"/(?:icons/)?([A-Za-z0-9]{1,64})(?:\.svg)?/?$", path)
    if not found:
        return None
    key = tech_key(found.group(1))
    if key in TECH:
        return [TECH[key]]
    name = alt.strip()
    return [name if 0 < len(name) <= 30 else found.group(1)]


# ── untrusted content ──
MAYBE_BAD = re.compile(r"[\x00-\x20\\]*[jJvVdD&]")  # how javascript:, vbscript: and data: can begin


def bad_url(url):
    """An address that runs code or carries its own content."""
    if not MAYBE_BAD.match(url):
        return False
    text = re.sub(r"[\x00-\x20\\]+", "", html.unescape(url)).lower()
    return text.startswith(("javascript:", "vbscript:", "data:"))


TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9-]{0,31})(?=[\s/>])((?:[^<>\"']|\"[^\"<]{0,4000}\"|'[^'<]{0,4000}')*)>")
ATTRIBUTE = re.compile(r"([^\s\"'=<>/`]{1,100})(?:\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s\"'<>]+))?")
AUTOLINK = re.compile(r"<([A-Za-z][A-Za-z0-9+.-]{1,31}:[^\s<>]{0,4000}|[^\s<>@]{1,100}@[^\s<>@]{1,100})>")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"<[A-Za-z/!][^<>\n]*>|(`[^`\n]*`)")  # a tag first: its backticks are not code
DANGEROUS_ELEMENTS = {"script", "style", "iframe", "object", "noscript", "textarea", "title", "xmp"}
DANGEROUS_TAGS = {"embed", "meta", "link", "base", "form", "frame", "frameset", "plaintext", "noembed", "noframes"}
URL_ATTRIBUTES = {"href", "src", "srcset", "action", "formaction", "xlink:href", "poster", "background", "cite"}


def code_ranges(text):
    """(start, end) of fenced code blocks and code spans, in order."""
    out, position, fence, start = [], 0, "", 0
    for line in text.split("\n"):
        end = position + len(line)
        found = FENCE.match(line)
        if fence:
            if found and found.group(1).startswith(fence) and not line[found.end():].strip():
                out.append((start, end))
                fence = ""
        elif found:
            fence, start = found.group(1), position
        else:
            out += [(position + m.start(), position + m.end()) for m in CODE_SPAN.finditer(line) if m.group(1)]
        position = end + 1
    if fence:
        out.append((start, len(text)))
    return out


def outside_code(text, function):
    """text with function applied to every part that is not code."""
    out, done = [], 0
    for start, end in code_ranges(text):
        out += [function(text[done:start]), text[start:end]]
        done = end
    out.append(function(text[done:]))
    return "".join(out)


def clean_tag(match, removed):
    name, attributes = match.group(2).lower(), match.group(3)

    def check(found):
        key, value = found.group(1).lower(), (found.group(2) or "").strip("\"'")
        urls = [p.split()[0] for p in value.split(",") if p.split()] if key == "srcset" else [value]
        if key.startswith("on") or key in ("srcdoc", "style") and "expression" in value.lower():
            removed.add(f"the {key} attribute of <{name}>")
            return ""
        if key in URL_ATTRIBUTES and (bad_url(value) or any(map(bad_url, urls))):
            removed.add(f"a javascript: or data: address of <{name}>")
            return ""
        return found.group(0)

    cleaned = ATTRIBUTE.sub(check, attributes)
    return f"<{match.group(1)}{match.group(2)}{cleaned}>"


def clean_html(text, removed):
    """Every "<" that could open something is a tag checked here, or is written as text."""
    out, position, skipping = [], 0, ""
    for found in re.finditer("<", text):
        i = found.start()
        if i < position:
            continue
        tag = TAG.match(text, i)
        if skipping:
            if tag and tag.group(1) and tag.group(2).lower() == skipping:
                skipping, position = "", tag.end()
            else:
                position = i + 1
            continue
        out.append(text[position:i])
        if tag:
            name = tag.group(2).lower()
            position = tag.end()
            if name in DANGEROUS_ELEMENTS or name in DANGEROUS_TAGS:
                removed.add(f"<{name}>")
                if name in DANGEROUS_ELEMENTS and not tag.group(1):
                    skipping = name
            else:
                out.append(clean_tag(tag, removed))
            continue
        link = AUTOLINK.match(text, i)
        if link:
            position = link.end()
            if bad_url(link.group(1)):
                removed.add("a javascript: or data: autolink")
            else:
                out.append(link.group(0))
            continue
        following = text[i + 1:i + 2]
        out.append("&lt;" if following and (following.isalpha() or following in "/!?") else "<")
        position = i + 1
    if not skipping:
        out.append(text[position:])
    return "".join(out)


def destination_end(text, start):
    """Where the address of a Markdown link that begins at start ends."""
    depth = 0
    for i in range(start, min(len(text), start + 4000)):
        c = text[i]
        if c.isspace() and i > start:
            return i
        if c == "(":
            depth += 1
        elif c == ")":
            if not depth:
                return i
            depth -= 1
    return min(len(text), start + 4000)


def clean_markdown(text, removed):
    out, done = [], 0
    for found in re.finditer(r"\]\([ \t]{0,20}<?|^ {0,3}\[[^\]\n]{1,200}\]:[ \t]{0,20}<?", text, re.M):
        start = found.end()
        if start >= done and bad_url(text[start:start + 300]):  # the scheme is at the start
            end = destination_end(text, start)
            removed.add("a javascript: or data: Markdown link")
            out += [text[done:start], "#"]
            done = end
    out.append(text[done:])
    return "".join(out)


def sanitize(text, removed):
    return outside_code(text, lambda part: clean_html(clean_markdown(part, removed), removed))


BLANK_REST = re.compile(r"[ \t]*(?=\n|\Z)")


def strip_comments(text):
    """(text without HTML comments, their contents, [(new line, lines removed before it)])."""
    skip = code_ranges(text)
    out, comments, shifts = [], [], []
    done, lines, next_code = 0, 0, 0
    position = text.find("<!--")
    while position >= 0:
        while next_code < len(skip) and skip[next_code][1] <= position:
            next_code += 1
        if next_code < len(skip) and skip[next_code][0] <= position:
            position = text.find("<!--", skip[next_code][1])
            continue
        end = text.find("-->", position + 4)
        end, content = (len(text), text[position + 4:]) if end < 0 else (end + 3, text[position + 4:end])
        comments.append(content.strip())
        start = position
        line_start = text.rfind("\n", done, position) + 1 or done
        rest = BLANK_REST.match(text, end)  # never the whole line: many comments may share one
        if rest and not text[line_start:position].strip():  # alone on its lines
            line_end = rest.end()
            start, end = max(line_start, done), min(line_end + 1, len(text))
        out.append(text[done:start])
        lines += out[-1].count("\n")
        shifts.append((lines, text[start:end].count("\n")))
        done = end
        position = text.find("<!--", done)
    out.append(text[done:])
    return "".join(out), comments, shifts


# ── blocks ──
CONTAINERS = {"p", "div", "center", "table", "details", "ul", "ol", "picture", "a", "h1", "h2", "h3", "h4", "h5",
              "h6", "pre", "blockquote", "sub", "sup", "span", "tr", "td", "th", "tbody", "thead"}
BLOCK_STARTS = {"p", "div", "center", "table", "details", "picture", "h1", "h2", "h3", "h4", "h5", "h6", "ul",
                "ol", "blockquote"}
ATX = re.compile(r" {0,3}(#{1,6})(?:[ \t]+|$)")
HTML_HEADING = re.compile(r"\s*<h([1-6])(?=[\s>])[^<>]*>(.*)</h\1\s*>\s*", re.I | re.S)


def element_pairs(text):
    """{start of an opening tag: (end of the tag, start of its closing tag, end of it, name)}."""
    skip, k = code_ranges(text), 0
    stack, open_names, pairs = [], {}, {}
    for tag in TAG.finditer(text):
        while k < len(skip) and skip[k][1] <= tag.start():
            k += 1
        if k < len(skip) and skip[k][0] <= tag.start():
            continue
        name = tag.group(2).lower()
        if name not in CONTAINERS:
            continue
        if not tag.group(1):
            if not tag.group(3).rstrip().endswith("/"):
                stack.append((name, tag))
                open_names[name] = open_names.get(name, 0) + 1
        elif open_names.get(name):
            while stack:
                top, opened = stack.pop()
                open_names[top] -= 1
                if top == name:
                    pairs[opened.start()] = (opened.end(), tag.start(), tag.end(), name)
                    break
    return pairs


class Block:
    def __init__(self, text, line, gap, wrappers):
        self.text, self.line, self.gap, self.wrappers = text, line, gap, wrappers
        self.level, self.title = 0, ""
        atx = ATX.match(text)
        tag = HTML_HEADING.fullmatch(text)
        lines = text.split("\n")
        if atx and "\n" not in text:
            self.level = len(atx.group(1))
            title = text[atx.end():].rstrip()
            closed = title.rstrip("#")
            self.title = closed.rstrip() if not closed or closed.endswith((" ", "\t")) else title
        elif tag:
            self.level, self.title = int(tag.group(1)), " ".join(tag.group(2).split())
        elif (len(lines) == 2 and re.fullmatch(r" {0,3}(=+|-{2,})[ \t]*", lines[1])
              and not re.match(r"\s*([-*+>|<#]|\d+\.)", lines[0])):
            self.level, self.title = 1 if "=" in lines[1] else 2, lines[0].strip()


def split_blocks(text, line=1, wrappers=()):
    """The blocks of text, in order. <div> and <center> are opened and remembered on their blocks."""
    pairs = element_pairs(text)
    lines = text.split("\n")
    offsets, total = [], 0
    for each in lines:
        offsets.append(total)
        total += len(each) + 1
    blocks, current, i = [], [], 0
    fence, held = "", 0  # held: end of the last element that spans lines
    gap, pending_gap = "\n\n", "\n"

    def flush():
        nonlocal current, pending_gap
        if current:
            blocks.append(Block("\n".join(lines[current[0]:current[-1] + 1]), line + current[0], pending_gap,
                                wrappers))
            current, pending_gap = [], "\n"

    while i < len(lines):
        each, start = lines[i], offsets[i]
        inside = start < held
        if not inside and not fence:
            if not each.strip():
                flush()
                pending_gap = "\n\n"
                i += 1
                continue
            lead = start + len(each) - len(each.lstrip())
            pair = pairs.get(lead)
            if pair and pair[3] in ("div", "center") and len(wrappers) < WRAPPER_DEPTH:
                open_end, close_start, close_end, _ = pair
                after = text.find("\n", close_end)
                if not text[close_end:len(text) if after < 0 else after].strip():
                    flush()
                    inner = text[open_end:close_start]
                    head, tail = len(inner) - len(inner.lstrip("\n")), len(inner) - len(inner.rstrip("\n \t"))
                    wrapper = (text[lead:open_end], text[close_start:close_end],
                               "\n\n" if head > 1 else "\n", "\n\n" if inner[len(inner) - tail:].count("\n") > 1
                               else "\n", line + i)
                    body = inner.strip("\n").rstrip()
                    skipped = i + text.count("\n", start, open_end) + head
                    blocks += split_blocks(body, line + skipped, wrappers + (wrapper,))
                    i += text.count("\n", start, close_end) + 1
                    pending_gap = "\n"
                    continue
            if ATX.match(each):
                flush()
                current = [i]
                flush()
                i += 1
                continue
            if pair and pair[3] in BLOCK_STARTS:
                flush()
        found = FENCE.match(each)
        if fence:
            if found and found.group(1).startswith(fence) and not each[found.end():].strip():
                fence = ""
        elif found and not inside:
            fence = found.group(1)
        closes, indent = None, len(each) - len(each.lstrip())
        for tag in TAG.finditer(each):
            pair = pairs.get(start + tag.start())
            if pair:
                held = max(held, pair[2])
                if pair[3] in BLOCK_STARTS and not inside and tag.start() <= indent:
                    closes = pair[2]
        current.append(i)
        if not fence and closes is not None:
            held = max(held, closes)
        if not fence and held and start <= held <= start + len(each) and (inside or closes is not None):
            if not each[held - start:].strip():
                flush()
        i += 1
    flush()
    return blocks


# ── what a block holds ──
IMG = re.compile(r"<img\b([^<>\"']*(?:(?:\"[^\"<]{0,4000}\"|'[^'<]{0,4000}')[^<>\"']*)*)>", re.I)
MD_IMAGE = re.compile(r"!\[([^\[\]]{0,500})\](?:\(\s{0,20}<?([^\s()<>]{1,4000})>?(?:\s{1,20}\"[^\"\n]{0,500}\")?"
                      r"\s{0,20}\)|\[([^\[\]]{0,200})\])")
MD_LINK = re.compile(r"(?<!!)\[([^\[\]]{0,500})\](?:\(\s{0,20}<?([^\s()<>]{1,4000}(?:\([^\s()]{0,500}\)"
                     r"[^\s()<>]{0,500})?)>?(?:\s{1,20}\"[^\"\n]{0,500}\")?\s{0,20}\)|\[([^\[\]]{0,200})\])")
ANCHOR = re.compile(r"<a\b([^<>]{0,4000})>((?:(?!<a\b|</a\s*>).){0,8000})</a\s*>", re.I | re.S)
BARE_URL = re.compile(r"<?\b(?:https?://|mailto:)[^\s<>()\[\]\"'\x00]{1,4000}>?")
DEFINITION = re.compile(r" {0,3}\[([^\]\n]{1,200})\]:[ \t]{0,20}<?([^\s>]{1,4000})>?.{0,500}")


def attributes_of(text):
    return {m.group(1).lower(): html.unescape((m.group(2) or "").strip("\"'")) for m in ATTRIBUTE.finditer(text)}


class Item:
    def __init__(self, src, alt, href, raw):
        self.src, self.alt, self.href, self.raw = src, alt, href, raw  # src "" for a plain link


def parse_items(text, references):
    """(images and links of a block, what is left of its text)."""
    items = []

    def add(src, alt, href, raw):
        items.append(Item(src, alt, href, raw))
        return f"\0{len(items) - 1}\0"

    def image_tag(m):
        a = attributes_of(m.group(1))
        return add(a.get("src", ""), a.get("alt", ""), "", m.group(0))

    text = re.sub(r"<source\b[^<>]{0,4000}>|</?picture\b[^<>]{0,200}>", " ", text, flags=re.I)
    text = IMG.sub(image_tag, text)
    text = MD_IMAGE.sub(lambda m: add(m.group(2) or references.get((m.group(3) or m.group(1)).lower(), ""),
                                      m.group(1), "", m.group(0)), text)

    def linked(href, label, raw):
        inner = [items[int(n)] for n in re.findall("\0(\\d+)\0", label)]
        words = re.sub("\0\\d+\0", "", label)
        words = html.unescape(re.sub(r"<[^<>]{0,500}>|&nbsp;", " ", words)).strip()
        if inner and not words:
            for item in inner:
                item.href = href
            return label
        if inner:
            return raw
        return add("", words, href, raw)

    text = ANCHOR.sub(lambda m: linked(attributes_of(m.group(1)).get("href", ""), m.group(2), m.group(0)), text)
    text = MD_LINK.sub(lambda m: linked(m.group(2) or references.get((m.group(3) or m.group(1)).lower(), ""),
                                        m.group(1), m.group(0)), text)

    def bare(m):
        url = m.group(0).strip("<>").rstrip(".,;:!")
        return add("", "", url, m.group(0))

    text = BARE_URL.sub(bare, text)
    return items, text


def plain(text):
    """Text without Markdown and HTML marks."""
    text = re.sub(r"!\[[^\[\]]{0,500}\]\([^()\n]{0,4000}\)", " ", text)
    text = re.sub(r"\[([^\[\]]{0,500})\]\([^()\n]{0,4000}\)", r"\1", text)
    text = re.sub(r"<[^<>]{0,4000}>", " ", text)
    text = re.sub(r"(\*\*|__|~~|`)", "", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)|(?<=\S)\*(?![\w*])", "", text)
    return " ".join(html.unescape(text).split())


def no_symbols(text):
    """Text without emoji and other pictures."""
    return " ".join("".join(c for c in text if unicodedata.category(c) not in ("So", "Cs", "Mn", "Cf", "Sk")
                            and not 0x1F000 <= ord(c)).split())


def words_of(text):
    return re.findall(r"[^\W\d_]+", text.lower())


def only_noise(text, items):
    """Whether nothing but separators and words such as "Email:" is left around the items."""
    text = re.sub("\0\\d+\0", " ", text)
    text = re.sub(r"</?(?:p|br|hr|div|span|sub|sup|center|a|picture|table|tbody|thead|tr|td|th|ul|ol|li|b|strong|em|i)"
                  r"\b[^<>]{0,500}>|&nbsp;|&emsp;|&ensp;", " ", text, flags=re.I)
    text = no_symbols(text)
    text = re.sub(r"(?m)^[ \t]*(?:\d{1,3}\.|[-*+>])[ \t]", " ", text)
    words = words_of(text)
    if words and not (items and all(w in CONTACT_WORDS for w in words)):
        return False
    return not re.sub(r"[\s|·•\-–—/*_:,+\\.]|[^\W\d_]+", "", text)


class Importer:
    def __init__(self, keep_widgets=False):
        self.keep_widgets = keep_widgets
        self.name = self.role = self.bio = ""
        self.links, self.seen_links = [], set()
        self.toolkit, self.seen_tools = {}, set()
        self.confirm, self.widgets, self.report = [], [], []
        self.seen_widgets, self.used_definitions = set(), set()
        self.removed = set()

    def quote(self, line, what, text):
        """A report line with the original of what left the README."""
        self.report.append(f"line {line}: {what}; it was: {sanitize(text, self.removed).strip()}")

    # ── proposals ──
    def add_tools(self, label, names):
        label = no_symbols(plain(label)).strip(" :-|#")
        if not label or len(label) > 40 or SALUTATION.search(label) or GREETING.search(label):
            label = self.default_label
        added = 0
        for name in names:
            name = name.strip()
            key = TECH_SLUGS.get(name, "-")
            key = tech_key(name) if key == "-" or name in ("React Native", "ASP.NET Core") else key
            if name and key not in self.seen_tools:
                self.seen_tools.add(key)
                self.toolkit.setdefault(label, []).append(name)
                added += 1
        return added

    def link_of(self, item, strict):
        """("links" or "email", type, url) for an address of the person, or None. strict: in prose."""
        url = html.unescape(item.href).strip()
        if not url or bad_url(url) or any(unicodedata.category(c)[0] in "CZ" for c in url):
            return None
        said = tech_key(no_symbols(plain(item.alt)))
        if url.lower().startswith("mailto:"):
            address = unquote(url[7:].split("?")[0])
            return ("email", "email", "mailto:" + url[7:].split("?")[0]) if re.fullmatch(
                r"[^@\s]{1,100}@[^@\s]{1,200}", address) else None
        if not url.lower().startswith(("https://", "http://")):
            return None
        kind = social_type(url)
        if kind:
            words = words_of(item.alt)
            named = said in SOCIAL_NAMES[kind].split() or any(
                n in words for n in SOCIAL_NAMES[kind].split() if len(n) > 1)
            named = named or any(w in CONTACT_WORDS for w in words)
            if not strict:  # a list or row of contacts: a bare address or an icon counts too
                named = named or not said or kind == "github" and "github" in item.src.lower()
            if (strict or kind == "github") and not named:
                return None
            return "links", kind, url
        if on_a_network(url):
            return None  # a repository, a video or a post is not the person's website
        words = words_of(plain(item.alt))
        own = all(w in SITE_WORDS or w in ("my", "mi", "personal", "official", "oficial") for w in words)
        site = next((SITE_WORDS[w] for w in words if w in SITE_WORDS), None) if own else None
        if not site and item.src:
            found = re.search(r"/badge/([^-/?]+)", item.src)
            site = SITE_WORDS.get(tech_key(unquote(found.group(1)))) if found else None
        return ("links", site, url) if site else None

    def add_link(self, found, line):
        key, kind, url = found
        if url.lower().startswith("http://"):
            url = "https://" + url[7:]
            self.report.append(f"line {line}: {kind} link was http://; proposed as {url}, check that it opens")
        url = "https://" + url[8:] if url.lower().startswith("https://") else url
        url = clean_url(url) if key == "links" else url
        same = re.sub(r"^https://(www\.)?|/$", "", url.lower())
        if same in self.seen_links:
            return
        self.seen_links.add(same)
        entry = {"type": kind, "url": url}
        if key == "email":
            self.confirm.append({"key": "links", "value": entry,
                                 "why": "an email address in links is public: add it only if the user says so"})
            self.report.append(f"line {line}: email address listed under \"confirm\", not in links")
        else:
            self.links.append(entry)

    def add_widget(self, item, found):
        name, option = found
        entry = {"service": name, "url": item.src, "option": option}
        if item.href and not bad_url(item.href):
            entry["link"] = item.href
        key = (item.src, entry.get("link"))
        if key not in self.seen_widgets:
            self.seen_widgets.add(key)
            self.widgets.append(entry)

    # ── blocks ──
    def move_images(self, block, label, tools_context):
        """True when the whole block was moved somewhere. Proposes what it recognizes either way."""
        items, rest = parse_items(block.text, self.references)
        if not items:
            return False
        done, tools, links, widgets, lost = 0, [], [], [], []
        for item in items:
            found = widget_of(item.src) if item.src else None
            if found:
                widgets.append((item, found))
                done += 1
                continue
            link = self.link_of(item, False) if item.href else None
            names = technologies_of(item.src, item.alt) if item.src else None
            if link and (link[0] == "email" or social_type(link[2]) or not names):
                links.append(link)
                done += 1
            elif names:
                tools += names
                done += 1
                if item.href and not bad_url(item.href):
                    lost.append(item.href)
        moved = done == len(items) and only_noise(rest, items)
        if not moved:  # prose: only the addresses that are clearly the person's
            links = [f for f in (self.link_of(i, True) for i in items if i.href) if f]
        for link in links:
            self.add_link(link, block.line)
        if tools:
            self.add_tools(label, tools)
        for item, found in widgets:
            self.add_widget(item, found)
        if widgets and (not moved or self.keep_widgets):
            self.report.append(f"line {block.line}: stats widget(s) stay in the README with their block")
        if moved:
            parts = [f"{len(links)} link(s)" if links else "", f"{len(tools)} technology item(s) to toolkit"
                     if tools else "", f"{len(widgets)} widget(s)" if widgets else ""]
            self.quote(block.line, f"moved ({', '.join(p for p in parts if p)})", block.text)
            if lost:
                self.report.append(f"line {block.line}: the toolkit keeps no links; dropped {', '.join(lost)}")
            return not (widgets and self.keep_widgets)
        if tools or links:
            self.report.append(f"line {block.line}: mixed block, kept whole; what it holds is also proposed")
        return False

    def entries_of(self, text):
        text = re.sub(r"\*\*|__|`", "", text)
        parts = re.split(r"[,|·•]|\s[-–/]\s", text)
        return [e for e in (no_symbols(p).strip(" .;*_") for p in parts) if e]

    def all_tools(self, entries, tools_context):
        if not entries or any(len(e) > 30 or len(e.split()) > 3 or "[" in e or "<" in e or "\0" in e
                              for e in entries):
            return False
        known = sum(tech_key(e) in TECH for e in entries)
        if tools_context:
            return known * 3 >= len(entries) * 2
        return known == len(entries) and known >= 2

    def move_list(self, block, label, tools_context):
        """A list or "Label: a, b" lines whose entries are all technologies."""
        groups, heading = [], label
        for line in block.text.split("\n"):
            line = re.sub(r"^\s*(?:\d{1,3}\.|[-*+])\s+", "", line.strip())
            line = re.sub(r"^<(?:p|br)[^<>]{0,200}>|<(?:/p|br\s*/?)>$", "", line).strip()
            if not line:
                continue
            found = re.match(r"([^:,|]{1,40}?)\s*(?::\*\*|\*\*:|__:|:)\s*(.*)$", line)
            group, value = (found.group(1), found.group(2)) if found else (heading, line)
            named = tools_context or bool(found and TOOL_WORDS.search(found.group(1)))
            if found and not value.strip(" *_"):
                heading, tools_context = found.group(1), named
                continue
            entries = self.entries_of(value)
            if not self.all_tools(entries, named):
                return False
            groups.append((group, entries))
        if not groups or sum(len(e) for _, e in groups) < (1 if tools_context else 2):
            return False
        for group, entries in groups:
            self.add_tools(group, [TECH.get(tech_key(e), e) for e in entries])
        self.quote(block.line, "technology list moved to toolkit", block.text)
        return True

    def move_table(self, block, label, tools_context):
        rows = [line.strip() for line in block.text.split("\n")]
        if len(rows) < 3 or not all(r.startswith("|") for r in rows) or not re.fullmatch(r"[|:\- ]+", rows[1]):
            return False
        cells = [[c.strip() for c in r.strip("|").split("|")] for r in [rows[0], *rows[2:]]]
        header, body = cells[0], cells[1:]
        if not all(not c or TABLE_WORDS.search(plain(c)) or tech_key(plain(c)) in TECH for c in header):
            return False
        groups = []
        for row in body:
            first = no_symbols(plain(row[0]))
            labelled = len(row) > 1 and tech_key(first) not in TECH and "![" not in row[0] and "<img" not in row[0]
            group = first if labelled else label
            names = []
            for cell in row[1 if labelled else 0:]:
                if not cell:
                    continue
                items, rest = parse_items(cell, self.references)
                if items:
                    found = [technologies_of(i.src, i.alt) for i in items]
                    if not all(found) or not only_noise(rest, []):
                        return False
                    names += [n for each in found for n in each]
                else:
                    entries = self.entries_of(plain(cell))
                    if not self.all_tools(entries, tools_context or bool(TOOL_WORDS.search(first))):
                        return False
                    names += [TECH.get(tech_key(e), e) for e in entries]
            groups.append((group, names))
        if not any(names for _, names in groups):
            return False
        for group, names in groups:
            self.add_tools(group, names)
        self.quote(block.line, "technology table moved to toolkit (its header row is dropped)", block.text)
        return True

    def move(self, block, label, tools_context):
        if block.level or FENCE.search(block.text) or block.text.startswith("    "):
            return False
        return (self.move_table(block, label, tools_context) or self.move_images(block, label, tools_context)
                or self.move_list(block, label, tools_context))

    # ── introduction ──
    def take_name(self, block):
        text = no_symbols(plain(block.title))
        name = greeted_name(text)
        if name:
            return name
        words = text.split()
        if (block.level == 1 and 2 <= len(words) <= 4 and all(w[0].isupper() for w in words)
                and not SECTION_WORDS.search(text) and not ROLE_WORDS.search(text) and not NOT_A_NAME.search(text)
                and NAME.fullmatch(text)):
            return text
        return ""

    def introduction(self, blocks, split):
        """Fills name, role and bio from the top of the README; returns the blocks they took."""
        taken, title = set(), None
        for i, block in enumerate(blocks[:12]):
            if block.level:
                name = self.take_name(block) if block.level <= 3 else ""
                if name:
                    self.name, title = name, i
                    taken.add(i)
                    if "<img" in block.title or "![" in block.title:
                        self.report.append(f"line {block.line}: the image of the title is dropped with it")
                    self.quote(block.line, "title moved to name", block.text)
                break
        start = 0 if title is None else title + 1
        intro, about = True, False
        for i, block in enumerate(blocks[:40]):
            text = no_symbols(plain(block.title if block.level else block.text))
            if i < start:
                if not block.level and not self.name:
                    self.name = greeted_name(text[:200])
                continue
            if block.level:
                short = (3 < len(text) <= 100 and not text.endswith(":")
                         and bool(ROLE_WORDS.search(text) or not SECTION_WORDS.search(text)))
                if not self.role and intro and i == start and short and (
                        ROLE_WORDS.search(text) or title is not None and block.level > 2):
                    self.role = text
                    taken.add(i)
                    start += 1
                    self.quote(block.line, "subtitle moved to role", block.text)
                    continue
                about = bool(ABOUT_WORDS.search(text))
                intro = intro and (block.level > split or i == 0 and block.level == 1)  # a title
                continue
            if not (intro or about) or re.match(r"\s*([-*+>|]|\d+\.)\s|\s*(```|~~~)", block.text):
                continue
            items, rest = parse_items(block.text, self.references)
            if any(item.src for item in items):
                continue
            if not self.name:
                self.name = greeted_name(text[:200])
            simple = not items and not re.search(r"<(?!/?(p|br|strong|em|b|i)\b)[A-Za-z/]", block.text)
            if (not self.role and intro and simple and "\n" not in block.text.strip() and len(text) <= 80
                    and ROLE_WORDS.search(text) and not GREETING.search(text) and not text.endswith(".")):
                self.role = text
                taken.add(i)
                self.quote(block.line, "short line moved to role", block.text)
            elif not self.bio and len(words_of(text)) >= 6 and not text.endswith(":"):
                if len(text) <= BIO_LIMIT:
                    self.bio = text
                    if intro and simple:
                        taken.add(i)
                        self.quote(block.line, "paragraph moved to bio", block.text)
                    else:
                        self.report.append(f"line {block.line}: paragraph copied to bio and kept")
                else:
                    cut = max(text.rfind(mark, 0, BIO_LIMIT) for mark in (". ", "! ", "? "))
                    self.bio = text[:cut + 1] if cut > 0 else text[:text.rfind(" ", 0, BIO_LIMIT)]
                    self.report.append(f"line {block.line}: bio holds the start of this paragraph, which is kept")
        return taken

    # ── the whole file ──
    def run(self, source):
        source = source.replace("\r\n", "\n").replace("\r", "\n").replace("\0", "")
        text, comments, shifts = strip_comments(source.lstrip("\ufeff"))
        if comments:
            self.report.append(f"{len(comments)} HTML comment(s) are not published; the first: "
                               + "; ".join(repr(c[:60]) for c in comments[:3]))
        lowered = text.lower()
        if "assets/header.svg" in lowered and any(f"assets/{n}.svg" in lowered
                                                  for n in ("made-with", "signal", "toolkit", "languages")):
            return {"made_by_profilestudio": True, "profile": {}, "confirm": [], "widgets": [],
                    "report": ["ProfileStudio made this README: nothing to import. Edit data/profile.json instead."]}
        self.references = {}
        definitions = {}
        lines = text.split("\n")
        inside = code_ranges(text)
        position, k = 0, 0
        for i, line in enumerate(lines):
            while k < len(inside) and inside[k][1] < position:
                k += 1
            found = DEFINITION.fullmatch(line)
            if found and not (k < len(inside) and inside[k][0] <= position):
                key = found.group(1).lower()
                self.references.setdefault(key, found.group(2))
                definitions.setdefault(key, line.strip())
                lines[i] = ""
            position += len(line) + 1
        text = "\n".join(lines).rstrip()
        spanish = len(re.findall(r"\b(soy|hola|sobre mí|tecnologías|herramientas|proyectos|aprendiendo)\b", lowered))
        self.default_label = "Herramientas" if spanish >= 2 else "Tools"
        if len(re.findall(r"\n", text)) > 60_000:
            raise ValueError("too many lines")

        def original(line):
            return line + removed_before[line] if line in removed_before else line

        removed_before = {}
        total, j = 0, 0
        for line in range(1, text.count("\n") + 2):
            while j < len(shifts) and shifts[j][0] < line:
                total += shifts[j][1]
                j += 1
            removed_before[line] = total
        blocks = split_blocks(text)
        for block in blocks:
            block.line = original(block.line)
        headings = [b for b in blocks if b.level]
        if headings and self.take_name(headings[0]):
            headings = headings[1:]  # the title does not decide which headings start a section
        split = max(2, min((b.level for b in headings), default=2))
        taken = self.introduction(blocks, split)

        sections = [{"block": None, "blocks": [], "moved": 0}]
        label, context, sub = self.default_label, False, None
        document_title = next((b for b in blocks if b.level), None)
        document_title = document_title if document_title and document_title.level == 1 else None
        for i, block in enumerate(blocks):
            if i in taken:
                continue
            title = no_symbols(plain(block.title)) if block.level else ""
            if block.level and block.level <= split:
                sections.append({"block": block, "blocks": [], "moved": 0})
                label, context, sub = title, bool(TOOL_WORDS.search(title)), None
                if block is document_title and not context:
                    label = self.default_label
                continue
            section = sections[-1]
            if block.level:
                label, context = title, bool(TOOL_WORDS.search(title))
                sub = {"block": block, "kept": 0, "moved": 0}
                section["blocks"].append((block, sub))
                continue
            short = re.fullmatch(r"\s*(?:\*\*|__)?([^\n:]{1,40}?):?(?:\*\*|__)?:?\s*", block.text)
            if short and TOOL_WORDS.search(short.group(1)) and i + 1 < len(blocks) and not blocks[i + 1].level:
                label, context = plain(short.group(1)), True
                sub = {"block": block, "kept": 0, "moved": 0}
                section["blocks"].append((block, sub))
                continue
            if self.move(block, label, context):
                section["moved"] += 1
                if sub:
                    sub["moved"] += 1
                continue
            if sub:
                sub["kept"] += 1
            section["blocks"].append((block, None))
        extra = self.sections(sections, definitions)
        unused = [sanitize(line, self.removed) for name, line in definitions.items()
                  if name not in self.used_definitions]
        if unused:
            self.report.append("link definition(s) not needed by the kept content: " + " ".join(unused))
        return self.result(extra)

    def sections(self, sections, definitions):
        extra, flattened = [], False
        order = {name: i for i, name in enumerate(definitions)}
        for section in sections:
            head = section["block"]
            kept = []
            for block, sub in section["blocks"]:
                if sub and sub["moved"] and not sub["kept"]:
                    section["moved"] += 1
                    self.quote(block.line, "heading dropped, its content moved", block.text)
                else:
                    kept.append(block)
            if not kept:
                if not head:
                    continue
                if section["moved"]:
                    self.quote(head.line, f"section {plain(head.title)[:60]!r} dropped, its content moved", head.text)
                    continue
                self.report.append(f"line {head.line}: section {plain(head.title)[:60]!r} has no content; "
                                   "it is kept, remove it if it is not wanted")
            heading = sanitize(head.title, self.removed).strip() if head else ""
            body = self.join(kept)
            body = sanitize(body, self.removed).strip("\n").rstrip()
            used = {name.lower() for name in re.findall(r"\[([^\[\]\n]{1,200})\]", body)}
            used = sorted((n for n in used if n in definitions), key=order.get)
            self.used_definitions.update(used)
            needed = [sanitize(definitions[name], self.removed) for name in used]
            if needed:
                body += "\n\n" + "\n".join(needed)
            if body.startswith("    "):
                body = "<!-- -->\n\n" + body  # the generator strips the text: keeps the code block
            if not heading and not body:
                continue
            extra.append({"heading": heading, "html": body})
            where = f"section {plain(heading)[:60]!r}" if heading else "text without a heading"
            lines = f"line {head.line if head else kept[0].line}"
            self.report.append(f"{lines}: {where} kept in extra_sections ({len(kept)} block(s))")
            flattened = flattened or bool(head) and (head.level != 2 or bool(head.wrappers) or "<" in head.text)
        if flattened:
            self.report.append("kept headings become level 2 headings; their alignment is not kept")
        local = sorted({m for e in extra for m in re.findall(
            r"(?:src=\"|\]\()(?!https?:|#|mailto:|//)([^\s\"()<>]{1,200}\.(?:png|jpe?g|gif|svg|webp))", e["html"])})
        if local:
            self.report.append("kept content uses files of the repository, keep them: " + ", ".join(local[:10]))
        return extra

    def join(self, blocks):
        """The text of blocks, each run inside the wrappers it had."""
        out, open_ = [], []
        for block in blocks:
            common = 0
            while common < min(len(open_), len(block.wrappers)) and open_[common] is block.wrappers[common]:
                common += 1
            while len(open_) > common:
                wrapper = open_.pop()
                out.append(wrapper[3] + wrapper[1])
            if out:
                out.append(block.gap if common == len(block.wrappers) and not out[-1].endswith(">\n") else "\n\n")
            for wrapper in block.wrappers[common:]:
                out.append(wrapper[0] + wrapper[2])
                open_.append(wrapper)
            out.append(block.text)
        while open_:
            wrapper = open_.pop()
            out.append(wrapper[3] + wrapper[1])
        return "".join(out)

    def result(self, extra):
        profile = {}
        for key, value in (("name", self.name), ("role", self.role), ("bio", self.bio), ("links", self.links)):
            if value:
                profile[key] = value
        if self.toolkit:
            profile["toolkit"] = [{"label": label, "items": items} for label, items in self.toolkit.items()]
            if len(self.toolkit) > 6:
                self.report.append(f"{len(self.toolkit)} toolkit groups: 4 to 6 fit best, offer to merge some")
        if extra:
            profile["extra_sections"] = extra
        if self.widgets:
            self.report.append(f"{len(self.widgets)} third-party widget(s) listed under \"widgets\"; "
                               "nothing was turned on for them")
        if self.removed:
            self.report.append("removed as unsafe: " + ", ".join(sorted(self.removed)))
        return {"made_by_profilestudio": False, "profile": profile, "confirm": self.confirm,
                "widgets": self.widgets, "report": self.report}


GREETING = re.compile(r"(?:\b(?:I\s?['’]?\s?a?m|my name is|soy|me llamo|mi nombre es)\b|\bI['’]m\b)[\s,:]+", re.I)
NAME = re.compile(r"(?!(?:a|an|the|un|una|el|la|currently|also|passionate|software|full|web|so|very|not|de|from)\b)"
                  r"(?-i:[A-ZÀ-ÖØ-Þ](?:\.|[\w'’-]{0,30})(?:\s+(?:(?:de|del|la|van|von|da|dos|y)\s+)?"
                  r"[A-ZÀ-ÖØ-Þ](?:\.|[\w'’-]{0,30})){0,3})", re.I)
ROLE_WORDS = re.compile(r"\b(developer|engineer|designer|student|programmer|architect|scientist|analyst|consultant|"
                        r"researcher|freelancer|maker|devops|full[- ]?stack|back[- ]?end|front[- ]?end|"
                        r"desarrollador[ae]?|ingenier[oa]|diseñador[ae]?|estudiante|programador[ae]?|analista|"
                        r"arquitect[oa]|científic[oa])\b", re.I)
SECTION_WORDS = re.compile(r"\b(about|sobre|tech|stack|skills?|tools?|stats?|statistics|projects?|proyectos?|"
                           r"contact|contacto|connect|reach|follow|links|redes|tecnolog\w*|herramientas?|"
                           r"habilidades|estad\w*|welcome|bienvenid\w*|me|mí|mi)\b", re.I)
NOT_A_NAME = re.compile(r"\b(my|your|the|awesome|profile|perfil|readme|hello|hi|hola)\b", re.I)
ABOUT_WORDS = re.compile(r"\b(about|sobre m[ií]|acerca de|who am i|qui[eé]n soy)\b", re.I)
TOOL_WORDS = re.compile(r"\b(tech\w*|stack|skills?|tools?|toolkit|languages?|frameworks?|libraries|databases?|"
                        r"technolog\w*|tecnolog\w*|herramientas?|habilidades|lenguajes|bases de datos|"
                        r"frontend|front[- ]end|backend|back[- ]end|devops|cloud|software)\b", re.I)
TABLE_WORDS = re.compile(r"\b(area|área|category|categor[ií]a|type|tipo|tools?|technolog\w*|tecnolog\w*|"
                         r"herramientas?|skills?|stack|lenguajes|languages|nivel)\b", re.I)


SALUTATION = re.compile(r"^(hi|hello|hey|hola|oi+|ol[aá]|bonjour)\b", re.I)


def greeted_name(text):
    """The name that follows "I'm" or "soy", or ""."""
    found = GREETING.search(text)
    name = NAME.match(text, found.end()) if found else None
    if not name or ROLE_WORDS.match(name.group(0)):
        return ""
    return name.group(0).strip(" .-")


def import_readme(source, keep_widgets=False):
    return Importer(keep_widgets).run(source)


def decode(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("readme", nargs="?", default="-", help="README file; - or nothing reads standard input")
    parser.add_argument("--keep-widgets", action="store_true", help="keep third-party widgets in extra_sections")
    args = parser.parse_args()
    try:
        if args.readme == "-":
            data = sys.stdin.buffer.read(SIZE_LIMIT + 1)
        else:
            with open(args.readme, "rb") as file:
                data = file.read(SIZE_LIMIT + 1)
        if len(data) > SIZE_LIMIT:
            sys.exit(f"The README is over {SIZE_LIMIT // 1024 // 1024} MB: too large to import.")
        result = import_readme(decode(data), args.keep_widgets)
    except OSError as error:
        sys.exit(f"Cannot read the README: {error.strerror}.")
    except ValueError as error:
        sys.exit(f"Cannot import this README: {error}.")
    print(json.dumps(result, indent=2))  # ASCII: no console encoding can fail on it


if __name__ == "__main__":
    main()
