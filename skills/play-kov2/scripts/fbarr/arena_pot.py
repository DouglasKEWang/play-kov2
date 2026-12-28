"""Solo challenge, validated item wheel. When the threat closes, release the menu without using an item."""

if __package__:
    from .solo_nanjun import Select
else:
    from solo_nanjun import Select
if __package__:
    from .arena_pickup import _bag
else:
    from arena_pickup import _bag
if __package__:
    from .live_items import WATER
else:
    from live_items import WATER
if __package__:
    from .kov2_state import item_ready
else:
    from kov2_state import item_ready
if __package__:
    from .pgm import C, D
else:
    from pgm import C, D

DRINK = "神龙古水"
RESERVE = "重敌补气"


def reserve_pair(hp, foes, supply=2):
    if (
        type(hp) is not int
        or not 0 < hp <= 128
        or len(foes) != 2
        or type(supply) is not int
        or not 2 <= supply <= 9
    ):
        return False
    if any(type(role) is not int or type(health) is not int for role, health in foes):
        return False
    by_role = dict(foes)
    if hp > 96:
        # Limited to the two intact bars. A partially spent bar is a real cost.
        return supply >= 4 and by_role == {31: 1056, 39: 1056}
    if set(by_role) == {31, 39}:
        return min(by_role.values()) >= 1000
    if set(by_role) in ({40, 42}, {46, 42}):
        return by_role[42] >= 600 and by_role.get(40, by_role.get(46)) >= 1000
    return False


def emergency(p, c, slots):
    return (
        len(slots) == 2
        and len(set(slots)) == 2
        and type(p.get("gauge_full")) is int
        and p.get("gauge_full") == 1
        and stock(p) >= 2
        and reserve_pair(
            c.get(36, {}).get("hp"),
            [(c.get(i, {}).get("role"), c.get(i, {}).get("hp")) for i in slots],
            stock(p),
        )
    )


def stock(p):
    return (_bag(p) or {}).get(WATER, 0)


def alert(s):
    return any(s.get(k) for k in ("hit_lanes", "hit_labels", "edge_attacks"))


def after_rider(c, slots):
    """One active halberd and a confirmed, retired partner. Never infer a zero."""
    if len(slots) != 2 or set(slots) != {28, 29}:
        return ()
    for live, other in ((28, 29), (29, 28)):
        boss = c.get(live) or {}
        rider = c.get(other) or {}
        if (
            boss.get("role") in (40, 46)
            and boss.get("form") == boss.get("role")
            and type(boss.get("hp")) is int
            and boss["hp"] > 360
            and rider.get("role") in (42, 45)
            and rider.get("form") == rider.get("role")
            and type(rider.get("hp")) is int
            and rider["hp"] == 0
        ):
            return (live,)
    return ()


def hard_pair(foes, stocked):
    """A second drink at zero, only with both tracked opponents still alive."""
    if (
        type(stocked) is not int
        or not 2 <= stocked <= 9
        or len(foes) != 2
        or any(type(role) is not int or type(hp) is not int or hp <= 0 for role, hp in foes)
    ):
        return False
    roster = {role for role, hp in foes}
    total = sum(hp for role, hp in foes)
    return (roster == {31, 39} and total > 600) or (roster == {23, 44} and stocked >= 4 and total > 440)


def repeat_water(earlier, paid, count, foes, *, survivor=False):
    """Keep one spare. Only bonus encounters justify three bottles."""
    if (
        type(earlier) is not int
        or earlier not in (1, 2)
        or type(paid) is not int
        or type(count) is not int
        or count > 9
        or count <= earlier
    ):
        return False
    if survivor:
        return (
            len(foes) == 1
            and foes[0][0] in (40, 46)
            and type(foes[0][1]) is int
            and foes[0][1] > 360
            and paid >= 5 * earlier
            and count >= 3
        )
    if not foes or any(type(i) is not int or type(h) is not int or h <= 0 for i, h in foes):
        return False
    pair = {i for i, _ in foes}
    left = sum(hp for _, hp in foes)
    if earlier == 2:
        return pair in ({40, 42}, {46, 42}) and paid >= 10 and left > 360
    if pair in ({31, 39}, {23, 44}):
        return paid >= 5 and hard_pair(foes, count)
    return pair in ({37, 43}, {40, 42}, {46, 42}, {44}) and paid >= 5 and left > 180


