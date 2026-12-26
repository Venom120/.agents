#!/usr/bin/env python3
"""End-to-end checks for the post-pull hook, on throwaway repos: python scripts/test_postpull.py"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
ENV.pop("AGENTS_POSTPULL", None)


def git(repo, *args):
    done = subprocess.run(["git", *args], cwd=repo, env=ENV, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(f"git {' '.join(args)}: {done.stdout}{done.stderr}")
    return done.stdout.strip()


def commit(repo, name, text):
    (repo / name).write_text(text)
    git(repo, "add", name)
    git(repo, "commit", "-qm", f"{name}: {text.strip()}")


def writable(func, path, _):
    os.chmod(path, stat.S_IWRITE)
    func(path)


class PostPull(unittest.TestCase):
    def setup_repos(self, shared):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, onerror=writable)
        self.origin, self.me, self.other = tmp / "origin.git", tmp / "me", tmp / "other"
        git(tmp, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(tmp, "clone", "-q", "origin.git", "other")
        shutil.copytree(ROOT / ".githooks", self.other / ".githooks")
        (self.other / "scripts").mkdir()
        shutil.copy2(ROOT / "scripts" / "postpull.py", self.other / "scripts")
        shutil.copy2(ROOT / "scripts" / "relocate.py", self.other / "scripts")
        (self.other / ".gitignore").write_text("__pycache__/\n")
        (self.other / "scripts" / "sync.py").write_text("")  # stand-in: nothing to link
        (self.other / "shared.txt").write_text("base\n")
        git(self.other, "add", ".")
        git(self.other, "update-index", "--chmod=+x", ".githooks/post-merge", ".githooks/post-rewrite")
        git(self.other, "commit", "-qm", "public snapshot")
        git(self.other, "push", "-q", "origin", "main")
        git(tmp, "clone", "-q", "origin.git", "me")
        if shared:
            git(self.me, "checkout", "-q", "-b", "local")
        else:  # local carries its own history, main is a separate snapshot
            git(self.me, "checkout", "-q", "--orphan", "local")
            git(self.me, "commit", "-qm", "private history")
        commit(self.me, "private.txt", "mine\n")
        git(self.me, "config", "core.hooksPath", ".githooks")

    def publish(self, name, text):
        commit(self.other, name, text)
        git(self.other, "push", "-q", "origin", "main")

    def postpull(self):
        return subprocess.run([sys.executable, "scripts/postpull.py"], cwd=self.me, env=ENV, capture_output=True, text=True)

    def edit_uncommitted(self):
        (self.me / "shared.txt").write_text("unsaved\n")
        (self.me / "keep.txt").write_text("untracked\n")

    def read(self, name):
        return (self.me / name).read_text()

    def assert_copied_and_discarded(self):
        self.assertEqual(git(self.me, "branch", "--show-current"), "local")
        self.assertEqual(self.read("new.txt"), "from main\n")
        self.assertEqual(self.read("private.txt"), "mine\n")
        self.assertEqual(self.read("shared.txt"), "base\n")
        self.assertEqual(self.read("keep.txt"), "untracked\n")

    def test_pull_on_main_copies_into_local(self):
        for shared in (False, True):
            with self.subTest(shared=shared):
                self.setup_repos(shared)
                self.publish("new.txt", "from main\n")
                self.edit_uncommitted()
                git(self.me, "checkout", "-q", "main")
                git(self.me, "pull", "-q")
                self.assert_copied_and_discarded()

    def test_run_from_local_copies_without_switching_first(self):
        self.setup_repos(shared=False)
        self.publish("new.txt", "from main\n")
        self.edit_uncommitted()
        done = self.postpull()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assert_copied_and_discarded()

    def test_nothing_new_keeps_uncommitted_edits(self):
        self.setup_repos(shared=False)
        commit(self.me, "new.txt", "from local\n")
        sha = git(self.me, "rev-parse", "HEAD")
        git(self.me, "checkout", "-q", "main")
        git(self.me, "cherry-pick", sha)  # the CP flow: already on both branches
        git(self.me, "push", "-q", "origin", "main")
        git(self.me, "checkout", "-q", "local")
        self.edit_uncommitted()
        before = git(self.me, "rev-parse", "local")
        done = self.postpull()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(git(self.me, "rev-parse", "local"), before)
        self.assertEqual(self.read("shared.txt"), "unsaved\n")

    def test_conflict_is_aborted_and_retried_next_time(self):
        self.setup_repos(shared=False)
        commit(self.me, "shared.txt", "local side\n")
        self.publish("shared.txt", "main side\n")
        for _ in range(2):
            done = self.postpull()
            self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
            self.assertIn("conflicts", done.stdout)
            self.assertEqual(self.read("shared.txt"), "local side\n")
            self.assertEqual(git(self.me, "status", "--porcelain"), "")

    def test_change_local_already_has_is_skipped(self):
        self.setup_repos(shared=False)
        (self.me / "shared.txt").write_text("same fix\n")
        commit(self.me, "extra.txt", "bundled with the fix\n")
        git(self.me, "commit", "-qam", "fix plus extra")
        self.publish("shared.txt", "same fix\n")
        self.publish("new.txt", "from main\n")
        done = self.postpull()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read("new.txt"), "from main\n")
        self.assertEqual(git(self.me, "status", "--porcelain"), "")

    def test_rewritten_main_copies_nothing(self):
        self.setup_repos(shared=False)
        self.publish("new.txt", "from main\n")
        self.assertEqual(self.postpull().returncode, 0)
        git(self.other, "commit", "-q", "--amend", "-m", "rewritten")
        git(self.other, "push", "-qf", "origin", "main")
        git(self.me, "fetch", "-q", "origin")
        git(self.me, "branch", "-f", "main", "origin/main")
        before = git(self.me, "rev-parse", "local")
        done = self.postpull()
        self.assertIn("rewritten", done.stdout)
        self.assertEqual(git(self.me, "rev-parse", "local"), before)

    def test_merge_on_local_does_not_run_the_hook(self):
        self.setup_repos(shared=False)
        git(self.me, "checkout", "-q", "-b", "side")
        commit(self.me, "side.txt", "side\n")
        git(self.me, "checkout", "-q", "local")
        self.publish("new.txt", "from main\n")
        self.edit_uncommitted()
        git(self.me, "merge", "-q", "side")
        self.assertEqual(self.read("shared.txt"), "unsaved\n")
        self.assertFalse((self.me / "new.txt").exists())

    def test_relocated_paths_survive_a_pull(self):
        text = "a ~/.agents/x\nb $HOME/.agents\nc <repo>/.agents ~/.agents-backup\nd\ne\nf\n"
        done_text = text.replace("~/.agents/x", "~/ai-orchestration/x").replace("$HOME/.agents", "$HOME/ai-orchestration")
        for shared in (False, True):
            with self.subTest(shared=shared):
                self.setup_repos(shared)
                self.publish("AGENTS.md", text)
                self.assertEqual(self.postpull().returncode, 0)
                git(self.me, "config", "agents.relocate", "ai-orchestration")
                self.assertEqual(self.postpull().returncode, 0)
                self.assertEqual(self.read("AGENTS.md"), done_text)
                self.publish("AGENTS.md", text + "g ~/.agents/new\n")  # upstream edits a rewritten file
                done = self.postpull()
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.read("AGENTS.md"), done_text + "g ~/ai-orchestration/new\n")
                self.assertEqual(self.read("private.txt"), "mine\n")
                self.assertEqual(git(self.me, "status", "--porcelain"), "")
                head = git(self.me, "rev-parse", "HEAD")
                self.assertEqual(self.postpull().returncode, 0)
                self.assertEqual(git(self.me, "rev-parse", "HEAD"), head)  # nothing new, no churn


if __name__ == "__main__":
    unittest.main()
