#!/usr/bin/env python3
"""別のモデルの CLI（agy / codex）に読み取り専用で 1 回相談し、答えを取り出す。

使い方:
  python3 ask.py --cli agy|codex --prompt <相談文ファイル> --out <出力ディレクトリ>
                 [--model <モデル>] [--resume <会話 ID>] [--idle 秒]

時間で打ち切らない。CLI が流すイベントで待つ。
- 終わりの合図: agy は event=result、codex は turn.completed / turn.failed / error。
  合図のあと CLI が終了しなければ（agy で起きる）、少し待ってから止める。
- 生きている合図: イベントが 1 行流れるたびに待ち時間を数え直す。
  --idle 秒のあいだ 1 行も流れなければ、止まったとみなして止める。

結果は最後に 1 行の JSON で標準出力に出す。
  {"status": ..., "session": ..., "answer": ..., "seconds": ...}
status: ok / empty（答えが空）/ failed（CLI が失敗を返した）/ stalled（イベントが途絶えた）
        / exited（合図なしで終了した）
"""

from __future__ import annotations

import argparse
import json
import os
import select
import signal
import subprocess
import sys
import time
from pathlib import Path

AFTER_RESULT_GRACE = 15  # 終わりの合図のあと、自分で終了するのを待つ秒数
KILL_GRACE = 5


def build_command(cli: str, prompt: str, model: str | None, resume: str | None) -> tuple[list[str], str | None]:
    """読み取り専用で動く CLI のコマンドと、標準入力に渡す文字列を返す。"""
    if cli == "agy":
        cmd = ["agy", "--mode", "plan", "--output-format", "stream-json"]
        if model:
            cmd += ["--model", model]
        if resume:
            cmd += ["--conversation", resume]
        # -p は直後の語をプロンプトとして取るので、= で付ける
        return cmd + [f"-p={prompt}"], None
    if cli == "codex":
        if resume:
            # resume は --sandbox を受け付けないので、設定で渡す
            cmd = ["codex", "exec", "resume", "--json", "-c", 'sandbox_mode="read-only"']
        else:
            cmd = ["codex", "exec", "--json", "--sandbox", "read-only"]
        if model:
            cmd += ["-m", model]
        cmd += [resume, "-"] if resume else ["-"]
        return cmd, prompt
    raise SystemExit(f"未対応の CLI: {cli}")


class Reader:
    """イベントを 1 行ずつ読み、会話 ID・答え・終わりの合図を拾う。"""

    def __init__(self, cli: str) -> None:
        self.cli = cli
        self.session: str | None = None
        self.answer = ""
        self.done: str | None = None  # ok / failed

    def feed(self, line: str) -> None:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            return
        if self.cli == "agy":
            self._agy(ev)
        else:
            self._codex(ev)

    def _agy(self, ev: dict) -> None:
        self.session = self.session or ev.get("conversation_id")
        if ev.get("event") == "result":
            res = ev.get("result", {})
            self.session = self.session or res.get("conversation_id")
            self.answer = res.get("response") or ""
            self.done = "ok" if res.get("status") == "SUCCESS" else "failed"

    def _codex(self, ev: dict) -> None:
        kind = ev.get("type")
        if kind == "thread.started":
            self.session = ev.get("thread_id")
        elif kind == "item.completed" and ev.get("item", {}).get("type") == "agent_message":
            self.answer = ev["item"].get("text") or ""
        elif kind == "turn.completed":
            self.done = "ok"
        elif kind in ("turn.failed", "error"):
            self.done = "failed"


def stop(proc: subprocess.Popen) -> None:
    for sig, wait in ((signal.SIGTERM, KILL_GRACE), (signal.SIGKILL, KILL_GRACE)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(wait)
            return
        except subprocess.TimeoutExpired:
            continue


def run(args: argparse.Namespace) -> dict:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    prompt = Path(args.prompt).read_text(encoding="utf-8")
    cmd, stdin_text = build_command(args.cli, prompt, args.model, args.resume)

    started = time.monotonic()
    with open(out / "stderr.log", "w") as err, open(out / "events.jsonl", "w") as log:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=err,
            start_new_session=True,
        )
        if stdin_text is not None:
            proc.stdin.write(stdin_text.encode())
            proc.stdin.close()

        reader = Reader(args.cli)
        buf = b""
        last_event = time.monotonic()
        done_at: float | None = None
        status: str | None = None
        fd = proc.stdout.fileno()

        while True:
            ready, _, _ = select.select([fd], [], [], 1.0)
            if ready:
                chunk = os.read(fd, 65536)
                if not chunk:  # CLI が出力を閉じた
                    proc.wait()
                    break
                buf += chunk
                *lines, buf = buf.split(b"\n")
                for raw in lines:
                    line = raw.decode(errors="replace")
                    log.write(line + "\n")
                    reader.feed(line)
                log.flush()
                last_event = time.monotonic()
                if reader.done and done_at is None:
                    done_at = time.monotonic()
            now = time.monotonic()
            if done_at is not None and now - done_at > AFTER_RESULT_GRACE:
                stop(proc)  # 答えたのに終了しない
                break
            if done_at is None and now - last_event > args.idle:
                status = "stalled"
                stop(proc)
                break

    if status is None:
        if reader.done == "ok":
            status = "ok" if reader.answer.strip() else "empty"
        elif reader.done == "failed":
            status = "failed"
        else:
            status = "exited"

    answer_path = out / "answer.md"
    answer_path.write_text(reader.answer, encoding="utf-8")
    return {
        "status": status,
        "session": reader.session,
        "answer": str(answer_path),
        "seconds": round(time.monotonic() - started),
        "exit_code": proc.returncode,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cli", required=True, choices=["agy", "codex"])
    p.add_argument("--prompt", required=True, help="相談文のファイル")
    p.add_argument("--out", required=True, help="出力ディレクトリ（answer.md・events.jsonl・stderr.log）")
    p.add_argument("--model")
    p.add_argument("--resume", help="続ける会話の ID（前回の結果の session）")
    p.add_argument("--idle", type=int, default=900, help="イベントが途絶えたとみなす秒数（既定 900）")
    result = run(p.parse_args())
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
