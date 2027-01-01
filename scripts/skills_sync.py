"""このリポジトリの APM 展開物を比較し、検証済みのコピーだけを反映する。"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TARGETS = (Path(".agents/skills"), Path(".claude/skills"))
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
PROTECTED = shutil.ignore_patterns(".env", ".env.*", "*.key", "*.pem")


def inventory(directory):
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError(f"通常のディレクトリではありません: {directory}")
    files = {}
    for path in directory.rglob("*"):
        rel = path.relative_to(directory)
        if IGNORE("", rel.parts):
            continue
        if path.is_symlink() or PROTECTED("", rel.parts):
            raise ValueError(f"リンクまたは保護対象を含むため中止しました: {directory}")
        if path.is_file():
            files[rel] = path.read_bytes()
    return files


def check(source, root):
    expected = inventory(source)
    if not any(len(path.parts) == 2 and path.name == "SKILL.md" for path in expected):
        raise ValueError(f"skill がありません: {source}")
    ok = True
    for target in TARGETS:
        actual = inventory(root / target)
        for label, paths in (
            ("未展開", expected.keys() - actual.keys()),
            ("余分", actual.keys() - expected.keys()),
            ("差分", {p for p in expected.keys() & actual.keys() if expected[p] != actual[p]}),
        ):
            if not paths:
                continue
            names = sorted({p.parts[0] for p in paths})
            print(f"{target} {label} ({len(names)}): {', '.join(names)}")
            ok = False
    return ok


def publish(root, staged, backup):
    # 2 か所目で失敗したときも逆順で戻す。復旧できない場合は退避先を残す。
    moved = []
    try:
        for target in TARGETS:
            dest = root / target
            dest.parent.mkdir(exist_ok=True)
            if dest.exists():
                saved = backup / target.parent
                dest.rename(saved)
                moved.append((saved, dest))
            (staged / target).rename(dest)
            moved.append((dest, staged / target))
    except BaseException:
        for current, original in reversed(moved):
            current.rename(original)
        raise


def sync(root):
    if not shutil.which("apm"):
        raise ValueError("APM が見つかりません。mise install で固定版を導入してください")
    if (root / "apm.yml").is_symlink():
        raise ValueError("apm.yml がリンクのため中止しました")
    for name in ("skills", "rules"):
        inventory(root / name)
    for target in TARGETS:
        inventory(root / target)
    # 同じファイルシステム内で rename できるよう、Git 管理外の .local/ に置く。
    local = root / ".local"
    if local.is_symlink():
        raise ValueError(f"作業先がリンクです: {local}")
    local.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=local, prefix="apm-") as tmp:
        package = Path(tmp) / "twin-soul"
        package.mkdir()
        shutil.copy2(root / "apm.yml", package)
        for name in ("skills", "rules"):
            shutil.copytree(root / name, package / name, ignore=IGNORE, symlinks=True)
        consumer = Path(tmp) / "consumer"
        consumer.mkdir()
        (consumer / "apm.yml").write_text(
            "name: sync-skills\nversion: 1.0.0\ndependencies:\n  apm:\n"
            f"    - {json.dumps(str(package))}\n", encoding="utf-8"
        )
        subprocess.run(["apm", "install", "--target", "cursor,claude", "--no-policy"],
                       cwd=consumer, check=True)
        subprocess.run(["apm", "audit", "--ci", "--no-policy"], cwd=consumer, check=True)
        if not check(root / "skills", consumer):
            raise ValueError("APM の展開内容が一致しないため同期を中止しました")
        backup = Path(tempfile.mkdtemp(dir=local, prefix="skills-backup-"))
        try:
            publish(root, consumer, backup)
        except BaseException:
            print(f"同期失敗。退避先を確認してください: {backup}", file=sys.stderr)
            raise
        shutil.rmtree(backup)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="APM を実行せず差分だけ確認する")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for target in TARGETS:
        if (root / target.parent).is_symlink():
            raise ValueError(f"展開先がリンクです: {target}")
    if not args.check:
        sync(root)
    if not check(root / "skills", root):
        return 1
    print("両方の展開先が skills/ と一致しています")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
