"""One interruptible item wheel for 1–4 managed seats. Read back every use."""
from collections import Counter
from dataclasses import dataclass

if __package__:
    from . import live_throw as throw
    from .item_terrain import RippleWindow
    from .live_courtyard import FIRE_CART
    from .live_items import VECTOR, item_ready, WATER
    from .live_pack import NAMES
    from .live_stern import Stern, WU
    from .live_zhoutai import MILITIA, NAVAL, SWORDS, TORTOISE
    from .pgm import B, C, D
else:
    import live_throw as throw
    from item_terrain import RippleWindow
    from live_courtyard import FIRE_CART
    from live_items import VECTOR, item_ready, WATER
    from live_pack import NAMES
    from live_stern import Stern, WU
    from live_zhoutai import MILITIA, NAVAL, SWORDS, TORTOISE
    from pgm import B, C, D


WEILINGXIAN = "0x021C"
WHITE_TIGER = "0x0213"


@dataclass
class Attempt:
    aim: throw.Aim
    start: int
    identity: tuple
    before: dict
    targets: tuple = ()
    phase: str = "open"
    picked: int = 0
    closed: int = 0


class Items:
    """Only one new throw at a time. A request is not an inventory receipt."""

    def __init__(self):
        self.ripples = RippleWindow()
        self.stats = Counter()
        self.events = []
        self.reset()

    def reset(self, f=0):
        interrupted = getattr(self, "active", None) or getattr(self, "pending", None)
        self.active = self.pending = self.request = self.track = self.flight = None
        self.cool = self.next_menu = f + 24 if interrupted else 0
        self.boosted = False
        self.stern = Stern()
        self.wait = {}
        self.terrain = {}
        self.last = ()
        self.events.clear()

    def note(self, aim, what, **extra):
        move = ("交出" if aim.give else "") + NAMES[aim.code]
        self.events.append(dict(seat=aim.seat, move=move, event=what, **extra))

    def abort(self, f, reason):
        if self.active:
            self.note(self.active.aim, "取消选物", reason=reason)
            self.active = None
            self.next_menu = f + 100
            self.cool = max(self.cool, f + 24)

    def observe(self, f, s, combat, motion, ids, managed):
        self.events.clear()
        self.request = None
        self.terrain = self.ripples.observe(f, s, combat, motion)
        if self.track and self.track[0].seat not in managed:
            self.track = self.flight = None
        if self.pending and self.pending.aim.seat not in managed:
            aim = self.pending.aim
            # A released seat no longer reports events to this controller.
            self.wait[aim.seat, aim.code] = f + 240
            self.pending = None
        if not self.active and any(p.get("open_panel") for p in s.get("players", {}).values()):
            self.cool = max(self.cool, f + 12)
        # Missing sprites are not empty bags. Keep the lock briefly, but
        # never issue another D to find out whether the first was accepted.
        if self.pending:
            use = self.pending
            aim = use.aim
            i, code = aim.seat, aim.code
            actor = combat.get(35+i, {})
            p = s.get("players", {}).get(i) or {}
            now = throw.bag(p)
            before, after = use.before, use.before.copy()
            after[code] -= 1
            if not after[code]:
                del after[code]
            if i in ids and ids[i] == use.identity and now == after:
                if (i == 2 and code in (WU, MILITIA, NAVAL) and (self.stern.returned or code == MILITIA)
                        and combat.get(28, {}).get("role") == 35):
                    self.stern.paid = code
                self.note(aim, "库存确认", before=before[code], after=after.get(code, 0),
                          delay=f-use.start)
                self.stats[f"{i}P {NAMES[code]}{'交出' if aim.give else '消耗'}"] += 1
                self.pending = None
            elif ((i in ids and ids[i] != use.identity) or not actor.get("hp")
                  or (now is not None and now != before) or f-use.start > 48):
                self.note(aim, "未确认扣件")
                self.pending = self.track = None
                self.wait[i, code] = f + 240
        if self.track:
            aim, start, previous = self.track
            if f-start > 110 or s.get("transition"):
                self.track = None
            else:
                # Compare adjacent samples only. A partner may hit between
                # D and the receipt, or replace the target in the same slot.
                for k, (role, form, hp) in list(previous.items()):
                    target = combat.get(k, {})
                    new = target.get("hp")
                    if (role != target.get("role") or form != target.get("form")
                            or type(new) is not int or not 0 <= new <= hp):
                        del previous[k]
                    elif self.pending is not None:
                        previous[k] = role, form, new
                    elif new < hp:
                        self.note(aim, "投后敌方减血", slot=k-27, before=hp, after=new,
                                  delay=f-start)
                        del previous[k]

    def _book_window(self, s, aim, identity, inventory, combat):
        # Validate both before opening the wheel and at the last possible
        # instant. Old requests for Zhang He may survive a controller handoff.
        boss = combat.get(28, {})
        return (not self.boosted and s is not None and s.get("chapter") == 4
                and s.get("phase_byte") == 10 and not s.get("transition")
                and not s.get("second_boss") and not s.get("position_suspended")
                and aim.seat == 2 and identity == (11, 13, 1) and aim.slots == (28,)
                and boss.get("role") == boss.get("form") == 35
                and 215 < (boss.get("hp") or 0) <= 704
                and (combat.get(37, {}).get("hp") or 0) > 0
                and inventory.get(throw.SUN) == 1 and not inventory.get(WATER)
                and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39)))

    def _press(self, f, aim, identity, inventory, combat, s=None):
        # Each approved consumable still needs its original owner and live target.
        if aim.give:
            if aim.code != WATER or inventory.get(WATER) != 1:
                return
        elif aim.code == throw.SUN:
            if not self._book_window(s, aim, identity, inventory, combat):
                return
        elif aim.code in (WU, MILITIA, NAVAL) and combat.get(28, {}).get("role") == 35:
            if (aim.seat != 2 or identity != (11, 13, 1) or aim.slots != (28,)
                    or not self.stern.valid(aim.code, inventory, combat)):
                return
        elif aim.code == MILITIA and combat.get(28, {}).get("role") == 45:
            target = combat[28]
            if (aim.seat != 2 or identity != (11, 13, 1) or aim.slots != (28,)
                    or inventory.get(MILITIA) != 1 or target.get("form") != 45
                    or not 1 < (target.get("hp") or 0) <= 120
                    or not 0 < (combat.get(37, {}).get("hp") or 0) <= 16):
                return
        elif aim.code == SWORDS:
            boss = combat.get(28, {})
            if (aim.seat != 2 or identity != (11, 13, 1) or aim.slots != (28,)
                    or inventory.get(SWORDS) != 1 or boss.get("role") != 36 or boss.get("form") != 36
                    or not 1 < (boss.get("hp") or 0) < 1056
                    or not 32 < (combat.get(37, {}).get("hp") or 0) <= 72):
                return
        elif aim.code in (NAVAL, MILITIA, TORTOISE):
            limit = 8 if aim.code == TORTOISE else 32
            if (aim.seat != 2 or identity != (11, 13, 1) or aim.slots != (28,)
                    or inventory.get(aim.code) != 1 or combat.get(28, {}).get("role") != 36
                    or (combat[28].get("hp") or 0) <= 1
                    or not 0 < (combat.get(37, {}).get("hp") or 0) <= limit):
                return
        elif aim.code == WHITE_TIGER:
            target = combat.get(28, {})
            if (aim.seat != 2 or identity != (11, 13, 1) or aim.slots != (28,)
                    or inventory.get(WHITE_TIGER) != 1 or target.get("role") != 9
                    or target.get("form") != 9 or target.get("hp") != 1408
                    or not 0 < (combat.get(37, {}).get("hp") or 0) <= 40):
                return
        elif aim.code == FIRE_CART:
            if (aim.seat != 2 or identity != (11, 13, 1) or inventory.get(FIRE_CART) != 1
                    or len(aim.slots) != 2 or any(k not in range(28, 36) for k in aim.slots)
                    or tuple(combat.get(k, {}).get("role") for k in aim.slots) != (9, 22)
                    or not combat[aim.slots[0]].get("hp")
                    or not 0 < (combat[aim.slots[1]].get("hp") or 0)*3 <= 704
                    or not 0 < (combat.get(37, {}).get("hp") or 0) <= 24):
                return
        elif aim.code == WEILINGXIAN:
            other = combat.get(37, {})
            partner = (aim.seat == 1 and other.get("role") == other.get("form") == 13
                       and (other.get("hp") or 0) > 0)
            limit = 30 if partner else 24
            if ((aim.seat, identity) not in ((1, (5, 5, 1)), (2, (11, 13, 1))) or aim.slots
                    or inventory.get(WEILINGXIAN) != 1
                    or not 0 < (combat.get(35+aim.seat, {}).get("hp") or 0) <= limit):
                return
        elif aim.code not in (*throw.BASIC, WATER):
            return
        self.targets = {k: (combat[k]["role"], combat[k].get("form"), combat[k]["hp"])
                        for k in aim.slots if aim.code in throw.BASIC}
        targets = tuple((k, *v) for k, v in self.targets.items())
        self.request = Attempt(aim, f, identity, inventory, targets)
        self.hp = combat[35+aim.seat]["hp"]
        button = B | C if aim.give else D
        return button, aim.reason + "，" + ("交出一瓶" if aim.give else "使用") + NAMES[aim.code]

    def wait_for_impact(self, f, combat, motion, free, ids):
        """Advancing before impact can induce an evasive leap. Guard still wins."""
        if not self.flight:
            return
        use, hp = self.flight
        i, code = use.aim.seat, use.aim.code
        age = f-use.start
        limit = {throw.SMOKE: 67, throw.FIRE: 47, throw.LOTUS: 56, throw.GOLD: 25}[code]
        # For a three-burst throw, walking into the first explosion can
        # knock the target clear of both later ones. Do not extend the cap.
        staggered = (code == throw.FIRE and use.identity[0] % 9 not in (5, 7)
                     and any(combat.get(k, {}).get("role") == role
                             and combat[k].get("form") == form
                             and type(combat[k].get("hp")) is int and 0 < combat[k]["hp"] < before
                             and motion.get(k, {}).get("mode") == 8
                             for k, role, form, before in use.targets))
        if (i not in free or ids.get(i) != use.identity or not self.track
                or age >= limit or combat[35+i]["hp"] != hp
                or motion.get(35+i, {}).get("mode") not in (2, 6)
                or (not staggered and len(self.track[2]) < len(use.aim.slots))):
            self.flight = None
            return
        return i, (0, "先看" + NAMES[code] + "落点")

    def finish(self, f, pads):
        self.last = tuple(pads)
        if not self.request:
            return
        aim = self.request.aim
        i = aim.seat
        if i <= len(pads) and pads[i-1] == (B | C if aim.give else D):
            self.pending = self.request
            if aim.code == throw.SUN:
                # One-attempt lock. Only observe() can confirm a spent book.
                self.boosted = True
            self.cool = f + (164 if aim.code == throw.SMOKE else 112)
            self.wait[i, aim.code] = f + (310 if aim.code == throw.SMOKE else 205)
            self.note(aim, "交水按键" if aim.give else "使用按键", reason=aim.reason,
                      targets=[k-27 for k in aim.slots])
            if self.targets:
                self.track = aim, f, self.targets
                self.flight = self.request, self.hp
        self.request = None

    def start(self, f, s, combat, ids, aim):
        i = aim.seat
        p = s["players"][i]
        inventory = throw.bag(p)
        if not inventory or not inventory.get(aim.code) or self.pending or f < self.cool:
            return
        if aim.code == throw.SUN and not self._book_window(s, aim, ids[i], inventory, combat):
            return
        old = self.last[i-1] if i <= len(self.last) else 0
        if item_ready(s, i, aim.code, inventory[aim.code]):
            if not (old & (B | C | D)):
                return self._press(f, aim, ids[i], inventory, combat, s)
            return 0, "松手后重新核对选中物"
        if (f < self.next_menu or not item_ready(s, i, p.get("hud_item_id"))
                or p.get("hud_item_id") == aim.code or aim.give and inventory[aim.code] != 1):
            return
        targets = tuple((k, combat[k]["role"], combat[k].get("form"), combat[k]["hp"])
                        for k in aim.slots)
        self.active = Attempt(aim, f, ids[i], inventory, targets)
        self.note(aim, "准备选物", reason=aim.reason)
        if old:
            self.active.phase = "release"
            return 0, "开盘前松手"
        return C, "开盘找" + NAMES[aim.code]

    def wheel(self, f, s, combat, ids, valid):
        """Read the actual panel, require a selected row and a fresh closed HUD.

        'valid' is called after closing, not when we first saw the enemy.
        Only an owned open panel can receive recovery C. Never chase a
        selection across a handover, scene change, death or ambiguous bag.
        """
        a = self.active
        aim = a.aim
        i, code = aim.seat, aim.code
        p = s.get("players", {}).get(i, {})
        if (ids.get(i) != a.identity or f-a.start > 46 or s.get("transition")
                or s.get("prompt") or s.get("position_suspended")
                or throw.bag(p) != a.before):
            return self.abort(f, "时限、背包或控制权变化")
        name = NAMES[code]
        age = f-a.start
        if a.phase == "release":
            if age >= 3 and item_ready(s, i, p.get("hud_item_id")):
                a.phase, a.start = "open", f
                return C, "开盘找" + name
            if age > 6:
                return self.abort(f, "无法确认开盘条件")
            return 0, "松开方向"
        if a.phase == "close":
            if not p.get("panel_closed") or p.get("open_panel") or f-a.closed < 5:
                return 0, "等收盘"
            # Sprite slots are reused. A replacement in the same lane must
            # not inherit a throw requested for the previous actor.
            for k, role, form, hp in a.targets:
                t = combat.get(k, {})
                if (t.get("role") != role or t.get("form") != form
                        or type(t.get("hp")) is not int or not 1 < t["hp"] <= hp):
                    return self.abort(f, "投掷目标变化")
            if not item_ready(s, i, code, a.before[code]) or not valid(aim):
                return self.abort(f, "选中格或投掷条件变化")
            self.active = None
            return self._press(f, aim, a.identity, a.before, combat, s)
        if age < 9:
            return 0, "等普通道具盘"
        if p.get("open_panel") != "items":
            return self.abort(f, "没有确认普通道具盘")
        row = next((v for v in p.get("panel_slots", ()) if v.get("id") == code
                    and v.get("count") == a.before[code]), None)
        if row and row.get("selected") and (not a.picked or f-a.picked >= 4):
            a.phase, a.closed = "close", f
            return C, "已高亮" + name + "，收盘"
        if age > 21:
            self.abort(f, "没有确认高亮")
            return C, "停止选物，收盘"
        if row and not row.get("selected") and not a.picked:
            key = VECTOR.get(str(row.get("direction")))
            if key:
                a.picked = f
                return key, "转到" + name
        return 0, "等道具高亮"
