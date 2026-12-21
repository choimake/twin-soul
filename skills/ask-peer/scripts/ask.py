#!/usr/bin/env python3
"""別のモデルの CLI（agy / codex / claude）に読み取り専用で 1 回相談し、答えを取り出す。

使い方:
  python3 ask.py install
      このファイルを ~/.local/lib/ask-peer/ask.py にコピーし、codex と agy に
      「/usr/bin/python3 -I <コピー先>」を承認なしでサンドボックスの外で動かす許可を足す。
      ユーザーが自分のシェルで実行する。もう一度実行すると、コピーを新しくする。
  /usr/bin/python3 -I ~/.local/lib/ask-peer/ask.py --cli agy|codex|claude
      --prompt <相談文ファイル> [--model <モデル>] [--resume <会話 ID>] [--idle 秒]
      [--read <ディレクトリ>]...
      --read は、リポジトリの外で相談先に読ませたいディレクトリ（複数回指定できる）。
      agy にだけ読み取りの許可として渡す。claude と codex は指定が無くても読める。

時間で打ち切らない。CLI が流すイベントで待つ。
- 終わりの合図: agy は event=result、codex は turn.completed / turn.failed / error、
  claude は type=result。合図のあと CLI が終了しなければ（agy で起きる）、少し待ってから止める。
- 生きている合図: イベントが 1 行流れるたびに待ち時間を数え直す。
  --idle 秒のあいだ 1 行も流れなければ、止まったとみなして止める。

結果は最後に 1 行の JSON で標準出力に出す。
  {"status": ..., "session": ..., "answer": ..., "dir": ..., "seconds": ..., "exit_code": ...}
status: ok / empty（答えが空）/ failed（CLI が失敗を返した）/ stalled（イベントが途絶えた）
        / exited（合図なしで終了した）
出力先は毎回新しく作る一時ディレクトリ（answer.md・events.jsonl・stderr.log）。

許可したコマンドは呼び出し元のサンドボックスの外で動くので、抜け道を作らないようにしている。
- 書き込むのは新しく作った一時ディレクトリの中だけで、既存のファイルには書かない
- --resume と --model は英数字と . _ : - だけを受け付ける（CLI のフラグとして解釈させない）
- claude はユーザーの設定だけを読み、ワークスペースの hooks と MCP を読まない
- agy は空の一時ディレクトリから起動し、ワークスペースと --read は読み取りの許可で渡す
  （ワークスペースから起動すると .agents/hooks.json を実行するため）
- 相談先の中からもう一度このスクリプトを呼ぶことは拒む
"""

from __future__ import annotations

import argparse
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AFTER_RESULT_GRACE = 15  # 終わりの合図のあと、自分で終了するのを待つ秒数
KILL_GRACE = 5
PYTHON = "/usr/bin/python3"
INSTALL_DIR = Path.home() / ".local" / "lib" / "ask-peer"
ACTIVE_ENV = "ASK_PEER_ACTIVE"
SAFE_ARG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")
# 相談先の CLI に読み込むコードや設定を差し込める環境変数。呼び出し元から引き継がない
DROP_ENV = re.compile(r"^(PYTHON|DYLD_|LD_|GIT_CONFIG|BASH_ENV$|ENV$|NODE_OPTIONS$|PERL5|RUBYOPT$)")


def child_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not DROP_ENV.match(k)}
    env[ACTIVE_ENV] = "1"
    return env


def build_command(
    cli: str, prompt: str, model: str | None, resume: str | None, workspace: str, reads: list[str]
) -> tuple[list[str], str | None]:
    """読み取り専用で動く CLI のコマンドと、標準入力に渡す文字列を返す。"""
    if cli == "agy":
        # agy はワークスペースの .agents/hooks.json をサンドボックスの外で実行する。
        # 空のディレクトリから起動し、呼び出し元のワークスペースは読み取りだけ許す
        allow = {"permissions": {"allow": [f"read_file({d}/)" for d in [workspace, *reads]]}}
        cmd = ["agy", "--mode", "plan", "--output-format", "stream-json", "--settings", json.dumps(allow)]
        if model:
            cmd += ["--model", model]
        if resume:
            cmd += ["--conversation", resume]
        note = f"（作業ディレクトリは {workspace}。相対パスはここから読む）\n\n"
        # -p は直後の語をプロンプトとして取るので、= で付ける
        return cmd + [f"-p={note}{prompt}"], None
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
    if cli == "claude":
        cmd = [
            "claude", "-p", "--output-format", "stream-json", "--verbose",
            "--permission-mode", "plan", "--tools", "Read,Grep,Glob",
            "--setting-sources", "user", "--strict-mcp-config",
        ]
        if model:
            cmd += ["--model", model]
        if resume:
            cmd += ["--resume", resume]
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
        getattr(self, f"_{self.cli}")(ev)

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

    def _claude(self, ev: dict) -> None:
        self.session = self.session or ev.get("session_id")
        if ev.get("type") == "result":
            self.answer = ev.get("result") or ""
            ok = ev.get("subtype") == "success" and not ev.get("is_error")
            self.done = "ok" if ok else "failed"


