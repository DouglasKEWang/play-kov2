"""大陆 204 武将对战。单席八组，逐场挑战一名或两名首领。"""

import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import sys

if __package__:
    from . import arena_select, challenge, live, play, spar, update
    from .fbarr import boss_guard, kov2_state, live_view, pgm, reactions, selection
    from .fbarr.arena_battle import Battle, readings
    from .fbarr.arena_gear import enrich
    from .fbarr.arena_balance import Balance
else:
    import arena_select
    import challenge
    import live
    import play
    import spar
    import update
    from fbarr import boss_guard, kov2_state, live_view, pgm, reactions, selection
    from fbarr.arena_battle import Battle, readings
    from fbarr.arena_gear import enrich
    from fbarr.arena_balance import Balance


CHOICES = {boss_guard.NAMES[r]: r for group in boss_guard.GRID for r in group}


class Seat(spar.Screen):
    """Count title inputs separately from ordinary movement or missing frames."""

    starts = 0

    def step(self, duration, *keys):
        if any(pgm.keymask(k) for k in keys[1:]):
            raise ValueError("只允许一人进入")
        key = pgm.keymask(keys[0]) if keys else 0
        if duration and key & pgm.START and not self.last_key & pgm.START:
            self.starts += 1
        if duration and key & pgm.COIN and not self.last_key & pgm.COIN and self.credits:
            raise ValueError("本局不能再投币")
        return super().step(duration, *keys)


def injury():
    return dict(
        start=None, at_ko=None, finish=None, events=0, lost=0, post_events=0, post_lost=0, recovered=0
    )


def observe_health(record, state, body, portrait, role, frame, ended, settled):
    # Surviving troops and projectiles can still hit during collection.
    # Stop at the confirmed award. Do not count the next round's entry bonus.
    player = (state.get("players") or {}).get(1) or {}
    hp = body.get("hp")
    if (
        state.get("transition")
        or state.get("chapter_signal") != 8
        or type(player.get("character_id")) is not int
        or player["character_id"] != portrait
        or body.get("role") != role
        or body.get("form") != role
        or type(hp) is not int
        or not 0 <= hp <= 128
        or (settled is not None and frame > settled)
    ):
        return
    before = record["finish"]
    if before is None:
        record["start"] = hp
    elif before > hp:
        record["events"] += 1
        record["lost"] += before - hp
        if ended is not None and frame > ended:
            record["post_events"] += 1
            record["post_lost"] += before - hp
    elif hp > before:
        record["recovered"] += hp - before
    record["finish"] = hp
    if ended == frame:
        record["at_ko"] = hp


