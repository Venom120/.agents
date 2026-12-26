#!/usr/bin/env python3
"""One MCP server list (~/.agents/mcp/servers.json) -> each harness's own file.

  mcp-link.py --global [--apply]          make global harness configs hold exactly the global servers
  mcp-link.py --project <repo> [--apply]  write <repo>/.agents/mcp/<harness files> from the repo's
                                          <repo>/.agents/mcp/settings.local.json {"enable": [...]} and link them
                                          to where each harness reads them. Dry run unless --apply.
"""
import argparse, json, os, re, shutil, sys
from pathlib import Path

HOME = Path.home()
SERVERS = Path(__file__).resolve().parents[1] / "mcp/servers.json"
APP_MANAGED = {"codex": {"node_repl"}}  # installed by the harness app itself: never touched


def load():
    return json.loads(SERVERS.read_text("utf-8"))["servers"]


def spec(srv, harness):
    s = dict(srv)
    ctx = s.get("ctx", {}).get(harness, "ide")
    s["args"] = [a.replace("{ctx}", ctx) for a in s.get("args", [])]
    return s


def toml_str(v):
    return "'" + v + "'" if "'" not in v else json.dumps(v)


def render(harness, names, servers):
    out = {n: spec(servers[n], harness) for n in names}
    if harness == "claude":
        return json.dumps({"mcpServers": {n: {"type": "stdio", "command": s["command"], "args": s["args"], "env": s.get("env", {})} for n, s in out.items()}}, indent=2) + "\n"
    if harness == "antigravity":
        return json.dumps({"mcpServers": {n: {"command": s["command"], "args": s["args"], "env": s.get("env", {})} for n, s in out.items()}}, indent=2) + "\n"
    if harness == "opencode":
        return json.dumps({"$schema": "https://opencode.ai/config.json", "mcp": {n: {"type": "local", "command": [s["command"], *s["args"]], "enabled": True, **({"environment": s["env"]} if s.get("env") else {})} for n, s in out.items()}}, indent=2) + "\n"
    if harness == "codex":
        t = ""
        for n, s in out.items():
            t += f"[mcp_servers.{n}]\ncommand = {toml_str(s['command'])}\nargs = [{', '.join(toml_str(a) for a in s['args'])}]\n"
            if s.get("env"):
                t += f"[mcp_servers.{n}.env]\n" + "".join(f"{k} = {toml_str(v)}\n" for k, v in s["env"].items())
        return t
    raise ValueError(harness)


def link(src, dst, apply):
    """dst -> src: symlink, else hard link, else copy. Never overwrites a different regular file."""
    if dst.exists() or dst.is_symlink():
        if dst.exists() and dst.samefile(src):
            return "ok (already linked)"
        if dst.is_symlink() or dst.read_bytes() != src.read_bytes():
            return f"SKIP: {dst} exists and is not ours (merge by hand)"
        if apply:
            dst.unlink()  # identical copy: replace with a link
    if not apply:
        return "would link"
    dst.parent.mkdir(parents=True, exist_ok=True)
    for how in ("symlink", "hardlink", "copy"):
        try:
            if how == "symlink":
                os.symlink(src, dst)
            elif how == "hardlink":
                os.link(src, dst)
            else:
                shutil.copyfile(src, dst)
            return f"linked ({how})"
        except OSError:
            continue
    return "FAILED"


def project(repo, apply):
    servers = load()
    mdir = repo / ".agents/mcp"
    cfg = mdir / "settings.local.json"
    enable = json.loads(cfg.read_text("utf-8")).get("enable", []) if cfg.exists() else []
    for n in enable:
        if n not in servers:
            sys.exit(f"unknown server in enable: {n}")
    names = [n for n in enable if not servers[n].get("global")]
    print(f"project {repo}: enable={names or 'none'} (global servers come from the harness's own config)")
    targets = {"claude": ("claude.mcp.json", repo / ".mcp.json"),
               "opencode": ("opencode.json", repo / "opencode.json"),
               "codex": ("codex.config.toml", repo / ".codex/config.toml")}
    if apply and not cfg.exists():
        mdir.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps({"enable": []}, indent=2) + "\n", "utf-8")
    for h, (fname, dst) in targets.items():
        src = mdir / fname
        if not names:  # nothing on: remove our files and the links to them
            if src.exists():
                print(f"  {h}: off -> remove {fname} and its link" + ("" if apply else " (dry run)"))
                if apply:
                    if dst.exists() and dst.samefile(src) or dst.is_symlink():
                        dst.unlink()
                    src.unlink()
            continue
        if apply:
            mdir.mkdir(parents=True, exist_ok=True)
            src.write_text(render(h, names, servers), "utf-8")
        print(f"  {h}: {fname} -> {dst}: {link(src, dst, apply) if (apply or src.exists()) else 'would write + link'}")
    print("  antigravity: no verified project-level MCP file, skipped")


