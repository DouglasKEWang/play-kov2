"""后半程双打教学回放。用同一输入和检查规则核实主线及互斥分支。"""
if __package__:
    from . import niujin as nj
else:
    import niujin as nj

zh = nj.zh


def run(g, start, crc, rows, checks, guide, trials, preview, every, checkpoint):
    """Continue exactly at a known route boundary. Comparisons return to the fork."""
    zh._check_options(every)
    if (g.frame != start or g.region != 0 or g.fps != 60 or zh.crc32(g.screen()) != crc):
        raise ValueError(f"需要大陆 204 双打本路线的第 {start} 帧，请核对上一步的选择")
    if set(trials).difference(checks, {start}):
        raise ValueError("对照起点应为已校验的入口或主线检查点")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def compare_at(game):
        for key, (moves, label, points) in trials.get(game.frame, {}).items():
            nj._trial(game, moves, points, key, ((max(points), "对照 · " + label),),
                      preview, every, capture)

    def reached(game, record):
        capture(game, record)
        compare_at(game)

    compare_at(g)
    nj.mh._advance(g, rows, checks, guide, max(checks), nj._observe,
                   preview, every, reached)
    return events
