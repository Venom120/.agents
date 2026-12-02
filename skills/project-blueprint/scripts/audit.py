#!/usr/bin/env python3
"""Audit a repo against the blueprint and write .blueprint/audit.json + .blueprint/canvas.html.

Usage: python audit.py <repo> [--out DIR]
Stdlib only. Read-only on the repo except the output folder (default <repo>/.blueprint).
"""
import json
import os
import re
import sys
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "worktrees",
        ".blueprint", "graphify-out", ".idea", ".vscode", "coverage", ".pytest_cache"}
HERE = Path(__file__).resolve().parent
CANVAS = HERE.parent / "canvas" / "blueprint-canvas.html"

# (id, label, regex matched against relative posix paths, why)
CHECKS = [
    ("layer.routes", "routes layer", r"(^|/)(routes|routers|controllers|handlers)/", "HTTP only"),
    ("layer.services", "services layer", r"(^|/)services/", "business rules"),
    ("layer.repositories", "repository layer", r"(^|/)(repositories|repos)/", "only DB access"),
    ("layer.models", "models", r"(^|/)(models|entities)/", "storage shapes"),
    ("dto.dir", "dto folder", r"(^|/)dtos?/", "one file per endpoint"),
    ("dto.common", "shared MessageResponse/ErrorResponse", r"(^|/)(Common|MessageResponse|ErrorResponse|common)\.\w+$", "union on every response"),
    ("fe.api", "frontend server-call folder (api/)", r"(^|/)(src/)?api/|(^|/)(http|clients?)/", "only place with server calls"),
    ("fe.mock", "frontend mock files", r"(^|/)(mock|mocks)/|(^|/)mock[^/]*\.\w+$", "mock switch"),
    ("fe.components", "components folder", r"(^|/)components/", "pages split into components"),
    ("fe.pages", "pages folder", r"(^|/)pages/", "screens"),
    ("rbac.shared", "shared/ folders for cross-role code", r"(^|/)shared/", "RBAC sharing"),
    ("theme.styles", "theme palettes / styles file", r"(^|/)(styles?|theme|themes|colors|palette)\.\w+$|(^|/)themes?/", "palettes + themed styles"),
    ("theme.context", "theme provider / context", r"Theme(Context|Provider|Store)\.\w+$|(^|/)themes?/", "isDark + colors"),
    ("theme.toggle", "theme toggle", r"Theme(Toggle|Switch|Picker)\.\w+$", "light/dark/system"),
    # compose files belong in the repo root; Dockerfiles and env files are checked per module (module_checks)
    ("compose.dev", "docker-compose.yml in repo root", r"^docker-compose\.ya?ml$", "dev stack: bind mounts + reload"),
    ("compose.server", "docker-compose-server.yml in repo root", r"^docker-compose[-.](server|prod)[^/]*\.ya?ml$", "server stack: no bind mounts"),
    ("deploy.hook", "post-receive hook", r"(^|/)post-receive$", "deploy hook"),
    ("nginx", "nginx config", r"(^|/)nginx[^/]*\.conf$|(^|/)nginx/", "gateway"),
    ("tests", "tests", r"(^|/)(tests?|__tests__|spec)/|\.(test|spec)\.\w+$|(^|/)test_[^/]*\.py$|_test\.(go|py)$|Tests?\.(java|cs|kt)$", "scoped tests"),
    ("validate", "validator scripts", r"(^|/)validate(_[^/]*)?/|(^|/)validate(_[^/]*)?\.(py|ts)$", "top-down, horizontal, bottom-up"),
    ("fixtures", "fixtures / seed data", r"(^|/)(fixtures?|seed|mock_data)[^/]*", "small fixtures + bulk layer"),
    ("docs.guides", "guides folder", r"(^|/)(docs/guides|guides)/", "one guide per flow"),
    ("docs.adr", "ADR folder", r"(^|/)(docs/adr|adr|decisions)/", "decisions"),
]


def walk(repo: Path):
    files, dirs = [], []
    for root, ds, fs in os.walk(repo):
        ds[:] = [d for d in ds if d not in SKIP]
        rel = Path(root).relative_to(repo).as_posix()
        for d in ds:
            dirs.append((rel + "/" + d if rel != "." else d) + "/")
        for f in fs:
            files.append(rel + "/" + f if rel != "." else f)
    return files, dirs


