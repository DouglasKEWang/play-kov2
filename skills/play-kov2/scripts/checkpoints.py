"""Capture private China 204 practice files from a finished run, or review a scene."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zlib import crc32

if __package__:
    from . import play
    from .fbarr import kov2_state, live_pack, live_view, pgm
else:
    import play
    from fbarr import kov2_state, live_pack, live_view, pgm


def inputs(path):
    pads = []
    with path.open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            end, n, a, b = (int(row[k]) for k in ("frame", "frames", "p1", "p2"))
            if end != len(pads) + n or not 1 <= n <= 60 or end > 360000:
                raise ValueError("按键日志有缺口或超过 360000 帧")
            pads.extend([(pgm.keymask(a), pgm.keymask(b))] * n)
    return pads


def observation(s, slots):
    """Read extra evidence for a trial without changing the saved signature format."""
    bosses = [dict(b) for b in (s.get("boss"), s.get("second_boss")) if b]
    # Only the opening encounter has a verified body mapping here. Never
    # infer that another boss, or a second bar, uses the same combat slot.
    body = slots.get(28, {})
    if (s["chapter"] == 1 and len(bosses) == 1 and bosses[0]["name"] == "夏侯惇"
            and body.get("role") == 29 and type(body.get("hp")) is int):
        bosses[0]["battle_hp"] = body["hp"]
    drops = []
    for item in s.get("drops") or []:
        drop = {k: item.get(k) for k in ("kind", "item_id", "center_x", "lane_y")}
        drop["name"] = live_pack.NAMES.get(drop["item_id"])
        drops.append(drop)
    return dict(bosses=bosses, drops=drops, hit_labels=s.get("hit_labels", []),
                camera=s.get("camera"), timer_hint=s.get("timer_hint"), prompt=s.get("prompt"),
                fire_sites=[{k: item.get(k) for k in ("point", "burning")}
                            for item in s.get("fire_sites") or []])


def signature(g, *, battle=True, details=False):
    s = kov2_state.read_ram(g.ram())
    roster = {}
    for i, p in s["players"].items():
        roster[str(i)] = {key: p.get(key) for key in (
            "character_id", "hp_pixels", "lives_with_current", "gauge_full", "score",
            "weapon_id_hint", "item_candidates", "spent_seals", "inventory_slot_count")}
    result = dict(frame=g.frame, crc=f"{crc32(g.screen()):08x}", chapter=s["chapter"],
                  phase=s["phase_byte"], section=s["section_signal"], players=roster)
    if battle:
        # The drawn health bar can take several frames to catch up with a hit.
        slots = g.combat() if s["chapter"] and g.frame >= 4479 else {}
        result["battle_hp"] = {str(i): slots[35+i]["hp"] for i in s["players"] if 35+i in slots}
        if details:
            result["scene"] = observation(s, slots)
    return result


def advance(g, pads, end):
    if not g.frame <= end <= len(pads):
        raise ValueError("指定帧不在日志中")
    while g.frame < end:
        start = g.frame
        pair = pads[start]
        stop = start + 1
        while stop < end and stop - start < 600 and pads[stop] == pair:
            stop += 1
        g.step(stop - start, *pair)


def capture(g, run, folder, points, *, base=None, progress=None):
    """Use a second cold boot. Never interrupt the live game's audio or timing."""
    pads = inputs(run / "inputs.csv")
    if (not points or g.frame or not g.practice_files or min(points) < 1856
            or max(points) > len(pads) or any(not name.strip() for name in points.values())):
        raise ValueError("需要新版前端、新实例及从模式页到本局结束之间的帧")
    checks = {int(f): h for f, h, _ in csv.reader((run / "checks.csv").read_text("ascii").splitlines())
              if 1856 <= int(f) <= len(pads)}
    if 1856 not in checks or 1916 not in checks:
        raise ValueError("缺少开场画面校验")
    if base is not None:
        # A published fork may share a very long opening with an already
        # verified main line. Require identical inputs and the new route's
        # original picture at the boundary before using the shorter path.
        source, at = base
        if at not in checks or at > min(points) - 8:
            raise ValueError("分路起点缺少校验或离首个快照太近")
        previous = restore(g, source, at)
        if previous[:at] != pads[:at] or f"{crc32(g.screen()):08x}" != checks[at]:
            raise ValueError("分路前的输入或画面与主线不符")
        checks = {f: h for f, h in checks.items() if f >= at}
    folder = folder.resolve()
    if folder.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("请在技能包之外保存")
    folder.mkdir(parents=True, exist_ok=False)
    log = (run / "inputs.csv").read_bytes()
    (folder / "inputs.csv").write_bytes(log)
    scenes = {}
    # First rendered frame after a native load may still use the preceding
    # palette. Reapply the original eight inputs before exposing the scene.
    anchors = {f - 8: f for f in points}
    tails = {f: min(f + 45, len(pads)) for f in points}
    ends = {}
    for start, end in tails.items():
        ends.setdefault(end, []).append(start)
    for at in sorted(set(checks) | set(anchors) | set(points) | set(ends)):
        advance(g, pads, at)
        if at in checks and f"{crc32(g.screen()):08x}" != checks[at]:
            raise ValueError(f"原局画面不符 F{at}，停止生成快照")
        if at in anchors:
            g.save_practice(folder / f"{anchors[at]}.kovsave")
        if at in points:
            scenes[str(at)] = dict(name=points[at], at=signature(g))
            g.snap(folder / f"{at}.png")
            if progress:
                progress(at, len(scenes))
        if at in ends:
            after = signature(g)
            for start in ends[at]:
                scenes[str(start)]["after"] = after
    manifest = dict(format=2, inputs_sha256=hashlib.sha256(log).hexdigest(), scenes=scenes)
    (folder / "index.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), "utf-8")
    return manifest


def open_set(folder):
    manifest = json.loads((folder / "index.json").read_text("utf-8"))
    if hashlib.sha256((folder / "inputs.csv").read_bytes()).hexdigest() != manifest["inputs_sha256"]:
        raise ValueError("本机快照按键日志不匹配")
    scenes, pads = manifest["scenes"], inputs(folder / "inputs.csv")
    if not scenes or manifest.get("format", 1) not in (1, 2):
        raise ValueError("空快照或不支持的索引版本")
    for key, scene in scenes.items():
        f = int(key)
        if (manifest.get("format") == 2 and
                not all("battle_hp" in scene[k] for k in ("at", "after"))):
            raise ValueError("缺少实血记录")
        if (key != str(f) or not 1856 <= f <= len(pads) or scene["at"]["frame"] != f
                or scene["after"]["frame"] != min(f + 45, len(pads))):
            raise ValueError("快照索引与回放帧数不符")
    return scenes, pads


def restore(g, folder, frame, *, dataset=None):
    """Return the original action list at a verified branch point, before its next input."""
    scenes, pads = dataset or open_set(folder)
    if type(frame) is not int or str(frame) not in scenes:
        raise ValueError("帧号不在快照索引中")
    g.load_practice(folder / f"{frame}.kovsave")
    if g.frame != frame - 8:
        raise ValueError("快照起点与索引不符")
    advance(g, pads, frame)
    expected = scenes[str(frame)]["at"]
    if signature(g, battle="battle_hp" in expected) != expected:
        raise ValueError(f"恢复后画面或状态不符 F{frame}")
    return pads


def seek(g, folder, frame, *, dataset=None):
    """Restore the closest verified predecessor, then run original inputs to frame."""
    dataset = dataset or open_set(folder)
    if type(frame) is not int or not 0 <= frame <= len(dataset[1]):
        raise ValueError("帧号超出原局记录")
    start = max((int(key) for key in dataset[0] if int(key) <= frame), default=None)
    if start is None:
        raise ValueError("指定时间早于第一个快照")
    pads = restore(g, folder, start, dataset=dataset)
    advance(g, pads, frame)
    return pads


def verify(g, folder, frame, *, dataset=None):
    dataset = dataset or open_set(folder)
    pads = restore(g, folder, frame, dataset=dataset)
    expected = dataset[0][str(frame)]["after"]
    advance(g, pads, expected["frame"])
    if signature(g, battle="battle_hp" in expected) != expected:
        raise ValueError(f"恢复后继续操作不符 F{frame}")


def actions(steps):
    def key(value):
        return None if value == "=" else pgm.keymask(value)

    result = []
    for step in steps:
        n, one, two = step.split()
        if not 1 <= int(n) <= 600:
            raise ValueError("每步需 1 至 600 帧")
        result.append((int(n), key(one), key(two)))
    return result


def branch(g, folder, frame, steps, *, between=False, compare=False):
    """Try ordinary arcade inputs from a verified snapshot. Leave the source intact."""
    moves = actions(steps)
    dataset = open_set(folder)
    load = seek if between else restore
    end = frame
    for n, a, b in moves:
        end += n
        if end > len(dataset[1]) and (a is None or b is None):
            raise ValueError("沿用原按键的帧超出原局记录")
    pads = load(g, folder, frame, dataset=dataset)
    result = dict(practice=True, start=signature(g, details=compare))
    if compare:
        if end <= len(pads):
            advance(g, pads, end)
            result["recorded"] = signature(g, details=True)
            load(g, folder, frame, dataset=dataset)
        else:
            result["recorded"] = None
            result["note"] = "分支超过原局末帧，没有同帧对照"
    for n, a, b in moves:
        if a is not None and b is not None:
            g.step(n, a, b)
        else:
            for one, two in pads[g.frame:g.frame + n]:
                g.step(1, one if a is None else a, two if b is None else b)
    result["end"] = signature(g, details=compare)
    return result


def show(g, pads, name, frames, view):
    # Show the exact requested frame first, including the final observation
    # of a run. Holding a still never advances the game or invents input.
    first = g.frame
    still = g.screen()
    for _ in range(min(frames, 120) if first == len(pads) else 1):
        label = f"{name} F{first}"
        if not view.pump(label):
            return
        view.present(still, bytes(pgm.PCM_BYTES), label)
    for pair in pads[first:first + frames - 1]:
        label = f"{name} F{g.frame + 1}"
        if not view.pump(label):
            return
        view.present(*g.step_av(*pair), label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="本地快照目录")
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", type=Path, help="从完整实战目录复现到新目录")
    mode.add_argument("--verify", action="store_true", help="逐个恢复并复验后续输入")
    mode.add_argument("--show", type=int, help="从指定帧开始观看，Esc 退出")
    mode.add_argument("--branch", type=int, help="从指定帧另试按键，只输出前后状态")
    parser.add_argument("--step", action="append", default=[], help="帧数 1P按键 2P按键，= 沿用该席原输入")
    parser.add_argument("--compare", action="store_true", help="对照同一时段的原按键，附首领、掉落和连击")
    parser.add_argument("--snap", type=Path, help="保存分支末帧到新的本地 PNG 文件")
    parser.add_argument("--point", action="append", default=[], help="帧号=场景名称，可重复")
    parser.add_argument("--frames", type=int, default=600)
    parser.add_argument("--seek", action="store_true", help="允许从前一个快照按原输入推进到中间帧")
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames 需要正数")
    if args.seek and args.branch is None and args.show is None:
        parser.error("--seek 仅用于 --branch 或 --show")
    if args.compare and args.branch is None:
        parser.error("--compare 仅用于 --branch")
    if (args.branch is None) != (not args.step) or (args.snap and args.branch is None):
        parser.error("请配对使用 --branch 和 --step，仅分支可加 --snap")
    if args.snap and (args.snap.suffix.lower() != ".png" or
                      args.snap.resolve().is_relative_to(Path(__file__).resolve().parents[1])):
        parser.error("请在技能包外指定新的 .png 文件")
    if bool(args.point) != bool(args.capture):
        parser.error("请配对使用 --capture 和 --point")
    if not (args.capture or args.verify or args.show is not None or args.branch is not None):
        for frame, row in open_set(args.folder)[0].items():
            print(frame, row["name"])
        return
    roms, exe = play.paths(args.roms, args.exe)
    if args.branch is not None:
        with pgm.PGM(roms, exe=exe) as g:
            result = branch(g, args.folder, args.branch, args.step, between=args.seek,
                            compare=args.compare)
            if args.snap:
                g.snap(args.snap)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.capture:
        points = {int(key): name for key, name in (v.split("=", 1) for v in args.point)}
        if len(points) != len(args.point):
            parser.error("快照帧号不能重复")
        with pgm.PGM(roms, exe=exe) as g:
            capture(g, args.capture, args.folder, points)
    dataset = open_set(args.folder)
    scenes = dataset[0]
    if args.show is not None:
        with pgm.PGM(roms, exe=exe) as g:
            load = seek if args.seek else restore
            pads = load(g, args.folder, args.show, dataset=dataset)
            name = scenes.get(str(args.show), {}).get("name", "快照间回放")
            with live_view.View(2, sound=g.frame < len(pads), lineup="练习回放 · " + name) as view:
                show(g, pads, name, args.frames, view)
        return
    with pgm.PGM(roms, exe=exe) as g:
        for frame in scenes:
            verify(g, args.folder, int(frame), dataset=dataset)
            print(frame, scenes[frame]["name"], "通过", flush=True)


if __name__ == "__main__":
    main()
