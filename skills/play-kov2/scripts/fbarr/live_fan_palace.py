"""Keep both weapon carriers alive at the Wu palace approach."""
if __package__:
    from .live_ice_sun import IceSun
    from .live_leopard import Flank, Leopard
    from .live_hidden_guard import hidden_guards
    from .live_rebound import Rebound
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
else:
    from live_ice_sun import IceSun
    from live_leopard import Flank, Leopard
    from live_hidden_guard import hidden_guards
    from live_rebound import Rebound
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, C, DOWN, LEFT, RIGHT, UP


def _team(s, c, m):
    sword = (s.get("players") or {}).get(1, {}).get("weapon_id_hint") == "0x0262"
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (5, 7, 3)
            or s.get("section_signal") not in ((4, 5) if sword else (5, 6))
            or s.get("boss") or s.get("second_boss") or s.get("exit_hint")
            or any(c.get(k, {}).get("hp") for k in (38, 39))):
        return False
    for slot, role, hero, weapon in ((36, 5, 5, "0x0262" if sword else "0x024D"), (37, 13, 11, "0x0243")):
        p = (s.get("players") or {}).get(slot-35, {})
        actor = c.get(slot, {})
        if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                or not positioned(m.get(slot, {})) or p.get("character_id") != hero
                or p.get("weapon_id_hint") != weapon or p.get("open_panel") or p.get("form_hint")):
            return False
    return True