def drive(game, view, session, limit):
    out, stats = session
    screen = Seat(game, view, mission=True)
    portrait = stats["portrait"]
    role = reactions.PLAYER_ROLES[portrait]
    order = [r for group in stats["pairs"] for r in group]
    try:
        plan = arena_select.select(screen, stats["name"], stats["double"], order)
        if (screen.credits, screen.starts, plan["player"], len(plan["checks"])) != (1, 2, portrait, 3):
            raise RuntimeError("核对投币、标题开始键、1P 角色和三条选人密令失败")
        stats.update(
            credits=screen.credits,
            starts=screen.starts,
            codes=selection.ITEMS,
            opening=game.frame,
            plan=plan,
            initial=None,
        )
        battle = Battle(plan["pairs"], portrait, role)
        stalled = spar.StalledAttack()
        state_label = None
        accounts = []
        injuries = []
        while True:
            f = game.frame
            ram = game.ram()
            state = kov2_state.read_ram(ram, sprites=True)
            combat, motion = game.combat(), game.party_motion()
            state = enrich(ram, state, combat)
            player = (state.get("players") or {}).get(1) or {}
            body = combat.get(36) or {}
            key, label, cue, _, group, evidence = battle.step(
                f, state, combat, motion, game.screen, ram=ram
            )
            ready = (
                battle.first
                and body.get("hp") == 128
                and player.get("gauge_full") == 5
                and player.get("lives_with_current") == 1
                and player.get("character_id") == portrait
                and body.get("role") == role
                and body.get("form") == role
            )
            if stats["initial"] is None:
                if ready:
                    stats["initial"] = f
                elif (key or group) and not battle.reason:
                    raise RuntimeError("未确认开场人物、一条命、满血和五格气，已停止")
            if (
                game.frame != f
                or type(key) is not int
                or not 0 <= key < 1024
                or key & (pgm.COIN | pgm.START)
            ):
                raise RuntimeError("战斗期间出现无效采样或无效按键")
            if evidence.get("start"):
                accounts.append(Balance(tuple(battle.schedule.current.initial.values())))
                injuries.append(injury())
            if not battle.reason and stalled.observe(f, state, combat, motion):
                stats["stalled_attack"] = stalled.evidence(state)
                label = battle.reason = stalled.reason
            final = bool(battle.reason or f >= limit)
            if not final:
                try:
                    screen.tick((key,), label)
                except spar.Closed:
                    key = 0
                    label = battle.reason = "窗口关闭"
                    final = True
                else:
                    stats["actions"][label] += 1
            if accounts and battle.no_input is None:
                done = battle.schedule.current.end is not None
                # The last frame is observed but never sent to the emulator.
                accounts[-1].observe(
                    f, state, combat, 0 if final else key, receipts=battle.bags[-1].receipts, post=done
                )
                tally = battle.points.latest
                observe_health(
                    injuries[-1],
                    state,
                    body,
                    portrait,
                    role,
                    f,
                    battle.schedule.current.end,
                    tally.settled if tally else None,
                )
            if out is not None and (final or label != state_label or evidence.keys() - {"assigned_slot"}):
                row = dict(
                    frame=f,
                    group=group,
                    hp=body.get("hp"),
                    bars=player.get("gauge_full"),
                    score=player.get("score"),
                    intent=label,
                    marks=evidence,
                    shown=cue,
                    buttons=None if final else key,
                )
                print(json.dumps(row, ensure_ascii=False), file=out)
            if final:
                result = battle.result()
                result["opening_fighter"] = result.pop("started")
                stats.update(result, inventory=[a.report() for a in accounts], health=injuries)
                stats["reconciled"] = bool(accounts and all(r["consistent"] for r in stats["inventory"]))
                stats["verified"] = bool(
                    stats["initial"]
                    and battle.reason == "个人榜"
                    and result["cleared"]
                    and not result["flags"]
                    and result["score"]["confirmed"]
                    and result["rounds"]
                    and result["zero"] is None
                    and injuries
                    and (injuries[-1]["finish"] or 0) > 0
                    and (injuries[-1]["at_ko"] or 0) > 0
                    and all(not r["flags"] for r in result["rounds"])
                )
                return battle.reason or "运行帧数上限"
            state_label = label
    except spar.Closed:
        return "窗口关闭"
    finally:
        stats.update(end=game.frame, buttons_sha256=screen.buttons.hexdigest())


def review_path():
    # Resolve existing junctions before creating anything. Update checks the entire skill.
    path = (
        play.config_path().parent / "runs" / datetime.now().strftime("arena-%Y%m%d-%H%M%S-%f")
    ).resolve()
    if path.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("复盘目录不能与技能目录重叠，请把本机配置和复盘目录移到技能外")
    return path


def compact_output(stats):
    for field in ("events", "actions", "receipts", "plan"):
        stats.pop(field, None)
    if stats.get("opening_fighter"):
        stats["opening_fighter"] = {
            k: stats["opening_fighter"].get(k) for k in ("frame", "hp", "lives", "bars")
        }
    for record in stats.get("inventory", ()):
        record.pop("events", None)


def check_archives(folder):
    """Only inspect the central directories. The frontend checks game data on startup."""
    for name in ("pgm.zip", "kov2nd.zip"):
        try:
            with ZipFile(folder / name) as archive:
                if any(
                    i.file_size > 0 and not i.is_dir() and not i.flag_bits & 1 for i in archive.infolist()
                ):
                    continue
        except (BadZipFile, OSError, UnicodeError) as exc:
            raise ValueError(f"{name} 的压缩目录不可读，请检查本地文件") from exc
        raise ValueError(f"{name} 中没有可读取的非空文件")


