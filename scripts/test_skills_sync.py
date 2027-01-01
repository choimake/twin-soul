"""実際の APM は ci:apm で確認する。失敗例は一時プロジェクトで再現する。"""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import skills_sync as skills


def put(root, path, content):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "skills"
        put(self.root, "apm.yml", "name: example")
        put(self.root, "apm.lock.yaml", "existing lock")
        (self.root / "rules").mkdir()
        put(self.source, "guide/SKILL.md", "new")
        put(self.source, "guide/scripts/check.py", "pass")
        for target in skills.TARGETS:
            put(self.root / target, "old/SKILL.md", "old")

    def assert_preserved(self):
        for target in skills.TARGETS:
            self.assertEqual(skills.inventory(self.root / target), {Path("old/SKILL.md"): b"old"})
        self.assertEqual((self.root / "apm.lock.yaml").read_text(), "existing lock")

    def install(self, command, *, cwd, check):
        self.assertTrue(check)
        self.assertNotEqual(cwd, self.root)
        if command[1] == "install":
            for target in skills.TARGETS:
                shutil.copytree(self.source, cwd / target)

    def sync(self, command):
        with patch("shutil.which", return_value="apm"), patch("subprocess.run", side_effect=command):
            skills.sync(self.root)

    def test_compare_is_read_only_and_checks_helpers(self):
        self.assertFalse(skills.check(self.source, self.root))
        self.assert_preserved()
        self.sync(self.install)
        self.assertTrue(skills.check(self.source, self.root))
        first = self.root / skills.TARGETS[0]
        put(first, "guide/scripts/__pycache__/ignored.pyc", "cache")
        self.assertTrue(skills.check(self.source, self.root))
        put(first, "guide/scripts/check.py", "changed")
        self.assertFalse(skills.check(self.source, self.root))

    def test_install_or_audit_failure_preserves_both_targets(self):
        for stage in ("install", "audit"):
            def fail(command, **kwargs):
                if command[1] == stage:
                    raise subprocess.CalledProcessError(1, command)
                self.install(command, **kwargs)

            with self.subTest(stage=stage), self.assertRaises(subprocess.CalledProcessError):
                self.sync(fail)
            self.assert_preserved()

    def test_incomplete_install_preserves_both_targets(self):
        with self.assertRaises(ValueError):
            self.sync(lambda *args, **kwargs: None)
        self.assert_preserved()

    def test_file_instead_of_skill_directory_is_preserved(self):
        other = self.root / "other"
        put(other, skills.TARGETS[0], "keep")
        with self.assertRaises(ValueError):
            skills.inventory(other / skills.TARGETS[0])
        self.assertEqual((other / skills.TARGETS[0]).read_text(), "keep")

    def test_second_move_fails_and_rolls_back(self):
        staged = self.root / "staged"
        backup = self.root / "backup"
        backup.mkdir()
        shutil.copytree(self.source, staged / skills.TARGETS[0])
        with self.assertRaises(FileNotFoundError):
            skills.publish(self.root, staged, backup)
        self.assert_preserved()
