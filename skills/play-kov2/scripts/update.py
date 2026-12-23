"""检查或手动更新独立安装的 play-kov2。仅标准库，不运行下载的程序。"""
import argparse
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.request import build_opener, HTTPRedirectHandler, Request
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as ZlibError

ROOT = Path(__file__).resolve().parents[1]
URL = "https://codeload.github.com/DouglasKEWang/play-kov2/zip/refs/heads/main"
MARK = "assets/version.json"
# 首次提供更新工具前，两个公开版本尚无版本文件。只认整份内容完全一致的安装。
LEGACY = {
    "c08b341abbe152fa9686e6956dd65f5cf018ea825a42ecda3ed3426cae1a4379": "508a4fe",
    "42681dce122cb3edef24d9134d9b28fec035ff107ec77e11b38abfa80328c318": "027848e",
}
MAX = 16 * 1024 * 1024
MAX_FILE = 2 * 1024 * 1024
EXTENSIONS = {".py", ".md", ".json", ".key", ".lua", ".cpp", ".yaml", ".html", ".h"}


def digest(files):
    """按路径和原始字节算整包指纹。保留键位文件的行尾。"""
    h = hashlib.sha256()
    for name, data in sorted(files.items()):
        if name != MARK:
            h.update(name.encode("utf8") + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def stamp(files):
    return (json.dumps({"sha256": digest(files)}, indent=2) + "\n").encode("ascii")


def valid(files):
    if not {"SKILL.md", "scripts/play.py", "references/local-agents.md"} <= files.keys():
        return False
    if MARK not in files:
        return digest(files) in LEGACY
    return "scripts/update.py" in files and files[MARK] == stamp(files)


def safe_name(name):
    parts = name.split("/")
    if (parts[0] not in ("scripts", "references", "agents", "assets") and name != "SKILL.md"
            or Path(name).suffix not in EXTENSIONS or len(name) > 160):
        return False
    for part in parts:
        if (not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", part) or part.endswith(".")
                or re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", part.split(".")[0], re.I)):
            return False
    return True


def linked(path):
    return path.is_symlink() or (getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def local(root):
    if linked(root) or not root.is_dir() or not (root / "SKILL.md").is_file():
        raise ValueError("请指定实际的技能目录，不能是链接或联接")
    result = {}
    total = 0
    # 不递归跟随目录链接。普通 Python 生成的字节码不参与比较，也不删除。
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            if linked(path):
                raise ValueError(f"检测到链接，保留原目录 {name}")
            if path.is_dir():
                if path.name == ".git":
                    raise ValueError("请指定含 SKILL.md 的目录，Git 仓库由 Git 更新")
                pending.append(path)
                continue
            if path.parent.name == "__pycache__" and path.suffix == ".pyc":
                continue
            if not safe_name(name) or not path.is_file() or path.stat().st_size > MAX_FILE:
                raise ValueError(f"有额外文件或文件过大，保留原目录 {name}")
            result[name] = path.read_bytes()
            total += len(result[name])
            if total > MAX or len(result) > 1000:
                raise ValueError("目录超出技能包范围，保留原目录")
    return result


def verified_version(root=ROOT):
    """A local-only release ID for reports. Never attach paths or unverified file digests."""
    try:
        files = local(root)
        return digest(files)[:12] if valid(files) else None
    except (ValueError, OSError):
        return None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(package):
    if package is not None:
        with package.open("rb") as f:
            body = f.read(MAX + 1)
    else:
        req = Request(URL, headers={"User-Agent": "play-kov2-version-check"})
        with build_opener(NoRedirect).open(req, timeout=30) as f:
            body = f.read(MAX + 1)
    if len(body) > MAX:
        raise ValueError("技能包超出大小限制")
    return unpack(body, official=package is None)


def unpack(body, *, official):
    """只解读技能内的普通文本文件。忽略仓库根目录，绝不使用 extractall。"""
    files, names = {}, set()
    with ZipFile(BytesIO(body)) as z:
        prefix = "play-kov2-main/skills/play-kov2/"
        commit = ""
        if official or any(i.filename.startswith(prefix) for i in z.infolist()):
            if not re.fullmatch(rb"[a-f0-9]{40}", z.comment):
                raise ValueError("缺少 GitHub 提交号")
            commit = z.comment.decode("ascii")
        else:
            prefix = "play-kov2/"
        total = 0
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith(prefix):
                continue
            name = item.filename[len(prefix):]
            total += item.file_size
            if (not safe_name(name) or name.lower() in names or len(names) >= 1000
                    or total > MAX or item.file_size > MAX_FILE or item.flag_bits & 1
                    or item.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                    or stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError("包内有异常路径、文件类型、大小或重名文件")
            names.add(name.lower())
            files[name] = z.read(item)
    if not valid(files) or (official and MARK not in files):
        raise ValueError("包内容与版本记录不一致，请保留当前版本")
    return files, commit


def replace_one(path, old, new):
    if path.exists() or path.is_symlink():
        if linked(path) or old is None or path.read_bytes() != old:
            raise ValueError(f"更新途中本地文件有变化，未覆盖 {path.name}")
    elif old is not None:
        raise ValueError(f"更新途中本地文件已移动 {path.name}")
    if new is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(new)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def install(root, old, new):
    root = root.absolute()
    if any((p / ".git").exists() for p in (root, *root.parents)):
        raise ValueError("Git 工作区请回仓库根目录使用 git pull --ff-only origin main")
    if (not valid(old) or not valid(new) or any(not safe_name(name) for name in new)
            or local(root) != old):
        raise ValueError("安装内容有改动或不是已知版本。请另装到空目录并手工合并")
    if old == new:
        return None
    with tempfile.NamedTemporaryFile(dir=root.parent, prefix="play-kov2-backup-",
                                     suffix=".zip", delete=False) as tmp:
        backup = Path(tmp.name)
        with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
            for name, data in sorted(old.items()):
                z.writestr("play-kov2/" + name, data)
    if fetch(backup)[0] != old:
        raise ValueError("备份校验失败，未更新")
    done = []
    try:
        for name in sorted(old.keys() | new.keys(), key=lambda n: (n == MARK, n)):
            if new.get(name) != old.get(name):
                replace_one(root / name, old.get(name), new.get(name))
                done.append(name)
        if local(root) != new:
            raise ValueError("更新结果不一致")
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as exc:
        failures = []
        for name in reversed(done):
            try:
                replace_one(root / name, new.get(name), old.get(name))
            except (ValueError, OSError):
                failures.append(name)
        status = "待手工恢复 " + ", ".join(failures) if failures else "已回退本次写入"
        raise RuntimeError(f"{exc}。{status}。备份在 {backup}") from exc
    return backup


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只比较公开 main 和本机，默认")
    mode.add_argument("--local", action="store_true", help="只看本机版本，不联网")
    mode.add_argument("--apply", action="store_true", help="先备份再更新，勿在练习中执行")
    p.add_argument("--package", type=Path, help="使用本人信任的技能 ZIP 或本工具备份，不联网")
    p.add_argument("--target", type=Path, default=ROOT, help="指定已安装的独立技能目录")
    p.add_argument("--expect", help="限定本次检查得到的目标指纹前 12 位")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if a.local and (a.package or a.expect):
        p.error("--local 只读取本机安装")
    try:
        old = local(a.target)
        info = dict(local=digest(old)[:12], clean=valid(old))
        if not a.local:
            new, commit = fetch(a.package)
            info.update(target=digest(new)[:12], commit=commit, changed=old != new)
            if a.expect and a.expect != info["target"]:
                p.error("目标版本已变化，请重新检查")
            if a.apply:
                saved = install(a.target, old, new)
                info.update(backup=str(saved) if saved else None, installed=info["target"])
    except (ValueError, OSError, RuntimeError, BadZipFile, ZlibError, EOFError) as exc:
        p.error(str(exc))
    if a.json:
        print(json.dumps(info, ensure_ascii=False))
    else:
        print("本机", info["local"], "校验通过" if info["clean"] else "有本地改动或版本未知，勿覆盖")
        if not a.local:
            print("目标", info["target"], info["commit"] or "本地 ZIP")
            if info.get("backup"):
                print("已更新。重新读取 SKILL.md，备份在", info["backup"])
            else:
                print("有差异，尚未更新" if info["changed"] else "内容一致")
    return 0 if info["clean"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
