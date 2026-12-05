"""Run: python test_audit.py"""
import tempfile
from pathlib import Path

import audit

with tempfile.TemporaryDirectory() as d:
    repo = Path(d)
    for f in ("Backend/requirements.txt", "Backend/Dockerfile", "Backend/.env.example", "Frontend/package.json", "Frontend/src/App.tsx"):
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text("", encoding="utf-8")
    audit.run(repo, repo / ".blueprint")
    md = (repo / ".blueprint" / "blueprint.md").read_text(encoding="utf-8")
    target = md.split("## Target structure")[1].split("## Checklist")[0]
    groups = {g.split("/")[0].split('"')[1]: g.split("\n  end")[0] for g in target.split("subgraph ")[1:]}
    for name in ("Backend", "Frontend"):  # each module keeps its own docker/env files inside its group
        for item in ("Dockerfile", ".env.example", ".env.server.example", "README.md"):
            assert item in groups[name], (name, item)
    assert "server.Dockerfile" in groups["Frontend"] and "server.Dockerfile" not in groups["Backend"]
    current = md.split("## Target structure")[0]
    assert "Dockerfile" in current and ".env.example" in current
print("ok")