class FanPalace:
    regroup = False
    pincer = False
    rear = None

    def __init__(self):
        self.pin = self.cats = None

    def poll(self, f, s, c, m):
        if getattr(self, "guard_frame", None) != f-1:
            self.airborne_guards = {}
        self.guard_frame = f
        hidden = hidden_guards(self, s, c, m)
        if hidden:
            c = {i: body for i, body in c.items() if i not in hidden}
        if getattr(self, "storm", None) is not None:
            if not hasattr(self, "flank"):
                self.flank = Flank()
            attack = self.flank.poll(f, s, c, m, self.flank.start is not None or _team(s, c, m))
            if attack is not None:
                return attack
        if not hasattr(self, "leopard"):
            self.leopard = Leopard()
        finish = self.leopard.poll(f, s, c, m)
        if finish is not None:
            return finish
        if c.get(28, {}).get("role") == 9:
            if not hasattr(self, "sun"):
                self.sun = IceSun()
                self.sun.covered = getattr(self, "volley", None) is not None
            if not hasattr(self, "rebound"):
                self.rebound = Rebound()
            closing = self.rebound.poll(f, s, c, m, sun=self.sun)
            if closing is not None:
                return closing
            return self.sun.poll(f, s, c, m)
        if not _team(s, c, m):
            return
        a, b = m[36], m[37]
        sword = s["players"][1]["weapon_id_hint"] == "0x0262"
        if self.pin is None and a["mode"] == b["mode"] == 2:
            for k in range(28, 35):
                e = m.get(k, {})
                if (c.get(k, {}).get("role") == 53 and 0 < (c[k].get("hp") or 0) <= 20
                        and positioned(e) and e["mode"] == 3 and not e["vertical_offset"]
                        and 0 < e["world_x"]-a["world_x"] < 46 and 0 < b["world_x"]-e["world_x"] < 40
                        and max(abs(e["world_y"]-h["world_y"]) for h in (a, b)) <= 10):
                    self.pin, self.enemy = f, k
                    break
        if self.pin is not None and 0 <= f-self.pin < 48 and c.get(self.enemy, {}).get("hp"):
            return (RIGHT | C, LEFT | (A if (f-self.pin) % 10 < 4 else 0)), "殿前刀兵夹在两席之间，孔明挡正面，血赵云从背后打断"

        cats = [m[k] for k in range(28, 35) if c.get(k, {}).get("role") == 69 and c[k].get("hp")
                and positioned(m.get(k, {}))]
        if sword:
            if cats:
                self.last_seen = f
            elif (not self.regroup and not self.pincer and (bag(s["players"][2]) or {}).get("0x025C")
                    and 0 < f - getattr(self, "last_seen", f) <= 265
                    and min(a["world_y"], b["world_y"]) >= 238
                    and 1490 <= a["world_x"] <= 1565 and 1420 <= b["world_x"] <= 1615
                    and not s.get("edge_attacks") and not s.get("pause_combat")
                    and all(c.get(i, {}).get("role") not in (9, 53, 58, 69) or not c[i].get("hp")
                            for i in range(28, 36))
                    and not any(c.get(e.get("slot", 0) + 27, {}).get("hp")
                                for e in s.get("enemies", ()) if type(e.get("slot")) is int)):
                return (0, LEFT if b["mode"] == 2 and b["world_x"] > 1580 else 0), "豹群已清，下沿收招避开喷火口"
            close = self._split(f, s, c, m, cats, a, b)
            if close is not None:
                return close
        if self.cats is None:
            if (len(cats) < 2 or not all(h["mode"] == 1 for h in cats)
                    or not any(h["world_y"] >= 238 for h in cats)
                    or not any(h["world_y"] <= 189 for h in cats)
                    or not 1750 <= a["world_x"] <= 1785 or not 184 <= a["world_y"] <= 195
                    or not 1790 <= b["world_x"] <= 1815 or not 200 <= b["world_y"] <= 215
                    or a["mode"] != 2 or b["mode"] != 2):
                return
            self.cats, self.storm = f, None
        if getattr(self, "fire", None) is not None:
            return self._spear_cover(f, s, m, cats, a, b)
        age = f-self.cats
        limit = 960 if self.regroup or getattr(self, "early", False) else 745
        if not 0 <= age < limit or self.storm is None and (not cats or age >= 285):
            return
        if self.storm is None:
            if b["world_x"] > 1620:
                return (0, LEFT | DOWN), "豹群同时出门，孔明避开下线，血赵云左下绕过扑击"
            if b["world_y"] > 207:
                return (0, UP), "避开第二只豹的落点，血赵云回到中线"
            # If the fan is still near the right gate and the leading cat
            # has lined up, waiting for the fourth to get closer loses the cast.
            rush = a["world_x"] > 1760 and any(
                h["world_x"] >= 1500 and abs(h["world_y"]-a["world_y"]) <= 10 for h in cats)
            rear, front = (1380, 1460) if rush else (1410, 1500)
            if sword:
                # The fast-route leader starts a pounce while the other
                # three are still further left. Wait for all four to land.
                rear, front = 1280, 1400
            if (len(cats) == 4 and min(h["world_x"] for h in cats) >= rear
                    and sum(h["world_x"] >= front for h in cats) >= 2 and all(h["mode"] == 2 for h in cats)):
                gauge = s["players"][1].get("gauge_full") or 0
                # A nearly filled next bar can be recovered on these four
                # leopards. Wait for the lower group to cross into range.
                if (sword and gauge == 1 and (s["players"][1].get("gauge_pixels") or 0) >= 48
                        and (s["players"][2].get("gauge_full") or 0) >= 4
                        and any(h["world_y"] <= 190 for h in cats)
                        and sum(h["world_y"] >= 235 for h in cats) >= 2):
                    self.regroup = True
                if self.regroup and gauge == 1:
                    if not (sum(h["world_y"] >= 235 for h in cats) >= 3
                            and sum(h["world_x"] >= 1500 for h in cats) >= 2):
                        return (0, 0), "豹群分散，等下路三只靠近再出手"
                    if a["mode"] != 2 or b["mode"] != 2 or s.get("pause_combat"):
                        return
                elif (gauge == 1 and (s["players"][2].get("gauge_full") or 0) >= 4
                        and a["mode"] == b["mode"] == 2 and not s.get("pause_combat")
                        and all(h["world_x"] < b["world_x"] for h in cats)):
                    self.fire, self.volley, self.last_cover = f, None, f-1
                    return self._spear_cover(f, s, m, cats, a, b)
                # A low pair without Sun Tzu needs both the last charge
                # and a clean exit from the four simultaneous pounces.
                if (sword and gauge == 1 and (s["players"][1].get("gauge_pixels") or 0) >= 32
                        and s["players"][2].get("gauge_full") == 3
                        and max(c[36]["hp"], c[37]["hp"]) <= 45
                        and a["mode"] == b["mode"] == 2 and not s.get("pause_combat")):
                    stock = bag(s["players"][2])
                    if stock and not stock.get("0x0225") and stock.get("0x0212"):
                        self.pincer = True
                if a["mode"] != 2 or gauge < (1 if self.regroup or self.pincer else 2):
                    return
                self.early = not sword and s.get("section_signal") == 5 and b["world_x"] < 1616
                self.storm = f
                self.targets = tuple(k-27 for k in range(28, 35) if k in m and any(m[k] is h for h in cats))
                self.flank = Flank()
                if self.flank.cover(f, s, cats, a, b):
                    return self.flank.poll(f, s, c, m, True)
            elif any(h["mode"] == 3 for h in cats):
                return
            else:
                return (0, 0), "等四只豹回身靠拢，保留一格气"
        step = f-self.storm
        if step < 12:
            self.last_storm = f
            if self.pincer:
                return (motion_key("46B", RIGHT, step) or 0, 0), "四豹已落地，普通孔明用落雷术清场回气"
            if self.regroup:
                return (motion_key("46B", RIGHT, step) or 0, 0), "普通孔明用落雷术清豹，追击余敌回气"
            return (motion_key("46B", RIGHT, step) or 0, 0), "普通孔明一次落雷术清豹，保留一格气"
        if step < 85:
            return (0, 0), "等落雷术收招，别冲回门口"
        if step < 150:
            return (LEFT | DOWN, LEFT | DOWN), "避开中线喷火口，双人去左下截最后一只豹"
        # Catch the last leopard as it lands between the two players.
        if self.pincer and len(cats) == 1:
            if (self.rear is None and cats[0]["mode"] == 1
                    and cats[0]["world_x"] > a["world_x"] > b["world_x"]
                    and min(a["world_y"], b["world_y"], cats[0]["world_y"]) >= 240):
                self.rear = f
            if self.rear is not None and 0 <= f-self.rear < 240:
                return tuple(side | (A if (f-self.rear+5*j) % 10 < 4 else 0)
                             for j, side in enumerate((LEFT, RIGHT))), "末豹从右后方落下，赤峰剑和长枪相向夹击"
        early = getattr(self, "early", False)
        if cats or step < 245:
            if cats and early and step >= 245:
                self.last_cat = f
            phase = step+5 if early else step
            name = "赤峰剑" if sword else "天罡劈水扇"
            return tuple(LEFT | (A if (phase+5*j) % 10 < 4 else 0) for j in range(2)), name + "和长枪交错封住下线"
        if (self.regroup or self.pincer) and a["world_y"] >= 236 and a["world_x"] < 1536:
            return (RIGHT, 0), "普通孔明回到下路喷火口左侧，血赵云原地收枪"
        if early and getattr(self, "last_cat", f) < f-1 and a["world_y"] >= 236:
            # Turn back towards the left edge of the fire lane after the last kill.
            if a["world_x"] >= 1555:
                self.aligned = True
            key = RIGHT if not getattr(self, "aligned", False) else LEFT if a["world_x"] > 1548 else 0
            return (key, 0), "豹群退场，两人留在下沿，普通孔明占住喷火口左侧"
        return (0, 0), "等喷火结束和孙权出现"

    def _split(self, f, s, c, m, cats, a, b):
        """Two separated cats. Stay below the flame jet and keep one bar for Sun Quan."""
        spear = getattr(self, "split_spear", None)
        if spear is not None:
            age = f - spear
            if (age > 720 or a["mode"] == 8 or b["mode"] == 8
                    or min(a["world_y"], b["world_y"]) < 230):
                return
            if not cats:
                return (0, 0), "黑豹已倒，收枪等孙权进入下沿"
            if age < 14:
                return (0, motion_key("82B", RIGHT, age) or 0), "血赵云长枪阵截后路，孔明留气打孙权"
            target = cats[0]
            return tuple((LEFT if target["world_x"] < me["world_x"] else RIGHT)
                         | (A if (age-14+5*j) % 10 < 4 else 0)
                         for j, me in enumerate((a, b))), "两人交替攻击，按黑豹落点换向"
        cast = getattr(self, "intercept", None)
        if cast is not None:
            age = f - cast
            if 0 <= age < 12 and a["mode"] in (2, 6):
                return (motion_key("46B", RIGHT, age) or 0, 0), "最后两只豹从两侧夹击，落雷术拦截"
            if 12 <= age < 275 and (age < 65 or a["mode"] == 6 or not cats):
                return (0, 0), "确认落雷术收招，留在喷火口下方"
            return
        if (len(cats) != 2 or a["mode"] != 2 or b["mode"] != 2 or s.get("pause_combat")
                or not 1425 <= b["world_x"] < a["world_x"] <= 1550
                or min(a["world_y"], b["world_y"]) < 238
                or (s["players"][1].get("gauge_full") or 0) < 2
                or any(h["mode"] != 2 or h["vertical_offset"] for h in cats)
                or not any(c[k].get("role") == 69 and 0 < (c[k].get("hp") or 0) <= 60
                           for k in range(28, 36) if k in c)):
            return
        rear, far = sorted(cats, key=lambda h: h["world_x"])
        dy = b["world_y"] - rear["world_y"]
        if (not 45 <= b["world_x"] - rear["world_x"] <= 94 or not 8 <= dy <= 41
                or far["world_x"] - a["world_x"] < 218 or far["world_y"] > 195):
            return
        self.gather = getattr(self, "gather", f)
        if f-self.gather > 38:
            return
        if (s["players"][1].get("gauge_full") == 2 and (s["players"][2].get("gauge_full") or 0) >= 4
                and 18 < dy <= 38 and 55 <= b["world_x"] - rear["world_x"] <= 80):
            if f == self.gather:
                return (0, 0), "血赵云收枪后确认豹群夹击方向"
            self.split_spear = f
            return (0, UP), "血赵云起长枪阵，孔明留气打孙权"
        if dy > 19:
            return (0, 0), "两人留在下沿，等左侧黑豹靠近"
        self.intercept = f
        return (LEFT, 0), "左侧黑豹切入，孔明准备落雷术"

    def _spear_cover(self, f, s, m, cats, a, b):
        """Keep Zhuge Liang's last charge for Sun Quan."""
        if self.last_cover != f-1 or f-self.fire > 1450:
            return
        self.last_cover = f
        step = f-self.fire
        if step == 0:
            self.cover_targets = tuple(k-27 for k in range(28, 35) if any(m.get(k) is h for h in cats))
        if step < 84:
            return (0, motion_key("41236B", LEFT, step) or 0), "血赵云面左放火弓阵，压住中线的豹"
        if step < 145:
            return (LEFT | DOWN, LEFT | DOWN), "两人错开喷火口，进下沿"
        if self.volley is None:
            if not cats or step > 650:
                return
            # The last leopard drops in behind the pair. Turn together on the next attack.
            flanked = (step % 10 == 0 and len(cats) >= 3 and any(h["mode"] == 1 for h in cats)
                       and all(h["world_x"] > max(a["world_x"], b["world_x"])
                               and h["world_y"] >= b["world_y"]-32 for h in cats))
            if not flanked:
                return tuple(LEFT | (A if (step+5*j) % 10 < 4 else 0) for j in range(2)), "沿下线分开站，交替截住豹群"
            if b["mode"] not in (2, 3) or (s["players"][2].get("gauge_full") or 0) < 2:
                return
            self.volley = f
            self.cover_targets = tuple(k-27 for k in range(28, 35) if any(m.get(k) is h for h in cats))
        if cats:
            first, second = tuple(RIGHT | (A if (step+5*j) % 10 < 4 else 0) for j in range(2))
            if f-self.volley < 110:
                second = motion_key("82B", RIGHT, f-self.volley) or 0
                return (first, second), "末豹从背后扑下，血赵云向右出长枪阵"
            return (first, second), "枪扇向右，压住残豹"
        first = LEFT if a["world_x"] > 1548 else 0
        second = LEFT if b["world_x"] > 1430 else 0
        return (first, second), "豹群已清，留在下沿等孙权"
