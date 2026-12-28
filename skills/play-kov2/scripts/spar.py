"""大陆 204 一至四席实时短战或单人剧情。默认只检查环境。"""
import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from . import challenge, live, play, selection_check, update
    from .fbarr.solo_finish import Finale, Journey
    from .fbarr import defense, duo, kov2_state, live_chain, live_solo, live_squad, live_view, pgm, reactions, selection, solo_mount
else:
    from fbarr.solo_finish import Finale, Journey
    import challenge
    import live
    import play
    import selection_check
    import update
    from fbarr import defense, duo, kov2_state, live_chain, live_solo, live_squad, live_view, pgm, reactions, selection, solo_mount


# HUD ids, combat roles and the physical arrangement are three different orders.
# The blue page wraps from 黄忠 to 赵云 and skips occupied portraits.
COLUMNS = (2, 4, 0, 8, 6, 1, 3, 5, 7)
REGULAR = tuple(defense.ROLES[r] for r in reactions.PLAYER_ROLES[:9])
PORTRAITS = {
    ("普通" if i < 9 else "") + defense.ROLES[r]: (COLUMNS[i % 9], int(i < 9), i)
    for i, r in enumerate(reactions.PLAYER_ROLES)
}


def lineup(names):
    team = tuple("普通" + n if n in REGULAR else n for n in names)
    if not 1 <= len(team) <= 4 or len(set(team)) != len(team) or not set(team) <= PORTRAITS.keys():
        raise ValueError("请指定一至四名不同的武将，可选" + "、".join(PORTRAITS))
    return team