def module_of(repo: Path, files):
    """Top-level folders that look like modules, with a guessed kind."""
    mods = {}
    for f in files:
        top = f.split("/")[0] if "/" in f else None
        if top and not top.startswith("."):
            mods.setdefault(top, []).append(f)
    out = []
    for name, fs in sorted(mods.items()):
        names = {Path(x).name for x in fs}
        manifest_text = ""
        for mf in ("package.json", "requirements.txt", "req.txt", "pyproject.toml", "pom.xml", "build.gradle", "composer.json", "Gemfile", "go.mod", "Cargo.toml"):
            if f"{name}/{mf}" in fs:
                try:
                    manifest_text += (repo / name / mf).read_text(encoding="utf-8", errors="ignore").lower()
                except OSError:
                    pass
        # the stack is DETECTED, never assumed: tags come from manifests and file extensions
        known = ["react", "vue", "svelte", "angular", "next", "nuxt", "vite", "express", "fastify", "nestjs", "koa", "fastapi", "django",
                 "flask", "spring", "laravel", "rails", "gin", "fiber", "actix", "axum"]
        stack = [k for k in known if re.search(rf"(^|[\"'\s/@:=<>~^-]){k}", manifest_text)]
        for ext, lang in ((".py", "python"), (".ts", "typescript"), (".tsx", "typescript"), (".js", "javascript"), (".go", "go"),
                          (".java", "java"), (".kt", "kotlin"), (".rb", "ruby"), (".php", "php"), (".rs", "rust"), (".cs", "csharp"),
                          (".dart", "dart"), (".swift", "swift")):
            if any(x.endswith(ext) for x in fs) and lang not in stack:
                stack.append(lang)
        ui = {"react", "vue", "svelte", "angular", "next", "nuxt"}
        server = {"express", "fastify", "nestjs", "koa", "fastapi", "django", "flask", "spring", "laravel", "rails", "gin", "fiber", "actix", "axum"}
        kind = "other"
        if ui & set(stack) or any(re.search(r"\.(tsx|jsx|vue|svelte|dart)$", x) for x in fs):
            kind = "frontend"
        elif server & set(stack) or names & {"requirements.txt", "req.txt", "pyproject.toml", "go.mod", "pom.xml", "build.gradle", "Cargo.toml", "composer.json", "Gemfile"} \
                or any(re.search(r"\.(py|go|java|rb|php|rs|cs)$", x) for x in fs):
            kind = "backend"
        elif any("nginx" in x.lower() for x in fs):
            kind = "gateway"
        out.append({"name": name, "kind": kind, "stack": stack, "files": len(fs),
                    "has_readme": any(Path(x).name.lower() == "readme.md" and x.count("/") == 1 for x in fs)})
    return out


def env_violations(text: str):
    """Entries under compose `environment:` that break the rule.
    Allowed: KEY_HOST-style keys whose value is a bare container/service name.
    Not allowed: IP addresses, localhost, any URL (://, @), secrets, flags, numbers, anything else."""
    bad, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        m = re.match(r"^(\s*)environment:\s*$", lines[i])
        i += 1
        if not m:
            continue
        base = len(m.group(1))
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > base):
            raw = re.sub(r"\s+#.*$", "", lines[i]).strip()
            i += 1
            if not raw or raw.startswith("#"):
                continue
            kv = re.match(r"^-?\s*([A-Za-z_][A-Za-z0-9_]*)\s*[:=]\s*(.*)$", raw)
            if not kv:
                continue
            key, val = kv.group(1), kv.group(2).strip().strip("'\"")
            is_host_key = re.search(r"(HOST|HOSTNAME)$", key, re.I) is not None
            is_name = re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", val) is not None and val.lower() != "localhost"
            if not (is_host_key and is_name):
                shown = "<hidden>" if re.search(r"PASS|SECRET|KEY|TOKEN", key, re.I) else val
                bad.append(f"{key}: {shown}")
    return bad[:5]