def calm(c, m, slots):
    me = m.get(36) or {}
    x, y = me.get("world_x"), me.get("world_y")
    if x is None or y is None or me.get("mode") != 2 or me.get("vertical_offset") != 0:
        return False
    if not slots or any((c.get(i) or {}).get("hp") and i not in slots for i in range(28, 36)):
        return False
    for i in slots:
        foe, foot = c.get(i) or {}, m.get(i) or {}
        if not foe.get("hp") or foe.get("role") != foe.get("form"):
            return False
        if foot.get("world_x") is None or foot.get("world_y") is None or foot.get("mode") in (0, None, 11):
            return False
        dx, dy = abs(foot["world_x"] - x), abs(foot["world_y"] - y)
        if foe.get("role") == 39 and foot["mode"] == 3 and dx <= 330 and dy <= 33:
            return False
        if dx < 130 and dy < 45 or foot["mode"] == 3 and dx < 240 and dy < 33:
            return False
    return True


class Drink:
    def __init__(self, f, p, *, reserve=False, tail=(), pair=()):
        self.pair = tuple(pair)
        self.tail = tail
        self.reserve = reserve
        self.start = f
        self.hero = p.get("character_id")
        self.quantity = stock(p)
        self.selector = Select()
        self.pressed = self.finished = None
        self.success = False

    def poll(self, f, s, c, m, slots):
        p = s.get("players", {}).get(1) or {}
        if self.finished is not None:
            return
        valid = (
            set(s.get("players") or {}) == {1}
            and self.hero is not None
            and p.get("character_id") == self.hero
            and s.get("chapter_signal") == 8
            and not s.get("transition")
            and not p.get("form_hint")
            and c.get(36, {}).get("hp")
        )
        if valid and self.pressed is not None:
            if (
                p.get("panel_closed")
                and p.get("gauge_full") == 5
                and _bag(p) is not None
                and stock(p) == self.quantity - 1
                and (self.quantity > 1 or p.get("hud_item_id") != WATER)
            ):
                self.finished, self.success = f, True
                return
            if f - self.pressed < 35:
                return 0, "确认神龙古水数量和气量"
        elif (
            valid
            and f - self.start < 75
            and self.quantity
            and not s.get("hit_lanes")
            and not s.get("hit_labels")
            and (emergency(p, c, slots) if self.reserve else p.get("gauge_full") == 0)
            and stock(p) == self.quantity
            and (not self.tail or (not alert(s) and self.tail == after_rider(c, slots)))
            and (
                not self.pair
                or (
                    not alert(s)
                    and tuple((c.get(i) or {}).get("role") for i in slots) == self.pair
                    and hard_pair([(c[i].get("role"), c[i].get("hp")) for i in slots], stock(p))
                )
            )
            and calm(c, m, self.tail or slots)
        ):
            press = self.selector.choose(f, s, p, WATER, expected=self.quantity)
            # A cropped enemy is a cue. A confirmed lane, missing player
            # position or unclosed inventory must veto the use button.
            if press is True and not s.get("position_suspended") and item_ready(s, 1, WATER, self.quantity):
                self.pressed = f
                return D, ("双敌血厚，留一格时补气" if self.reserve else "气不足一格，喝一瓶神龙古水")
            if type(press) is int and not press & D:
                return press, "选中神龙古水"
        self.finished = f
        if valid and p.get("open_panel") == "items":
            return C, "风险升高，收起道具栏"