def stop(proc: subprocess.Popen) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(KILL_GRACE)
            return
        except subprocess.TimeoutExpired:
            continue


def run(args: argparse.Namespace) -> dict:
    out = Path(tempfile.mkdtemp(prefix="ask-peer-"))
    prompt = Path(args.prompt).read_text(encoding="utf-8")
    workspace = os.getcwd()
    cmd, stdin_text = build_command(args.cli, prompt, args.model, args.resume, workspace, args.read)
    cwd = workspace
    if args.cli == "agy":
        cwd = out / "cwd"
        cwd.mkdir()

    started = time.monotonic()
    # "x" で開く: 先に置かれたファイルやシンボリックリンクには書かない
    with open(out / "stderr.log", "x") as err, open(out / "events.jsonl", "x") as log:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=err,
            start_new_session=True,
            cwd=cwd,
            env=child_env(),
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
    with open(answer_path, "x", encoding="utf-8") as f:
        f.write(reader.answer)
    return {
        "status": status,
        "session": reader.session,
        "answer": str(answer_path),
        "dir": str(out),
        "seconds": round(time.monotonic() - started),
        "exit_code": proc.returncode,
    }


def install() -> None:
    """このファイルを固定パスにコピーし、codex と agy に許可を足す。何度実行しても同じ結果になる。"""
    src = Path(__file__).resolve()
    dest = INSTALL_DIR / "ask.py"
    if dest.exists() and src == dest.resolve():
        raise SystemExit("コピー先からは install できない。skill の scripts/ask.py から実行する")
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    print(f"コピーした: {dest}")

    codex_home = Path.home() / ".codex"
    if codex_home.is_dir():
        rules = codex_home / "rules" / "ask-peer.rules"
        rules.parent.mkdir(exist_ok=True)
        rules.write_text(
            "# ask-peer（skill の ask.py install が書く）\n"
            f'prefix_rule(pattern=["{PYTHON}", "-I", "{dest}"], decision="allow")\n',
            encoding="utf-8",
        )
        print(f"codex に許可を書いた: {rules}")

    settings = Path.home() / ".gemini" / "antigravity-cli" / "settings.json"
    if settings.parent.is_dir():
        data = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
        allow = data.setdefault("permissions", {}).setdefault("allow", [])
        entry = f"command({PYTHON} -I {dest})"
        if entry not in allow:
            allow.append(entry)
            settings.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"agy に許可を書いた: {settings}")


def main() -> None:
    if sys.argv[1:] == ["install"]:
        install()
        return
    if os.environ.get(ACTIVE_ENV):
        raise SystemExit("相談先の中からは相談できない")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cli", required=True, choices=["agy", "codex", "claude"])
    p.add_argument("--prompt", required=True, help="相談文のファイル")
    p.add_argument("--model")
    p.add_argument("--resume", help="続ける会話の ID（前回の結果の session）")
    p.add_argument("--idle", type=int, default=900, help="イベントが途絶えたとみなす秒数（既定 900）")
    p.add_argument(
        "--read", action="append", default=[], metavar="DIR",
        help="リポジトリの外で読ませるディレクトリ（複数回指定できる）",
    )
    args = p.parse_args()
    for name in ("model", "resume"):
        value = getattr(args, name)
        if value is not None and not SAFE_ARG.match(value):
            p.error(f"--{name} に使えない文字がある: {value!r}")
    # 許可は実体のパスで照らされる（/tmp は /private/tmp へのリンク）ので、正規化して渡す
    reads = []
    for value in args.read:
        path = os.path.realpath(value)
        if not os.path.isdir(path):
            p.error(f"--read のディレクトリが無い: {value!r}")
        reads.append(path)
    args.read = reads
    result = run(args)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