def docker_checks(repo: Path, mods, files):
    """Dockerfile + env files per module, compose in root, and no env values inside compose."""
    res = []

    def add(cid, label, ok, why, examples=(), bad="MISSING"):
        res.append({"id": cid, "label": label, "status": "OK" if ok else bad, "why": why, "examples": list(examples)[:3]})

    fileset = set(files)
    for m in mods:
        n = m["name"]
        if m["kind"] not in ("frontend", "backend", "gateway"):
            continue
        add(f"docker.{n}", f"{n}/Dockerfile", f"{n}/Dockerfile" in fileset, "each module owns its image")
        if m["kind"] in ("frontend", "backend"):
            top = {x.split("/")[1] for x in fileset if x.startswith(n + "/") and x.count("/") == 1}
            has_example = any(re.match(r"^\.env[.-]example$", t) for t in top)
            has_server = any(re.match(r"^\.env\.server([.-]example)?$", t) for t in top)
            add(f"env.{n}", f"{n}/.env example + .env.server (or its example)", has_example and has_server,
                "env values live in env files, never in compose")
        if m["kind"] == "frontend":
            add(f"docker.server.{n}", f"{n}/server.Dockerfile (bundle build for the server)", f"{n}/server.Dockerfile" in fileset,
                "a static frontend cannot hot-reload on the server, so the server image builds the bundle")
    for f in sorted(x for x in fileset if re.match(r"^docker-compose[^/]*\.ya?ml$", x)):
        text = (repo / f).read_text(encoding="utf-8", errors="ignore")
        bad = env_violations(text)
        add(f"compose.env.{f}", f"{f}: env values come from env_file (only container-name hosts inline)", not bad,
            "no IPs, URLs, passwords or other values inside compose", bad, bad="DIFFERENT")
    return res


