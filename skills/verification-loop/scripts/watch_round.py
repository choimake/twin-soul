#!/usr/bin/env python3
"""担当のプロセスが終わるか、ラウンドディレクトリの更新が止まるまで待つ。

使い方: watch_round.py --pid PID --round-dir D [--stall-min 20]
  終了コード 0: プロセスが終わった
  終了コード 1: プロセスが生きたまま、D の下のどのファイルも stall-min 分更新されなかった
pgrep で名前から探すと、同じ文字列を含む親シェルや別セッションのプロセスを拾うので、起動した PID を渡す。
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import time


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def newest_mtime(root: Path) -> float:
    return max((p.stat().st_mtime for p in root.rglob("*") if p.is_file()), default=0.0)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--round-dir", type=Path, required=True)
    parser.add_argument("--stall-min", type=float, default=20)
    parser.add_argument("--interval-sec", type=float, default=60)
    args = parser.parse_args()
    started = time.time()
    while alive(args.pid):
        # 見張りを始める前の更新は数えない。始めた直後に止まり扱いしないため
        last = max(newest_mtime(args.round_dir), started)
        idle = time.time() - last
        if idle >= args.stall_min * 60:
            print(f"STALL: pid {args.pid} は生きているが、{args.round_dir} の更新が {idle / 60:.0f} 分無い")
            return 1
        time.sleep(args.interval_sec)
    print(f"DONE: pid {args.pid} が終わった（{(time.time() - started) / 60:.0f} 分）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
