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

with tempfile.TemporaryDirectory() as d:
    repo = Path(d)
    bad = {
        "api/requirements.txt": "",
        "api/routes/users.py": 'import sqlite3\nsql = "SELECT id FROM users"\nddl = "CREATE TABLE x (id int)"',
        "api/repositories/users.py": 'sql = "DELETE FROM users"',
        "api/migrate.py": 'ddl = "ALTER TABLE users ADD c int"',
        "docs/nginx-adr.md": "",
    }
    for f, text in bad.items():
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text(text, encoding="utf-8")
    (repo / "api/backup.sql").write_text("CREATE TABLE users (id int);\nINSERT INTO users VALUES (1);\n", encoding="utf-16")
    result = audit.run(repo, repo / ".blueprint")
    rows = {r["id"]: r for r in result["checks"]}
    assert result["capabilities"]["has_database"]
    assert rows["db.migrate"]["status"] == "OK"
    assert rows["db.ddl"]["examples"] == ["api/routes/users.py"]
    assert rows["db.sql"]["examples"] == ["api/routes/users.py"]
    assert rows["db.dump"]["examples"] == ["api/backup.sql (tables + data rows)"]
    assert [m["kind"] for m in result["modules"] if m["name"] == "docs"] == ["other"]
print("ok")
