"""Chifeng and the pear-blossom spear after crossing the oil river together."""
if __package__:
    from .live_duo_armor import worn
    from .live_moves import motion_key
    from .pgm import LEFT, RIGHT
else:
    from live_duo_armor import worn
    from live_moves import motion_key
    from pgm import LEFT, RIGHT


def armoured_spear(players):
    a, b = players.get(1) or {}, players.get(2) or {}
    return (a.get("weapon_id_hint") == "0x0262" and b.get("weapon_id_hint") == "0x0243"
            and a.get("lives_with_current") == b.get("lives_with_current") == 1
            and (worn(a), worn(b)) in (("0x026D", "0x026F"), ("0x026B", "0x026D")))


class SpearCorridor:
    """Keep the two normal specials independent of the meter reserved for Zuo Ci."""

    attack = dash = None

    def snake(self, f, cx, one, two, foes):
        if self.attack is None:
            if (cx != 0 or len(foes) != 1 or not self.from_bridge
                    or any(h["mode"] != 2 or h["vertical_offset"] for h in (one, two))
                    or abs(one["world_x"] - two["world_x"]) > 32):
                return
            role, x, y, state, z = next(iter(foes.values()))
            if (role != 72 or state != 2 or not -160 <= z <= -85
                    or not 0 < x - one["world_x"] <= 65 or abs(y - one["world_y"]) > 32):
                return
            self.attack = f
        age = f - self.attack
        if 0 <= age < 9:
            return ("普通孔明迎风掸尘，血赵云大鹏展翅接落蛇",
                    motion_key("236A", RIGHT, age) or 0, motion_key("28A", RIGHT, age) or 0)

    from_bridge = False

    ambush = None

    def turn_back(self, f, cx, one, two, players, foes):
        """The second barrels descend behind the heroes at the right wall."""
        if not self.from_bridge or not foes or any(t[0] != 65 for t in foes.values()):
            return
        if self.ambush is None:
            if (cx < 1400 or len(foes) != 1 or players[1].get("gauge_full") != 0
                    or players[2].get("gauge_full") != 2 or any(
                        h["mode"] != 2 or h["vertical_offset"] or h["world_y"] < 228 for h in (one, two))
                    or abs(one["world_x"]-two["world_x"]) > 38):
                return
            _, x, y, mode, z = next(iter(foes.values()))
            if (mode != 1 or z > -165 or not 115 <= two["world_x"]-x <= 205
                    or two["world_y"]-y < 50):
                return
            self.ambush = f
        if 0 <= f-self.ambush < 9 and two["mode"] in (2, 3, 6):
            return motion_key("82B", LEFT, f-self.ambush) or 0

    def pins(self, f, cx, x, y, pins):
        # The marker on the neighbouring row appears before the last
        # spike on our own line. Dash on retraction, before the next rise.
        if self.dash is None:
            if (not self.from_bridge or not 660 <= cx <= 1000 or y <= 230
                    or not any(15 <= u - x <= 55 and abs(v - y) <= 26 and tip == 0x79F002
                               for u, v, tip in pins)):
                return
            self.dash = f
        key = motion_key("236A", RIGHT, f-self.dash)
        if key is not None:
            return key, "孔明趁地刺回落用迎风掸尘通过"