def checked_paths(folder, binary):
    try:
        folder, binary = challenge.paths(folder, binary)
        binary = pgm.realtime_binary(binary)
    except (AttributeError, TypeError) as exc:
        raise ValueError("前端 build.json 的格式有误，请核对构建信息和 features 列表") from exc
    check_archives(folder)
    return folder, binary


def console(data, stream):
    raw = json.dumps(data, ensure_ascii=False)
    try:
        raw.encode(getattr(stream, "encoding", None) or "utf8")
    except UnicodeEncodeError:
        raw = json.dumps(data, ensure_ascii=True)
    print(raw, file=stream)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只检查配置和对手名单，默认")
    mode.add_argument("--start", action="store_true", help="开启一个新实例")
    p.add_argument("--hero", default="普通孔明", help="1P 角色全名")
    p.add_argument("--double", action="store_true", help="每组选两名首领，仍然只有一名玩家")
    p.add_argument("--order", nargs="+", choices=tuple(CHOICES), help="自选对手，按顺序列 8 名或 16 名")
    p.add_argument("--headless", action="store_true", help="不显示画面，不播放声音")
    p.add_argument("--mute", action="store_true")
    p.add_argument("--frames", type=int, default=220000, help="停止观察的游戏帧号，先完成选人")
    p.add_argument("--review", action="store_true", help="只为本局保存动作变化、结果和拾取记录，默认关闭")
    p.add_argument("--roms", type=Path)
    p.add_argument("--exe", type=Path)
    args = p.parse_args(argv)
    if not 1 <= args.frames <= 220000:
        p.error("整局帧数上限应在 1 到 220000 之间")
    created = None
    try:
        (name,) = spar.lineup([args.hero])
        idx = spar.PORTRAITS[name][2]
        order = [CHOICES[n] for n in args.order] if args.order else None
        pairs = arena_select.itinerary(args.double, order)
        roms, exe = checked_paths(args.roms, args.exe)
        if not args.headless:
            live_view.media_modules()
        stats = dict(
            mode="C",
            players=1,
            name=name,
            portrait=idx,
            role=reactions.PLAYER_ROLES[idx],
            double=args.double,
            headless=args.headless,
            started=args.start,
            verified=False,
            opponents=[[boss_guard.NAMES[i] for i in pair] for pair in pairs],
            pairs=pairs,
            skill_version=update.verified_version(),
            actions=Counter(),
        )
        stats["situations"] = len(readings(idx, args.double))
        if not stats["situations"]:
            stats["warning"] = "缺少该人物与赛制的局面表，本局只能常规应对。请检查 assets/arena 是否完整。"
        path = review_path() if args.start and args.review else None
        stats.update(
            recording=bool(args.start and args.review),
            review_requested=args.review,
            output=str(path) if args.start and args.review else None,
        )
        if args.start:
            with ExitStack() as stack:
                view = None
                if not args.headless:
                    view = stack.enter_context(
                        live_view.View("auto", sound=not args.mute, lineup=name, smooth=True)
                    )
                game = stack.enter_context(pgm.PGM(roms, exe=exe))
                log = None
                if args.review:
                    path.mkdir(parents=True, exist_ok=False)
                    created = path
                    log = stack.enter_context((path / "events.jsonl").open("x", encoding="utf8"))
                if args.headless:
                    stats["reason"] = drive(game, None, (log, stats), args.frames)
                else:
                    stats["reason"] = live.run(game, view, (log, stats), args.frames, drive=drive)
                    stats.update(view.stats())
                    if stats["reason"] == "窗口关闭":
                        stats["verified"] = False
                if args.review:
                    with (path / "summary.json").open("x", encoding="utf8") as dest:
                        json.dump(stats, dest, ensure_ascii=False, indent=2)
        if not args.review:
            compact_output(stats)
        console(stats, sys.stdout)
        return 0
    except play.ERRORS as exc:
        error = {"error": str(exc)}
        if created:
            error.update(output=str(created), verified=False)
        console(error, sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
