"""Local control protocol for verified 204 openings. No network or desktop keys."""
from itertools import groupby, zip_longest
import re
from zlib import crc32

if __package__:
    from . import coach, duo, party, pgm, spectate
    from .kov2_state import read_ram
else:
    import coach, duo, party, pgm, spectate
    from kov2_state import read_ram


MAX_FRAMES = 120
MAX_MOVES = 4096
VECTOR = {"1": pgm.DOWN | pgm.LEFT, "2": pgm.DOWN, "3": pgm.DOWN | pgm.RIGHT,
          "4": pgm.LEFT, "5": 0, "6": pgm.RIGHT, "7": pgm.UP | pgm.LEFT,
          "8": pgm.UP, "9": pgm.UP | pgm.RIGHT}
PART = re.compile(r"([1-9]?)([ABCD]{0,4})(?::([1-9][0-9]{0,2}))?")
LEGACY_FORMAT = "play-kov2/1"
FORMAT = "play-kov2/2"


def sequence(text, *, remote=False):
    """One seat. Each space starts a new chord, never inherited keys."""
    if type(text) is not str or not 1 <= len(text) <= 400 or not text.isascii() or not text.strip():
        raise ValueError("每席要填一段按键。空等写 5:4")
    seq = []
    for token in text.upper().split():
        m = PART.fullmatch(token)
        if not m or not (m[1] or m[2]) or len(set(m[2])) != len(m[2]):
            raise ValueError("按键格式为一个数字方向加可选 ABCD，持续帧写在冒号后。例如 2 3 6A:4")
        if remote and (m[2] not in ("", "A", "B", "C") or (m[2] == "C" and m[1] not in ("4", "6"))):
            raise ValueError("API 练习只允许方向、单次攻击或跳跃、横向格挡")
        mask = VECTOR[m[1] or "5"] | sum(pgm.KEYS[b.lower()] for b in m[2])
        n = int(m[3] or 4)
        if len(seq) + n > (24 if remote else MAX_FRAMES):
            raise ValueError("按键片段超出本次帧数上限")
        seq.extend([mask] * n)
    return seq


def timeline(moves, players, *, remote=False):
    if type(players) is not int or players not in coach.TEAMS:
        raise ValueError("只支持 2、3、4 人练习")
    seats = {str(i) for i in range(1, players + 1)}
    if type(moves) is not dict or not moves or not moves.keys() <= seats or (remote and moves.keys() != seats):
        raise ValueError("核对在场机位。API 必须逐席给出动作")
    per_seat = [sequence(moves[s], remote=remote) if s in moves else [] for s in ("1", "2", "3", "4")]
    return [(sum(1 for _ in frames), chord) for chord, frames in groupby(zip_longest(*per_seat, fillvalue=0))]


def opening(g, players, *, legacy=False):
    if type(players) is not int or players not in coach.TEAMS:
        raise ValueError("请使用 2、3 或 4 名 AI")
    if players == 2:
        duo.start(g, legacy=legacy)
    else:
        party.start(g, players, legacy=legacy)
    board = read_ram(g.ram(), sprites=True)
    issue = coach.stop_reason(board, players)
    if issue:
        raise RuntimeError("开场核对失败，" + issue)
    state = observe(g, board)
    if not legacy:
        marks = duo.UNLOCKS if players == 2 else party.UNLOCKS
        state["unlocked_at"] = {item: f for f, item in marks.items()}
    return state


def _item(code):
    return spectate.ITEMS.get(code, code)


def _position(p):
    return {"x": p.get("center_x"), "y": p.get("lane_y")}


def _player(p, sprites):
    idx = p.get("sprite_index")
    flip = sprites[idx][5] if type(idx) is int and 0 <= idx < len(sprites) else None
    items = [*p.get("item_candidates", []), *p.get("spent_seals", [])]
    name = {5: "普通孔明", 2: "普通赵云"}.get(p.get("character_id"), p.get("character_name"))
    row = dict(name=name, form=p.get("form_hint"), **_position(p),
               facing_hint={0: "right", 1: "left"}.get(flip) if p.get("position_valid") else None,
               hp=p.get("hp_pixels"), lives=p.get("lives_with_current"), score=p.get("score"),
               gauge=p.get("gauge_full"), weapon_hint=_item(p.get("weapon_id_hint")),
               selected=_item(p.get("hud_item_id")), panel=p.get("open_panel"),
               inventory=[[_item(v["id"]), v["count"]] for v in sorted(items, key=lambda it: it["slot"])])
    if p.get("clipped_edge"):
        row["clipped_edge"] = p["clipped_edge"]
    armor = p.get("equipment_candidates", [])
    if len(armor) == 1 and armor[0]["count"] == 1:
        row["armor_hint"] = _item(armor[0]["id"])
    if p.get("panel_slots"):
        row["options"] = [[v["direction"], _item(v["id"]), v["count"]] for v in p["panel_slots"]]
    return row


def observe(g, board=None):
    """Use game values only. Omit memory bytes, filesystem paths and emulator details."""
    if board is None:
        board = read_ram(g.ram(), sprites=True)
    out = {"frame": g.frame, "picture_crc32": f"{crc32(g.screen()):08x}",
           "chapter": board.get("chapter"), "section": board.get("section_signal"),
           "timer": board.get("timer_hint"),
           "players": {str(i): _player(p, board["sprites"]) for i, p in board["players"].items()},
           "enemies": [dict(_position(v), slot=v["slot"], boss=v.get("is_boss")) for v in board["enemies"]],
           "drops": [dict(_position(v), kind=v.get("kind"), item=_item(v.get("item_id")),
                          **({"possible": [_item(x) for x in v["possible_ids"]]} if v.get("possible_ids") else {}))
                     for v in board["drops"]]}
    for field in ("boss", "second_boss", "transition", "pause_combat", "prompt", "choice_marks",
                  "position_suspended", "effects", "gear_labels", "exit_hint"):
        if board.get(field):
            out[field] = board[field]
    if board.get("chests"):
        out["chests"] = [_position(v) for v in board["chests"]]
    return out


