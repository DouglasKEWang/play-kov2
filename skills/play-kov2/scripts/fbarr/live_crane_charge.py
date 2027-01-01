"""Spend Kongming's water before Zuo Ci, then share the dragon after both meters empty."""
if __package__:
    from .live_halberd import HALBERD
    from .live_huarong import _Seal
    from .live_items import VECTOR, WATER
    from .live_moves import motion_key
    from .live_throw import bag, positioned, standing
    from .pgm import C, D, LEFT, RIGHT
else:
    from live_halberd import HALBERD
    from live_huarong import _Seal
    from live_items import VECTOR, WATER
    from live_moves import motion_key
    from live_throw import bag, positioned, standing
    from pgm import C, D, LEFT, RIGHT


DRAGON = "0x0212"
_RING = ("8", "9", "6", "3", "2", "1", "4", "7")


class CraneCharge:
    water = dragon = correction = bird = bolt = None
    drunk = charged = False

    @staticmethod
    def _opening(s, c, m, p, q, keys):
        one, two = m[36], m[37]
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        if not foes:
            return (q.get("gauge_full") == 1 and 0 <= two["world_x"]-one["world_x"] < 35
                    and two["mode"] == 8 and min(one["world_y"], two["world_y"]) >= 235
                    and keys[0] & RIGHT and any(d.get("source") == "crane_approach"
                    and d.get("observed_heal_pixels") == 34 for d in s.get("drops", ())))
        # On the halberd route the water was recovered at the landing. Wait
        # until the last barrel falls and the flying crane is in hitstun.
        if (len(foes) != 1 or not (bag(q) or {}).get(HALBERD) or q.get("gauge_full") != 2
                or not standing(q, two) or keys[0] or not 45 <= one["world_x"]-two["world_x"] <= 135):
            return False
        k = foes[0]
        bird = m.get(k, {})
        return (c[k].get("role") == c[k].get("form") == 44 and c[k]["hp"] > 1
                and positioned(bird) and bird["mode"] == 8 and bird["vertical_offset"] < -48
                and bird["world_x"] < two["world_x"])

    def _steer(self, key, player):
        # Zuo Ci's curse can turn the wheel. Measure the difference between
        # the lit sector and the intended one. _Seal still requires an exact
        # item, count and closed panel before use.
        if not key or key in (C, D) or player.get("open_panel") != "items":
            return key
        rows = player.get("panel_slots") or ()
        target = next((str(r.get("direction")) for r in rows if r.get("id") == DRAGON), None)
        lit = next((str(r.get("direction")) for r in rows if r.get("selected")), None)
        if target not in _RING or lit not in _RING:
            return key
        if self.correction is None:
            self.correction = _RING.index(target)
        else:
            self.correction = (self.correction + _RING.index(target) - _RING.index(lit)) % 8
        return VECTOR[_RING[self.correction]]

    def poll(self, f, s, c, m, keys, *, busy=False):
        if (s.get("phase_byte") != 2 or s.get("section_signal") not in (4, 5)
                or s.get("transition") or s.get("position_suspended") or s.get("prompt")
                or s.get("second_boss") or (s.get("boss") or {}).get("name") not in (None, "左慈")
                or any(c.get(k, {}).get("role") != role or c[k].get("form") != role or not c[k].get("hp")
                       or not positioned(m.get(k, {})) for k, role in ((36, 5), (37, 13)))):
            return
        players = s.get("players") or {}
        p, q = players.get(1, {}), players.get(2, {})
        one, two = m[36], m[37]
        if self.water is None:
            if (busy or s.get("pause_combat") or s.get("section_signal") != 4
                    or p.get("weapon_id_hint") != "0x0262" or q.get("weapon_id_hint") != "0x0243"
                    or p.get("lives_with_current") != 1 or q.get("lives_with_current") != 1
                    or p.get("gauge_full") != 0
                    or not standing(p, one) or not p.get("panel_closed") or q.get("open_panel")
                    or not self._opening(s, c, m, p, q, keys)
                    or (bag(p) or {}).get(WATER) != 1 or (bag(q) or {}).get(DRAGON) != 1):
                return
            self.water = _Seal(f, WATER, 1, once=True)
        if not self.water.done:
            key = self.water.poll(f, s, 1, p, one)
            return "木桶已清，孔明用神龙古水补气", (key, keys[1])
        if not self.drunk:
            stock = bag(p)
            if (self.water.sent is None or f-self.water.sent > 48 or stock is None
                    or WATER in stock or p.get("gauge_full") != 5):
                return
            self.drunk = True
        if self.dragon is None:
            if (busy or s.get("pause_combat") or p.get("gauge_full") != 0 or q.get("gauge_full") != 0
                    or not standing(q, two) or not q.get("panel_closed") or (bag(q) or {}).get(DRAGON) != 1):
                return
            birds = [k for k in range(28, 36) if c.get(k, {}).get("role") == 44
                     and c[k].get("form") == 44 and 1 < (c[k].get("hp") or 0) <= 500]
            if len(birds) != 1 or any(c.get(k, {}).get("role") == 65 and c[k].get("hp") for k in range(28, 36)):
                return
            self.bird = birds[0]
            self.dragon = _Seal(f, DRAGON, 1, once=True)
        target, body = c.get(self.bird, {}), m.get(self.bird, {})
        if target.get("role") != 44 or (target.get("hp") or 0) <= 1 or not positioned(body):
            return
        if not self.dragon.done:
            key = self.dragon.poll(f, s, 2, q, two)
            return "双人气已用尽，赵云核对亮格使用青龙神器", (keys[0], self._steer(key, q))
        if not self.charged:
            stock = bag(q)
            if (self.dragon.sent is None or f-self.dragon.sent > 48 or stock is None or DRAGON in stock
                    or p.get("gauge_full") != 5 or q.get("gauge_full") != 5):
                return
            self.charged = True
        if target["hp"] > 10:
            return
        if self.bolt is None or f-self.bolt[0] >= 28:
            if (one["mode"] != 2 or one["vertical_offset"] or not p.get("gauge_full")
                    or s.get("pause_combat") or p.get("open_panel")):
                return
            self.bolt = f, LEFT if body["world_x"] < one["world_x"] else RIGHT
        start, side = self.bolt
        if f-start < 9:
            return "左慈仍有残血，孔明趁青龙有效补落雷", (motion_key("46B", side, f-start) or 0, keys[1])