def global_(apply):
    servers = load()
    want = [n for n, s in servers.items() if s.get("global")]
    print("global servers (on everywhere):", ", ".join(want))
    # Claude: report only (use the CLI so ~/.claude.json is never edited by hand)
    cj = json.loads((HOME / ".claude.json").read_text("utf-8")).get("mcpServers", {})
    for n in sorted(set(cj) - set(want)):
        print(f"  claude: extra '{n}' -> run: claude mcp remove -s user {n}")
    for n in want:
        if n not in cj:
            print(f"  claude: missing '{n}' -> run: claude mcp add-json -s user {n} '<see mcp/servers.json>'")
    print(f"  claude: {'in sync' if set(cj) == set(want) else 'differs (see above)'}")
    # Antigravity: plain JSON
    ag = HOME / ".gemini/config/mcp_config.json"
    if ag.exists():
        d = json.loads(ag.read_text("utf-8")); cur = d.get("mcpServers", {})
        extra, miss = sorted(set(cur) - set(want)), [n for n in want if n not in cur]
        print(f"  antigravity: remove {extra or 'none'}, add {miss or 'none'}" + ("" if apply else " (dry run)"))
        if apply and (extra or miss):
            for n in extra: cur.pop(n)
            for n in miss: cur[n] = json.loads(render("antigravity", [n], servers))["mcpServers"][n]
            d["mcpServers"] = cur; ag.write_text(json.dumps(d, indent=2) + "\n", "utf-8")
    # OpenCode: only an empty "mcp": {} is edited automatically (the file is JSONC with comments)
    oc = HOME / ".config/opencode/opencode.jsonc"
    if oc.exists():
        t = oc.read_text("utf-8"); have = [n for n in want if re.search(rf'"{re.escape(n)}"\s*:\s*\{{', t)]
        miss = [n for n in want if n not in have]
        if not miss: print("  opencode: in sync")
        elif re.search(r'"mcp"\s*:\s*\{\s*\}', t):
            blk = json.dumps(json.loads(render("opencode", miss, servers))["mcp"], indent=2).replace("\n", "\n  ")
            print(f"  opencode: add {miss} into the empty mcp block" + ("" if apply else " (dry run)"))
            if apply: oc.write_text(re.sub(r'"mcp"\s*:\s*\{\s*\}', lambda m: '"mcp": ' + blk, t, count=1), "utf-8")
        else: print(f"  opencode: missing {miss}, mcp block not empty -> add by hand (format: mcp/servers.json via --project output)")
    # Codex: append missing blocks; app-managed servers are never touched
    cx = HOME / ".codex/config.toml"
    if cx.exists():
        t = cx.read_text("utf-8"); miss = [n for n in want if f"[mcp_servers.{n}]" not in t]
        other = sorted(set(re.findall(r"^\[mcp_servers\.([\w-]+)\]", t, re.M)) - set(want))
        prot = [n for n in other if n in APP_MANAGED["codex"]]
        print(f"  codex: add {miss or 'none'}; left alone (app-managed) {prot or 'none'}; not global, remove by hand {[n for n in other if n not in prot] or 'none'}" + ("" if apply else " (dry run)"))
        if apply and miss:
            cx.write_text(t.rstrip("\n") + "\n\n# --- global MCP servers (scripts/mcp-link.py) ---\n" + render("codex", miss, servers) + "# --- end ---\n", "utf-8")
    print("  claude.ai connectors and plugin MCP servers are account-managed: switch them off in the app, not here")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--global", dest="glob", action="store_true")
    ap.add_argument("--project", type=Path)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if a.glob: global_(a.apply)
    elif a.project: project(a.project.resolve(), a.apply)
    else: ap.print_help()