def check_seats(state, count):
    """Some actors disappear for a few frames when a summoned general leaves."""
    missing = [str(i) for i in range(1, count + 1) if str(i) not in state["players"]]
    if missing:
        state["unseen_seats"] = missing
        state["pause_combat"] = True
        state["hint"] = "席位暂不可见，不能据此判断阵亡。核对画面，必要时只松手等几帧"
    return state


def opening_issue(g, players):
    """Stop model-controlled practice before menus, pickups or a change of scene."""
    if not coach.OPEN[players] <= g.frame < coach.OPEN[players] + coach.LIMIT:
        return "已超出第一屏练习范围"
    board = read_ram(g.ram(), sprites=True)
    reason = coach.stop_reason(board, players)
    if reason:
        return reason
    if board.get("choice_marks") or board.get("position_suspended"):
        return "正在选择或角色位置不明确"
    if board.get("drops"):
        return "有掉落物，需要先分配"
    if any(v.get("form_hint") for v in board["players"].values()):
        return "角色形态有变化"
    if not any(not v.get("is_boss") and 0 <= v["center_x"] < 448 and 85 <= v["lane_y"] < 224
               for v in board["enemies"]):
        return "画面内没有可确认的杂兵"
    return ""


def prompt_state(state):
    """Allow only the combat measurements needed for this exercise."""
    return {"frame": state["frame"],
            "pads": {k: {name: p[name] for name in ("name", "x", "y", "facing_hint", "hp", "gauge", "score")}
                     for k, p in state["players"].items()},
            "foes": [[p["x"], p["y"]] for p in state["enemies"]
                     if not p.get("boss") and 0 <= p["x"] < 448 and 85 <= p["y"] < 224]}


def remote_move(g, players, at, moves):
    reason = opening_issue(g, players)
    if reason:
        raise ValueError(reason)
    duration = 1 + sum(n for n, _ in timeline(moves, players, remote=True))
    if g.frame + duration > coach.OPEN[players] + coach.LIMIT:
        raise ValueError("本次输入会超出第一屏练习范围")
    state = apply(g, players, at, moves, remote=True)
    state["stop"] = opening_issue(g, players)
    if any(v.get("hp", 0) < 0 or v.get("lives", 0) < 0 or v.get("inventory_changed")
           for v in state["delta"].values()):
        state["stop"] = "队员受伤或背包变化，先复盘"
    return state


def delta(before, after):
    result = {}
    for seat, p in after["players"].items():
        old = before["players"].get(seat)
        if not old:
            continue
        changes = {k: p[k] - old[k] for k in ("hp", "score", "lives", "gauge")
                   if type(p.get(k)) is int and type(old.get(k)) is int and p[k] != old[k]}
        if p.get("inventory") != old.get("inventory"):
            changes["inventory_changed"] = True
        if p.get("armor_hint") != old.get("armor_hint"):
            changes["armor_changed"] = True
        if changes:
            result[seat] = changes
    return result


def apply(g, players, at, moves, *, remote=False):
    if type(at) is not int or at != g.frame:
        raise ValueError(f"旧局面。当前帧 {g.frame}，请重新观察")
    rows = timeline(moves, players, remote=remote)
    before = observe(g)
    for n, masks in rows:
        g.step(n, *masks)
    g.step(1)  # one explicit neutral frame at every handoff
    after = check_seats(observe(g), players)
    after["delta"] = delta(before, after)
    after["advanced"] = after["frame"] - at
    return after


def stamp(state):
    return [state["frame"], state["picture_crc32"]]


def record(players, start):
    return {"format": FORMAT, "players": players, "start": stamp(start), "moves": []}


def remember(log, moves, state):
    log["moves"].append([moves, *stamp(state)])


def validate(log):
    if (not isinstance(log, dict) or set(log) != {"format", "players", "start", "moves"}
            or type(log["players"]) is not int or log["players"] not in coach.TEAMS
            or log["format"] not in (FORMAT, LEGACY_FORMAT)
            or type(log["moves"]) is not list or len(log["moves"]) > MAX_MOVES):
        raise ValueError("无法识别这份按键记录")
    players = log["players"]
    expected = coach.OPEN[players]
    for i, row in enumerate([log["start"], *log["moves"]]):
        if type(row) is not list or len(row) != (3 if i else 2):
            raise ValueError("检查按键记录的结构")
        if i:
            expected += 1 + sum(n for n, _ in timeline(row[0], players))
        if (type(row[-2]) is not int or row[-2] != expected or type(row[-1]) is not str
                or not re.fullmatch("[a-f0-9]{8}", row[-1])):
            raise ValueError("按键记录的帧数或画面校验值有误")


def replay(g, log):
    validate(log)
    players = log["players"]
    current = opening(g, players, legacy=True) if log["format"] == LEGACY_FORMAT else opening(g, players)
    if stamp(current) != log["start"]:
        raise RuntimeError("开局画面不符")
    for i, (moves, frame, checksum) in enumerate(log["moves"], 1):
        current = apply(g, players, g.frame, moves)
        if stamp(current) != [frame, checksum]:
            raise RuntimeError(f"第 {i} 段复演在帧 {frame} 出现画面差异")
    return {"verified": len(log["moves"]), "observed": current}
