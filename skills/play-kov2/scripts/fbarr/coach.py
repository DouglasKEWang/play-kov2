"""大陆 204 N 第一屏练习。开局后每四帧读取当前场面，再同时控制全部练习席。"""
import argparse
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import duo, party, spectate
    from .kov2_state import read_ram
    from .pgm import PGM, UP, DOWN, LEFT, RIGHT, A
else:
    import duo
    import party
    import spectate
    from kov2_state import read_ram
    from pgm import PGM, UP, DOWN, LEFT, RIGHT, A

TEAMS = {2: ((5, "孔明"), (11, "血赵云")), **party.TEAMS}
OPEN = {2: max(duo.CHECKS), **party.END}
# Screen-space estimates for this opening, not measured collision boxes.
PAIR_REACH = {5: 54, 11: 98}
PARTY_REACH = {5: 49, 11: 80, 1: 69, 3: 68}
INTERVAL, LIMIT = 4, 1200
NEUTRAL = (0, 0, 0, 0)


def _fingerprint(p):
    return tuple((v["id"], v["count"]) for v in p["item_candidates"])


def _treasure(item):
    return (item.get("kind") == "score" and item.get("observed_score") == 8000
            and item.get("item_id") is None and item.get("center_x") is not None
            and item.get("lane_y") is not None)


FIRE = "0x022B"


def _fire(item):
    return (item.get("item_id") == FIRE and item.get("kind") == "inventory"
            and item.get("center_x") is not None and item.get("lane_y") is not None)


def _count_fire(p):
    return sum(v["count"] for v in p["item_candidates"] if v["id"] == FIRE)


def stop_reason(state, count, baseline=None, *, check_position=True, collect_fire=False, lineup=None):
    """Fail closed when the observed scene no longer matches this narrow exercise."""
    if state.get("chapter") != 1 or state.get("section_signal") != 0:
        return "离开第一章开场或场景字段不完整"
    if state.get("prompt") or state.get("transition") or state.get("pause_combat"):
        return "对话、切场或暂停战斗"
    if state.get("boss") or state.get("second_boss"):
        return "出现首领"
    floor = state.get("drops", ())
    if sum(_fire(item) for item in floor) > 1:
        return "多处火焰弹，先分配"
    if state.get("chests") or any(not (_treasure(d) or (collect_fire and _fire(d))) for d in floor):
        return "有道具、未识别掉落或箱子，先分配"
    players = state.get("players", {})
    if set(players) != set(range(1, count+1)):
        return "席位有变化或暂时不可见"
    collected = ""
    for seat, (code, name) in enumerate(lineup or TEAMS[count], 1):
        p = players[seat]
        if p.get("character_id") != code:
            return f"{seat}P 未确认是{name}"
        if p.get("open_panel"):
            return f"{seat}P 正在开盘"
        if check_position and (not p.get("position_valid") or p.get("lane_y") is None
                               or p.get("center_x") is None):
            return f"{seat}P 脚底或位置不明"
        idx = p.get("sprite_index")
        if type(idx) is not int or not 0 <= idx < len(state.get("sprites", ())):
            return f"{seat}P 朝向不明"
        if any(p.get(k) is None for k in ("score", "hp_pixels", "lives_with_current", "item_candidates")):
            return f"{seat}P 状态不完整"
        if p["hp_pixels"] <= 16 or p["lives_with_current"] <= 0:
            return f"{seat}P 体力不足"
        if baseline:
            old = baseline["players"][seat]
            if p["hp_pixels"] < old["hp_pixels"] or p["lives_with_current"] < old["lives_with_current"]:
                return f"{seat}P 受伤，停下复盘"
            if _fingerprint(p) != _fingerprint(old):
                if collect_fire and _count_fire(p) > _count_fire(old):
                    collected = f"{seat}P 已拾取火焰弹，核对余量"
                else:
                    return f"{seat}P 背包有变化"
    return collected


def fire_runner(state, drop):
    """Pick once by distance. Exclude a full bag without room to stack."""
    p = state["players"]
    candidates = [i for i, row in p.items() if _count_fire(row) < 9
                  and (len(row["item_candidates"]) < 8 or _count_fire(row))]
    return min(candidates, key=lambda i: (
        abs(p[i]["center_x"]-drop["center_x"]) + 3*abs(p[i]["lane_y"]-drop["lane_y"]),
        _count_fire(p[i]), i), default=None)