def _positions(g, n):
    tags = {}
    for x, y, w, h, pal, _, shape in kov2_state.read_ram(g.ram(), sprites=True)["sprites"]:
        if shape in range(0x680225, 0x680225+26*n, 26) and (w, h) == (32, 11) and pal in (27, 31):
            tags[(shape-0x680225)//26] = round((x-12)/42.5), int(y > 100)
    if len(tags) != n or len(set(tags.values())) != n:
        raise RuntimeError("选人光标不全或重合，停止确认")
    return tuple(tags[i] for i in range(n))


def _shift(now, goals):
    # Move one cursor, then re-read all of them. On either row the game
    # skips occupied portraits. Switch rows only at a free destination.
    pending = [i for i, point in enumerate(now) if point != goals[i]]
    if not pending:
        raise ValueError("阵容已就位")
    i = next((j for j in pending if goals[j] not in now), pending[0])
    busy = set(now)
    goal = goals[i] if goals[i] not in busy else None  # break a swap using a spare cell
    frontier = [(now[i], None)]
    seen = {now[i]}
    for (x, y), first in frontier:
        choices = [(pgm.UP, (x, 1-y))]
        for key, step in ((pgm.RIGHT, 1), (pgm.LEFT, -1)):
            for count in range(1, 9):
                point = ((x + count*step) % 9, y)
                if point not in busy:
                    choices.append((key, point))
                    break
        for key, point in choices:
            if point in busy or point in seen:
                continue
            if goal is None or point == goal:
                return i, first or key
            seen.add(point)
            frontier.append((point, first or key))
    raise RuntimeError("选人光标无可用路径")


def enter(g, team, boss=None, *, mode="N"):
    """Cold selection only. Never supply any battle input here."""
    n = len(team)
    if mode not in ("N", "R") or (boss and mode != "N"):
        raise ValueError("一般任务、专家排名与武将对战只能选一种")
    selection_check.enter(g, n, "C" if boss else mode)
    for count, (moves, chord) in enumerate(selection.groups(n), 1):
        for row in moves + chord:
            g.step(*row)
        selection.verify(g.frame, g.ram(), count)
    goals = tuple(PORTRAITS[name][:2] for name in team)
    g.step(12)
    for _ in range(26):
        here = _positions(g, n)
        if here == goals:
            break
        seat, key = _shift(here, goals)
        g.step(4, *([0]*seat), key)
        g.step(8)
    else:
        raise RuntimeError("选人不能到达指定武将，停止输入")
    selection.verify(g.frame, g.ram())
    ids = tuple(PORTRAITS[name][2] for name in team)
    if boss:
        challenge.confirm(g, n, n >= 3)
        challenge.opening(g, n, n >= 3, boss, lineup=ids)
    else:
        for duration, *keys in duo.TO_BATTLE:
            g.step(duration, *([keys[0]]*n if keys else ()))
    roster = reactions.identified_players(kov2_state.read_ram(g.ram()))
    combat = g.combat()
    if (tuple(roster.get(i, (None,))[0] for i in range(1, n+1)) != ids or len(roster) != n
            or any(combat.get(35+i, {}).get("role") != r[1]
                   or combat[35+i]["form"] != r[1] or not combat[35+i]["hp"] for i, r in roster.items())):
        raise RuntimeError("实战角色与指定阵容不符，停止输入")


class Closed(Exception):
    pass


class Screen:
    """One opening for both the window and the no-presentation audit."""

    def __init__(self, game, view, *, mission=False):
        self.g, self.view = game, view
        self.credits = self.last_key = 0
        self.buttons = sha256() if mission else None
        self.region, self.fps = game.region, game.fps
        self.ram, self.combat, self.screen = game.ram, game.combat, game.screen
        self.diagnostics = game.diagnostics  # multi-player cabinet setting, before joining

    @property
    def frame(self):
        return self.g.frame

    def _record(self, keys, duration):
        # Compare independent starts, including their selection inputs. The
        # digest is output only. No recorded buttons can enter the controller.
        if self.buttons is not None:
            key = pgm.keymask(keys[0]) if keys else 0
            self.buttons.update(key.to_bytes(2, "little") * duration)

    def tick(self, keys, label):
        if self.view is None:
            self.g.step(1, *keys)
            self._record(keys, 1)
            return
        if not self.view.pump(label):
            raise Closed
        picture, pcm = self.g.step_av(*keys)
        self._record(keys, 1)
        self.view.present(picture, pcm, label)

    def step(self, duration, *keys):
        key = pgm.keymask(keys[0]) if keys else 0
        if duration and key & pgm.COIN and not self.last_key & pgm.COIN:
            self.credits += 1
        if duration:
            self.last_key = key
        if self.view is None:
            result = self.g.step(duration, *keys)
            self._record(keys, duration)
            return result
        for _ in range(duration):
            self.tick(keys, "投币与选人" if self.frame < 4100 else "进入战斗")


class Results:
    """Report only observations. Individual damage sources need separate review."""

    def __init__(self, team):
        self.expected = tuple(PORTRAITS[name][2] for name in team)
        self.seats = [dict(score=0, hp_drops=0, hp_lost=0, lives=None) for _ in team]
        self.last = {}
        self.peak = 0

    def observe(self, state, combat):
        for i, hud in enumerate(self.expected, 1):
            p = state.get("players", {}).get(i, {})
            actor = combat.get(35+i) or {}
            if p.get("character_id") != hud:
                self.last.pop(i, None)
                continue
            rec = self.seats[i-1]
            score = p.get("score")
            if type(score) is int:
                rec["score"] = max(score, rec["score"])
            lives, hp = p.get("lives_with_current"), actor.get("hp")
            # A verified recruit borrows this player's health. Preserve the
            # comparison across that change, never across a transient slot.
            original = actor.get("form") == reactions.PLAYER_ROLES[hud]
            playing = original and actor.get("role") == actor.get("form")
            previous, prior_identity = self.last.get(i, (None, None))
            identity = None
            valid = playing
            if not playing and original and len(self.expected) == 1:
                role = solo_mount.recruit_in_slot(state, actor)
                if role is not None:
                    identity = (role, lives, state.get("chapter_signal"), state.get("phase_byte"))
                    # The finishing blow can leave the recruit in the seat at zero HP.
                    # Require the same observed recruit and life on consecutive samples.
                    valid = hp != 0 or (type(lives) is int and lives > 0 and identity == prior_identity)
            if state.get("transition") or type(hp) is not int or hp < 0 or not valid:
                self.last.pop(i, None)
                continue
            if type(lives) is int and lives > 0:
                rec.setdefault("starting_lives", lives)
                rec["lives"] = lives
            if previous and hp < previous:
                rec["hp_lost"] += previous - hp
                rec["hp_drops"] += 1
                if not playing:
                    rec["ally_hp_lost"] = rec.get("ally_hp_lost", 0) + previous - hp
                    rec["ally_hp_drops"] = rec.get("ally_hp_drops", 0) + 1
            self.last[i] = hp, identity
        for hit in state.get("hit_labels", ()):
            self.peak = max(self.peak, hit["value"])


class StalledAttack:
    """Stop a solo trial only when both combat and its running clock have frozen."""

    def __init__(self):
        self.first = self.last = self.scene = None

    def observe(self, frame, s, combat, motion):
        if (s.get("timer_hint") not in range(1, 100) or not s.get("chapter_signal")
                or set(s.get("players") or {}) != {1}
                or s.get("prompt") or s.get("pause_combat") or s.get("transition")
                or s.get("position_suspended") or s.get("horse_race")
                or not combat.get(36, {}).get("hp") or motion.get(36, {}).get("mode") not in (3, 6)):
            self.first = self.last = self.scene = None
            return False
        # The host frame counter can keep advancing after a midair hit has
        # stopped the game. No extra screen capture or emulator call is needed.
        player = s["players"][1]
        scene = (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"),
                 s["timer_hint"], player.get("lives_with_current"), player.get("score"),
                 player.get("gauge_full"), combat, motion)
        if self.last != frame - 1 or self.scene != scene:
            self.first = frame
        self.last, self.scene = frame, scene
        return frame - self.first >= 900


def drive(g, view, session, limit):
    out, stats = session
    team, boss = stats["team"], stats["boss"]
    n = len(team)
    solo = stats.get("mission", False)
    policy = (live_solo.Pilot(stats["goal"], mode=stats.get("mode", "N")) if solo
              else live_squad.Squad(stats["goal"], challenge=bool(boss)))
    screen = Screen(g, view, mission=solo)
    result = Results(team)
    ending = Finale() if solo else None
    stalled = StalledAttack() if solo else None
    if solo:
        portrait = PORTRAITS[team[0]][2]
        journey = Journey(portrait, reactions.PLAYER_ROLES[portrait])
    try:
        # enter() keeps its historical convention: boss selects C, while
        # mode only selects the N/R story page when no boss is specified.
        mode = stats.get("mode", "N")
        enter(screen, team, boss, mode="N" if boss and mode == "C" else mode)
        opening = g.combat()
        if solo:
            state = kov2_state.read_ram(g.ram())
            lives = (state["players"].get(1) or {}).get("lives_with_current")
            if screen.credits != 1 or lives != 2:
                raise RuntimeError("一币两命开局未确认，停止本局")
            stats.update(credits=screen.credits, starting_lives=lives)
        # On three and four seats the game chooses the other boss. Preserve
        # both observed identities, never infer the partner from the menu.
        roster = {slot: opening[slot]["role"] for slot in range(28, 36)
                  if boss and opening.get(slot, {}).get("hp")
                  and opening[slot].get("role") in challenge.OPENINGS}
        stats.update(opening=g.frame, codes=selection.ITEMS, hp_before=challenge._hp(opening, n),
                     mode="C" if boss else mode,
                     actual_bosses=[challenge.NAMES[r] for r in roster.values()])
        seen = bool(roster)
        clear = missing = 0
        for _ in range(limit):
            f = g.frame
            ram = g.ram()
            s = kov2_state.read_ram(ram, sprites=True)
            combat, motion = g.combat(), g.party_motion()
            if g.frame != f:
                raise RuntimeError("观察时帧号漂移")
            result.observe(s, combat)
            if solo:
                journey.observe(f, s, combat)
                evidence = ending.observe(f, s, combat)
                if evidence is not None:
                    stats["completion"] = evidence
                    return "第六章首领归零，已到通关结算"
                if ending.at is None and stalled.observe(f, s, combat, motion):
                    stats["stalled_attack"] = dict(first=stalled.first, last=f, timer=s["timer_hint"])
                    return "出招中战况和倒计时连续 15 秒未变，停止本局"
                keys = policy.decide(f, s, combat, motion)
                missing = missing + 1 if not s.get("players") and not s.get("horse_race") else 0
                if s.get("chapter"):
                    stats["last_chapter"] = s["chapter"]
                if missing >= 2700:
                    return "连续 45 秒未识别本席，停止本局"
            else:
                keys = policy.decide(f, s, combat, motion, (0,)*n, seats=stats["seats"])
            if len(keys) != n or any(pgm.keymask(k) & (pgm.START | pgm.COIN) for k in keys):
                raise RuntimeError("战斗按键越界")
            events = policy.chains.events + policy.special.events
            tactics = getattr(policy, "tactics", None)
            if tactics:
                events += tactics.events
            for event in events:
                stats["actions"][str(event["seat"]) + "P " + event["move"] + " " + event["event"]] += 1
            if out and (events or policy.guard.reasons or f % 30 == 0):
                row = dict(frame=f, pads=keys, action=policy.labels, events=events,
                           defense=policy.guard.reasons, hp=challenge._hp(combat, n),
                           opponents={j-27: (actor["role"], actor["hp"]) for j, actor in combat.items()
                                      if j < 36 and actor.get("hp")})
                if solo:
                    panel = kov2_state.observe_late_mount(ram, s, combat, motion)
                    if panel:
                        row["observed_boss_panel"] = panel
                print(json.dumps(row, ensure_ascii=False), file=out)
            # A charging boss can disappear from the sprite list for more
            # than 90 frames. Count it only for battle lifetime, never aiming.
            present = bool(s["enemies"]) or any(
                combat.get(slot, {}).get("role") == role and combat[slot].get("hp", 0) > 0
                for slot, role in roster.items())
            seen |= present
            clear = clear + 1 if seen and not present else 0
            if not solo and (s["prompt"] or s["transition"] or clear >= 90 or not any(challenge._hp(combat, n))):
                return "遇到选择、转场或连续离场，结束短战"
            screen.tick(keys, " / ".join(f"{i}P {label}" for i, label in policy.labels.items()))
        return "达到练习帧数"
    except Closed:
        return "窗口关闭"
    finally:
        if solo:
            stats["route"] = journey.report()
            stats["buttons_sha256"] = screen.buttons.hexdigest()
        if solo and getattr(policy, "counsel", None):
            stats["situational_choices"] = policy.counsel.uses
            if getattr(policy.counsel, "cast_choices", None):
                stats["special_choices"] = dict(policy.counsel.cast_choices)
        if getattr(policy, "tactics", None):
            stats["tactics"] = policy.tactics.report()
        stats.update(end=g.frame, hp_after=challenge._hp(g.combat(), n),
                     players=result.seats, peak_hit=result.peak)


def compare_mission(stats, book):
    """Compare only after play. Never feed published scores back to the pilot."""
    matching = [r for r in book.get("runs", ())
                if r.get("mode") == stats.get("mode") and r.get("name") == stats["team"][0]]
    if len(matching) != 1:
        return
    record = matching[0]
    finished = bool(stats.get("completion"))
    return dict(finished=finished,
                same_inputs=stats.get("buttons_sha256") == record["audit"]["buttons_sha256"],
                same_route=stats.get("route") == record["route"],
                same_result=finished and stats["completion"] == record["completion"])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--start", action="store_true")
    p.add_argument("--team", nargs="+", default=("血赵云", "普通庞统"))
    p.add_argument("--boss", choices=tuple(challenge.ROLES), help="指定 C 模式首领，省略即 N 模式首战")
    p.add_argument("--mode", choices=("N", "R"), default="N", help="N 一般任务、R 专家排名")
    p.add_argument("--mission", action="store_true", help="仅限单人，从选人连续尝试剧情，不续关")
    p.add_argument("--headless", action="store_true", help="仅限单人剧情，省略窗口和声音，逐帧实测")
    p.add_argument("--seats", help="逗号分隔托管席，其他席松手")
    p.add_argument("--goal", choices=live_chain.GOALS, default="auto")
    p.add_argument("--frames", type=int, help="战斗帧数，另计选人时间。短战默认 1200，单人剧情默认 240000")
    p.add_argument("--roms", type=Path)
    p.add_argument("--exe", type=Path)
    p.add_argument("--mute", action="store_true")
    p.add_argument("--review", action="store_true", help="本次输出简要复盘，默认不写盘")
    args = p.parse_args(argv)
    maximum = 240000 if args.mission else 18000
    if args.frames is None:
        args.frames = 240000 if args.mission else 1200
    if not 1 <= args.frames <= maximum:
        p.error(f"战斗帧数必须在 1 至 {maximum} 之间")
    if args.boss and (args.mission or args.mode != "N"):
        p.error("武将对战不能同时指定专家排名或单人剧情")
    if args.headless and not args.mission:
        p.error("无窗口复测需要使用 --mission")
    if args.mission and len(args.team) != 1:
        p.error("单人剧情需要用 --team 指定一名武将")
    try:
        team = lineup(args.team)
        seats = challenge.seats_for(len(team), args.seats)
        roms, exe = challenge.paths(args.roms, args.exe)
        exe = pgm.realtime_binary(exe)
        if not args.headless:
            live_view.media_modules()
        stats = dict(team=team, boss=args.boss, seats=seats, goal=args.goal, started=args.start,
                     mode="C" if args.boss else args.mode, mission=args.mission, headless=args.headless,
                     skill_version=update.verified_version(), actions=Counter())
        if args.mission:
            role = reactions.PLAYER_ROLES[PORTRAITS[team[0]][2]]
            status, count = "disabled", None
            if args.goal == "auto":
                count = live_solo.Counsel(args.mode).read(role)
                status = "missing" if count is None else "ready" if count else "empty"
            stats["solo_profile"] = dict(role=role, status=status, choices=count or 0)
        if args.start:
            with ExitStack() as stack:
                log = None
                if args.review:
                    dest = play.config_path().parent / "runs" / datetime.now().strftime("spar-%Y%m%d-%H%M%S-%f")
                    dest.mkdir(parents=True, exist_ok=False)
                    log = stack.enter_context((dest / "events.jsonl").open("x", encoding="utf8"))
                if args.headless:
                    with pgm.PGM(roms, exe=exe) as game:
                        stats["reason"] = drive(game, None, (log, stats), args.frames)
                else:
                    with live_view.View("auto", sound=not args.mute, lineup=" × ".join(team), smooth=True) as view, \
                            pgm.PGM(roms, exe=exe) as game:
                        stats["reason"] = live.run(game, view, (log, stats), args.frames, drive=drive)
                        stats.update(view.stats())
                reference = Path(__file__).resolve().parents[1]/"assets"/"solo-results.json"
                if args.mission and args.goal == "auto" and reference.is_file():
                    try:
                        book = json.loads(reference.read_text("utf-8"))
                        stats["verification"] = compare_mission(stats, book)
                    except (OSError, ValueError, KeyError, TypeError, AttributeError):
                        stats["verification"] = None
                if args.review:
                    with (dest / "summary.json").open("x", encoding="utf8") as out:
                        json.dump(stats, out, ensure_ascii=False, indent=2)
                    stats["output"] = str(dest)  # Console only. Keep local paths out of shared reports.
        print(json.dumps(stats, ensure_ascii=False))
        return 0
    except play.ERRORS as exc:
        print(json.dumps(dict(error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
