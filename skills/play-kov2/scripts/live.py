"""Live local two-player China 204 session. Default to a read-only preflight."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, nullcontext
from datetime import datetime
import json
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Semaphore
import sys
from time import perf_counter
from zlib import crc32

if __package__:
    from . import play, update
    from .fbarr.live_stall import StalledAttack
    from .fbarr import coach, duo, kov2_state, live_duo, live_review, live_roof, live_view, pgm, solo_finish, xinye as city
else:
    from fbarr.live_stall import StalledAttack
    import play
    import update
    from fbarr import coach, duo, kov2_state, live_duo, live_review, live_roof, live_view, pgm, solo_finish, xinye as city


def recording_path():
    return play.config_path().with_name("recording.json")


def set_recording(enabled):
    path = recording_path()
    previous = path.read_bytes() if path.is_file() else None
    update.replace_one(path, previous, json.dumps({"enabled": enabled}).encode("utf-8"))


def recording_enabled():
    try:
        data = play._read(recording_path(), 1024)
        if type(data) is dict and set(data) == {"enabled"} and type(data["enabled"]) is bool:
            return data["enabled"]
    except FileNotFoundError:
        return False
    except (OSError, ValueError, RecursionError):
        pass
    print("本机记录配置无效，本局默认不保存。", file=sys.stderr)
    return False


def selection(team, mode):
    """Resolve the cold-start equipment goals before the first input."""
    names = tuple("普通" + n if n in ("孔明", "貂蝉", "庞统") else n for n in team)
    if names == live_duo.Controller.names:
        goals = {city.ICE: (1, names[0])}
        return names, city.plan(goals, mode=mode, turtle=True)
    if names == live_roof.WeaponPair.names:
        goals = {name: (seat, names[seat-1]) for seat, name in live_roof.WEAPONS.values()}
        return names, city.plan(goals, mode=mode)
    raise ValueError("实时双打仅支持按席位选择普通孔明 血赵云，或普通貂蝉 普通庞统")


def mission(names, side=None, recruit_zhang_he=False, halberd=False):
    if names != live_duo.Controller.names:
        if side is not None or recruit_zhang_he or halberd:
            raise ValueError("赤壁分路和张郃交水选项仅用于普通孔明与血赵云")
        return {}
    if side not in (None, "wu", "wei"):
        raise ValueError("赤壁分路请选择 wu 或 wei")
    route = dict(side=side or "wu", recruit_zhang_he=recruit_zhang_he)
    if halberd:
        if recruit_zhang_he or side == "wei":
            raise ValueError("取真方天画戟仅限吴线，不能与单独招降张郃同时启用")
        route["halberd"] = True
    return route


PAIR_DELAYS = (0, 1, 2, 10)


def start_delay(names, frames):
    if type(frames) is not int or frames not in PAIR_DELAYS:
        raise ValueError("投币前只支持额外等待 0、1、2 或 10 帧")
    if frames and names != live_duo.Controller.names:
        raise ValueError("额外等待仅核验了普通孔明与血赵云")
    return frames


def opening(program=duo):
    """Yield only the verified cold opening. Never read scripted battle inputs."""
    for count, *seats in program.STEPS:
        pair = tuple(map(pgm.keymask, seats)) + (0,) * (2 - len(seats))
        for _ in range(count):
            yield pair


def label(frame):
    if frame < 1300:
        return "开机"
    if frame < 1916:
        return "投币与模式"
    if frame < 2558:
        return "选人"
    return "进入第一章"


def sample(f, s, controller, keys):
    fields = ("character_id", "score", "hp_pixels", "lives_with_current", "gauge_full", "center_x",
              "lane_y", "weapon_id_hint", "open_panel", "hud_item_id", "hud_item_count", "item_candidates",
              "hp_width", "equipment_candidates", "equipment_slot_count", "form_hint")
    return dict(frame=f, chapter=s.get("chapter"), phase=s.get("phase_byte"), section=s.get("section_signal"),
                timer=s.get("timer_hint"), transition=s.get("transition"), prompt=s.get("prompt"),
                choice_marks=s.get("choice_marks"), xiahou_hp=controller.xiahou_hp,
                exit_hint=s.get("exit_hint"), boss=s.get("boss"), second_boss=s.get("second_boss"),
                hits=[v["value"] for v in s.get("hit_labels", ())], action=controller.label,
                attack_group=controller.guard.group, defense=controller.reaction, next_input=keys,
                fire_sites={d["point"]: d["burning"] for d in s.get("fire_sites", ())},
                gate_stage=(s.get("dam") or {}).get("stage"), xinye_fire=controller.xinye_fire,
                players={i: {n: p.get(n) for n in fields} for i, p in s["players"].items()})


class Record:
    """Keep checks and counters in memory. A path explicitly enables file output."""

    def __init__(self, path=None, *, review=False, xinye="auto", team=live_duo.Controller.names,
                 side=None, recruit_zhang_he=False, coin_delay=0, halberd=False):
        self.team, self.plan = selection(team, xinye)
        self.mission = mission(self.team, side, recruit_zhang_he, halberd)
        self.coin_delay = start_delay(self.team, coin_delay)
        self.xinye = self.plan["route"]
        self.program = live_roof if self.team == live_roof.WeaponPair.names else duo
        self.unlocks = {}
        self.changban = self.tactics = None
        self.regression = live_roof.Regression(self.xinye) if self.program is live_roof else None
        self.receipts = {}
        self.rematch = None
        self.finale = {i: solo_finish.Finale(i) for i in (1, 2)} if self.program is duo else {}
        self.completion = {}
        self.peak_scores = [0, 0]
        self.path = Path(path).resolve() if path is not None else None
        self.stack = ExitStack()
        self.with_review = review and self.path is not None
        self.cast_review = live_review.CastReview() if self.path is not None else None
        self.review = None
        self.keys = self.last_event = None
        self.count = self.frame = self.decisions = self.slow = 0
        self.longest = 0

    def __enter__(self):
        if self.path is None:
            return self
        self.path.mkdir(parents=True, exist_ok=False)
        try:
            def writer(name):
                return self.stack.enter_context((self.path / name).open("x", encoding="utf-8", newline=""))
            self.inputs = writer("inputs.csv")
            self.inputs.write("frame,frames,p1,p2\n")
            self.checks = writer("checks.csv")
            self.events = writer("events.jsonl")
            if self.with_review:
                self.review = live_review.Review(writer("review.md"), self.team, self.plan)
        except BaseException:
            self.stack.close()
            raise
        return self

    def drain(self):
        if self.count:
            self.inputs.write(f"{self.frame},{self.count},{self.keys[0]},{self.keys[1]}\n")
            self.count = 0

    def check_unlocks(self, f, ram):
        relative = f - self.coin_delay
        duo.check_unlocks(relative, ram)
        if relative in duo.UNLOCKS:
            item = duo.UNLOCKS[relative]
            self.unlocks[item] = f
            if self.review:
                self.review.stream.write(f"| {f} | 选人确认{item}开启标记 | — | — | — | — |\n")

    def frame_done(self, f, keys, pixels):
        if f != self.frame + 1:
            raise RuntimeError("输入日志帧号不连续")
        if self.path is not None:
            if self.keys != keys:
                self.drain()
            self.keys, self.count = keys, self.count + 1
        self.frame = f
        check = self.program.CHECKS.get(f - self.coin_delay)
        if check or (self.path is not None and f % 600 == 0):
            actual = crc32(pixels)
            name = check[1] if check else "sample"
            if self.path is not None:
                self.checks.write(f"{f},{actual:08x},{name}\n")
            if check and check[0] != actual:
                raise RuntimeError(f"开场 F{f} {name} 不匹配，画面 {actual:08x}，期望 {check[0]:08x}")
        if self.path is not None and (f % 60 == 0 or check):
            self.drain()
            self.inputs.flush()
            self.checks.flush()

    def decision(self, f, s, controller, keys, elapsed):
        if self.program is live_roof:
            self.receipts = controller.receipts.copy()
            self.regression.observe(f, s, controller, keys)
        elif controller.changban.plan is not None:
            self.changban = controller.changban
            if self.changban.received is not None:
                self.receipts["0x0243"] = self.changban.received
        if self.mission.get("halberd"):
            self.rematch = getattr(controller, "zhang_halberd", None)
            if self.rematch and self.rematch.got:
                self.receipts.setdefault("0x025C", f)
        self.tactics = getattr(controller, "tactics", None)
        self.decisions += 1
        self.longest = max(self.longest, elapsed)
        self.slow += int(elapsed > 1/60)
        if self.path is None:
            return
        casts = self.cast_review.observe(f, s, controller, keys)
        notes = self.review.observe(f, s, controller, keys, casts) if self.review else None
        event = (s["chapter_signal"], s["phase_byte"], s["section_signal"], s["prompt"],
                 s["transition"], (s["boss"] or {}).get("name"), tuple(controller.reaction.items()),
                 controller.xiahou_hp, tuple((s.get("choice_marks") or {}).items()),
                 controller.exit.world_x, controller.relay.stage, controller.guard.group, controller.route_note,
                 tuple((s.get("observed_hero_hp") or {}).items()),
                 tuple((i, p.get("hp_pixels"), p.get("lives_with_current"), p.get("gauge_full"), p.get("open_panel"),
                        live_review.armor.worn(p), p.get("weapon_id_hint"),
                        tuple((x["id"], x["count"]) for x in p["item_candidates"]))
                       for i, p in s["players"].items()),
                 tuple((d["point"], d["burning"]) for d in s.get("fire_sites", ())),
                 (s.get("dam") or {}).get("stage"), controller.xinye_fire)
        chain = controller.chains.events + controller.special.events
        actions = self.tactics.events if self.tactics else ()
        if notes or casts or chain or actions or event != self.last_event or f % 30 == 0 or any(k & (pgm.B | pgm.D) for k in keys):
            self.last_event = event
            row = sample(f, s, controller, keys)
            if s.get("observed_boss_panels"):
                row["observed_boss_panels"] = s["observed_boss_panels"]
            row["defense_reason"] = dict(controller.guard.reasons)
            row["enemy_hp"] = controller.enemy_hp
            if "observed_hero_hp" in s:
                row["hero_hp"] = s["observed_hero_hp"]
            if actions:
                row["tactics"] = actions
            if casts:
                row["casts"] = casts
            if chain:
                row["chains"] = chain
            if s.get("chapter") == 3 and self.changban:
                row["route_note"] = controller.route_note
                row["changban"] = self.changban.report()
            if s.get("chapter") == 2:
                row["xinye"] = self.xinye
                row["route_note"] = controller.route_note
                if self.program is live_roof:
                    row["hole_landings"] = controller.jumps.landed
                    row["p1_vertical_offset"] = controller.last_offset
                    row["weapons_in_bag_at"] = self.receipts
            if self.review:
                row["review"] = notes
                row["drops"] = [{name: d.get(name) for name in ("kind", "item_id", "center_x", "lane_y",
                                                                  "observed_heal_pixels", "observed_score")}
                                for d in s.get("drops", ())]
            self.events.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            self.events.flush()

    def observe_end(self, f, s, combat):
        """Retain scores for departed partners, but certify each seat independently."""
        if not self.finale:
            return
        final = (s.get("chapter_signal"), s.get("phase_byte")) == (6, 8)
        players = s.get("players") or {}
        for seat, judge in self.finale.items():
            player = players.get(seat) or {}
            score = player.get("score")
            if player.get("character_id") == (5, 11)[seat - 1] and type(score) is int:
                self.peak_scores[seat - 1] = max(self.peak_scores[seat - 1], score)
            if (final or judge.at is not None) and seat not in self.completion:
                proof = judge.observe(f, s, combat)
                if proof:
                    self.completion[seat] = proof

    def finish(self, view, why, release):
        self.drain()
        stats = dict(skill_version=release, reason=why, frame=self.frame, decisions=self.decisions,
                     controller="local_rules", coin_delay=self.coin_delay,
                     opening_frames=min(self.frame, max(self.program.CHECKS) + self.coin_delay),
                     seats=self.team, review=self.with_review, xinye=self.xinye, xinye_plan=self.plan,
                     mission=self.mission,
                     weapons_in_bag_at=self.receipts, unlocked_at=self.unlocks,
                     state_and_decision_max_ms=round(self.longest * 1000, 3),
                     state_and_decision_over_budget=self.slow, **view.stats())
        stats["recording"] = self.path is not None
        if self.completion:
            stats.update(completion=self.completion, peak_scores=self.peak_scores)
        if self.tactics:
            stats["tactics"] = self.tactics.report()
        if self.changban:
            stats["changban"] = self.changban.report()
        if self.rematch:
            r = self.rematch
            stats["zhang_he_rematch"] = dict(water_spent=r.paid, recovered=r.recovered,
                                              shoulder_hits=r.hits, halberd_in_bag=r.got,
                                              phase=r.stage, reason=r.reason)
        if self.regression:
            result = stats["regression"] = self.regression.result(self.unlocks)
            if self.review:
                self.review.regression(result)
        if self.path is not None:
            with (self.path / "summary.json").open("x", encoding="utf-8") as fp:
                json.dump(stats, fp, ensure_ascii=False, indent=2)
        return stats

    def __exit__(self, *exc):
        self.stack.close()


class Frames:
    """One producer owns the controls. A permit limits work ahead of the viewer."""

    def __init__(self, depth, game_task, drive=None):
        self.drive = drive or _drive
        self.game_task = game_task
        self.credits = Semaphore(depth)
        self.stop = Event()
        self.mailbox = Queue()

    def pump(self, label):
        self.credits.acquire()
        return not self.stop.is_set()

    def present(self, pixels, pcm, label):
        self.mailbox.put((pixels, pcm, label))

    def produce(self, g, record, limit):
        try:
            with self.game_task:
                return self.drive(g, self, record, limit)
        finally:
            self.mailbox.put(None)


def run(g, view, record, limit=None, *, drive=None):
    """Bound the display delay, including at startup, pause and window close."""
    depth = getattr(view, "depth", 1)
    if depth == 1:
        return (drive or _drive)(g, view, record, limit)
    if not 2 <= depth <= 8:
        raise ValueError("实时画面缓冲需要 2 至 8 帧")
    if not view.pump(label(0)):
        return "窗口关闭"
    pipe = Frames(depth, getattr(view, "game_task", nullcontext()), drive)
    pending = deque()
    with getattr(view, "playback_task", nullcontext()), \
            ThreadPoolExecutor(max_workers=1, thread_name_prefix="kov2") as worker:
        task = worker.submit(pipe.produce, g, record, limit)
        done = False
        priming = True
        try:
            while True:
                # Prime once. After that, render available frames without
                # waiting for slow logging, state reads or the next decision.
                while not done and len(pending) < depth:
                    try:
                        frame = pipe.mailbox.get(timeout=.016 if priming or not pending else 0)
                    except Empty:
                        if pending and not priming:
                            break
                        if not view.pump("读取画面"):
                            return "窗口关闭"
                        continue
                    if frame is None:
                        done = True
                    else:
                        pending.append(frame)
                priming = False
                if not pending:
                    return task.result()
                pixels, pcm, caption = pending.popleft()
                if not view.pump(caption):
                    return "窗口关闭"
                view.present(pixels, pcm, caption, ahead=tuple(item[1] for item in pending))
                pipe.credits.release()
        finally:
            pipe.stop.set()
            pipe.credits.release()


def _drive(g, view, record, limit=None):
    """A single owner advances the game. Audio never drives inputs or reads game state."""
    if g.frame != 0 or g.region != 0 or g.fps != 60:
        raise ValueError("需要全新大陆 204 实例，帧率 60")
    practice = record.program is live_roof
    pilot = (live_roof.WeaponPair(record.xinye) if practice
             else live_duo.Controller(record.xinye, **record.mission))
    frames = opening(record.program)
    absent = 0
    stalled = StalledAttack()
    opening_end = max(record.program.CHECKS) + record.coin_delay
    while limit is None or g.frame < limit:
        f = g.frame
        relative = f - record.coin_delay
        if not view.pump(label(relative) if f < opening_end else pilot.label):
            return "窗口关闭"
        if f < opening_end:
            if relative in duo.UNLOCKS or relative == 2558:
                record.check_unlocks(f, g.ram())
            keys = (0, 0) if relative < 0 else next(frames)
            task = label(relative)
        else:
            begin = perf_counter()
            ram = g.ram()
            s = kov2_state.read_ram(ram, sprites=True)
            if f == opening_end:
                lineup = tuple((pilot.roster[i][0], name) for i, name in enumerate(record.team, 1))
                issue = coach.stop_reason(s, 2, lineup=lineup)
                if issue:
                    raise RuntimeError("选人后核验失败，" + issue)
            combat = g.combat()
            record.observe_end(f, s, combat)
            # Grounded/airborne status is needed for defense in every chapter.
            motion = g.party_motion() if getattr(g, "party_motion_available", False) else g.motion()
            if g.frame != f:
                raise RuntimeError("观察期间帧号改变")
            present = any(p.get("character_id") == pilot.roster[i][0]
                          for i, p in s["players"].items() if i in (1, 2))
            absent = 0 if present or s.get("horse_race") else absent + 1
            if absent > 2700:
                if record.completion:
                    return "第六章终战已核对首领归零和个人结算"
                return "两席连续 45 秒未识别，停止本局"
            if not record.completion and stalled.observe(f, s, combat, motion):
                return stalled.reason
            keys = pilot.decide(f, s, combat, motion)
            if len(keys) != 2 or any(pgm.keymask(k) & (pgm.COIN | pgm.START) for k in keys):
                raise RuntimeError("战斗控制器输入越界")
            elapsed = perf_counter() - begin
            if record.path:
                s = dict(s, observed_hero_hp={i: combat[35+i]["hp"] for i in (1, 2)
                                             if "hp" in combat.get(35+i, {})})
            if record.path and s.get("chapter_signal") == 6:
                panels = kov2_state.observe_mountain_pair(ram, s, combat, motion)
                if panels:
                    # Keep review-only observations out of the policy input.
                    s = dict(s, observed_boss_panels=panels)
            record.decision(f, s, pilot, keys, elapsed)
            if practice and pilot.finished:
                return pilot.finished
            task = f"第{s['chapter']}章 · {pilot.label}" if s["chapter"] else pilot.label
        pixels, pcm = g.step_av(*keys)
        record.frame_done(g.frame, keys, pixels)
        view.present(pixels, pcm, task)
    return "达到帧数上限"


def prepare(args):
    names, plan = selection(args.team, args.xinye)
    route = mission(names, args.side, args.recruit_zhang_he, getattr(args, "halberd", False))
    delay = start_delay(names, args.coin_delay)
    roms, exe = play.paths(args.roms, play.party_host(args.exe))
    host = pgm.realtime_binary(exe)
    pg, _ = live_view.media_modules()
    features = json.loads(host.with_name("build.json").read_text("ascii")).get("features", [])
    details = dict(ready=True, started=False, skill_version=update.verified_version(),
                   party_motion="party-motion-v1" in features,
                   audio_mixer="audioop" if live_view.audioop else "python",
                   media="pygame-ce " + pg.version.ver, seats=names, fps=60,
                   source_size=list(pgm.SIZE), requested_scale=args.scale,
                   requested_filter="scale2x" if args.smooth else "pixel",
                   xinye=plan["route"], xinye_plan=plan, mission=route, coin_delay=delay)
    return roms, host, details


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="仅检查文件、前端和媒体依赖，默认行为")
    mode.add_argument("--start", action="store_true", help="从开机选人开始一局，退出按 Esc")
    mode.add_argument("--set-recording", choices=("on", "off"), help="只设置本机默认记录开关，不启动游戏")
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--output", type=Path, help="仅在开启记录时使用的全新目录，单独指定不会开启记录")
    parser.add_argument("--scale", type=lambda s: s if s == "auto" else int(s),
                        choices=("auto", *range(1, live_view.MAX_SCALE + 1)), default=2,
                        help="整数倍显示，默认 2 倍。auto 按主屏尺寸选择倍数")
    parser.add_argument("--smooth", action="store_true", help="放大时默认平滑像素轮廓，F2 可切换")
    parser.add_argument("--mute", action="store_true", help="不打开声音设备")
    parser.add_argument("--team", nargs=2, default=live_duo.Controller.names, metavar=("1P", "2P"),
                        help="默认普通孔明 血赵云，普通貂蝉 普通庞统回归至新野密室出口木箱")
    parser.add_argument("--xinye", choices=city.OPTIONS, default="auto",
                        help="按武器目标决定新野路线，armory 强制不点火进武器库，roof 强制放火走屋顶")
    parser.add_argument("--side", choices=("wu", "wei"), help="普通孔明与血赵云在赤壁默认投 B 走吴线，wei 投 A")
    parser.add_argument("--coin-delay", type=int, choices=PAIR_DELAYS, default=0,
                        help="普通孔明和血赵云投币前额外等待的帧数，默认 0，可用 1、2 或 10 对照")
    parser.add_argument("--recruit-zhang-he", action="store_true",
                        help="普通孔明与血赵云主动尝试交一瓶神龙古水招降张郃。默认保留自用")
    parser.add_argument("--halberd", action="store_true",
                        help="吴线普通孔明交一瓶神龙古水。血赵云取真方天画戟，第四至六章持戟清兵，首领出现后再换枪。默认保水")
    saving = parser.add_mutually_exclusive_group()
    saving.add_argument("--review", action="store_true", default=None, help="仅本局开启记录和中文复盘")
    saving.add_argument("--no-record", action="store_false", dest="review", help="仅本局关闭所有实战记录")
    parser.add_argument("--frames", type=int, help="最多运行多少帧，含开场")
    args = parser.parse_args(argv)
    if args.frames is not None and args.frames <= 0:
        parser.error("--frames 需要正整数")
    try:
        if args.set_recording:
            if args.review is not None:
                parser.error("设置本机默认值时请勿同时指定单局开关")
            enabled = args.set_recording == "on"
            set_recording(enabled)
            print(json.dumps(dict(started=False, recording=enabled, config=str(recording_path())), ensure_ascii=False))
            return 0
        recording = recording_enabled() if args.review is None else args.review
        roms, exe, info = prepare(args)
        info["review"] = info["recording"] = recording
        if not args.start:
            print(json.dumps(info, ensure_ascii=False))
            return 0
        output = None
        if recording:
            output = args.output or play.config_path().parent / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            if output.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
                raise ValueError("实测目录请放在技能包之外")
        with Record(output, review=recording, xinye=args.xinye, team=args.team, side=args.side,
                    recruit_zhang_he=args.recruit_zhang_he, coin_delay=args.coin_delay,
                    halberd=args.halberd) as log, \
                live_view.View(args.scale, sound=not args.mute, lineup=" × ".join(log.team),
                               smooth=args.smooth) as view:
            if view.audio_error:
                print("音频设备不可用，本局无声运行。", file=sys.stderr, flush=True)
            why = "运行错误"
            try:
                with pgm.PGM(roms, exe=exe) as g:
                    why = run(g, view, log, args.frames)
            except KeyboardInterrupt:
                why = "手动停止"
            finally:
                result = log.finish(view, why, info["skill_version"])
        print(json.dumps(dict(output=str(output) if output else None, **result), ensure_ascii=False))
        return 0
    except play.ERRORS as exc:
        print(json.dumps(dict(error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
