"""大陆 M204，普通孔明与血赵云收吕布后打孙权和曹操，复核结算。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, den
else:
    import continuation, den

nj, wei, zh = den.nj, den.wei, den.zh
START, END = den.END, 195438
LOG = Path(__file__).with_name("twin.json")
both = den.both

CHECKS = {
    188332: both(0xecf2ca5a, "血赵云左下选吕布，确认还剩一次", hp=(85, 103), chapter=6, lu=(0, 1),
                 selected2="0x0237", panel2="items", panel_sel2=1, used=(8, 7)),
    188347: both(0x39ee81da, "收盘后看选中编号，别提前召唤", hp=(85, 103), chapter=6, lu=(0, 1),
                 selected2="0x0237", panel2=None),
    188660: both(0xd6e4aa25, "孙权在下，曹操在上，分别看血条", hp=(85, 103), chapter=6, boss=660,
                 boss_name="孙权", second_hp=676, second_name="曹操", score=(177091400, 40063200)),
    188812: both(0x071dbce9, "两人一起按攻击加跳后各扣八血，转交给吕布", hp=(77, 95), chapter=6, boss=660,
                 second_hp=621, score=(177091400, 40063200), selected2="0x0237", lu=(0, 1)),
    188829: both(0x878f0633, "血赵云向上错开后再按道具键", hp=(77, 95), chapter=6, selected2="0x0237",
                 lu=(0, 1), timer=93),
    188849: nj.mark(0x03b75d73, "换将演出中，以画面为准"),
    188888: both(0xf075a1d4, "血赵云已变吕布，核对首个青天霹雳的方向", hp=(77, 95), chapter=6, form2="吕布",
                 lu=(0, 0), boss=660, second_hp=600, score=(177091400, 40063200)),
    188933: both(0xb5c4027b, "血赵云先加五万六千分，再等孙权扣血", hp=(77, 95), chapter=6, form2="吕布",
                 boss=660, second_hp=600, score=(177091400, 40119200)),
    188956: both(0x282e4762, "确认打到孙权，分开看两条血", hp=(77, 95), chapter=6, boss=637, second_hp=600),
    189028: both(0x358df655, "孙权剩五百八十三，检查同点少按跳跃键的反例", hp=(77, 95), chapter=6,
                 score=(177091400, 40119200), boss=583, second_hp=600),
    189124: both(0x3db6d270, "吕布面左出第二轮，记录两席分数", hp=(77, 95), chapter=6, boss=542,
                 second_hp=600, score=(177091400, 40175200), form2="吕布"),
    189150: both(0x2c677227, "向左出青天霹雳，不要过早转向", hp=(77, 95), chapter=6, form2="吕布",
                 boss=516, second_hp=600),
    189195: both(0xfac204d8, "补下上加跳，检查曹操是否扣血", hp=(77, 95), chapter=6, boss=481,
                 second_hp=600, form2="吕布"),
    189220: both(0xe5ed0f72, "曹操开始扣血，观察血赵云是否受到反击", hp=(76, 95), chapter=6, boss=481,
                 second_hp=579, score=(177091400, 40231200), form2="吕布"),
    189307: both(0xb21dba9b, "曹操剩五百四十九，核对少按两次跳跃键的区别", hp=(66, 85), chapter=6,
                 boss=481, second_hp=549, score=(177091400, 40231200)),
    189568: both(0x3db23735, "注意普通孔明已少于半血，退到侧面", hp=(46, 75), chapter=6, boss=435,
                 second_hp=473, timer=86),
    189829: both(0x2d01cda0, "吕布在场的最后一轮，准备切回血赵云", hp=(39, 75), chapter=6, form2="吕布",
                 boss=401, second_hp=364, score=(177091400, 40315200)),
    189893: nj.mark(0x064c58ff, "退将过渡中先看画面"),
    189921: both(0xa356ab0f, "回本体，核对吕布余次和孙权血量", hp=(39, 75), chapter=6, form2=None,
                 lu=(0, 0), boss=332, second_hp=364),
    190242: both(0x7c260910, "高低错开再贴近，别两席一起迎击", hp=(39, 75), chapter=6, boss=283,
                 second_hp=290, pos1=(432, 209), pos2=(112, 214)),
    190670: both(0xad6f7b98, "孙权先掉到二百以下，注意曹操", hp=(39, 75), chapter=6, boss=196,
                 second_hp=278),
    191098: both(0xde74d38b, "普通孔明准备用许褚，血赵云让开正面", hp=(39, 75), chapter=6, boss=128,
                 second_hp=244, chu=(1, 0), timer=70),
    191156: both(0x18771af6, "普通孔明下方选中许褚，收盘后按道具键", hp=(39, 68), chapter=6,
                 selected1="0x0232", chu=(1, 0), boss=99, second_hp=244),
    191225: both(0x560c078c, "看到许褚在场，查剩余次数", hp=(39, 53), chapter=6, form1="许褚", chu=(0, 0),
                 boss=98),
    191260: both(0x3ba01f83, "下上加跳，核对泰山压顶的起跳", hp=(39, 53), chapter=6, form1="许褚", boss=98,
                 second_hp=244),
    191540: both(0x3600a77c, "普通孔明剩十六血，不要只看许褚的招式", hp=(16, 47), chapter=6, form1="许褚",
                 boss=98, second_hp=244),
    191813: both(0xebc32235, "孙权十五，曹操一百三十，两席先顾低血者", hp=(6, 47), chapter=6, boss=15,
                 second_hp=130, form1="许褚"),
    191904: both(0xcad40a19, "孙权归零，普通孔明只剩一血", hp=(1, 47), chapter=6, boss=0, second_hp=130,
                 form1="许褚"),
    192086: both(0xf506fc51, "还要躲曹操的反击，血赵云继续追", hp=(1, 47), chapter=6, second_hp=122,
                 form1="许褚"),
    192164: both(0xdc71aa89, "孙权血条消失，曹操还剩五十八", hp=(1, 47), chapter=6, boss=None,
                 second_hp=58, second_name="曹操"),
    192186: nj.mark(0xef9c5162, "退将中先看画面"),
    192213: nj.mark(0x4bb194dd, "准备让普通孔明沿纵向脱离"),
    192260: both(0x2eda8ad7, "两人退出降将，血赵云还有二十五血，开始对照", hp=(1, 25), chapter=6,
                 form1=None, second_hp=58, timer=60),
    192349: both(0xca23a489, "曹操剩二十五，血赵云先等一拍再向上错位", hp=(1, 25), chapter=6, second_hp=25,
                 pos1=(128, 214), pos2=(290, 214), timer=59),
    192521: both(0x699ddbd1, "普通孔明远离，血赵云防守后再按攻击加跳", hp=(1, 25), chapter=6, second_hp=25,
                 pos1=(24, 135), pos2=(265, 214), timer=58),
    192634: both(0xf4ca8114, "曹操剩两血，血赵云还剩十七，向右补攻击", hp=(1, 17), chapter=6, second_hp=2,
                 pos1=(37, 135), pos2=(258, 214)),
    192700: both(0x5fd4aa35, "继续等最后一击，目标仍有两血", hp=(1, 17), chapter=6, second_hp=2),
    192758: both(0x16430c79, "曹操还在挥刀，普通孔明保持距离", hp=(1, 17), chapter=6, second_hp=2,
                 timer=55),
    192786: both(0x1224412b, "曹操血条归零，先别冲向掉落", hp=(1, 17), chapter=6, second_hp=0,
                 score=(177114600, 40333600)),
    192846: both(0x3297d116, "血赵云持续朝左防守，普通孔明拉开", hp=(1, 17), chapter=6, second_hp=0),
    192990: both(0xc2fc7b89, "仍需确认血量和命数", hp=(1, 17), chapter=6, second_hp=0, timer=54),
    193038: both(0xb512195c, "画面恢复后再次核对，确认没有掉命", hp=(1, 17), chapter=6, second_hp=0,
                 timer=54),
    193153: both(0x0d4d39df, "八件战利品，两人血量一和十七，开始分头拾取", hp=(1, 17), chapter=6,
                 treasure=(5000, 5000, 8000, 15000, 30000, 60000, 80000, 300000), timer=54,
                 score=(177114600, 40333600), team_score=217448200),
    193223: both(0x035644a7, "还剩四件，优先拿高分物品", hp=(1, 17), chapter=6,
                 treasure=(5000, 5000, 80000, 300000), score=(177144600, 40348600)),
    193391: both(0x5c92cec0, "八件全收，实加五十万三千分", hp=(1, 17), chapter=6, treasure=(),
                 score=(177532600, 40418600), team_score=217951200, timer=54),
    193652: both(0x18753a57, "核对场上分数，等待结算奖励", hp=(1, 17), chapter=6,
                 score=(177532600, 40418600), team_score=217951200),
    194081: both(0x831f9e7a, "结算演出开始，停止依赖战斗血条", chapter=6, score=(177532600, 40418600),
                 team_score=217951200),
    195131: both(0x2b6fbc32, "奖励数字仍在跳，暂不记作最终得分", chapter=6, score=(177532600, 40418600),
                 team_score=217951200),
    195215: both(0x827a6923, "两席奖励已到账，按每人总分结算", chapter=6, score=(211232900, 83312500),
                 team_score=294545400),
    195438: both(0x00ee2f07, "保持不动再次确认双人合计二亿九千四百五十四万五千四百", chapter=6,
                 score=(211232900, 83312500), team_score=294545400),
}
CUES = (
    (START, "双首领"),
    (188812, "吕布"),
    (189124, "第二轮"),
    (189921, "退将"),
    (191098, "许褚"),
    (191904, "孙权归零"),
    (192260, "两人低血"),
    (192786, "曹操归零"),
    (193153, "八件战利品"),
    (END, "结算"),
)
GUIDE = (
    (START, "左下选吕布，别急着用"),
    (188812, "血赵云上移再召吕布"),
    (188888, "青天霹雳朝左，看下方孙权"),
    (189124, "再来一轮，看上方曹操"),
    (189921, "已退将，留意两人的血"),
    (191098, "普通孔明下方选许褚"),
    (191225, "看到许褚才出泰山压顶"),
    (191904, "孙权归零，普通孔明回避"),
    (192260, "血赵云守住，别一起冲"),
    (192634, "曹操剩两血，补攻击"),
    (192786, "别抢先捡，先看两人的血量"),
    (193153, "分开捡，确认八件得分"),
    (195215, "奖励已经加进总分"),
    (END, "两人合计二亿九千四百五十四万五千四百"),
)
TRIALS = {
    188812: {
        "first": ([
            (4, 8, 4), (4, 24, 4), (4, 80, 4), (5, 0, 4), (4, 0, 512),
            (18, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (10, 0, 0),
            (4, 0, 8), (4, 0, 24), (4, 0, 16), (2, 0, 0), (1, 8, 0),
            (21, 4, 0), (4, 4, 8), (1, 4, 24), (3, 8, 24), (1, 8, 144),
            (3, 40, 144), (1, 40, 0), (4, 96, 0), (7, 0, 0), (3, 32, 0),
            (4, 32, 8), (4, 32, 132), (2, 32, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (70, 0, 0),
        ], "去掉第一次青天霹雳的跳跃键", {
            188888: both(0x5fdad958, "核对吕布在场，未删道具键", hp=(77, 95), chapter=6, form2="吕布",
                         lu=(0, 0), boss=660, second_hp=600),
            188933: both(0xef9ecff6, "对照孙权扣血前的得分", hp=(77, 95), chapter=6,
                         score=(177091400, 40063200), boss=660, second_hp=600),
            188956: both(0x5f3aa15f, "看孙权有没有被击中", hp=(77, 95), chapter=6,
                         score=(177091400, 40063200), boss=660, second_hp=600),
            189028: both(0x85c9fe6f, "同一时刻比两条血和两席得分", hp=(70, 95), chapter=6, form2="吕布",
                         boss=660, second_hp=600, score=(177091400, 40063200)),
        }),
        "repeat": ([
            (4, 8, 4), (4, 24, 4), (4, 80, 4), (5, 0, 4), (4, 0, 512),
            (18, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (10, 0, 0),
            (4, 0, 8), (4, 0, 24), (4, 0, 144), (2, 0, 0), (1, 8, 0),
            (21, 4, 0), (4, 4, 8), (1, 4, 24), (3, 8, 24), (1, 8, 16),
            (3, 40, 16), (1, 40, 0), (4, 96, 0), (7, 0, 0), (3, 32, 0),
            (4, 32, 8), (4, 32, 132), (2, 32, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (70, 0, 0),
        ], "只去掉重复的跳跃键", {
            188888: both(0xf075a1d4, "核对吕布在场，未删道具键", hp=(77, 95), chapter=6, form2="吕布",
                         lu=(0, 0), boss=660, second_hp=600),
            188933: both(0xb5c4027b, "对照孙权扣血前的得分", hp=(77, 95), chapter=6,
                         score=(177091400, 40119200), boss=660, second_hp=600),
            188956: both(0x282e4762, "看孙权有没有被击中", hp=(77, 95), chapter=6,
                         score=(177091400, 40119200), boss=637, second_hp=600),
            189028: both(0x358df655, "同一时刻比两条血和两席得分", hp=(77, 95), chapter=6, form2="吕布",
                         boss=583, second_hp=600, score=(177091400, 40119200)),
        }),
        "rise": ([
            (4, 8, 4), (4, 24, 4), (4, 80, 4), (5, 0, 4), (4, 0, 512),
            (18, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (10, 0, 0),
            (4, 0, 8), (4, 0, 24), (4, 0, 144), (2, 0, 0), (1, 8, 0),
            (21, 4, 0), (4, 4, 8), (1, 4, 24), (3, 8, 24), (1, 8, 144),
            (3, 40, 144), (1, 40, 0), (4, 96, 0), (7, 0, 0), (3, 32, 0),
            (4, 32, 8), (4, 32, 4), (2, 32, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (70, 0, 0),
        ], "只去掉下上后的跳跃键", {
            188888: both(0xf075a1d4, "核对吕布在场，未删道具键", hp=(77, 95), chapter=6, form2="吕布",
                         lu=(0, 0), boss=660, second_hp=600),
            188933: both(0xb5c4027b, "对照孙权扣血前的得分", hp=(77, 95), chapter=6,
                         score=(177091400, 40119200), boss=660, second_hp=600),
            188956: both(0x4d347ecd, "看孙权有没有被击中", hp=(77, 95), chapter=6,
                         score=(177091400, 40119200), boss=637, second_hp=600),
            189028: both(0x14ca7756, "同一时刻比两条血和两席得分", hp=(77, 95), chapter=6, form2="吕布",
                         boss=583, second_hp=600, score=(177091400, 40119200)),
        }),
        "all": ([
            (4, 8, 4), (4, 24, 4), (4, 80, 4), (5, 0, 4), (4, 0, 512),
            (18, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (10, 0, 0),
            (4, 0, 8), (4, 0, 24), (4, 0, 16), (2, 0, 0), (1, 8, 0),
            (21, 4, 0), (4, 4, 8), (1, 4, 24), (3, 8, 24), (1, 8, 16),
            (3, 40, 16), (1, 40, 0), (4, 96, 0), (7, 0, 0), (3, 32, 0),
            (4, 32, 8), (4, 32, 4), (2, 32, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (70, 0, 0),
        ], "去掉三处跳跃键", {
            188888: both(0x5fdad958, "核对吕布在场，未删道具键", hp=(77, 95), chapter=6, form2="吕布",
                         lu=(0, 0), boss=660, second_hp=600),
            188933: both(0xef9ecff6, "对照孙权扣血前的得分", hp=(77, 95), chapter=6,
                         score=(177091400, 40063200), boss=660, second_hp=600),
            188956: both(0x4836dddc, "看孙权有没有被击中", hp=(77, 95), chapter=6,
                         score=(177091400, 40063200), boss=660, second_hp=600),
            189028: both(0x66d70af2, "同一时刻比两条血和两席得分", hp=(70, 95), chapter=6, form2="吕布",
                         boss=660, second_hp=600, score=(177091400, 40063200)),
        }),
    },
    189124: {
        "strike": ([
            (14, 4, 4), (4, 4, 8), (4, 4, 24), (1, 4, 16), (3, 32, 16),
            (35, 32, 0), (1, 96, 0), (3, 96, 8), (1, 0, 8), (4, 0, 132),
            (4, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0), (5, 0, 0),
            (23, 8, 4), (4, 80, 8), (4, 0, 24), (4, 0, 144), (1, 0, 0),
            (4, 64, 0), (9, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0),
            (5, 0, 0), (4, 0, 8), (4, 8, 132), (4, 24, 0), (4, 80, 0),
        ], "第二轮去掉青天霹雳的跳跃键", {
            189150: both(0xe81ba26e, "方向照常，仅比较跳跃键", hp=(77, 95), chapter=6, form2="吕布",
                         boss=516, second_hp=600),
            189195: both(0xc28c9c77, "观察血赵云是否更早受伤", hp=(77, 95), chapter=6, form2="吕布",
                         boss=481, second_hp=600),
            189220: both(0x8fc98cb9, "看曹操有没有扣血，血赵云得分是否变化", hp=(76, 95), chapter=6,
                         score=(177091400, 40175200), boss=481, second_hp=600),
            189307: both(0x9f3307c5, "比较这轮结束时的得分和双方血量", hp=(66, 85), chapter=6, boss=481,
                         second_hp=600, score=(177091400, 40175200)),
        }),
        "follow": ([
            (14, 4, 4), (4, 4, 8), (4, 4, 24), (1, 4, 144), (3, 32, 144),
            (35, 32, 0), (1, 96, 0), (3, 96, 8), (1, 0, 8), (4, 0, 4),
            (4, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0), (5, 0, 0),
            (23, 8, 4), (4, 80, 8), (4, 0, 24), (4, 0, 144), (1, 0, 0),
            (4, 64, 0), (9, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0),
            (5, 0, 0), (4, 0, 8), (4, 8, 132), (4, 24, 0), (4, 80, 0),
        ], "去掉接霸气无双的跳跃键", {
            189150: both(0x2c677227, "方向照常，仅比较跳跃键", hp=(77, 95), chapter=6, form2="吕布",
                         boss=516, second_hp=600),
            189195: both(0xe0272a00, "观察血赵云是否更早受伤", hp=(77, 94), chapter=6, form2="吕布",
                         boss=481, second_hp=600),
            189220: both(0x0925fd7b, "看曹操有没有扣血，血赵云得分是否变化", hp=(76, 85), chapter=6,
                         score=(177091400, 40231200), boss=481, second_hp=579),
            189307: both(0x33a2b24a, "比较这轮结束时的得分和双方血量", hp=(66, 85), chapter=6, boss=481,
                         second_hp=549, score=(177091400, 40231200)),
        }),
        "paired": ([
            (14, 4, 4), (4, 4, 8), (4, 4, 24), (1, 4, 16), (3, 32, 16),
            (35, 32, 0), (1, 96, 0), (3, 96, 8), (1, 0, 8), (4, 0, 4),
            (4, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0), (5, 0, 0),
            (23, 8, 4), (4, 80, 8), (4, 0, 24), (4, 0, 144), (1, 0, 0),
            (4, 64, 0), (9, 0, 0), (4, 64, 0), (9, 0, 0), (4, 64, 0),
            (5, 0, 0), (4, 0, 8), (4, 8, 132), (4, 24, 0), (4, 80, 0),
        ], "同时删去这两处跳跃键", {
            189150: both(0xe81ba26e, "方向照常，仅比较跳跃键", hp=(77, 95), chapter=6, form2="吕布",
                         boss=516, second_hp=600),
            189195: both(0x9bb879b6, "观察血赵云是否更早受伤", hp=(77, 95), chapter=6, form2="吕布",
                         boss=481, second_hp=600),
            189220: both(0xaf771fef, "看曹操有没有扣血，血赵云得分是否变化", hp=(76, 85), chapter=6,
                         score=(177091400, 40175200), boss=481, second_hp=600),
            189307: both(0x58c477a8, "比较这轮结束时的得分和双方血量", hp=(66, 85), chapter=6, boss=481,
                         second_hp=600, score=(177091400, 40175200)),
        }),
    },
    192260: {
        "fall": ([
            (4, 80, 80), (9, 0, 0), (4, 64, 0), (4, 0, 8), (4, 0, 24),
            (1, 0, 80), (3, 64, 80), (1, 64, 0), (9, 0, 0), (4, 64, 0),
            (9, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (4, 0, 8),
            (4, 0, 68), (17, 0, 0), (47, 4, 0), (18, 4, 272), (4, 32, 272),
            (4, 0, 272), (46, 32, 272), (4, 32, 0), (4, 32, 8), (4, 32, 68),
            (39, 32, 0), (4, 4, 80), (9, 4, 0), (4, 4, 64), (9, 4, 0),
            (4, 4, 8), (4, 4, 24), (4, 4, 80), (30, 4, 0), (4, 32, 192),
            (35, 32, 0), (4, 8, 0), (4, 40, 0), (4, 96, 0), (10, 0, 0),
            (4, 0, 8), (4, 0, 68), (65, 0, 0), (4, 8, 16), (4, 8, 0),
            (12, 8, 16), (4, 24, 16), (4, 80, 16), (4, 0, 16), (4, 0, 80),
            (12, 0, 0), (4, 0, 80), (1, 0, 0), (4, 8, 0), (4, 24, 0),
            (4, 80, 0), (4, 0, 8), (4, 0, 68), (487, 0, 0),
        ], "击杀后双双掉命，不能把血条归零当作安全", {
            192349: both(0xca23a489, "同样是二十五血的曹操，血赵云也有二十五血", hp=(1, 25), chapter=6,
                         timer=59, second_hp=25),
            192519: both(0x970697a9, "血赵云先掉到九血，后面不能照搬", hp=(1, 9), chapter=6, second_hp=25),
            192634: both(0x1696053f, "两人都只剩一血，曹操还剩二血", hp=(1, 1), chapter=6, second_hp=2),
            192785: both(0x9e3a0ff9, "曹操血条归零，两人还活着", hp=(1, 1), chapter=6, second_hp=0),
            192910: both(0xbe4e0fbb, "双方仍各有一血，上前有风险", hp=(1, 1), chapter=6, second_hp=0),
            193005: both(0x6f13a3da, "两人已同时归零，命数还没扣", hp=(0, 0), chapter=6, second_hp=0),
            193036: both(0xacdb0c40, "等画面稳定再查命数", hp=(0, 0), chapter=6, second_hp=0),
            193164: nj.mark(0x67c4ad0d, "重新上场前，人物暂不可见"),
            193281: nj.mark(0x6f190f99, "两人各少一命，重生后的满血并非无伤", hp=(112, 112), chapter=6, lives=(2, 1),
                         timer=99, score=(177114600, 40333600)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 188297 or den.CHECKS[START].crc != 0xaeb25975:
        raise ValueError("需要三熊阵后双首领入场")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, den.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = den.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class TwinViewer(den.DenViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        self._detail = label
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括吕布按键与击杀后双双掉命的对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (den.lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.axu.seven.golden.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.axu.seven.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.axu.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.wood.CUES[:-1]
                + den.lubu.sanctum.grotto.hammer.CUES[:-1]
                + den.lubu.sanctum.grotto.CUES[:-1]
                + den.lubu.sanctum.CUES[:-1]
                + den.lubu.CUES[:-1]
                + den.CUES[:-1] + CUES)
        wei._run_lesson(args, "孙权、曹操与双人结算", END, cues, TwinViewer,
                        play, args.compare, "分开看两条血，血条归零后再检查两席命数和得分")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
