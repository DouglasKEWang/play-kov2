"""A local, frame-checked pad bridge. Only a private game instance receives inputs."""
import argparse
from contextlib import suppress
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
from zipfile import BadZipFile

if __package__:
    from . import update
    from .fbarr import agent_game as game
else:
    import update
    from fbarr import agent_game as game


IDLE = 900
MAX_LOG_BYTES = 8 * 1024 * 1024
ERRORS = (ValueError, OSError, RuntimeError, BadZipFile, RecursionError)


def config_path():
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".config"))
    return base / "play-kov2" / "paths.json"


def _settings(roms, exe, *, need_exe=True):
    if not roms:
        roms = os.getenv("KOV2_ROMS")
    if not roms and os.getenv("KOV2_GAME_DIR"):
        roms = Path(os.environ["KOV2_GAME_DIR"]) / "Roms"
    exe = exe or os.getenv("KOV2_PGM_EXE")
    if (not roms or (need_exe and not exe)) and config_path().is_file():
        config = _read(config_path(), 8192)
        if (type(config) is not dict or set(config) != {"roms", "exe"} or
                any(type(s) is not str or not Path(s).is_absolute() for s in config.values())):
            raise ValueError("本机路径配置有误，请用 --roms 和 --exe 指定完整路径")
        roms = roms or config["roms"]
        exe = exe or config["exe"]
    if not roms:
        raise ValueError("请指定 --roms 或设置 KOV2_ROMS，也可使用 KOV2_GAME_DIR 下的 Roms")
    return Path(roms).resolve(), exe


def party_host(exe):
    """When not overridden, prefer the local host with all twelve motion slots."""
    if not exe and not os.getenv("KOV2_PGM_EXE"):
        sibling = config_path().parent / "v007-party-01" / "kov2pgm.exe"
        if sibling.is_file():
            return sibling
    return exe


def paths(roms, exe):
    folder, exe = _settings(roms, exe)
    for name in ("pgm.zip", "kov2nd.zip"):
        if not (folder / name).is_file():
            raise ValueError("本机缺少 " + name)
    return folder, game.pgm.verified_binary(exe)


def game_archive(roms):
    """The static table check needs no executable or BIOS."""
    folder, _ = _settings(roms, None, need_exe=False)
    path = folder / "kov2nd.zip"
    if not path.is_file():
        raise ValueError("本机缺少 kov2nd.zip")
    return path


def directory(session):
    if type(session) is not str or not re.fullmatch("[a-f0-9]{24}", session):
        raise ValueError("请用 open 返回的 session")
    d = Path(tempfile.gettempdir()) / ("play-kov2-" + session)
    if not d.is_dir() or d.is_symlink() or d.resolve().parent != Path(tempfile.gettempdir()).resolve():
        raise ValueError("未找到本机练习，检查会话号和当前用户")
    return d


def _write(path, value):
    tmp = path.with_suffix(".tmp")
    try:
        with tmp.open("x", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, separators=(",", ":"))
        tmp.replace(path)
    finally:
        with suppress(FileNotFoundError):
            tmp.unlink()


def _read(path, limit=MAX_LOG_BYTES):
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("记录超出上限")
    return json.loads(raw)


def _wait(d, file, timeout):
    deadline = time.monotonic() + timeout
    while not file.exists():
        if (d / "stopped.json").exists():
            raise RuntimeError("练习已结束或超过空闲时限")
        if time.monotonic() >= deadline:
            raise RuntimeError("等待本机会话超时。先 look 核对当前帧，不要重发动作")
        time.sleep(.04)
    result = _read(file)
    file.unlink()
    if "error" in result:
        raise RuntimeError(result["error"])
    return result


def receive(session, op, **kwargs):
    """Send to the one local process; no model API or network connection."""
    d = directory(session)
    if (d / "stopped.json").exists():
        raise RuntimeError("练习已结束")
    ticket = secrets.token_hex(10)
    request = d / ("in-" + ticket + ".json")
    _write(request, dict(op=op, **kwargs))
    return _wait(d, d / ("out-" + ticket + ".json"), 45)


