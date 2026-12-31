"""Run: python scripts/test_sync.py"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync


class CommandSkillStubs(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.source = self.home / "commands" / "sample.md"
        self.source.parent.mkdir()
        self.source.write_text("---\ndescription: Sample command\n---\n", encoding="utf-8")
        self.target = self.home / ".gemini" / "antigravity-cli" / "skills" / "sample" / "SKILL.md"
        self.home_patch = patch.object(sync, "HOME", self.home)
        self.sources_patch = patch.object(sync, "command_sources", return_value=[self.source])
        self.home_patch.start()
        self.sources_patch.start()
        self.addCleanup(self.sources_patch.stop)
        self.addCleanup(self.home_patch.stop)

    def test_dry_run_does_not_create_stub(self):
        result = sync.command_skill_stubs(set(), apply=False)

        self.assertEqual(len(result), 1)
        self.assertTrue(result[0].startswith("PLAN antigravity command sample:"))
        self.assertFalse(self.target.exists())

    def test_apply_creates_and_refreshes_sync_owned_stub(self):
        created = sync.command_skill_stubs(set(), apply=True)
        self.assertTrue(created[0].startswith("LINK antigravity command sample:"))
        original = self.target.read_text(encoding="utf-8")
        self.assertIn(sync.COMMAND_STUB, original)
        self.assertIn("Sample command", original)

        self.source.write_text("---\ndescription: Updated command\n---\n", encoding="utf-8")
        refreshed = sync.command_skill_stubs(set(), apply=True)

        self.assertTrue(refreshed[0].startswith("REFRESH antigravity command sample:"))
        self.assertIn("Updated command", self.target.read_text(encoding="utf-8"))

    def test_preserves_manual_stub_and_honors_exclusion(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_text("user-owned", encoding="utf-8")

        skipped = sync.command_skill_stubs(set(), apply=True)
        self.assertIn("exists and was not made by sync", skipped[0])
        self.assertEqual(self.target.read_text(encoding="utf-8"), "user-owned")
        self.assertEqual(sync.command_skill_stubs({"sample"}, apply=True), [])


if __name__ == "__main__":
    unittest.main()
