"""Split Cao Ren's seal and the overlapping skewer before the ordinary armor pass."""

if __package__:
    from . import live_items as items
    from .live_throw import bag
    from .pgm import A
else:
    import live_items as items
    from live_throw import bag
    from pgm import A


class CaoLoot:
    """An optional, bounded first pickup. Safety and actor checks belong to Supplies."""

    def __init__(self):
        self.start = self.health = self.tapped = self.seal_tap = None
        self.stopped = {}

    def _approach(self, f, m, seat, x, y, radius, margin):
        body = m[35 + seat]
        px, py = body["world_x"], body["world_y"]
        key = items.go(dict(center_x=px, lane_y=py), x, y, radius, margin)
        if key:
            self.stopped.pop(seat, None)
            return key, False
        still = self.stopped.get(seat) == (f - 1, px, py)
        self.stopped[seat] = f, px, py
        return key, still

    def poll(self, f, s, c, m, available, drops):
        if ((s.get("chapter"), s.get("phase_byte")) != (2, 2)
                or self.start is not None and f - self.start > 150):
            return
        seal = next((d for d in drops if d.get("item_id") == items.CAO_REN_SEAL
                     and not d.get("hidden")), None)
        if not seal:
            return
        food = next((d for d in drops if d.get("kind") == "meat_skewer"
                     and (d.get("observed_heal_pixels") or 0) > 0 and not d.get("hidden")), None)
        # Only the measured formation permits two safe pickup lanes. Hand
        # ordinary drops back to the established seal owner without delay.
        split = (food and abs(food["center_x"] - seal["center_x"]) <= 16
                 and food["lane_y"] - seal["lane_y"] == 8)
        if self.start is None:
            if (not split or set(available) != {1, 2} or c[37]["hp"] >= c[36]["hp"]
                    or any(d.get("item_id") == items.XIAHOU_SEAL for d in drops)):
                return
            stock = bag(available[1])
            if stock is None or len(stock) >= 8 or items.CAO_REN_SEAL in stock:
                return
            self.start, self.health = f, c[37]["hp"]
        if self.seal_tap is not None:
            if f - self.seal_tap <= 22:
                return (0, 0), "核对普通孔明的将军印（曹仁）"
            return

        camera = s["camera"]
        sx, sy = seal["center_x"] + camera["x"], seal["lane_y"] + camera["y"]
        k1 = k2 = 0
        healed = self.tapped is not None and (c.get(37, {}).get("hp") or 0) > self.health
        if 1 in available:
            k1, still = self._approach(f, m, 1, sx, sy, 5, 3)
            if still and healed:
                self.seal_tap = f
                k1 = A
        if not healed and split and 2 in available and self.tapped is None:
            # A can take food AND an inventory item. Align on the outer
            # edge of the food, with at least 11 pixels clear of the seal.
            fx, fy = food["center_x"] + camera["x"], food["lane_y"] + camera["y"]
            k2, still = self._approach(f, m, 2, fx + 8, fy + 5, 4, 2)
            if still and m[37]["world_y"] - sy >= 11 and f - self.start >= 25:
                self.tapped = f
                k2 = A
        if not healed and (f - self.start >= 100 or self.tapped is not None and f - self.tapped > 24):
            return
        return (k1, k2), "血赵云先取肉串，普通孔明收将军印（曹仁）"