def handle(g, log, req):
    if not isinstance(req, dict) or type(req.get("picture", False)) is not bool:
        raise ValueError("命令必须是本地协议对象")
    op = req.get("op")
    if op in ("close", "record") and set(req) == {"op"}:
        return {"closed": True} if op == "close" else log
    if op == "look" and set(req) <= {"op", "picture"}:
        return game.check_seats(game.observe(g), log["players"])
    if op == "sample" and set(req) == {"op"}:
        issue = game.opening_issue(g, log["players"])
        if issue:
            raise ValueError(issue)
        if len(log["moves"]) >= game.MAX_MOVES:
            raise ValueError("已到操作段数上限")
        return game.prompt_state(game.observe(g))
    local = op == "step" and {"at", "moves"} <= req.keys() <= {"op", "at", "moves", "picture"}
    if local or (op == "assist" and set(req) == {"op", "at", "moves"}):
        if len(log["moves"]) >= game.MAX_MOVES:
            raise ValueError("已到操作段数上限，请导出并关闭本局")
        action = game.apply if local else game.remote_move
        out = action(g, log["players"], req["at"], req["moves"])
        game.remember(log, req["moves"], out)
        return out
    raise ValueError("不支持这条本机练习命令")


def _picture(g, d):
    path = d / "current.png"
    tmp = d / "updating.png"
    tmp.write_bytes(g.png())
    tmp.replace(path)
    return str(path)


