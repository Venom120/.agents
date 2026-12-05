#!/usr/bin/env python3
"""Audit a repo against the blueprint and write .blueprint/audit.json + .blueprint/blueprint.md.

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
    (out / "blueprint.md").write_text(build_blueprint(repo, mods, files, dirs, results), encoding="utf-8")
    return audit


def label(*lines):
    """A quoted Mermaid label; <role> style placeholders must survive as text."""
    esc = lambda t: t.replace('"', "'").replace("<", "#lt;").replace(">", "#gt;")
    return '"' + "<br/>".join(esc(x) for x in lines) + '"'


def current_diagram(mods, files):
    out = ["flowchart LR"]
    for i, m in enumerate(mods):
        kids = sorted({f.split("/")[1] + ("/" if f.count("/") > 1 else "") for f in files
                       if f.split("/")[0] == m["name"] and not f.split("/")[1].startswith(".env.local")},
                      key=lambda k: (not k.endswith("/"), k.lower()))
        kids = [k for k in kids if not k.startswith(".") or k.startswith(".env")]
        docker = [k for k in kids if "Dockerfile" in k or k.startswith(".env")]
        rest = [k for k in kids if k not in docker][:10]  # folders first; Dockerfiles and env files always shown
        out.append(f"  c{i}[{label(m['name'] + '/ (' + m['kind'] + ')', *rest, *docker)}]")
    return "\n".join(out)


def target_diagram(mods, dirs):
    """One group per module, holding its layers AND its Dockerfile, env examples and README."""
    dir_names = {d.rstrip("/").split("/")[-1] for d in dirs}

    def pick(rx, default):
        """The project's own folder name for a layer if it has one, else the blueprint default."""
        found = sorted(n for n in dir_names if re.fullmatch(rx, n, re.I))
        return found[0] if found else default

    routes, services = pick(r"routes|routers|controllers|handlers", "routes"), pick(r"services", "services")
    repos, dto = pick(r"repositories|repos", "repositories"), pick(r"dtos?|schemas", "dto")
    api, mock = pick(r"api|clients?|http", "api"), pick(r"mocks?", "mock")
    pages, comps = pick(r"pages|screens|views", "pages"), pick(r"components", "components")
    targets = [m for m in mods if m["kind"] in ("backend", "frontend", "gateway")]
    if not any(m["kind"] in ("backend", "frontend") for m in targets):  # new project: show everything
        targets = [{"name": n, "kind": k, "stack": []} for n, k in
                   (("Backend", "backend"), ("Frontend", "frontend"), ("nginx", "gateway"))]
    out, links, backs, fronts = ["flowchart TB"], [], [], []
    for i, m in enumerate(targets):
        g, kind = f"m{i}", m["kind"]
        title = m["name"] + "/" + (f" ({', '.join(m['stack'][:3])})" if m["stack"] else "")
        out.append(f"  subgraph {g}[{label(title)}]")
        if kind == "backend":
            backs.append(g)
            parts = [("repo", (f"{repos}/", "only DB access")), ("svc", (f"{services}/", "business rules")),
                     ("routes", (f"{routes}/<role>/", "shared/ (if roles)")),
                     ("dto", (f"{dto}/<domain>/<Endpoint>", "MessageResponse | ErrorResponse"))]
            files_ = ["Dockerfile", ".env.example", ".env.server.example", "README.md"]
            links += [f"  db <-->|rows| {g}_repo", f"  {g}_repo <-->|DTO| {g}_svc", f"  {g}_svc <-->|DTO| {g}_routes",
                      f"  {g}_svc --> {g}_dto", f"  {g}_routes --> {g}_dto"]
        elif kind == "frontend":
            fronts.append(g)
            parts = [("page", (f"{pages}/<role>/",)), ("comp", (f"{comps}/<area>/",)),
                     ("api", (f"{api}/<role>/", f"{api}/shared/")), ("mock", (f"{mock}/<domain>", "typed with the DTO")),
                     ("theme", ("theme", "palettes, provider, toggle"))]
            files_ = ["Dockerfile", "server.Dockerfile (built bundle)", ".env.example", ".env.server.example", "README.md"]
            links += [f"  {g}_page --> {g}_comp", f"  {g}_page --> {g}_api", f"  {g}_api <-->|DTO if mock flag| {g}_mock",
                      f"  {g}_comp --> {g}_theme", f"  {g}_page --> {g}_theme"]
        else:
            parts, files_ = [], ["Dockerfile", "nginx.conf", "security-headers.conf"]
        out += [f"    {g}_{key}[{label(*lines)}]" for key, lines in parts]
        out += [f"    {g}_files[{label(*files_)}]", "  end"]
    if backs:
        out.append(f"  db[({label('DB: tables / models')})]")
    links += [f"  {b}_routes <-->|DTO| {f}_api" for b in backs for f in fronts]
    out.append(f"  subgraph root[{label('Repo root')}]")
    out.append(f"    root_compose[{label('docker-compose.yml: dev, bind mounts, reload', 'docker-compose-server.yml: server, no mounts', 'env via env_file; inline = container-name host only', 'deploy hook')}]")
    out.append(f"    root_docs[{label('docs/guides/', 'docs/adr/', 'tests (scoped + full)', 'validate: top-down, horizontal, bottom-up')}]")
    out.append("  end")
    links += [f"  root_compose -->|build + env_file| m{i}" for i in range(len(targets))]
    return "\n".join(out + links)


def build_blueprint(repo: Path, mods, files, dirs, results):
    cell = lambda t: t.replace("|", "\\|")
    rows = "\n".join(f"| {r['status']} | {cell(r['label'])} | {cell(r['why'])} |" for r in results)
    current = f"```mermaid\n{current_diagram(mods, files)}\n```" if mods else "No module folders yet."
    return f"""# Blueprint: {repo.name}

Comment on any box, arrow or line to change the target: add, remove, rename, move, or change an arrow
(`-->` one-way, `<-->` two-way). Approve when the target is right.

## Current structure

{current}

## Target structure and data flow

```mermaid
{target_diagram(mods, dirs)}
```

## Checklist

| Status | Item | Why |
|---|---|---|
{rows}
"""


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
    print(f"blueprint: {out / 'blueprint.md'}")


if __name__ == "__main__":
    main()
