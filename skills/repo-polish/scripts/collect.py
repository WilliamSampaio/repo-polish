#!/usr/bin/env python3
"""Collect facts about how a GitHub repository is presented. Read-only.

Writes facts.json and a copy of each README to the output folder, then prints a
short summary. Standard library only, Python 3.11+.

Examples:
  python3 scripts/collect.py https://github.com/owner/repo
  python3 scripts/collect.py owner/repo --branch develop
  python3 scripts/collect.py ~/code/my-project
  python3 scripts/collect.py owner/repo --docs-url https://docs.example.com

Null means "not verified". Absence is reported as false, 0 or an empty value.
Exit codes: 0 collected, 2 bad input, 3 repository not found or GitHub unreachable.
"""
import argparse, base64, concurrent.futures as cf, datetime as dt, ipaddress, json, os, re, socket
import ssl, subprocess, sys, tempfile, time, tomllib, urllib.error, urllib.parse, urllib.request
from html.parser import HTMLParser

API = "https://api.github.com"
UA = "repo-polish"
MAX_BYTES = 3_000_000
NOTES = []  # things that could not be verified


def note(msg):
    if msg not in NOTES:
        NOTES.append(msg)


def run(*cmd, cwd=None):
    """Return stdout, or None if the command is missing or fails."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


# ---------------------------------------------------------------- GitHub API
class Unreachable(Exception):
    pass


_token = None


def token():
    global _token
    if _token is None:
        _token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or (run("gh", "auth", "token") or "").strip()
    return _token


def api(path, body=None):
    """JSON from the API, None on 404. Raises Unreachable on any other failure."""
    url = path if path.startswith(API + "/") else f"{API}/{path}"
    head = {"Accept": "application/vnd.github+json", "User-Agent": UA}
    if token():
        head["Authorization"] = f"Bearer {token()}"
    last = ""
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=head, data=json.dumps(body).encode() if body else None)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code in (404, 409, 451):
                return None
            last = f"HTTP {e.code}"
            if e.code in (401, 403, 429) and e.headers.get("x-ratelimit-remaining") == "0":
                raise Unreachable("GitHub rate limit reached. Log in with `gh auth login` or set GITHUB_TOKEN.")
            if e.code < 500 and e.code != 429:
                break
        except (OSError, ValueError) as e:
            last = str(e)
        time.sleep(1.5 * (attempt + 1))
    raise Unreachable(f"{path.split('?')[0]}: {last}")


def soft(path, what):
    """(ok, data): a failure becomes a note instead of stopping the run."""
    try:
        return True, api(path)
    except Unreachable as e:
        note(f"{what}: {e}")
        return False, None


# ---------------------------------------------------------------- web pages
def public_host(url):
    """Repositories are untrusted, so never follow their links into a private network."""
    host = urllib.parse.urlsplit(url).hostname
    if not host:
        return False
    try:
        found = {i[4][0].split("%")[0] for i in socket.getaddrinfo(host, None)}
    except (OSError, UnicodeError):
        # Behind a proxy the name may only resolve at the proxy.
        return bool(urllib.request.getproxies()) and "." in host and not re.fullmatch(r"[\d.]+", host)
    return all(ipaddress.ip_address(a).is_global for a in found)


class Guard(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(("http://", "https://")) or not public_host(newurl):
            raise urllib.error.URLError("redirect to a non-public address")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(Guard)


def fetch(url, method="GET", timeout=20):
    """Dict with status, url, type and text. On failure status is None and error is set."""
    if not url.startswith(("http://", "https://")):
        return {"status": None, "url": url, "error": "not an http(s) address"}
    if not public_host(url):
        return {"status": None, "url": url, "error": "host does not resolve to a public address"}
    parts = urllib.parse.urlsplit(url)
    safe = urllib.parse.urlunsplit(parts._replace(path=urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~"),
                                                  query=urllib.parse.quote(parts.query, safe="/%:@!$&'()*+,;=~?"), fragment=""))
    req = urllib.request.Request(safe, method=method, headers={
        "User-Agent": f"Mozilla/5.0 (compatible; {UA})", "Accept": "text/html,text/plain,*/*"})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            kind = r.headers.get("Content-Type", "")
            raw = b"" if method == "HEAD" else r.read(MAX_BYTES)
            return {"status": r.status, "url": r.url, "type": kind, "text": raw.decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "url": url, "error": f"HTTP {e.code}"}
    except Exception as e:  # network, TLS and malformed-response errors all mean "not verified"
        reason = getattr(e, "reason", e)
        kind = "TLS certificate problem: " if isinstance(reason, ssl.SSLError) else ""
        return {"status": None, "url": url, "error": (kind + str(reason))[:200]}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.links, self.heads, self.words = {}, [], [], []
        self.title = self.lang = ""
        self.images = self.scripts = 0
        self.search = False
        self._skip, self._a, self._h = 0, None, None

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key:
                self.meta.setdefault(key, a.get("content", ""))
        elif tag in ("img", "video", "picture"):
            self.images += 1
        elif tag == "a" and a.get("href"):
            self._a = [a["href"], a.get("aria-label", "")]
        elif tag in ("h1", "h2", "h3"):
            self._h = [tag, ""]
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
            self.scripts += tag == "script"
        if tag == "title":
            self._skip += 1
            self._h = ["title", ""]
        blob = " ".join(a.values()).lower()
        if tag in ("input", "button", "form", "div", "a") and re.search(r"\bsearch|docsearch|pagefind", blob):
            self.search = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "title"):
            self._skip = max(0, self._skip - 1)
        if tag == "a" and self._a:
            self.links.append((self._a[0], " ".join(self._a[1].split())[:100]))
            self._a = None
        if self._h and tag == self._h[0]:
            text = " ".join(self._h[1].split())
            if tag == "title":
                self.title = self.title or text
            elif text:
                self.heads.append(f"{tag}: {text[:120]}")
            self._h = None

    def handle_data(self, data):
        if self._h:
            self._h[1] += data
        if self._skip:
            return
        if self._a:
            self._a[1] += " " + data
        self.words += data.split()


def read_page(url):
    r = fetch(url)
    out = {"requested": url, "final_url": r["url"], "status": r["status"], "error": r.get("error")}
    if r["status"] != 200:
        note(f"page not verified: {url} ({r.get('error') or r['status']})")
        return out, None
    p = Page()
    try:
        p.feed(r["text"])
    except Exception as e:
        note(f"page not fully parsed: {url} ({e})")
    links = []
    for href, text in p.links:
        try:
            links.append((urllib.parse.urljoin(r["url"], href), text))
        except ValueError:
            pass
    blob = " ".join(p.words)
    out.update(title=p.title, meta_description=p.meta.get("description", ""), og_image=bool(p.meta.get("og:image")),
               viewport_meta="viewport" in p.meta, lang=p.lang, headings=p.heads[:40], words=len(p.words),
               images=p.images, first_text=blob[:700], link_count=len(links), has_search=p.search,
               edit_link=any(re.search(r"/(-/)?edit/|action=edit", u) or re.search(r"\b(edit|improve) (this|page)", t, re.I) for u, t in links),
               shows_update_date=bool(re.search(r"last (updated|modified|edited)|updated on", blob, re.I)),
               likely_needs_javascript=len(p.words) < 60 and p.scripts > 0,
               links=[list(x) for x in dict.fromkeys(links)][:150])
    if out["likely_needs_javascript"]:
        note(f"content needs a browser to be judged: {url}")
    return out, links


# ---------------------------------------------------------------- README
INSTALL = (r"\b(npm (i|install|add)|npx|yarn add|pnpm add|bun add|pipx? install|pip3 install|uv (add|tool|pip)|uvx|conda install|"
           r"cargo (add|install)|go (get|install)|brew (install|tap)|apt(-get)? install|dnf install|pacman -S|winget install|"
           r"scoop install|choco install|docker (run|pull|compose)|composer require|gem install|nix (run|profile|shell)|snap install|"
           r"flatpak install|git clone|mvn |dotnet add)\b|<dependency>|implementation\s*[(\"']|curl [^\n]*\|\s*(ba|z)?sh")
BADGE = r"shields\.io|badge|/workflows/|codecov|coveralls|travis-ci|appveyor|circleci|star-history|contrib\.rocks|opencollective|goreportcard"


def slug(text):
    text = re.sub(r"<[^>]+>|!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[`*]|(?<!\w)_|_(?!\w)", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def read_readme(path, text, files):
    """Facts from the raw file. Markdown is parsed closely, other formats only roughly."""
    md = bool(re.search(r"\.(md|markdown|mdown)$", path, re.I))
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    fence = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n(.*?)^[ \t]*\1[`~]*[ \t]*$", re.S | re.M)
    code = [m.group(2) for m in fence.finditer(body)]
    first = fence.search(body)
    prose = fence.sub("\n", body)
    bare = re.sub(r"`[^`\n]*`", "", prose)
    plain = lambda s: len(re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)|\]\([^)]*\)|^\s*\[[^\]]+\]:.*$|[#*`|\[\]>-]", " ", s, flags=re.M).split())
    heads = [(len(a), re.sub(r"\s+#+\s*$", "", b).strip()) for a, b in re.findall(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*$", prose, re.M)]
    heads += [(1 if c == "=" else 2, a.strip()) for a, c in re.findall(r"^([^\n#>|*\-].*)\n(=|-)\2{2,}[ \t]*$", prose, re.M)]
    heads += [(int(a), re.sub(r"<[^>]+>", "", b).strip()) for a, b in re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", prose, re.S | re.I)]
    images = [(u, a) for a, u in re.findall(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)", bare)]
    for tag in re.findall(r"<(?:img|source|video)\b[^>]*>", bare, re.I):
        src, alt = re.search(r"src(?:set)?=[\"']([^\"'\s]+)", tag, re.I), re.search(r"alt=[\"']([^\"']*)", tag, re.I)
        if src:
            images.append((src.group(1), alt.group(1) if alt else ""))
    refs = dict((k.lower(), v) for k, v in re.findall(r"^ {0,3}\[([^\]]+)\]:\s*<?(\S+?)>?(?:\s|$)", bare, re.M))
    images += [(refs[(k or a).lower()], a) for a, k in re.findall(r"!\[([^\]]*)\]\[([^\]]*)\]", bare) if (k or a).lower() in refs]
    links = [u for u in re.findall(r"(?<!!)\[(?:[^\[\]]|!?\[[^\]]*\](?:\([^)]*\))?)*\]\(\s*<?([^)\s>]+)", bare)]
    links += re.findall(r"<a\b[^>]*href=[\"']([^\"']+)", bare, re.I) + re.findall(r"<(https?://[^>\s]+)>", bare)
    links += [v for v in refs.values() if v not in {u for u, _ in images}]
    links = list(dict.fromkeys(links))
    # local targets
    base, missing = os.path.dirname(path), []
    folders = {os.path.dirname(f) for f in files}
    folders |= {"/".join(f.split("/")[:i]) for f in folders for i in range(1, f.count("/") + 2)} | {""}
    for u in dict.fromkeys(links + [u for u, _ in images]):
        if re.match(r"[a-z][a-z0-9+.-]*:|//|#", u, re.I):
            continue
        target = urllib.parse.unquote(re.split(r"[?#]", u)[0])
        full = os.path.normpath(target.lstrip("/") if target.startswith("/") else os.path.join(base, target)).replace("\\", "/")
        full = "" if full == "." else full
        if files and not full.startswith("..") and full not in files and full not in folders:
            missing.append(u)
    seen, anchors = {}, set(re.findall(r"(?:id|name)=[\"']([^\"']+)", body))
    for _, h in heads:
        s = slug(h)
        anchors.add(s if s not in seen else f"{s}-{seen[s]}")
        seen[s] = seen.get(s, 0) + 1
    if not md:
        note(f"{path} is not Markdown: headings, links and images were read roughly")
    return {"path": path, "bytes": len(text.encode()), "words": plain(prose), "headings": [f"{'#' * n} {h}" for n, h in heads][:80],
            "badges": sum(bool(re.search(BADGE, u, re.I)) for u, _ in images),
            "images": [{"src": u[:200], "alt": a} for u, a in images if not re.search(BADGE, u, re.I)][:30],
            "code_blocks": len(code), "words_before_first_code": plain(body[:first.start()]) if first else None,
            "install_command": bool(re.search(INSTALL, body)), "links": links[:200],
            "missing_relative_targets": missing,
            "missing_anchors": [u for u in links if md and u.startswith("#") and len(u) > 1
                                and urllib.parse.unquote(u[1:]).lower() not in {a.lower() for a in anchors}]}


def lost_page(url, final):
    """A specific page that now answers with the home page of some site: the content is probably gone."""
    page, end = urllib.parse.urlsplit(url), urllib.parse.urlsplit(final)
    return len(page.path.strip("/").split("/")) > 1 and not end.path.strip("/") and not end.query


def check_links(urls, limit):
    urls = [u for u in urls if u.startswith(("http://", "https://"))]
    if len(urls) > limit:
        note(f"only the first {limit} of {len(urls)} external README links were checked")
        urls = urls[:limit]

    def one(u):
        r = fetch(u, "HEAD", 15)
        if r["status"] != 200:
            r = fetch(u, "GET", 20)
        return u, r["status"], r.get("error"), r["url"]
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, urls))
    return {"checked": len(res), "broken": [{"url": u, "status": s} for u, s, _, _ in res if s in (404, 410)],
            "unverified": [{"url": u, "reason": e} for u, s, e, _ in res if s not in (200, 404, 410)],
            "redirected_to_home": [{"url": u, "final_url": f} for u, s, _, f in res if s == 200 and lost_page(u, f)]}


# ---------------------------------------------------------------- files at one revision
KINDS = {"license": r"(licen[sc]e|copying|unlicense)([._-].*)?", "contributing": r"contributing(\..+)?", "code_of_conduct": r"code[_-]of[_-]conduct(\..+)?",
         "security": r"security(\..+)?", "support": r"support(\.(md|rst|txt))?", "changelog": r"(change(log|s)|news|history|releases?)(\.(md|rst|txt|adoc))?",
         "funding": r"funding\.ya?ml", "pull_request_template": r"pull_request_template(\..+)?", "citation": r"citation\.cff",
         "agent_instructions": r"(agents|claude|gemini)\.md|copilot-instructions\.md"}
MANIFESTS = ("package.json", "pyproject.toml", "setup.py", "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts",
             "composer.json", "Gemfile", "Dockerfile", "docker-compose.yml", "compose.yaml", "pubspec.yaml", "SKILL.md", "action.yml", "action.yaml")


def manifest_facts(files, read):
    out, hints = {}, []
    for name in MANIFESTS:
        if name not in files:
            continue
        info, text = {}, read(name) or ""
        if name in ("package.json", "composer.json"):
            try:
                j = json.loads(text)
                repo = j.get("repository")
                info = {"name": j.get("name"), "description": j.get("description"), "homepage": j.get("homepage"), "license": j.get("license"),
                        "repository": repo.get("url") if isinstance(repo, dict) else repo, "private": j.get("private")}
                hints += ["cli: package.json has bin"] * bool(j.get("bin"))
                hints += ["library: package.json has an entry point"] * bool(not j.get("private") and any(j.get(k) for k in ("main", "module", "exports", "types")))
                hints += ["app: package.json is private"] * bool(j.get("private"))
            except (ValueError, AttributeError):
                note(f"{name} could not be parsed")
        elif name in ("pyproject.toml", "Cargo.toml"):
            try:
                j = tomllib.loads(text)
                p = j.get("project") or j.get("package") or j.get("tool", {}).get("poetry") or {}
                info = {k: p.get(k) for k in ("name", "description", "homepage", "repository", "urls", "license")}
                hints += ["cli: pyproject.toml declares scripts"] * bool(p.get("scripts"))
                hints += ["cli: Cargo.toml declares bin"] * bool(j.get("bin"))
            except (ValueError, AttributeError):
                note(f"{name} could not be parsed")
        out[name] = {k: v for k, v in info.items() if v not in (None, "")}
    has = lambda p: any(re.fullmatch(p, f) for f in files)
    for pat, hint in ((r"SKILL\.md|skills/[^/]+/SKILL\.md", "agent skill: has SKILL.md"), (r"action\.ya?ml", "github action: has action.yml"),
                      (r"src/lib\.rs", "library: src/lib.rs"), (r"src/main\.rs", "cli or app: src/main.rs"), (r"main\.go|cmd/.+\.go", "cli or app: Go main package"),
                      (r"docker-compose\.ya?ml|compose\.ya?ml", "app: compose file"), (r"(.+/)?AndroidManifest\.xml", "app: Android manifest"),
                      (r"(.+/)?Info\.plist", "app: Info.plist"), (r"(man|doc)/.+\.1(\..+)?", "cli: man page"), (r"completions?/.+", "cli: shell completions")):
        if has(pat):
            hints.append(hint)
    return out, list(dict.fromkeys(hints))


def snapshot(label, files, read, out_dir):
    """Facts that depend on the revision: README, community files and manifests."""
    root = [f for f in files if "/" not in f]
    top = [f for f in files if f.count("/") == 0 or re.fullmatch(r"(\.github|docs)/[^/]+", f, re.I)]
    snap = {"label": label, "root_entries": sorted(set(f.split("/")[0] for f in files))[:100]}
    for kind, pat in KINDS.items():
        snap[kind] = [f for f in top if re.fullmatch(pat, f.split("/")[-1], re.I)]
    snap["issue_templates"] = [f for f in files if re.match(r"\.github/ISSUE_TEMPLATE(/|\.)", f, re.I)]
    snap["workflows"] = [f for f in files if re.match(r"\.github/workflows/.+\.ya?ml$", f)]
    snap["docs_files"] = sum(bool(re.match(r"(docs?|documentation)/.+\.(md|mdx|rst|adoc|html)$", f, re.I)) for f in files)
    snap["manifests"], snap["type_hints"] = manifest_facts(set(files), read)
    for d in (r"\.github/", "", r"docs/"):  # GitHub picks README in this order
        found = sorted((f for f in files if re.fullmatch(d + r"readme(\.[a-z]+)?", f, re.I)), key=lambda f: (not f.lower().endswith(".md"), f))
        if found:
            break
    snap["readme"] = None
    if found:
        text = read(found[0])
        if text is None:
            note(f"README could not be read at {label}")
            snap["readme"] = {"path": found[0], "error": "not read"}
        else:
            snap["readme"] = read_readme(found[0], text, set(files))
            copy = os.path.join(out_dir, f"README.{re.sub(r'[^A-Za-z0-9.-]', '-', label)}{os.path.splitext(found[0])[1] or '.txt'}")
            with open(copy, "w", encoding="utf-8") as f:
                f.write(text)
            snap["readme"]["copy"] = copy
    snap["translated_readmes"] = [f for f in top if re.fullmatch(r"readme[._-][a-z]{2}([-_][a-z]+)?\.(md|rst)", f.split("/")[-1], re.I)]
    return snap


def remote_files(repo, ref):
    tree = api(f"repos/{repo}/git/trees/{urllib.parse.quote(ref, safe='')}?recursive=1")
    if not tree:
        return None
    if tree.get("truncated"):
        note(f"file list of {ref} was truncated by GitHub: missing files may exist")
    return [t["path"] for t in tree["tree"] if t["type"] != "tree"]


def remote_reader(repo, ref):
    def read(path):
        ok, j = soft(f"repos/{repo}/contents/{urllib.parse.quote(path)}?ref={urllib.parse.quote(ref, safe='')}", path)
        if not j or not isinstance(j, dict):
            return None
        if j.get("type") == "symlink" or not j.get("content"):
            ok, j = soft(f"repos/{repo}/git/blobs/{j['sha']}", path)
        return base64.b64decode(j["content"]).decode("utf-8", "replace") if j and j.get("content") else ""
    return read


# ---------------------------------------------------------------- repository-wide facts
def repo_facts(repo, meta):
    out = {k: meta.get(k) for k in ("full_name", "html_url", "description", "homepage", "topics", "private", "archived", "fork", "default_branch",
                                    "stargazers_count", "forks_count", "open_issues_count", "has_issues", "has_discussions", "has_wiki", "has_pages",
                                    "created_at", "pushed_at", "mirror_url")}
    out["license_detected"] = (meta.get("license") or {}).get("spdx_id")
    perm = meta.get("permissions")
    out["viewer_can_push"] = perm.get("push") if perm else None
    out["viewer_can_administer"] = perm.get("admin") if perm else None
    ok, rel = soft(f"repos/{repo}/releases?per_page=10", "releases")
    stable = [r for r in rel or [] if not r.get("draft")]
    out["releases"] = None if not ok else {"recent": len(stable), "latest": {
        "tag": stable[0]["tag_name"], "published_at": stable[0]["published_at"], "notes_characters": len(stable[0].get("body") or ""),
        "assets": len(stable[0].get("assets") or [])} if stable else None}
    ok, tags = soft(f"repos/{repo}/tags?per_page=1", "tags")
    out["has_tags"] = bool(tags) if ok else None
    ok, runs = soft(f"repos/{repo}/actions/runs?branch={urllib.parse.quote(meta['default_branch'], safe='')}&event=push&per_page=30", "workflow results")
    latest = {}
    for r in (runs or {}).get("workflow_runs", []):  # newest first
        if r.get("status") == "completed":
            latest.setdefault(r["name"], r["conclusion"])
    out["latest_workflow_results"] = latest if ok else None
    ok, prof = soft(f"repos/{repo}/community/profile", "community profile")
    files = (prof or {}).get("files") or {}
    out["community_profile"] = {k: bool(v) for k, v in files.items()} if prof else None  # includes files inherited from the owner
    ok, pvr = soft(f"repos/{repo}/private-vulnerability-reporting", "private vulnerability reporting")
    out["private_vulnerability_reporting"] = pvr.get("enabled") if pvr else None
    out["custom_social_preview"] = out["security_policy"] = None
    if token():
        owner, name = repo.split("/")
        q = "query($o:String!,$n:String!){repository(owner:$o,name:$n){usesCustomOpenGraphImage isSecurityPolicyEnabled}}"
        try:
            g = ((api("graphql", {"query": q, "variables": {"o": owner, "n": name}}) or {}).get("data") or {}).get("repository") or {}
            out["custom_social_preview"], out["security_policy"] = g.get("usesCustomOpenGraphImage"), g.get("isSecurityPolicyEnabled")
        except Unreachable as e:
            note(f"social preview and security policy: {e}")
    else:
        note("social preview and security policy need a logged-in `gh` or GITHUB_TOKEN")
    return out


def find_readme_elsewhere(repo, default):
    ok, branches = soft(f"repos/{repo}/branches?per_page=100", "branches")
    names = [b["name"] for b in branches or [] if b["name"] != default]
    names.sort(key=lambda n: (n not in ("develop", "dev", "main", "master", "next", "staging"), n))
    if len(names) > 30:
        note("only 30 branches were searched for a README")
    return [n for n in names[:30] if soft(f"repos/{repo}/readme?ref={urllib.parse.quote(n, safe='')}", f"README in {n}")[1]]


def site_key(url):
    """What identifies a site. Project pages on github.io share the host, so the first folder counts too."""
    p = urllib.parse.urlsplit(url if "://" in (url or "") else f"https://{url or ''}")
    host = (p.hostname or "").lower()
    folder = p.path.strip("/").split("/")[0].lower()
    return f"{host}/{folder}" if host.endswith(".github.io") and folder else host


def site_sources(repo, pages, home):
    """Repositories that may hold the website or docs. Candidates only: confirm before editing."""
    found = {}
    for page, links in pages:
        for u, _ in links or []:
            m = re.match(r"https?://github\.com/([\w.-]+/[\w.-]+)/(edit|blob|tree)/", u)
            if m and m.group(1).lower() != repo.lower():
                found.setdefault(m.group(1), f"source link on {page}")
    site = site_key(home)
    pages_repo = site.split("/")[-1] if ".github.io" in site else site  # owner.github.io/name is served by the repository "name"
    ok, repos = soft(f"users/{repo.split('/')[0]}/repos?per_page=100&sort=pushed", "other repositories of the owner")
    for r in repos or []:
        n = r["name"].lower()
        same = site and not site.endswith("github.com") and site == site_key(r.get("homepage"))
        if r["full_name"].lower() != repo.lower() and (same or (site and n == pages_repo) or re.search(re.escape(repo.split("/")[1].lower()) + r"[-_.](site|website|docs?|web|www)$", n)):
            found.setdefault(r["full_name"], "same website field" if same else "name matches")
    return [{"repo": k, "why": v} for k, v in list(found.items())[:10]]


def docs_candidates(links, name=""):
    seen = []
    for u in links:
        # A generated reference counts only if it is for this project, not for a dependency.
        if re.search(r"//(docs\.rs|pkg\.go\.dev|(www\.)?javadoc\.io)/", u) and name.lower().replace("_", "-") not in u.lower().replace("_", "-"):
            continue
        if re.search(r"shields\.io|badge|docs\.github\.com|docker\.com|docs\.python\.org", u):
            continue
        if re.search(r"https?://(docs?|wiki|help|manual|support)\.|docs\.rs/|pkg\.go\.dev/|readthedocs|javadoc\.io|/(docs?|documentation|wiki|manual|guide)(/|$|#)", u, re.I):
            if not re.search(r"github\.com/[^/]+/[^/]+/(blob|tree|issues|pull)", u):
                seen.append(u)
    return list(dict.fromkeys(seen))[:10]


# ---------------------------------------------------------------- main
def parse_target(target):
    """('local', path) or ('remote', 'owner/repo', branch or None)."""
    if os.path.isdir(os.path.expanduser(target)):
        return "local", os.path.abspath(os.path.expanduser(target)), None
    m = re.fullmatch(r"(?:(?:https?://|ssh://)?(?:git@)?(?:www\.)?github\.com[/:])?([A-Za-z0-9-]+)/([\w.-]+?)(?:\.git)?(?:/(?:tree|blob)/(.+?))?/?(?:[?#].*)?", target)
    if not m:
        return None, None, None
    return "remote", f"{m.group(1)}/{m.group(2)}", m.group(3)


def collect_local(path, branch, out_dir, facts):
    top = run("git", "rev-parse", "--show-toplevel", cwd=path)
    if not top:
        note("folder is not a git repository")
        files = [os.path.relpath(os.path.join(d, f), path) for d, ds, fs in os.walk(path)
                 if not ds.__setitem__(slice(None), [x for x in ds if x not in (".git", "node_modules", "target", ".venv")]) for f in fs]
        ref, root = None, path
    else:
        root = top.strip()
        current = (run("git", "branch", "--show-current", cwd=root) or "").strip()
        ref = None
        if branch and branch != current:
            ref = next((r for r in (branch, f"origin/{branch}") if run("git", "rev-parse", "--verify", "-q", r + "^{commit}", cwd=root)), None)
            if not ref:
                sys.exit(f"error: branch '{branch}' was not found in {root}. Run `git fetch` or check the name.")
        ahead = run("git", "rev-list", "--count", "@{upstream}..HEAD", cwd=root)
        url = (run("git", "remote", "get-url", "origin", cwd=root) or "").strip()
        kind, repo, _ = parse_target(url) if url else (None, None, None)
        facts["local"] = {"path": root, "branch": branch or current or "(detached)", "uncommitted_changes": bool((run("git", "status", "--porcelain", cwd=root) or "").strip()),
                          "unpushed_commits": int(ahead) if ahead else None, "remote_repo": repo if kind == "remote" else None}
        listing = run("git", "ls-tree", "-r", "-z", "--name-only", ref, cwd=root) if ref else run("git", "ls-files", "-z", "-co", "--exclude-standard", cwd=root)
        files = sorted(set(filter(None, (listing or "").split("\0"))))
        if not ref:
            files = [f for f in files if os.path.lexists(os.path.join(root, f))]

    def read(f):
        if ref:
            return run("git", "show", f"{ref}:{f}", cwd=root)
        full = os.path.realpath(os.path.join(root, f))
        if os.path.commonpath([full, os.path.realpath(root)]) != os.path.realpath(root):
            return None  # symlink that leaves the repository
        try:
            with open(full, encoding="utf-8", errors="replace") as h:
                return h.read()
        except OSError:
            return None
    facts["requested_view"] = snapshot(f"local {facts.get('local', {}).get('branch', 'folder')}", [f.replace(os.sep, "/") for f in files], read, out_dir)
    return facts.get("local", {}).get("remote_repo")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="GitHub link, owner/repo or local folder")
    ap.add_argument("--branch", help="branch to analyze (default: the default branch, or the current one in a local folder)")
    ap.add_argument("--out", help="output folder (default: a new temporary folder)")
    ap.add_argument("--site-url", help="website, if it is not in the repository's Website field")
    ap.add_argument("--docs-url", help="documentation address, if the detected one is wrong")
    ap.add_argument("--no-web", action="store_true", help="do not open the website, docs or README links")
    ap.add_argument("--max-links", type=int, default=60, help="external README links to check (default: 60)")
    a = ap.parse_args()
    kind, where, url_branch = parse_target(a.target)
    if not kind:
        print(f"error: '{a.target}' is not a folder, a GitHub link or owner/repo.", file=sys.stderr)
        return 2
    branch = a.branch or url_branch
    out_dir = os.path.abspath(a.out) if a.out else tempfile.mkdtemp(prefix="repo-polish-")
    os.makedirs(out_dir, exist_ok=True)
    facts = {"schema": 1, "target": a.target, "collected_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "repository": None, "local": None, "visitor_view": None, "requested_view": None}
    repo = collect_local(where, branch, out_dir, facts) if kind == "local" else where
    try:
        meta = api(f"repos/{repo}") if repo else None
    except Unreachable as e:
        if kind == "remote":
            print(f"error: {e}", file=sys.stderr)
            return 3
        note(f"GitHub repository: {e}")
        meta = None
    if repo and not meta and kind == "remote":
        print(f"error: {repo} was not found, or it is private and you are not logged in (`gh auth login`).", file=sys.stderr)
        return 3
    if kind == "local" and not meta:
        note("no GitHub repository was read: description, topics, website, releases and settings are not verified")
    if meta:
        repo = meta["full_name"]
        facts["repository"] = repo_facts(repo, meta)
        default = meta["default_branch"]
        try:
            files = remote_files(repo, default)
            if files is None:
                note("the default branch has no commits")
            else:
                facts["visitor_view"] = snapshot(default, files, remote_reader(repo, default), out_dir)
            if kind == "remote" and branch and branch != default:
                files = remote_files(repo, branch)
                if files is None:  # a /tree/ link may carry a folder after the branch name
                    print(f"error: branch '{branch}' was not found in {repo}. Pass it with --branch.", file=sys.stderr)
                    return 2
                facts["requested_view"] = snapshot(branch, files, remote_reader(repo, branch), out_dir)
                ok, c = soft(f"repos/{repo}/compare/{urllib.parse.quote(default, safe='')}...{urllib.parse.quote(branch, safe='')}", "branch comparison")
                facts["branch_comparison"] = {k: c.get(k) for k in ("status", "ahead_by", "behind_by")} if c else None
        except Unreachable as e:
            print(f"error: {e}", file=sys.stderr)
            return 3
        if facts["visitor_view"] and not facts["visitor_view"]["readme"]:
            facts["branches_with_readme"] = find_readme_elsewhere(repo, default)
    view = facts["requested_view"] or facts["visitor_view"] or {}
    readme = view.get("readme") or {}
    home = a.site_url or (facts["repository"] or {}).get("homepage") or ""
    if home and not re.match(r"https?://", home):
        home = "https://" + home
    name = (repo or where).rstrip("/").split("/")[-1]
    facts["website"], facts["documentation"], pages = None, {"candidates": docs_candidates(readme.get("links", []), name), "page": None}, []
    if a.no_web:
        note("website, documentation and external links were skipped (--no-web)")
    else:
        if home:
            facts["website"], links = read_page(home)
            pages.append((home, links))
            facts["documentation"]["candidates"] = list(dict.fromkeys(facts["documentation"]["candidates"] + docs_candidates([u for u, _ in links or []], name)))[:10]
        docs = a.docs_url or next(iter(facts["documentation"]["candidates"]), None)
        if docs:
            page, links = read_page(docs)
            facts["documentation"]["page"] = page
            pages.append((docs, links))
        for key in ("website", "documentation"):
            page = facts[key] if key == "website" else facts[key]["page"]
            if page and page["status"] == 200:
                p = urllib.parse.urlsplit(page["final_url"])
                if p.hostname and not re.search(r"(^|\.)(github\.com|docs\.rs|pkg\.go\.dev)$", p.hostname):
                    r = fetch(f"{p.scheme}://{p.netloc}/llms.txt")
                    page["llms_txt"] = None if r["status"] is None else r["status"] == 200 and "html" not in r.get("type", "") and "<html" not in r["text"][:500].lower()
        if readme.get("links") is not None:
            facts["readme_link_check"] = check_links(readme["links"] + [i["src"] for i in readme["images"]], a.max_links)
    if meta:
        facts["site_source_candidates"] = site_sources(repo, pages, home)
    if meta and meta.get("private"):
        note("the repository is private: only people with access can open it or its links")
        check = facts.get("readme_link_check")
        if check:  # these pages answer 404 to anyone who is not logged in, so that proves nothing
            own = re.compile(re.escape(f"https://github.com/{repo}") + r"(?![\w.-])", re.I)
            check["unverified"] += [{"url": b["url"], "reason": "this repository is private"} for b in check["broken"] if own.match(b["url"])]
            check["broken"] = [b for b in check["broken"] if not own.match(b["url"])]
    facts["not_verified"] = NOTES
    path = os.path.join(out_dir, "facts.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)
    r = facts["repository"] or {}
    print(f"facts: {path}")
    for v in (facts["visitor_view"], facts["requested_view"]):
        if v:
            m = v["readme"] or {}
            print(f"[{v['label']}] README: {m.get('copy', 'none')} ({m.get('words', 0)} words, {m.get('code_blocks', 0)} code blocks, "
                  f"{len(m.get('missing_relative_targets', []))} missing targets) | license: {v['license'] or 'none'} | type hints: {'; '.join(v['type_hints']) or 'none'}")
    if r:
        print(f"description: {r['description'] or 'none'}\ntopics: {', '.join(r['topics'] or []) or 'none'}\nwebsite: {r['homepage'] or 'none'}\ncan push: {r['viewer_can_push']}")
        failing = [k for k, c in (r["latest_workflow_results"] or {}).items() if c == "failure"]
        if failing:
            print(f"failing workflows on the default branch: {', '.join(failing)}")
    if facts.get("branches_with_readme"):
        print(f"README found in other branches: {', '.join(facts['branches_with_readme'])}")
    for n in NOTES:
        print(f"not verified: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
