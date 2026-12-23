"""Check staged skill files or refresh their content marker. No network, staging or commits."""
import argparse
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
SUBDIR = "skills/play-kov2"
sys.path.insert(0, str(REPO / SUBDIR / "scripts"))
import update


def staged(repo):
    """Read regular Git entries. Compare raw bytes so checkout and archive must agree."""
    raw = subprocess.check_output(["git", "ls-files", "-s", "-z", "--", SUBDIR], cwd=repo)
    result = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        meta, path = record.decode("utf-8").split("\t", 1)
        mode, oid, stage = meta.split()
        name = path.removeprefix(SUBDIR + "/")
        if (mode not in ("100644", "100755") or stage != "0" or not update.safe_name(name)
                or name in result):
            raise ValueError("暂存区含不支持的文件、链接或合并冲突")
        result[name] = oid
    return result


def prepare(repo, write=False):
    root = repo / SUBDIR
    files = update.local(root)
    entries = staged(repo)
    if entries.keys() != files.keys() or update.MARK not in files:
        raise ValueError("请核对新文件、删除和本地笔记。仅暂存要发布的技能内容")
    paths = "".join(SUBDIR + "/" + name + "\n" for name in entries)
    hashes = subprocess.check_output(["git", "hash-object", "--no-filters", "--stdin-paths"],
                                     input=paths.encode("ascii"), cwd=repo).decode("ascii").splitlines()
    if hashes != list(entries.values()):
        raise ValueError("技能目录与暂存区不同。先核对改动、行尾和暂存内容")
    marker = update.stamp(files)
    candidate = {**files, update.MARK: marker}
    if (not update.valid(candidate) or len({n.lower() for n in files}) != len(files)
            or len(marker) + sum(len(v) for k, v in files.items() if k != update.MARK) > update.MAX):
        raise ValueError("技能目录不满足更新包要求")
    changed = marker != files[update.MARK]
    if changed and not write:
        raise ValueError("技能内容已改变，核对后加 --write 刷新版本记录")
    if changed:
        update.replace_one(root / update.MARK, files[update.MARK], marker)
    return update.digest(files)[:12], changed


def main(argv=None):
    p = argparse.ArgumentParser(description="维护者检查已暂存的技能文件。默认不写入。", allow_abbrev=False)
    p.add_argument("--write", action="store_true", help="只重算 assets/version.json，不暂存、不提交")
    args = p.parse_args(argv)
    try:
        fingerprint, changed = prepare(REPO, args.write)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))
    print(fingerprint, "版本已刷新，请暂存版本文件后再次检查" if changed else "技能和暂存区核对通过")


if __name__ == "__main__":
    main()
