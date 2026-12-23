"""大陆 M204 双人第四章。用兵策和降将击退牛金，比较开盘失误与保留七星灯的操作。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import wei
else:
    import wei

mh, zh, mark = wei.mh, wei.zh, wei.mark
if zh.replay.read_ram is not None:
    if __package__:
        from .kov2_state import item_ready
    else:
        from kov2_state import item_ready
LOG = Path(__file__).with_name("niujin.json")
START, FIGHT, MENU = 83232, 87173, 88455
CHIBI, END = 93911, 94213
NIU = "0x0234"
XU = "0x0231"
ZHANG = "0x0233"
WATER_BOOK = "0x0223"
HP = (48, 55)


def pair(crc, text, hp=HP, **fields):
    return mark(crc, text, hp=hp, lives=(2, 2), chapter=4, **fields)


def battle(crc, text, pixels, **fields):
    return pair(crc, text, boss=pixels, boss_name="牛金", boss_width=1056, **fields)


CHECKS = {
    83320: pair(0x15afc9f4, "两人向右上出舱，先等转场", section=4, phase=15),
    83535: pair(0xcf0af489, "回到甲板，孔明先顾上路，留好水兵策", timer=98, water_book=(1, 0),
                tactic=(0, 2), gauge=(0, 2), used=(8, 8)),
    84410: pair(0x1466cd77, "留意左侧的箱子和可叠放的铁莲花", lotus=(3, 0), ground_lotus=1),
    84640: pair(0x7977d6ac, "孔明上前捡宝物，血赵云面向右侧", treasure=(30000,), ground_lotus=1),
    84810: pair(0x59e2df49, "孔明加三万，铁莲花叠到四枚", lotus=(4, 0), score=(14319400, 6858000)),
    85798: pair(0xa53c9ef2, "清完左端的兵，见箭头后往右冲", section=5),
    86645: pair(0x3c687763, "避开地火，两人靠近右下方，保留两格气", score=(14360000, 6869400),
                selected1=WATER_BOOK, selected2=mh.TACTIC, gauge=(0, 2)),
    86891: pair(0x7bfddea6, "倒计时重置到 98，松手等牛金登场", timer=98, boss=None),
    87053: battle(0x8659a983, "先看上排蓝条，牛金在第二个敌人位置", 1056, actor=2),
    FIGHT: battle(0x3ef3c81e, "孔明用水兵策，血赵云左、右+B", 1056, timer=98, actor=None,
                  water_book=(1, 0), tactic=(0, 2), caoren=(0, 1), token=(1, 0), lamp=(1, 0),
                  ready_water=True, ready_knife=True, used=(8, 8), score=(14360000, 6869400)),
    87188: battle(0xb7d75b2e, "孔明已经换到七星灯，别再按 D", 1056, gauge=(0, 1),
                  water_book=(0, 0), used=(7, 8), selected1=zh.longban.LAMP, lamp=(1, 0)),
    87221: battle(0x67c0b8cf, "见四连，2P 保留最后一格气", 1023, hits=(4,)),
    87324: battle(0x9d6beb98, "孔明向左打，血赵云用一本刀兵策", 963, ready_knife=True, tactic=(0, 2)),
    87408: battle(0xc713f8cd, "牛金倒下，孔明挡住左边杂兵，2P 开盘选曹仁", 915, tactic=(0, 1)),
    87438: battle(0x108c39e7, "右上选中将军印，先关盘", 915, panel2="items", selected2="0x023A"),
    87468: mark(0x0b4cb505, "血赵云暂时离画，等曹仁出现"),
    87503: battle(0x158104fb, "2P 已是曹仁，注意第一轮朝向", 904, form2="曹仁", caoren=(0, 0)),
    87550: battle(0x9b3ea7ac, "牛金在右侧被挑起，孔明与曹仁同向出招", 893, form2="曹仁"),
    87775: battle(0xd89d2ac1, "孔明补普攻，曹仁切到下上 B", 866, timer=92),
    87908: battle(0x88d4725e, "孔明上移避开反击，曹仁盯下线", 800, form2="曹仁"),
    88016: battle(0xd53ffafb, "牛金已到左侧，曹仁改向左出招", 770, section=6),
    88220: battle(0x2e0865b7, "孔明引开杂兵，曹仁出右 A 后接下右 B", 740),
    88322: battle(0x6f436100, "上排蓝色将尽，继续贴身接手", 710, form2="曹仁"),
    88424: battle(0x0356e018, "蓝条已尽。先确认开盘，七星灯还在", 679, form2="曹仁",
                  selected1=zh.longban.LAMP, lamp=(1, 0), token=(1, 0), used=(7, 8)),

    MENU: battle(0xfa3afc37, "第一次 C 未开盘，1P 仍选七星灯", 648, panel1=None,
                 selected1=zh.longban.LAMP, ready_zhang=False, token=(1, 0), lamp=(1, 0)),
    88460: battle(0x64fdd1e7, "看见道具盘再转左下", 643, panel1="items", selected1=zh.longban.LAMP),
    88468: battle(0x528b7a92, "张郃亮起，盘还开着", 642, panel1="items", selected1=ZHANG, ready_zhang=False),
    88474: battle(0x87d9e4c8, "确认关盘和张郃令数量，等曹仁退场", 642,
                  panel1=None, ready_zhang=True, lamp=(1, 0)),
    88526: battle(0x5f9ed084, "同一时刻见十连，保住七星灯", 611, hits=(10,), lamp=(1, 0),
                  used=(7, 8), form2="曹仁", score=(14396900, 7074200)),
    88661: mark(0x4e6a6ffe, "曹仁离场，2P 暂时没有可确认的身体"),
    88696: battle(0xf8e48db1, "两人重新入画，1P 确认张郃令后点 D", 574, ready_zhang=True, form2=None),
    88757: battle(0xbf5c10db, "张郃就位，面朝右，按下、上+A 起手", 574, form1="张郃", token=(0, 0),
                  score=(14396900, 7085000)),
    88884: battle(0x6025fb0b, "十一连，孔明这一席增加 116600 分", 463, form1="张郃", hits=(11,),
                  score=(14513500, 7085000), gauge=(0, 1)),
    88994: battle(0x20759f2d, "见牛金朝向变化再接招", 414, form1="张郃"),
    89214: battle(0xed094a22, "红条只剩下排，血赵云照看杂兵", 336, form1="张郃"),
    89654: battle(0x90f1d127, "张郃继续靠近，尽量留住对手", 230, form1="张郃"),
    89764: battle(0xfb0acc7a, "八连，留意降将时间", 171, hits=(8,), form1="张郃"),
    89911: battle(0xa5d0d45d, "两席回到本体，均已无整格气", 164, hits=(10,), gauge=(0, 0),
                  form1=None, form2=None, lamp=(1, 0), fire=(0, 3), tactic=(0, 1)),
    90046: battle(0x00a8eef3, "孔明上移，血赵云下上 A", 146),
    90194: battle(0xb6c3485a, "2P 选择火焰弹", 110, fire=(0, 3)),
    90223: battle(0x8192b975, "火焰弹三枚，先关盘", 110, panel2="items", fire=(0, 3)),
    90360: battle(0x6c454374, "两枚已用，换刀兵策", 83, fire=(0, 1)),
    90411: battle(0x365fe731, "确认刀兵策后再按 D", 74, ready_knife=True),
    90514: battle(0x757ed1d9, "火焰弹还剩最后一枚", 62, tactic=(0, 0), fire=(0, 1)),
    90666: battle(0xbe67fb62, "血条首次核到零，等画面恢复", 0, hits=(4, 5), fire=(0, 0), tactic=(0, 0)),
    90841: battle(0xd712dfc9, "倒计时停在 64，两人血条未减", 0, timer=64, lamp=(1, 0)),
    90939: battle(0xdfa50813, "血赵云与牛金对话，停止攻击", 0, prompt="dialogue"),
    91161: pair(0xa715ebaf, "牛金答应归降，令还没落地", section=7, prompt="dialogue", ground_niu=0),
    91319: pair(0xd234e068, "不要提前离场，孔明留好最后一格", used=(7, 6), ground_niu=0),
    91399: pair(0xb6837ee5, "令已落地。孔明去捡，血赵云去拿项链", ground_niu=1, niu=(0, 0)),
    91485: pair(0xa7949d5c, "孔明捡令，血赵云加六万", ground_niu=0, niu=(1, 0),
                used=(8, 6), score=(14867800, 7233200)),
    91545: pair(0xc952679e, "铁莲花叠到五枚，孔明接食物", lotus=(5, 0)),
    91617: pair(0xbb3dc4c6, "孔明回血二十，血赵云再得一本吴子兵法", hp=(68, 55), book=(0, 2)),
    91656: pair(0x60642bed, "烟雾弹叠到四枚，七星灯仍在", hp=(68, 55), smoke=(4, 0), lamp=(1, 0)),
    91692: pair(0xc4001d85, "孔明左上选牛金，正下是零次张郃", hp=(68, 55), panel1="items",
                selected1=NIU, ready_niu=False, exhausted1=((5, ZHANG),)),
    91718: pair(0xc14e1afe, "已关盘。保留牛金供后面刷分", hp=(68, 55), panel1=None, ready_niu=True,
                niu=(1, 0), used=(8, 6), lamp=(1, 0)),
    91996: mark(0xaa801c87, "退场时停手，等结算", transition="chapter_end", team_score=22101000),
    92777: mark(0x6dff7ef3, "计入本关奖励前的队伍合计", team_score=22101000, transition="scoreboard"),
    92933: mark(0x24f3af28, "结算两席总分，别把奖励算进连击得分", transition="scoreboard",
                score=(21229900, 14310900), team_score=35540800),
    93451: mark(0xc926897b, "第五章开场"),
    CHIBI: mark(0x9f9dbd42, "赤壁首战，孔明仍持有一次牛金", chapter=5, hp=(68, 55), lives=(2, 2),
              score=(21229900, 14310900), team_score=35540800, niu=(1, 0), lamp=(1, 0),
              ready_niu=True, used=(8, 6), token=(0, 0), caoren=(0, 0)),
    94012: mark(0x84bdac2f, "本体分线，先用招式试探", niu=(1, 0), hp=(68, 55)),
    94113: mark(0x30a7b3a9, "孔明向上挪，血赵云转身", niu=(1, 0), hp=(68, 55)),
    END: mark(0x8b7d5c5c, "本体加六千，保住牛金和七星灯", chapter=5, hp=(68, 55),
              lives=(2, 2), score=(21229900, 14316900), team_score=35546800, hits=(2,),
              niu=(1, 0), lamp=(1, 0), used=(8, 6), form1=None),
}
MISTAKE = {
    88475: battle(0x50f2dec1, "对照 · 误以为已经关盘，实际还在七星灯", 642,
                  panel1="items", selected1=zh.longban.LAMP, ready_zhang=False),
    88479: battle(0xa1a17833, "对照 · D 用掉了七星灯，自动切到张郃", 642, lamp=(0, 0), selected1=ZHANG),
    88526: battle(0x05bd23dd, "对照 · 得分相同却少了一盏灯", 611, lamp=(0, 0), used=(6, 8),
                  score=(14396900, 7074200)),
}

DISCARD = {
    93945: mark(0x9e844578, "对照 · 丢零次曹仁，2P 占用从六格变五格", hp=(68, 55),
                used=(8, 5), selected2="0x0218", niu=(1, 0), caoren=(0, 0)),
}
NO_CAST = {
    93977: mark(0xc7f39dd4, "对照 · 孔明等候，保留牛金令", form1=None, niu=(1, 0), hp=(68, 55)),
    END: mark(0x8fc5fe7a, "对照 · 照搬走位，2P 血条短了十三", form1=None,
              score=(21229900, 14310900), niu=(1, 0), hp=(68, 42)),
}
CAST = {
    93977: mark(0xf69ea871, "对照 · 牛金登场，令牌零次仍占一格", form1="牛金",
                niu=(0, 0), used=(8, 6), hp=(68, 55)),
    94097: mark(0xc0dc8521, "对照 · 对手还远，分数尚未动", form1="牛金", score=(21229900, 14310900)),
    94181: mark(0x9b3f35aa, "对照 · 下前 A 后见二连", form1="牛金", hits=(2,), score=(21234300, 14310900)),
    END: mark(0x51b527d8, "对照 · 牛金三连加八千八，1P 已无余次", hp=(68, 55), hits=(3,),
              score=(21238700, 14310900), form1="牛金", niu=(0, 0), used=(8, 6)),
}

CUES = ((1, "冷启动"), (START, "回舱"), (83535, "甲板"), (84640, "铁莲花"), (86645, "避火"),
        (87053, "牛金"), (FIGHT, "水兵策"), (87324, "刀兵策"), (87438, "将军印"), (87503, "曹仁"),
        (MENU, "保七星灯"), (88696, "交接"), (88757, "张郃"), (88884, "十一连"), (89911, "本体"),
        (90223, "火焰弹"), (90841, "倒计时"), (91161, "归降"), (91399, "掉令"), (91692, "八格盘"),
        (92933, "总分"), (CHIBI, "赤壁"), (END, "保令"))
GUIDE = (
    (83535, "双人向右上离开船舱，在甲板集合"),
    (84410, "一人管上，一人管下，护住两格气和水兵策"),
    (84810, "靠近可叠加的铁莲花，拿分后再转身"),
    (86891, "等方向箭头，沿右下通过火区"),
    (FIGHT, "等牛金进场，认清上排覆盖的蓝条"),
    (87324, "孔明水兵策，血赵云向右猛龙出闸"),
    (87438, "2P 用一本刀兵策，等倒地后选将军印"),
    (87503, "令牌确认后再按 D，等曹仁入画"),
    (88424, "2P 朝对手方向下前 B，孔明错线护住曹仁"),
    (MENU, "1P 先确认道具盘是否已打开"),
    (88474, "1P 左下选张郃，松开、关盘、确认次数"),
    (88696, "等曹仁退场，不抢按 D"),
    (88884, "张郃下上 A 后接下前 B，血赵云看落点"),
    (89911, "贴身续连，时间有限，不等另一格气"),
    (90194, "恢复本体，血赵云下上 A 补伤"),
    (90666, "火焰弹两枚、刀兵策、剩下的火焰弹"),
    (91319, "停手读完招降对话，等牛金令落地"),
    (91656, "孔明捡令和食物，血赵云捡项链和吴子兵法"),
    (91718, "1P 开盘核对格位，选左上后关盘，别用 D"),
    (CHIBI, "右移离场，等两人分数结算完再计算与一亿的差距"),
    (END, "本体分线防守，孔明下前 A、血赵云下上 A，留牛金打厚血目标"),
)


def read_inputs(path=LOG):
    if wei.END != START or wei.CHECKS[START].crc != 0xef0f3b35:
        raise ValueError("需要从魏船密室安全回舱的主线")
    return zh.replay.read_inputs(path, frames=END-START)


def _summary(state):
    info = wei._summary(state)
    p, q = (state["players"][i] for i in (1, 2))
    info.update(team_score=sum(info["score"]), transition=state.get("transition"),
                can_drink1=item_ready(state, 1, zh.WATER, 1),
                ready_turtle=item_ready(state, 2, "0x0215", 1),
                raw_chapter=state.get("chapter_signal"),
                exhausted1=tuple((x["slot"], x["id"]) for x in p["panel_slots"] if not x["count"]),
                spent1=tuple((x["slot"], x["id"]) for x in p["spent_seals"]),
                spent2=tuple((x["slot"], x["id"]) for x in q["spent_seals"]),
                spent_xu=sum(x["kind"] == "spent_seal" and x["item_id"] == XU for x in state["drops"]),
                actor=(state.get("boss") or {}).get("slot"), form2=q.get("form_hint"),
                used=(p["inventory_slot_count"], q["inventory_slot_count"]),
                hits=tuple(sorted(row["value"] for row in state["hit_labels"])))
    for name, code in (("water_book", WATER_BOOK), ("niu", NIU), ("xu", XU),
                       ("chu", "0x0232"), ("red", "0x0262"), ("fan", "0x024C"),
                       ("ice", "0x024D"), ("tiger", "0x0213"),
                       ("wuyu", "0x0261"), ("cheng", "0x022E"),
                       ("blue", "0x0212"), ("bomb", "0x022B"), ("box", "0x0224"),
                       ("ox", "0x0221"), ("turtle", "0x0215"), ("dun", "0x0230"), ("he", "0x0233"),
                       ("canon", "0x0229"), ("lu", "0x0237"), ("ordinary_halberd", "0x023F")):
        info[name] = tuple(sum(it["count"] for it in player["item_candidates"] if it["id"] == code)
                           for player in (p, q))
        info["ground_"+name] = sum(d["item_id"] == code and d["kind"] != "spent_seal"
                                   for d in state["drops"])
    info["medallion"] = sum(d["kind"] == "rematch_medallion" for d in state["drops"])
    cave = state.get("fire_cave") or {}
    info.update(cave=cave.get("area"), flash=cave.get("flash"),
                masks=tuple(cave.get("mask_x", ())), iron=tuple(cave.get("iron_box") or ()))
    ship = state.get("wu_ship") or {}
    info.update(wu_area=ship.get("area"), wu_ring=(ship.get("ring") or {}).get("stage"),
                wu_hit=tuple(ship.get("hit", ())), wu_blast=ship.get("blast"),
                wu_visible=tuple(v["number"] for v in ship.get("visible", ())),
                panel_sel1=next((v["direction"] for v in p["panel_slots"] if v["selected"]), None),
                panel_sel2=next((v["direction"] for v in q["panel_slots"] if v["selected"]), None),
                refill=sum(v["kind"] == "seal_refill" for v in state["drops"]))
    for name, seat, code in (("ready_water", 1, WATER_BOOK), ("ready_knife", 2, mh.TACTIC),
                             ("ready_zhang", 1, ZHANG), ("ready_niu", 1, NIU),
                             ("ready_xu", 2, XU), ("ready_chu", 1, "0x0232")):
        info[name] = item_ready(state, seat, code)
    return info


def _observe(g, point):
    record = mh._observe(g, point, summarize=_summary)
    if record.get("boss") is not None and zh.read_hud is not None:
        # After the last blue pixel has gone, a single frame no longer shows the initial capacity.
        panel = zh.read_hud(g.screen()).get("boss") or {}
        if panel.get("hp_pixels") != record["boss"]:
            raise RuntimeError(f"第 {g.frame} 帧首领画面血条和状态记录不一致")
    return record


def _trial(g, rows, checks, name, guide, preview, every, checkpoint):
    """Keep both the input stream and each comparison isolated from the main run."""
    origin, crc = g.frame, zh.crc32(g.screen())
    g.save(28)

    def check(game, point):
        result = _observe(game, point)
        result["branch"] = name
        return result

    try:
        mh._advance(g, rows, checks, guide, max(checks), check, preview, every, checkpoint)
    finally:
        g.load(28)
    if g.frame != origin or zh.crc32(g.screen()) != crc:
        raise RuntimeError(f"未能恢复第 {origin} 帧的对照起点")


def _comparisons(g, preview, every, checkpoint):
    def run(rows, checks, name, text):
        _trial(g, rows, checks, name, ((max(checks), text),), preview, every, checkpoint)

    if g.frame == MENU:
        run([(4, 0, 0), (4, 256, 0), (12, 0, 0), (4, 512, 0), (47, 0, 0)],
            MISTAKE, "lamp", "对照 · 误以为已经关盘，按 D 将消耗七星灯")
    elif g.frame == CHIBI:
        run([(4, 4, 384), (30, 4, 0)], DISCARD, "discard", "对照 · 零次将军印，血赵云用 B+C")
        # Identical movement in both arms. Only 1P's first four frames change.
        for first, checks, name, text in ((0, NO_CAST, "wait", "本体照搬换将走位"),
                                          (512, CAST, "niu", "牛金下前 A，血赵云牵制")):
            rows = [(4, first, 288), (62, 0, 288), (4, 32, 4), (4, 0, 4), (22, 32, 4),
                    (4, 8, 4), (4, 40, 4), (4, 96, 4), (2, 0, 4), (35, 0, 288), (4, 8, 288),
                    (4, 40, 288), (4, 96, 288), (29, 0, 288), (34, 32, 272), (4, 8, 272),
                    (4, 40, 272), (4, 96, 272), (28, 0, 272), (4, 8, 272), (4, 40, 272),
                    (4, 96, 272), (30, 0, 272)]
            run(rows, checks, name, "对照 · " + text)


def _tail(g, rows, preview, every, compare, checkpoint, *, end=END):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != wei.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打回舱的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and game.frame in (MENU, CHIBI):
            _comparisons(game, preview, every, capture)

    checks = {f: point for f, point in CHECKS.items() if f <= end}
    mh._advance(g, rows, checks, GUIDE, end, _observe, preview, every, reached)
    return events


def resume(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Start at the end of wei.play(). The optional contrast uses slot 28."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, compare, checkpoint)


def play(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Recreate the two-player N-mode run from power on."""
    zh._check_options(every)
    rows = read_inputs()
    wei.play(g, preview=preview, every=every)
    return _tail(g, rows, preview, every, compare, checkpoint)