class Window:
    """Optional passive display. Only step advances the core."""
    def __init__(self):
        try:
            import tkinter as tk
            self.tk = tk
            self.root = tk.Tk()
        except (ImportError, RuntimeError) as exc:
            raise RuntimeError("无法启动 Tk 观战窗口，请省略 --watch") from exc
        except tk.TclError as exc:
            raise RuntimeError("无法显示观战窗口，请检查本机桌面") from exc
        self.root.title("群雄争霸 204 · 本地 AI 练习")
        self.root.configure(bg="#111823")
        self.root.resizable(False, False)
        self.scale = max(1, min(3, (self.root.winfo_screenwidth()-50)//448,
                                (self.root.winfo_screenheight()-145)//224))
        self.picture = tk.Label(self.root, bd=0)
        self.picture.pack()
        self.status = tk.Label(self.root, bg="#111823", fg="#f8dc8a", pady=8)
        self.status.pack()
        self.closed = False
        self.root.protocol("WM_DELETE_WINDOW", self.stop)
        self.root.bind("<Escape>", self.stop)

    def stop(self, event=None):
        self.closed = True
        self.root.destroy()

    def show(self, g):
        self.image = self.tk.PhotoImage(data=g.png(), format="png").zoom(self.scale)
        self.picture.configure(image=self.image)
        self.status.configure(text=f"第 {g.frame} 帧    ·    等待本地按键    ·    Esc 结束练习")
        self.root.update_idletasks()


def _host(args):
    d = directory(args.session)
    ready = d / "ready.json"
    started = False
    try:
        with game.pgm.PGM(args.roms, exe=args.exe) as g:
            state = game.opening(g, args.players)
            log = game.record(args.players, state)
            window = Window() if args.watch else None
            if window:
                window.show(g)
            if args.picture:
                state["picture"] = _picture(g, d)
            # Only after the selected route has passed every opening checkpoint.
            checked = dict(version="中国版 M204XX", mode="N 一般任务", combo="多人连段",
                           players=args.players, starting_frame=state["frame"])
            _write(ready, dict(session=args.session, opening_checked=checked, **state))
            started = True
            until = time.monotonic() + IDLE
            while time.monotonic() < until:
                if window:
                    window.root.update()
                    if window.closed:
                        return
                for path in sorted(d.glob("in-*.json")):
                    if not re.fullmatch(r"in-[a-f0-9]{20}\.json", path.name):
                        continue
                    req = None
                    try:
                        req = _read(path, 8192)
                        reply = handle(g, log, req)
                        if window and req.get("op") in ("step", "assist"):
                            window.show(g)
                        if req.get("picture"):
                            reply["picture"] = _picture(g, d)
                    except (ValueError, OSError, RecursionError) as exc:
                        reply = {"error": str(exc)}
                    path.unlink()
                    _write(d / ("out-" + path.name[3:]), reply)
                    if reply.get("closed"):
                        return
                    until = time.monotonic() + IDLE
                time.sleep(.04)
    except ERRORS as exc:
        if not started:
            _write(ready, {"error": str(exc)})
    finally:
        with suppress(FileNotFoundError):
            (d / "current.png").unlink()
        _write(d / "stopped.json", {"closed": True})


def launch(args):
    folder, exe = paths(args.roms, args.exe)
    session = secrets.token_hex(12)
    d = Path(tempfile.gettempdir()) / ("play-kov2-" + session)
    d.mkdir(mode=0o700)
    cmd = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "_host", session,
           "--players", str(args.players), "--roms", str(folder), "--exe", str(exe)]
    if args.picture:
        cmd.append("--picture")
    if args.watch:
        cmd.append("--watch")
    env = {k: v for k, v in os.environ.items() if not k.upper().endswith("_API_KEY")}
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True, env=env, start_new_session=os.name != "nt",
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return _wait(d, d / "ready.json", 150)


def parser():
    p = argparse.ArgumentParser(description="本机独立练习。无桌面输入、无网络、无模型密钥。", allow_abbrev=False)
    commands = p.add_subparsers(dest="cmd", required=True)
    for name in ("doctor", "configure", "open", "_host", "look", "step", "export", "verify", "close"):
        s = commands.add_parser(name, allow_abbrev=False)
        if name in ("look", "step", "close", "export", "_host"):
            s.add_argument("session")
        if name in ("doctor", "configure", "open", "_host", "verify"):
            s.add_argument("--roms", type=Path, required=name == "configure")
            s.add_argument("--exe", type=Path, required=name == "configure")
        if name in ("open", "_host"):
            s.add_argument("--watch", action="store_true", help="显示只读观战窗口。关闭窗口将结束这一局")
            s.add_argument("--players", type=int, default=2, choices=(2, 3, 4))
        if name in ("open", "_host", "look", "step"):
            s.add_argument("--picture", action="store_true", help="在本机会话目录写一张当前游戏画面")
        if name == "step":
            s.add_argument("--at", type=int, required=True, help="上次读到的 frame，过期拒绝")
            for i in range(1, 5):
                s.add_argument(f"--p{i}", help="按时间顺序填数字方向和 ABCD，例如 2 3 6A:4")
        if name in ("export", "verify"):
            s.add_argument("file", type=Path)
    return p


def execute(args):
    if args.cmd == "configure":
        folder, host = paths(args.roms, args.exe)
        cfg = config_path()
        settings = {"roms": str(folder), "exe": str(host)}
        cfg.parent.mkdir(parents=True, exist_ok=True)
        if cfg.exists():
            if _read(cfg, 8192) != settings:
                raise ValueError("已保留原有路径设置。临时切换请传 --roms 与 --exe")
        else:
            with cfg.open("x", encoding="utf-8") as out:
                json.dump(settings, out, ensure_ascii=False)
        return {"configured": True, "location": str(cfg)}
    if args.cmd == "doctor":
        version = update.verified_version()
        preview = game.timeline({"1": "2 3 6A", "2": "2 8A"}, 2)
        try:
            paths(args.roms, args.exe)
        except ERRORS as exc:
            return {"skill_version": version, "timeline_ok": bool(preview), "ready": False, "reason": str(exc),
                    "guide": "scripts/fbarr/README.md"}
        return {"skill_version": version, "timeline_ok": bool(preview), "ready": True,
                "next": "open 会从零启动并逐处核对开场画面"}
    if args.cmd == "open":
        return launch(args)
    if args.cmd == "verify":
        log = _read(args.file)
        game.validate(log)
        folder, exe = paths(args.roms, args.exe)
        with game.pgm.PGM(folder, exe=exe) as g:
            return game.replay(g, log)
    if args.cmd == "export":
        log = receive(args.session, "record")
        game.validate(log)
        with args.file.open("x", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, separators=(",", ":"))
        return {"saved": len(log["moves"]), "file": str(args.file)}
    if args.cmd == "look":
        return receive(args.session, "look", picture=args.picture)
    if args.cmd == "step":
        moves = {str(i): getattr(args, f"p{i}") for i in range(1, 5) if getattr(args, f"p{i}") is not None}
        game.timeline(moves, 4)
        return receive(args.session, "step", at=args.at, moves=moves, picture=args.picture)
    if args.cmd == "close":
        return receive(args.session, "close")
    if args.cmd == "_host":
        _host(args)
        return {"closed": True}
    raise ValueError("未识别命令")


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = execute(args)
    except ERRORS as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