def run(repo: Path, out: Path):
    files, dirs = walk(repo)
    haystack = files + dirs
    results = []
    for cid, label, rx, why in CHECKS:
        pat = re.compile(rx, re.I)
        hits = [h for h in haystack if pat.search(h)][:5]
        results.append({"id": cid, "label": label, "status": "OK" if hits else "MISSING", "why": why, "examples": hits})
    mods = module_of(repo, files)
    # checks for a part the project does not have are not applicable (the stack is the project's, never forced)
    kinds = {m["kind"] for m in mods}
    needs = {"layer": "backend", "dto": "backend", "fe": "frontend", "theme": "frontend"}
    if kinds & {"backend", "frontend"}:
        for r in results:
            need = needs.get(r["id"].split(".")[0])
            if need and need not in kinds:
                r["status"] = "N/A"
    # a module README per module is part of the blueprint
    for m in mods:
        if m["kind"] in ("frontend", "backend") and not m["has_readme"]:
            results.append({"id": "readme." + m["name"], "label": f"README in {m['name']}/", "status": "MISSING",
                            "why": "each module documents itself", "examples": []})
    results += docker_checks(repo, mods, files)
    out.mkdir(parents=True, exist_ok=True)
    count = lambda s: sum(r["status"] == s for r in results)
    audit = {"repo": str(repo), "modules": mods, "checks": results,
             "summary": {"ok": count("OK"), "missing": count("MISSING"), "different": count("DIFFERENT"), "n/a": count("N/A")}}
    (out / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (out / "canvas.html").write_text(build_canvas(repo, mods, files, dirs), encoding="utf-8")
    return audit


def node(i, x, y, title, body, kind, w=240, h=150):
    return {"id": f"n{i}", "x": x, "y": y, "w": w, "h": h, "title": title, "body": body, "kind": kind}


def build_canvas(repo: Path, mods, files, dirs):
    nodes, edges, i = [], [], 1
    # left: current structure, one node per module (first level + a few children)
    y, col = 40, 0
    for m in mods:
        kids = sorted({f.split("/")[1] + ("/" if f.count("/") > 1 else "") for f in files
                       if f.split("/")[0] == m["name"] and f.count("/") >= 1 and not f.split("/")[1].startswith(".")},
                      key=lambda k: (not k.endswith("/"), k.lower()))[:10]  # folders first, no dotfiles
        h = 60 + 18 * len(kids)
        if y + h > 900:  # wrap into a new column so the board stays compact
            y, col = 40, col + 1
        nodes.append(node(i, 40 + col * 290, y, f"CURRENT {m['name']}/ ({m['kind']})", "\n".join(kids), "current", 260, h))
        y += 30 + h
        i += 1
    # right: the default flow, named after the PROJECT's own folders and modules (never a forced stack)
    cx = 80 + (col + 1) * 290
    dir_names = {d.rstrip("/").split("/")[-1] for d in dirs}

    def pick(rx, default):
        """The project's own folder name for a layer if it has one, else the blueprint default."""
        found = sorted(n for n in dir_names if re.fullmatch(rx, n, re.I))
        return found[0] if found else default

    kinds = {m["kind"] for m in mods}
    empty = not (kinds & {"backend", "frontend"})  # new project: show everything
    be, fe = empty or "backend" in kinds, empty or "frontend" in kinds
    routes, services = pick(r"routes|routers|controllers|handlers", "routes"), pick(r"services", "services")
    repos, dto = pick(r"repositories|repos", "repositories"), pick(r"dtos?|schemas", "dto")
    api, mock = pick(r"api|clients?|http", "api"), pick(r"mocks?", "mock")
    pages, comps = pick(r"pages|screens|views", "pages"), pick(r"components", "components")
    flow = []
    if be:
        flow += [
            ("DB", "tables / models", cx, 40),
            ("Repository", f"{repos}/\n  only DB access", cx + 260, 40),
            ("Service", f"{services}/\n  business rules", cx + 520, 40),
            ("Routes", f"{routes}/<role>/\n  shared/ (if roles)", cx + 780, 40),
            ("DTO", f"{dto}/<domain>/<Endpoint>\n  request + response union\n  MessageResponse | ErrorResponse", cx + 520, 480),
        ]
    if fe:
        flow += [
            ("API function", f"{api}/<role>/\n  {api}/shared/\n  if mock flag -> mock data", cx + 780, 260),
            ("Mock data", f"{mock}/<domain>\n  typed with the DTO", cx + 780, 480),
            ("Page", f"{pages}/<role>/", cx + 520, 260),
            ("Components", f"{comps}/<area>/", cx + 260, 260),
            ("Theme", "palettes + themed styles\n  theme provider / context\n  theme toggle", cx, 260),
        ]
    flow.append(("Docs / tests", "README.md per module\ndocs/guides/\ndocs/adr/\ntests (scoped + full)\nvalidate: top-down, horizontal, bottom-up", cx, 480))
    flow.append(("Repo root", "docker-compose.yml\n  dev: bind mounts, reload\ndocker-compose-server.yml\n  server: no mounts\n  env via env_file;\n  inline = container-name host only\ndeploy hook", cx, 700))
    mx = cx + 260
    mod_nodes = []
    for m in mods:
        if m["kind"] not in ("backend", "frontend", "gateway"):
            continue
        extra = ("\n  server.Dockerfile (only if the server image\n    differs, e.g. a built bundle)" if m["kind"] == "frontend" else "")
        env = "" if m["kind"] == "gateway" else "\n  .env.example\n  .env.server.example"
        title = f"{m['name']} module" + (f" ({', '.join(m['stack'][:3])})" if m["stack"] else "")
        flow.append((title, f"{m['name']}/\n  Dockerfile{extra}{env}\n  README.md", mx, 700))
        mod_nodes.append(title)
        mx += 260
    ids = {}
    for title, body, x, yy in flow:
        nodes.append(node(i, x, yy, title, body, "target", 230, 150))
        ids[title] = f"n{i}"
        i += 1
    e = 1

    def arrow(a, b, d, label=""):
        nonlocal e
        if a in ids and b in ids:
            edges.append({"id": f"e{e}", "from": ids[a], "to": ids[b], "dir": d, "label": label})
            e += 1

    arrow("DB", "Repository", "bi")
    arrow("Repository", "Service", "bi", "DTO")
    arrow("Service", "Routes", "bi", "DTO")
    arrow("Routes", "API function", "bi", "DTO")
    arrow("API function", "Mock data", "bi", "DTO")
    arrow("Page", "API function", "uni")
    arrow("Page", "Components", "uni")
    arrow("Components", "Theme", "uni")
    arrow("Page", "Theme", "uni")
    for t in mod_nodes:
        arrow("Repo root", t, "uni", "build + env_file")
    init = json.dumps({"version": 1, "nodes": nodes, "edges": edges}).replace("</", "<\\/")
    html = CANVAS.read_text(encoding="utf-8")
    return html.replace('/*__INIT__*/{"nodes":[],"edges":[]}', "/*__INIT__*/" + init)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: audit.py <repo> [--out DIR]")
    repo = Path(args[0]).resolve()
    out = Path(args[args.index("--out") + 1]).resolve() if "--out" in args else repo / ".blueprint"
    if not repo.is_dir():
        sys.exit(f"not a directory: {repo}")
    audit = run(repo, out)
    s = audit["summary"]
    print(f"{repo}: {s['ok']} OK, {s['missing']} MISSING, {s['different']} DIFFERENT, {s['n/a']} N/A")
    for m in audit["modules"]:
        if m["kind"] != "other":
            print(f"  module {m['name']}/: {m['kind']} ({', '.join(m['stack']) or 'stack unknown'})")
    for r in audit["checks"]:
        print(f"  [{r['status']:7}] {r['label']}" + (f"  e.g. {r['examples'][0]}" if r["examples"] else ""))
    print(f"canvas: {out / 'canvas.html'}")


if __name__ == "__main__":
    main()