def through(g, end, *, preview=None, every=1):
    """Replay the common route from power on through a verified Niu Jin checkpoint."""
    zh._check_options(every)
    if end not in CHECKS:
        raise ValueError("需要牛金战主线的检查点")
    prefix = wei.prefix(read_inputs(), end - START)
    wei.play(g, preview=preview, every=every)
    return _tail(g, prefix, preview, every, False, None, end=end)


def enter_chibi(g, *, preview=None, every=1):
    """From cold boot, stop before the first decision in chapter five."""
    return through(g, CHIBI, preview=preview, every=every)


class NiuViewer(wei.WeiViewer):
    def preview(self, g, p1mask, p2mask, label):
        if any(g.frame in points for points in (CHECKS, MISTAKE, DISCARD, NO_CAST, CAST)):
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        if self.frame >= 93451:
            self._put("chapter", "第 5 章")
        boss = state.get("boss") or {}
        if boss.get("name") == "牛金":
            self._detail = f"牛金    {boss['hp_pixels']} / {boss['hp_width']}"
        elif not boss and state.get("players", {}).get(1, {}).get("form_hint") == "牛金":
            self._detail = "1P 孔明已换牛金，令牌零次"
        elif any(d.get("item_id") == NIU for d in state.get("drops", ())):
            self._detail = "牛金令已落地，检查 1P 背包"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare",
                            "对照误用七星灯、丢零次令和赤壁开局换牛金，回主线保留道具")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "牛金招降", END, CUES, NiuViewer, play, args.compare, "保住牛金令进入赤壁")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
