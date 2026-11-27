#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "dotclaude-update-check.py"
SOURCE = HOOK.parent.parent.parent  # the dotclaude checkout these tests live in


def git(cwd, *args):
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@unittest.skipUnless((SOURCE / "scripts" / "sync-global.sh").is_file(), "needs a dotclaude checkout")
class DotclaudeUpdateCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.upstream = self.tmp / "upstream.git"
        self.repo = self.tmp / "dotclaude"
        self.claude_dir = self.tmp / "claude"
        seed = self.tmp / "seed"
        (seed / "scripts").mkdir(parents=True)
        shutil.copytree(SOURCE / "global", seed / "global")
        shutil.copy2(SOURCE / "scripts" / "sync-global.sh", seed / "scripts" / "sync-global.sh")
        (seed / "README.md").write_text("seed\n")
        git(self.tmp, "init", "-q", "-b", "main", str(seed))
        self._commit(seed, "seed")
        git(self.tmp, "clone", "-q", "--bare", str(seed), str(self.upstream))
        git(self.tmp, "clone", "-q", str(self.upstream), str(self.repo))
        self.claude_dir.mkdir()
        env = {**os.environ, "CLAUDE_DIR": str(self.claude_dir)}
        subprocess.run(["bash", "scripts/sync-global.sh", "push"], cwd=self.repo, env=env,
                       check=True, capture_output=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _commit(self, cwd, msg):
        git(cwd, "add", "-A")
        git(cwd, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", msg)

    def _push_upstream_change(self, rel, text):
        other = self.tmp / "other"
        if not other.exists():
            git(self.tmp, "clone", "-q", str(self.upstream), str(other))
        path = other / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self._commit(other, f"change {rel}")
        git(other, "push", "-q", "origin", "main")

    def _run(self, repo=None):
        env = {**os.environ, "CLAUDE_DIR": str(self.claude_dir),
               "DOTCLAUDE_REPO": str(repo or self.repo), "GIT_TERMINAL_PROMPT": "0"}
        proc = subprocess.run(["python3", str(HOOK)], input="{}", env=env,
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["systemMessage"] if proc.stdout.strip() else ""

    def test_in_sync_and_up_to_date_prints_nothing(self):
        self.assertEqual(self._run(), "")

    def test_upstream_global_commit_reports_pull_then_push(self):
        self._push_upstream_change("global/CLAUDE.md", "new guidance\n")
        msg = self._run()
        self.assertIn("git pull", msg)
        self.assertIn("sync-global.sh push", msg)
        self.assertIn("1", msg)

    def test_upstream_commit_outside_global_is_silent(self):
        self._push_upstream_change("README.md", "changed\n")
        self.assertEqual(self._run(), "")

    def test_local_drift_reports_sync(self):
        (self.claude_dir / "CLAUDE.md").write_text("edited only in ~/.claude\n")
        msg = self._run()
        self.assertIn("sync-global.sh", msg)
        self.assertNotIn("git pull", msg)

    def test_fresh_stamp_skips_fetch(self):
        (self.claude_dir / ".dotclaude-fetch-stamp").write_text(str(time.time()))
        self._push_upstream_change("global/CLAUDE.md", "new guidance\n")
        self.assertEqual(self._run(), "")

    def test_stale_stamp_fetches_again(self):
        (self.claude_dir / ".dotclaude-fetch-stamp").write_text(str(time.time() - 21 * 3600))
        self._push_upstream_change("global/CLAUDE.md", "new guidance\n")
        self.assertIn("git pull", self._run())

    def test_missing_repo_is_silent(self):
        self.assertEqual(self._run(repo=self.tmp / "nope"), "")

    def test_unreachable_remote_is_silent_and_stamps(self):
        git(self.repo, "remote", "set-url", "origin", str(self.tmp / "gone.git"))
        self.assertEqual(self._run(), "")
        self.assertTrue((self.claude_dir / ".dotclaude-fetch-stamp").exists())


if __name__ == "__main__":
    unittest.main()
