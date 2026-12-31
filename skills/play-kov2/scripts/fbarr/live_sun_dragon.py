"""Maintain a right-wall attack during the temporary Blue Dragon effect."""

if __package__:
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


def _active(s):
    return bool(((s.get("effects") or {}).get("artifact_counters") or {}).get("0x0212"))


class DragonPress:
    """A fresh recovery after the first launch, including brief HUD loss."""

    @staticmethod
    def ready(s, c, m):
        p, z = ((s.get("players") or {}).get(i, {}) for i in (1, 2))
        e, a, b = m[28], m[36], m[37]
        return (_active(s) and p.get("gauge_full") == z.get("gauge_full") == 5
                and p.get("weapon_id_hint") == "0x0262" and z.get("weapon_id_hint") == "0x0243"
                and not p.get("open_panel") and not z.get("open_panel") and not s.get("pause_combat")
                and (bag(z) or {}).get("0x0213") == 1
                and all(h["mode"] == 2 and not h["vertical_offset"] for h in (a, b))
                and e["mode"] == 8 and e["world_x"] >= 1850 and e["world_y"] >= 235
                and 0 < e["world_x"]-b["world_x"] < 96 and 0 < b["world_x"]-a["world_x"] < 128
                and abs(e["world_y"]-b["world_y"]) <= 25
                and any(c.get(j, {}).get("role") == 69 and c[j].get("hp") for j in range(29, 36)))

    def __init__(self, f, c):
        self.start, self.last = f, f-1
        self.health = c[28]["hp"]
        self.targets = tuple(j-27 for j in range(28, 36) if c.get(j, {}).get("hp"))
        self.casts = [(f, RIGHT), (f, RIGHT)]
        self.seen = [f, f]
        self.tiger = self.split = self.evade = None

    def poll(self, f, s, c, m):
        e, a, b = m[28], m[36], m[37]
        p, z = ((s.get("players") or {}).get(i, {}) for i in (1, 2))
        # A rising spear hides its portrait briefly. The combat slots are
        # still checked by IceSun and a missing HUD cannot start a cast.
        if (self.last != f-1 or f-self.start > 2400 or not (p or z)
                or p.get("open_panel") or z.get("open_panel") and (not self.tiger or self.tiger.done)):
            return
        if c[28]["hp"] != getattr(self, "remaining", None):
            self.remaining, self.hit = c[28]["hp"], f
        elif f-self.hit > 420:
            return
        for i, (hero, weapon) in enumerate(((p, "0x0262"), (z, "0x0243"))):
            if hero and hero.get("weapon_id_hint") == weapon:
                self.seen[i] = f
            elif hero or f-self.seen[i] > 24 or self.tiger and not self.tiger.done:
                return
        self.last = f
        age = f-self.start
        if age < 12:
            return (motion_key("46B", RIGHT, age) or 0,
                    motion_key("28B", RIGHT, age) or 0), "孙权撞墙，落雷术拦后豹，子龙朱雀追落点"
        x, y, hp = e["world_x"], e["world_y"], c[28]["hp"]
        if (self.tiger is None and _active(s) and e["mode"] == 8 and hp < self.health
                and a["mode"] == b["mode"] == 2 and x > b["world_x"]
                and not s.get("pause_combat") and (bag(z) or {}).get("0x0213") == 1):
            self.tiger = _Seal(f, "0x0213", 1, once=True)

        def attack(i, h, hero, move):
            if i and self.tiger and not self.tiger.done:
                return self.tiger.poll(f, s, 2, hero, h)
            start, facing = self.casts[i] or (None, RIGHT)
            side = RIGHT if h["world_x"] < x else LEFT
            if (_active(s) and hero.get("gauge_full") and h["mode"] == 2
                    and (start is None or f-start > 60) and (e["mode"] != 8 or hp < self.health-64)):
                start, facing = self.casts[i] = f, side
            if start is not None and f-start < 15:
                return motion_key(move, facing, f-start) or 0
            dy = y-h["world_y"]
            return (DOWN if dy > 7 else UP if dy < -7 else side) | (A if (age-12+5*i) % 10 < 4 else 0)

        # A fresh motion may begin as soon as the initial hit lands.
        if age == 12:
            self.casts = [None, None]
        first, second = attack(0, a, p, "46B"), attack(1, b, z, "28B")
        if (self.split is None and hp <= 300 and x >= 1850 and e["mode"] == 8
                and a["world_x"] > b["world_x"] and b["world_y"] >= 235):
            self.split = f
        if self.split is not None and f-self.split < 80:
            second = UP
        if (hp < 200 and e["mode"] == 3 and 0 < x-a["world_x"] < 130
                and a["mode"] == 2 and self.evade is None):
            self.evade = f
        if self.evade is not None and f-self.evade < 55:
            return (UP, second), "孙权第二次贴身反击，普通孔明上移离开攻击线"
        if (200 <= hp < 255 and e["mode"] == 3 and 0 < x-a["world_x"] < 130
                and a["mode"] == 2 and c[36]["hp"] > 9):
            first = A | B
            return (first, second), "孙权近身起手，普通孔明用 A+B 避开第一击"
        if self.tiger and not self.tiger.done:
            return (first, second), "孙权被击倒，血赵云使用一次白虎神器，普通孔明继续压制"
        if self.split is not None and f-self.split < 80:
            return (first, second), "孙权在右下角倒地，血赵云走上路错开起身攻击"
        if _active(s):
            return (first, second), "青龙神器仍在，按孙权受击情况接落雷术和子龙朱雀"
        return (first, second), "青龙神器已结束，沿孙权脚线交替普通攻击"