def decide(state, tick, fire_seat=None):
    """Run only after stop_reason(). Return four masks and the enemy slots being targeted."""
    players, enemies = state["players"], state["enemies"]
    pair = len(players) == 2
    foes = [e for e in enemies if not e.get("is_boss") and e["xywh"][3] >= 20
            and 0 <= e["center_x"] < 448 and 85 <= e["lane_y"] < 224]
    claimed = set()
    # One runner for the known score pickup. All others keep fighting.
    treasure = next((d for d in state.get("drops", ()) if _treasure(d)), None)
    runner = None
    if fire_seat:
        treasure = next(d for d in state["drops"] if _fire(d))
        runner = fire_seat
    elif treasure:
        def steps(i):
            p = players[i]
            return abs(p["center_x"]-treasure["center_x"]) + 3*abs(p["lane_y"]-treasure["lane_y"]), i
        runner = min(players, key=steps)
    masks, targets = list(NEUTRAL), [None] * 4
    for seat in sorted(players):
        p = players[seat]
        x, y = p["center_x"], p["lane_y"]
        if seat == runner:
            dx, dy = treasure["center_x"]-x, treasure["lane_y"]-y
            mask = 0
            if abs(dx) > 13:
                mask |= RIGHT if dx > 0 else LEFT
            if abs(dy) > 8:
                mask |= DOWN if dy > 0 else UP
            if not mask and (tick+seat) % 2 == 0:
                mask = A
            masks[seat-1] = mask
            targets[seat-1] = -2 if fire_seat else -1
            continue
        if not foes:
            # Spread out while approaching. Never tap A just to advance.
            line = 150 + (seat-1)*18
            masks[seat-1] = RIGHT | (UP if y > line+8 else DOWN if y < line-8 else 0)
            continue

        def priority(foe):
            target_x = foe["center_x"]
            cost = abs(target_x-x) + (1 if pair else 3)*abs(foe["lane_y"]-y)
            if pair:
                # Keep a partner near mid-screen when a launched target flies to the edge.
                cost += 6*max(0, x-300 if target_x > x else 145-x)
            duplicate = (35 if pair else 64) if foe["slot"] in claimed else 0
            return cost + duplicate, foe["slot"]

        target = min(foes, key=priority)
        claimed.add(target["slot"])
        targets[seat-1] = target["slot"]
        dx, dy = target["center_x"]-x, target["lane_y"]-y
        reach = (PAIR_REACH if pair else PARTY_REACH)[p["character_id"]]
        left = bool(state["sprites"][p["sprite_index"]][5] & 1)
        mask = 0
        if abs(dy) > 10:
            mask |= UP if dy < 0 else DOWN
        if abs(dx) > reach or (abs(dx) > 18 and left != (dx < 0)):
            mask |= LEFT if dx < 0 else RIGHT
        aligned = abs(dy) <= (15 if pair else 14) and abs(dx) <= reach+(19 if pair else 16)
        if aligned and (tick+seat+int(pair)) % 2 == 0:
            mask |= A
        masks[seat-1] = mask
    if fire_seat:
        for seat, p in players.items():
            if seat != fire_seat and abs(p["center_x"]-treasure["center_x"]) < 60 and abs(p["lane_y"]-treasure["lane_y"]) < 32:
                masks[seat-1] &= ~A
    return tuple(masks), tuple(targets)


def _limits(count, frames):
    if type(count) is not int or count not in TEAMS:
        raise ValueError("只支持 2、3 或 4 人的独立练习")
    if type(frames) is not int or not INTERVAL <= frames <= LIMIT or frames % INTERVAL:
        raise ValueError(f"练习帧数应在 {INTERVAL} 到 {LIMIT} 之间且为 {INTERVAL} 的倍数")


