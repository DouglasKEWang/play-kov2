"""C 模式全队用气预案。离线计算，不启动游戏，也不把预期补给记成收入。"""
import argparse
import json

if __package__:
    from .fbarr.boss_guard import GRID, NAMES
    from .fbarr.challenge_ledger import FightBudget
else:
    from fbarr.boss_guard import GRID, NAMES
    from fbarr.challenge_ledger import FightBudget


# Independent, two-player, single-boss trials. Do not multiply these by party size.
SINGLE = {NAMES[role]: n for n, row in enumerate(GRID) for role in row}
# The two nine-fight solo routes reached different pickups at Sun Quan (0 vs 1).
SOLO = {"牛金": 2, "周泰": 2, "徐晃": 2, "曹操": 2, "许褚": 2, "黄盖": 2,
        "孙权": 0, "沙摩柯": 1}
BOSSES = tuple(SINGLE) + ("普通吕布", "真吕布", "吕布", "骑象孟优")


def sample(bosses, n):
    """Return (confirmed in this configuration, two-player comparison) in bottles."""
    pair = frozenset(bosses)
    comparison = (sum(SINGLE[b] for b in bosses) if all(b in SINGLE for b in bosses)
                  else None)
    if n == 1 and len(bosses) == 1:
        return SOLO.get(bosses[0]), comparison
    if n == 1 and len(pair) == 2:
        # Single-seat double-boss runs. Count the conservative bag gain, not
        # the sum of two separate two-player fights.
        if pair in ({"夏侯惇", "徐晃"}, {"牛金", "孟获"}, {"步战孟优", "孙权"}, {"张郃", "张辽"}):
            return 2, comparison
        if pair == {"曹仁", "曹操"}:
            return 3, comparison
    if n == 2 and len(bosses) == 1:
        return comparison, comparison
    # Use the lower verified haul when part of a batch expired in another run.
    # Never infer these from the number of seats or images on the ground.
    if n in (2, 3, 4) and pair == {"曹仁", "张辽"}:
        return {2: 2, 3: 3, 4: 4}[n], comparison
    if n in (2, 3, 4) and pair == {"夏侯惇", "徐晃"}:
        return 2, comparison
    if n == 3 and pair == {"夏侯惇", "程昱"}:
        return 0, comparison
    return None, comparison


def prepare(bosses, gauges, requests, *, spent=None, expected=None, capacity=None):
    """A plan is never a receipt. A caller retains the ledger for actual play."""
    n = len(gauges)
    if (not 1 <= n <= 4 or any(type(g) is not int or not 0 <= g <= 5 for g in gauges)
            or len(set(bosses)) != len(bosses) or not 1 <= len(bosses) <= 2
            or any(b not in BOSSES for b in bosses)):
        raise ValueError("请提供一至两位不同的首领，以及一至四席各自的气量（0～5）")
    if n > 2 and len(bosses) != 2:
        raise ValueError("三、四人对战需填两位首领")
    if spent is None:
        spent = [0]*n
    if len(spent) != n or any(type(x) is not int or x < 0 for x in spent):
        raise ValueError("每个席位都要有已花的整格数")
    if expected is not None and (type(expected) is not int or not 0 <= expected <= 9*n):
        raise ValueError("预计能入包的瓶数应为非负整数，至多九瓶乘以人数")
    if capacity is not None and (len(capacity) != n or any(
            type(x) is not int or not 0 <= x <= 9 for x in capacity)):
        raise ValueError("请逐席填写当前还能装下的瓶数（0～9）")
    confirmed, comparison = sample(bosses, n)
    forecast = (confirmed or 0) if expected is None else expected
    if capacity is not None:
        forecast = min(forecast, sum(capacity))
    ledger = FightBudget(bosses, range(1, n+1), expected_water=forecast)
    for i, cost in enumerate(spent, 1):
        ledger.carry(i, cost)
    allowed = ledger.propose(dict(enumerate(gauges, 1)), requests)
    cap = None if ledger.exempt else forecast * 5
    return ledger, dict(bosses=ledger.bosses, players=n, sample_bottles=confirmed,
                        two_player_reference=comparison, planned_bottles=forecast,
                        team_limit=cap, team_spent=ledger.spent, allowed=allowed,
                        full_only=not ledger.exempt and cap == 0,
                        note=("吕布战单列，按保命与时限分配" if ledger.exempt else
                              "仅为预案。决算只认本场实际入包的神龙古水"))


def request(s):
    try:
        i, bars = s.split(":")
        return int(i), int(bars)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("请用 席位:气格，例如 3:1") from exc


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--boss", choices=BOSSES, nargs="+", required=True, help="一场的一至两位首领")
    p.add_argument("--gauges", nargs="+", type=int, required=True, help="按 1P 至 4P 顺序填当前整格数")
    p.add_argument("--spent", nargs="+", type=int, help="逐席累计花费，不扣除打回来的气")
    p.add_argument("--capacity", nargs="+", type=int, help="每人还能装下的瓶数。没有格子填 0")
    p.add_argument("--expect", type=int, help="全队预计能拿到的总瓶数，无把握填 0")
    p.add_argument("--ask", nargs="+", type=request, default=[], help="申请一招，按优先顺序，例如 3:1 1:2")
    args = p.parse_args(argv)
    try:
        _, result = prepare(args.boss, args.gauges, args.ask, spent=args.spent,
                            expected=args.expect, capacity=args.capacity)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
