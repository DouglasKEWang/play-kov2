"""C 模式的全队用气和实收物资。每组首领共用一份账目。"""
from collections import Counter

WATER = "0x021B"
EXEMPT = {"吕布", "普通吕布", "真吕布"}


def _count(n, limit=None):
    return type(n) is int and n >= 0 and (limit is None or n <= limit)


def _stacks(state, seats, item):
    """Only use complete, closed bags. An absent participant is not an empty bag."""
    result = {}
    for seat in seats:
        player = state.get("players", {}).get(seat) or {}
        bag = player.get("item_candidates")
        # A spent general still occupies one slot, but contributes zero stock.
        grey = player.get("spent_seals", [])
        if not isinstance(bag, list) or not isinstance(grey, list):
            return None
        layout = bag + grey
        if (not player.get("panel_closed") or player.get("open_panel")
                or not _count(player.get("inventory_slot_count"), 8)
                or player["inventory_slot_count"] != len(layout)
                or any(not isinstance(row, dict) or not isinstance(row.get("id"), str)
                       or not row["id"] or not _count(row.get("count"), 9) for row in layout)
                or any(row["count"] == 0 for row in bag)
                or any(row["count"] or row["id"] == WATER for row in grey)
                or len({row["id"] for row in layout}) != len(layout)):
            return None
        result[seat] = sum(row["count"] for row in bag if row["id"] == item)
    return result


class FightBudget:
    """Separate the plan from actual costs and confirmed pickups in one encounter.

    A caller can try a batch before sending pads. Only actual resource changes
    are booked. Dropped objects, refills and planned inputs never generate credit.
    """

    def __init__(self, bosses, seats, *, expected_water=0):
        if isinstance(bosses, str):
            bosses = [bosses]
        self.bosses = tuple(bosses)
        self.seats = tuple(seats)
        if (not 1 <= len(self.bosses) <= 2 or not all(isinstance(b, str) and b.strip() for b in self.bosses)
                or not self.seats or any(type(i) is not int or not 1 <= i <= 4 for i in self.seats)
                or len(set(self.seats)) != len(self.seats) or not _count(expected_water)):
            raise ValueError("需要一至两名首领、独立的参战席位和非负的预期瓶数")
        self.exempt = any(b in EXEMPT for b in self.bosses)
        self.expected = expected_water
        self.cost = Counter()
        self.loot = {i: Counter() for i in self.seats}
        self.receipts = set()
        self.refilled = Counter()
        self.used = Counter()

    def _seat(self, i):
        if type(i) is not int or i not in self.seats:
            raise ValueError("未参战的席位不能记账")

    @property
    def spent(self):
        return sum(self.cost.values())

    @property
    def picked(self):
        return sum(bag[WATER] for bag in self.loot.values())

    def propose(self, gauges, requests):
        """Consider one request per seat in priority order, with one shared limit.

        Each request is (seat, integer cost). A full seat may spend one bar if
        there is no water plan. A five-bar cap is still binding for one bottle.
        """
        remaining = max(0, 5 * max(self.expected, self.picked) - self.spent)
        allowed, seen = {}, set()
        for i, cost in requests:
            self._seat(i)
            if i in seen or not _count(cost, 5) or not cost:
                raise ValueError("每席每次只能申请一招，耗气一至五格")
            seen.add(i)
            power = gauges.get(i)
            full = self.expected == self.picked == 0 and power == 5 and cost == 1 and not allowed
            if _count(power, 5) and cost <= power and (self.exempt or cost <= remaining or full):
                allowed[i] = cost
                remaining -= cost
        return allowed

    def carry(self, seat, bars):
        """Initialize per-seat costs for a drill starting in the middle of a fight."""
        self._seat(seat)
        if not _count(bars) or seat in self.cost:
            raise ValueError("各席只能带入一次本场已经实际花费的气")
        self.cost[seat] = bars

    def spend(self, seat, bars):
        """Record a confirmed expense, even if it exceeded the recommendation."""
        self._seat(seat)
        if not _count(bars, 5) or not bars:
            raise ValueError("逐次按实际耗气记一至五格")
        self.cost[seat] += bars

    def pickup(self, drop, item, seat, before, after):
        """Pass one unique ID per boss drop, never per frame or teammate handoff.

        Pair an observed boss drop with the same-seat pickup prompt and the
        before/after team inventories. Separate simultaneous gains are allowed
        with distinct drop IDs. Reject any decrease that could be a transfer.
        """
        self._seat(seat)
        if not isinstance(drop, str) or not drop.strip() or not isinstance(item, str) or not item:
            raise ValueError("需要本场唯一的掉落编号和物品编号")
        if drop in self.receipts:
            return 0
        start, end = (_stacks(s, self.seats, item) for s in (before, after))
        if start is None or end is None:
            return 0
        gained = end[seat] - start[seat]
        # Each water jar in this mode adds one. A larger jump cannot be
        # attributed to one unique pickup and should be checked in smaller steps.
        if gained <= 0 or (item == WATER and gained != 1) or any(end[i] < start[i] for i in self.seats):
            return 0
        self.receipts.add(drop)
        self.loot[seat][item] += gained
        return gained

    def drink(self, seat, before, after, *, pixels_before=0, pixels_after=0):
        """Book one confirmed use, keeping partial bars separate from five-bar value.

        The HUD under MAX reads 64 pixels. It does not represent a sixth bar.
        Pass samples bracketing the confirmed consumption, not an entire fight.
        """
        self._seat(seat)

        def units(full, pixels):
            if not _count(full, 5) or not _count(pixels, 64 if full == 5 else 63):
                raise ValueError("核对饮用前后的整格与进度条")
            return full * 64 + (pixels if full < 5 else 0)

        gain = units(after, pixels_after) - units(before, pixels_before)
        if gain < 0:
            raise ValueError("核对饮用前后气格，不计自然蓄气、军令状或续币")
        self.refilled[seat] += gain
        self.used[seat] += 1

    def report(self):
        margin = 5 * self.picked - self.spent
        return dict(bosses=self.bosses, planned_bottles=self.expected,
                    team_spent=self.spent, bottles_picked=self.picked,
                    covered_bars=5 * self.picked,
                    actual_water_gain=sum(self.refilled.values()) / 64,
                    bottles_used=sum(self.used.values()), margin=None if self.exempt else margin,
                    result="吕布战单列" if self.exempt else (
                        "亏" if margin < 0 else "有余" if margin > 0 else "持平"),
                    seats={i: dict(spent=self.cost[i], items=dict(self.loot[i]),
                                   bottles_used=self.used[i], actual_water_gain=self.refilled[i] / 64) for i in self.seats})
