"""Independent end-of-story evidence for M204. Never treat a blank HUD as a win."""
if __package__:
    from .live_pack import NAMES as ITEMS
    from .live_throw import bag
else:
    from live_pack import NAMES as ITEMS
    from live_throw import bag


FINAL_NAMES = {9: "孙权", 22: "曹操", 46: "真吕布"}


def solo_bonus(rows, seat=1):
    """Read only this seat's panel. A missing award digit is not a zero."""
    if type(seat) is not int or seat not in (1, 2):
        return
    origin = 224 * (seat - 1)
    panel = title = False
    digits = {}
    for x, y, w, h, palette, flip, shape in rows:
        x -= origin
        if (x, y, w, h, palette, flip, shape) == (0, 0, 112, 84, 29, 0, 0x68C403):
            panel = True
        elif (x, y, w, h, palette, flip, shape) == (8, 90, 96, 17, 13, 0, 0x5694FF):
            title = True
        elif ((y, w, h, palette, flip) == (90, 16, 16, 12, 0)
              and 108 <= x <= 204 and x % 12 == 0 and shape in range(0x568FFF, 0x5690C7, 20)):
            if x in digits:
                return
            digits[x] = (shape-0x568FFF)//20
    if (panel and title and digits and max(digits) == 204
            and 204-min(digits) == (len(digits)-1)*12):
        return sum(n * 10**((204-x)//12) for x, n in digits.items())


class Journey:
    """Summarize a single seat. A vote is an input, a chapter is its observed outcome."""

    def __init__(self, portrait, role):
        self.portrait, self.role = portrait, role
        self.seen = set()
        self.vote = self.pending = None
        self.chapters, self.votes, self.weapons = [], [], []
        self.inventory, self.highs = [], {}
        self.previous_bag = None

    def _holdings(self, f, chapter, p):
        # A drop on the ground and a menu selection prove neither ownership
        # nor usage. Record only a new high verified in two complete bags.
        current = bag(p) if p.get("position_valid") and not p.get("open_panel") else None
        if current and self.previous_bag == (f-1, chapter, current):
            for code, count in current.items():
                if code in ITEMS and count > self.highs.get(code, 0):
                    self.highs[code] = count
                    self.inventory.append(dict(frame=f-1, chapter=chapter, id=code,
                                               name=ITEMS[code], count=count))
        self.previous_bag = (f, chapter, current)

    def observe(self, f, s, c):
        p = (s.get("players") or {}).get(1) or {}
        chapter = s.get("chapter")
        if s.get("prompt") != "choice":
            self.vote = None
        if p.get("character_id") != self.portrait or chapter not in range(1, 7):
            return
        if s.get("prompt") == "choice" and self.vote is None:
            marks = s.get("choice_marks") or {}
            picked = [k for k in ("A", "B") if marks.get(k)]
            if len(picked) == 1:
                self.vote = picked[0]
                self.votes.append(dict(frame=f, chapter=chapter, button=self.vote))
        actor = c.get(36, {})
        if (s.get("transition") or p.get("form_hint") or not p.get("lives_with_current")
                or not actor.get("hp") or actor.get("role") != self.role or actor.get("form") != self.role):
            return
        if chapter not in self.seen:
            branch = {5: "魏", 7: "吴"}.get(s.get("chapter_signal")) if chapter == 5 else None
            self.seen.add(chapter)
            self.chapters.append(dict(frame=f, chapter=chapter, branch=branch,
                                      hp=actor["hp"], lives=p["lives_with_current"]))
        if not s.get("prompt") and not s.get("position_suspended"):
            self._holdings(f, chapter, p)
        weapon = p.get("weapon_id_hint")
        if (weapon and self.pending == (f-1, weapon)
                and (not self.weapons or weapon != self.weapons[-1]["id"])):
            self.weapons.append(dict(frame=f-1, chapter=chapter, id=weapon))
        self.pending = f, weapon

    def report(self):
        return dict(chapters=self.chapters, votes=self.votes, weapons=self.weapons,
                    inventory_highs=self.inventory)


class Finale:
    """Follow the opponents' own slots. Losing a target or a sprite is inconclusive."""

    def __init__(self, seat=1):
        if type(seat) is not int or seat not in (1, 2):
            raise ValueError("结算只支持 1P 或 2P")
        self.seat = seat
        self.active = {}
        self.zero = {}
        self.at = None
        self.score = self.lives = self.hp = 0
        self.panel = self.last_bonus = None
        self.completed = None

    def _party(self):
        if 46 in self.active:
            return (46,)
        return 9, 22

    def observe(self, f, s, c):
        if self.completed is not None:
            return self.completed
        final = (s.get("chapter_signal"), s.get("phase_byte")) == (6, 8)
        seat = getattr(self, "seat", 1)
        bonus = solo_bonus(s.get("sprites") or (), seat) if self.at is not None else None
        player = (s.get("players") or {}).get(seat) or {}
        if (final and bonus is None and s.get("transition") != "scoreboard"
                and getattr(self, "panel", None) is None):
            for i in range(28, 36):
                actor = c.get(i, {})
                who, hp = actor.get("role"), actor.get("hp")
                if who not in FINAL_NAMES or type(hp) is not int:
                    continue
                if hp > 0:
                    # An actor with the same name elsewhere on the map, or
                    # an empty slot from an earlier wave, is not a new fight.
                    if who not in self.active and hp >= 352 and s.get("chapter") == 6:
                        self.active[who] = i
                    if self.active.get(who) == i:
                        self.zero.pop(who, None)
                        self.at = None
                elif hp == 0 and self.active.get(who) == i:
                    self.zero.setdefault(who, f)
            hp = c.get(35 + seat, {}).get("hp")
            if player.get("lives_with_current") and hp:
                self.score = max(self.score, player.get("score") or 0)
                self.hp, self.lives = hp, player["lives_with_current"]
                if self.at is None and all(who in self.zero for who in self._party()):
                    self.at = f
            elif self.at is not None and hp == 0 and player:
                self.at = None
        if self.at is not None and f > self.at and bonus is not None:
            if getattr(self, "panel", None) is None:
                self.panel = f
            # The panel counts up first. Stop only when two consecutive
            # readings agree and the personal total has actually increased.
            total = player.get("score")
            if (bonus > 0 and total == self.score+bonus and
                    getattr(self, "last_bonus", None) == (f-1, bonus, total)):
                self.completed = dict(defeated={FINAL_NAMES[x]: self.zero[x] for x in self._party()},
                                      hp=self.hp, lives=self.lives, score_before_bonus=self.score,
                                      scoreboard=self.panel, bonus=bonus, total=total, settled=f)
            self.last_bonus = f, bonus, total
        return self.completed
