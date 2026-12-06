"""watch_round.py のテスト。実行: python3 skills/verification-loop/scripts/test_watch_round.py"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "watch_round.py"


def watch(pid: int, round_dir: str, stall_min: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--pid", str(pid), "--round-dir", round_dir,
         "--stall-min", stall_min, "--interval-sec", "0.2"],
        capture_output=True, text=True, timeout=30,
    )


class WatchRoundTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.mkdtemp()
        self.proc = subprocess.Popen(["sleep", "60"])
        self.addCleanup(self.finish)

    def finish(self) -> None:
        self.proc.kill()
        self.proc.wait()

    def test_生きたまま更新が止まったら1で知らせる(self) -> None:
        r = watch(self.proc.pid, self.dir, "0.02")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("STALL", r.stdout)

    def test_担当が終わったら0で終わる(self) -> None:
        # 終わったプロセスも親が回収するまで残り、生きている扱いになるので、回収までを担当の終わりにする
        threading.Timer(1, self.finish).start()
        r = watch(self.proc.pid, self.dir, "1")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("DONE", r.stdout)

    def test_ラウンドディレクトリの更新が続く間は止まり扱いしない(self) -> None:
        # 止まりの閾値 1.2 秒より短い間隔で 3 秒書き続け、その後に担当を終わらせる
        def touch_then_kill() -> None:
            for _ in range(10):
                time.sleep(0.3)
                (Path(self.dir) / "sub").mkdir(exist_ok=True)
                (Path(self.dir) / "sub" / "log").write_text(str(time.time()))
            self.finish()

        threading.Thread(target=touch_then_kill).start()
        r = watch(self.proc.pid, self.dir, "0.02")
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