def practice(g, count, frames=LIMIT, *, preview=None, collect_fire=False):
    """Take over a freshly verified opening. No loads, retries, coins or OS input."""
    _limits(count, frames)
    start = g.frame
    if start != OPEN[count] or g.fps != 60 or g.region != 0:
        raise ValueError("请先在新开的大陆 204 实例中完成对应开局")
    baseline, last, observed = None, None, start
    attacks = [0]*count
    simultaneous = waiting = neutral = 0
    previous, label = NEUTRAL, "核对开局"
    fire_seat = None
    for tick in range(frames//INTERVAL+1):
        if g.frame != start + tick*INTERVAL:
            raise RuntimeError("实际机台帧数与练习步长不一致")
        state = read_ram(g.ram(), sprites=True)
        reason = stop_reason(state, count, baseline, check_position=False, collect_fire=collect_fire)
        obscured = not reason and any(not p.get('position_valid') or p.get('lane_y') is None
                                    or p.get('center_x') is None for p in state['players'].values())
        if obscured and (waiting >= 6 or baseline is None):
            reason = '位置不明，暂停追击'
        players = state.get("players", {})
        if all(players.get(i, {}).get("character_id") == code and
               all(players[i].get(k) is not None for k in ("score", "hp_pixels", "item_candidates"))
               for i, (code, _) in enumerate(TEAMS[count], 1)):
            last, observed = state, g.frame
        if collect_fire and not reason and not obscured:
            drop = next((d for d in state["drops"] if _fire(d)), None)
            if drop is None and fire_seat:
                reason = "火焰弹已离开画面，未确认拾取"
            elif drop and not fire_seat:
                fire_seat = fire_runner(state, drop)
                if fire_seat is None:
                    reason = "没有合适的背包空格"
        if not reason and g.frame-start >= frames:
            reason = "达到练习帧数"
        if preview:
            preview(g, previous, reason or label)
        if reason:
            break
        if baseline is None:
            baseline = state
        if obscured:
            # A long spear can move the sprite centre briefly outside the screen.
            # Never steer with old coordinates or guess which way to turn.
            waiting += 1
            neutral += 1
            previous, label = NEUTRAL, "全松，等武将回到画面内"
            g.step(INTERVAL, *NEUTRAL)
            continue
        waiting = 0
        masks, targets = decide(state, tick, fire_seat)
        label = "  ".join(f"{i}P 接火焰弹" if v == -2 else f"{i}P 拾分" if v == -1 else
                          f"{i}P→敌{v}" if v is not None else f"{i}P 前进"
                          for i, v in enumerate(targets[:count], 1))
        for i, mask in enumerate(masks[:count]):
            attacks[i] += bool(mask & A)
        simultaneous += sum(bool(x) for x in masks) >= 2
        g.step(INTERVAL, *masks)
        previous = masks
    rows = []
    if baseline and last:
        for seat, (_, name) in enumerate(TEAMS[count], 1):
            old, p = baseline["players"][seat], last["players"][seat]
            rows.append(dict(seat=seat, name=name, hp=p["hp_pixels"], delta_hp=p["hp_pixels"]-old["hp_pixels"],
                             points=p["score"]-old["score"], attacks=attacks[seat-1],
                             fire=_count_fire(p), delta_fire=_count_fire(p)-_count_fire(old)))
    return dict(start=start, end=g.frame, observed_until=observed, reason=reason,
                simultaneous=simultaneous, neutral=neutral, fire_seat=fire_seat, players=rows)


def run(args):
    _limits(args.players, args.frames)
    count = args.players
    viewer = None
    try:
        with PGM(args.roms, region=0, exe=args.exe) as g:
            if count == 2:
                duo.start(g)
            else:
                party.start(g, count)
            preview = None
            if args.watch:
                options = dict(speed=args.speed, paused=args.paused)
                if count == 2:
                    viewer = spectate.Spectator(title="双人接敌练习", **options)

                    def preview(game, buttons, label):
                        viewer.preview(game, buttons[0], buttons[1], label)
                else:
                    viewer = party.PartyViewer(count, live=True, **options)
                    preview = viewer.preview
            result = practice(g, count, args.frames, preview=preview, collect_fire=args.collect_fire)
        print(f'F{result["start"]} → F{result["end"]}　{result["reason"]}　'
              f'多席同时输入 {result["simultaneous"]} 次　统计至 F{result["observed_until"]}')
        for row in result["players"]:
            print(f'{row["seat"]}P {row["name"]}　得分 {row["points"]:+}　'
                  f'血条 {row["hp"]}（{row["delta_hp"]:+}）　点 A {row["attacks"]} 次　'
                  f'火焰弹 {row["fire"]}（{row["delta_fire"]:+}）')
        if viewer:
            viewer.finish()
        return 0 if result["players"] else 1
    finally:
        if viewer:
            viewer.close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path)
    p.add_argument("--exe", type=Path)
    p.add_argument("--players", type=int, choices=tuple(TEAMS), default=2)
    p.add_argument("--frames", type=int, default=LIMIT)
    p.add_argument("--collect-fire", action="store_true", help="尝试分配并拾取首处火焰弹，再核对背包")
    p.add_argument("--watch", action="store_true")
    p.add_argument("--paused", action="store_true")
    p.add_argument("--speed", type=float, choices=(0.25, 0.5, 1, 2, 4, 8), default=1)
    args = p.parse_args(argv)
    if not args.watch and (args.paused or args.speed != 1):
        p.error("暂停和播放速度需要 --watch")
    try:
        return run(args)
    except spectate.SpectatorClosed:
        return 0
    except (RuntimeError, ValueError, OSError, BadZipFile, spectate.TclError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
