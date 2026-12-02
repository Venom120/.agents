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
    ("layer.routes", "routes layer", r"(^|/)(routes|routers|controllers)/", "HTTP only"),
    ("layer.services", "services layer", r"(^|/)services/", "business rules"),
    ("layer.repositories", "repository layer", r"(^|/)(repositories|repos)/", "only DB access"),
    ("layer.models", "models", r"(^|/)(models|entities)/", "storage shapes"),
    ("dto.dir", "dto folder", r"(^|/)dtos?/", "one file per endpoint"),
    ("dto.common", "shared MessageResponse/ErrorResponse", r"(^|/)(Common|MessageResponse|ErrorResponse|common)\.(ts|py)$", "union on every response"),
    ("fe.api", "frontend api/ folder", r"(^|/)src/api/", "only place with server calls"),
    ("fe.mock", "frontend mock files", r"(^|/)(mock|mocks)/|(^|/)mock[^/]*\.(ts|js)$", "mock switch"),
    ("fe.components", "components folder", r"(^|/)components/", "pages split into components"),
    ("fe.pages", "pages folder", r"(^|/)pages/", "screens"),
    ("rbac.shared", "shared/ folders for cross-role code", r"(^|/)shared/", "RBAC sharing"),
    ("theme.styles", "theme styles.ts", r"(^|/)styles\.ts$", "palettes + themed styles"),
    ("theme.context", "ThemeContext", r"ThemeContext\.tsx$", "isDark + colors"),
    ("theme.toggle", "ThemeToggle", r"ThemeToggle\.tsx$", "light/dark/system"),
    ("docker.local", "Dockerfile (local)", r"(^|/)Dockerfile$", "dev image"),
    ("docker.server", "server.Dockerfile", r"(^|/)server\.Dockerfile$|Dockerfile\.server$|Dockerfile\.prod$", "prod image"),
    ("compose.dev", "docker-compose.yml", r"(^|/)docker-compose\.ya?ml$", "dev stack"),
    ("compose.server", "docker-compose-server.yml", r"(^|/)docker-compose[-.](server|prod)[^/]*\.ya?ml$", "server stack"),
    ("env.example", ".env example", r"(^|/)\.env[^/]*\.example$|(^|/)\.env\.example$", "dev env template"),
    ("env.server", ".env.server example", r"(^|/)\.env\.server(\.example)?$", "server env template"),
    ("deploy.hook", "post-receive hook", r"(^|/)post-receive$", "deploy hook"),
    ("nginx", "nginx config", r"(^|/)nginx[^/]*\.conf$|(^|/)nginx/", "gateway"),
    ("tests", "tests", r"(^|/)(tests?|__tests__)/|\.(test|spec)\.(ts|tsx|js)$|(^|/)test_[^/]*\.py$", "scoped tests"),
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
        kind = "other"
        if names & {"package.json"} and any(re.search(r"\.(tsx|jsx|vue)$", x) for x in fs):
            kind = "frontend"
        elif names & {"requirements.txt", "req.txt", "pyproject.toml", "go.mod", "pom.xml", "Cargo.toml"} or any(x.endswith(".py") for x in fs):
            kind = "backend"
        elif any("nginx" in x.lower() for x in fs):
            kind = "gateway"
        out.append({"name": name, "kind": kind, "files": len(fs),
                    "has_readme": any(Path(x).name.lower() == "readme.md" and x.count("/") == 1 for x in fs)})
    return out


def run(repo: Path, out: Path):
    files, dirs = walk(repo)
    haystack = files + dirs
    results = []
    for cid, label, rx, why in CHECKS:
        pat = re.compile(rx, re.I)
        hits = [h for h in haystack if pat.search(h)][:5]
        results.append({"id": cid, "label": label, "status": "OK" if hits else "MISSING", "why": why, "examples": hits})
    mods = module_of(repo, files)
    # a module README per module is part of the blueprint
    for m in mods:
        if m["kind"] in ("frontend", "backend") and not m["has_readme"]:
            results.append({"id": "readme." + m["name"], "label": f"README in {m['name']}/", "status": "MISSING",
                            "why": "each module documents itself", "examples": []})
    out.mkdir(parents=True, exist_ok=True)
    audit = {"repo": str(repo), "modules": mods, "checks": results,
             "summary": {"ok": sum(r["status"] == "OK" for r in results), "missing": sum(r["status"] == "MISSING" for r in results)}}
    (out / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (out / "canvas.html").write_text(build_canvas(repo, mods, files), encoding="utf-8")
    return audit


def node(i, x, y, title, body, kind, w=240, h=150):
    return {"id": f"n{i}", "x": x, "y": y, "w": w, "h": h, "title": title, "body": body, "kind": kind}


def build_canvas(repo: Path, mods, files):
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
    # right: the standard flow from the whiteboard
    cx = 80 + (col + 1) * 290
    flow = [
        ("DB", "tables / models", cx, 40),
        ("Repository", "repositories/\n  only DB access", cx + 260, 40),
        ("Service", "services/\n  business rules", cx + 520, 40),
        ("Routes", "routes/<role>/\n  shared/", cx + 780, 40),
        ("API function", "src/api/<role>/\n  src/api/shared/\n  if USE_MOCK_DATA -> mock", cx + 780, 260),
        ("mock.ts", "src/mock/<domain>.ts\n  typed with the DTO", cx + 780, 480),
        ("Page", "src/pages/<role>/", cx + 520, 260),
        ("Components", "src/components/<area>/", cx + 260, 260),
        ("Theme", "theme/styles.ts\n  ThemeContext.tsx\n  ThemeToggle.tsx", cx, 260),
        ("DTO", "dto/<domain>/<Endpoint>\n  request + response union\n  MessageResponse | ErrorResponse", cx + 520, 480),
        ("Docker / env / deploy", "Dockerfile\nserver.Dockerfile\ndocker-compose.yml\ndocker-compose-server.yml\n.env.example\n.env.server.example\npost-receive\nnginx/", cx, 480),
        ("Docs / tests", "README.md per module\ndocs/guides/\ndocs/adr/\ntests (scoped + full)\nvalidate: top-down, horizontal, bottom-up", cx + 260, 480),
    ]
    ids = {}
    for title, body, x, yy in flow:
        nodes.append(node(i, x, yy, title, body, "target", 230, 150))
        ids[title] = f"n{i}"
        i += 1
    e = 1

    def arrow(a, b, d, label=""):
        nonlocal e
        edges.append({"id": f"e{e}", "from": ids[a], "to": ids[b], "dir": d, "label": label})
        e += 1

    arrow("DB", "Repository", "bi")
    arrow("Repository", "Service", "bi", "DTO")
    arrow("Service", "Routes", "bi", "DTO")
    arrow("Routes", "API function", "bi", "DTO")
    arrow("API function", "mock.ts", "bi", "DTO")
    arrow("Page", "API function", "uni")
    arrow("Page", "Components", "uni")
    arrow("Components", "Theme", "uni")
    arrow("Page", "Theme", "uni")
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
    print(f"{repo}: {audit['summary']['ok']} OK, {audit['summary']['missing']} MISSING")
    for r in audit["checks"]:
        print(f"  [{r['status']:7}] {r['label']}" + (f"  e.g. {r['examples'][0]}" if r["examples"] else ""))
    print(f"canvas: {out / 'canvas.html'}")


if __name__ == "__main__":
    main()
