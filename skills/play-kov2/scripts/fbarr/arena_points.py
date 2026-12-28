"""Match settled stage bonuses against the player's cumulative score. No guess from time."""

from dataclasses import asdict, dataclass, field


def _number(x):
    return type(x) is int and x >= 0


@dataclass
class RoundScore:
    number: int
    start: int
    initial: int | None = None
    defeated: int | None = None
    on_clear: int | None = None
    sampling: int | None = None
    stop_loot: int | None = None
    provisional: tuple | None = None
    before: int | None = None
    bonus: int | None = None
    credited: int | None = None
    settled: int | None = None
    combo: int | None = None
    changes: list = field(default_factory=list)
    flags: list = field(default_factory=list)

    def warn(self, reason):
        if reason not in self.flags:
            self.flags.append(reason)

    def close(self, f):
        if self.defeated is None:
            self.defeated = f
            self.on_clear = self.changes[-1][1] if self.changes else None

    def observe(self, f, score, *, down=False, sampled=False, screen=None):
        if _number(score):
            if self.initial is None:
                self.initial = score
            if not self.changes or self.changes[-1][1] != score:
                if self.changes and score < self.changes[-1][1]:
                    self.warn("score_reversed")
                else:
                    self.changes.append([f, score])
        if not down:
            if self.defeated is not None:
                self.warn("resumed_after_zero")
                self.defeated = self.stop_loot = self.on_clear = None
                self.provisional = self.before = self.credited = self.settled = self.bonus = None
                self.combo = self.sampling = None
            return
        self.close(f)
        if not sampled:
            return
        if self.sampling is not None and f <= self.sampling:
            raise ValueError("奖励需要两个不同的画面")
        self.sampling = f
        previous, self.provisional = self.provisional, None
        if not screen or self.settled is not None:
            return
        kind = screen.get("kind")
        if kind in ("bonus", "slash", "thanks", "name_entry", "personal", "ranking", "credits"):
            if self.stop_loot is None:
                self.stop_loot = f
        if kind != "bonus" or not _number(score):
            return
        grant, combo = screen.get("bonus"), screen.get("combo")
        if not _number(grant) or not grant or len(self.changes) < 2:
            return
        (pre_at, old), (new_at, new) = self.changes[-2:]
        if new_at <= self.defeated or old + grant != new or new != score or "score_reversed" in self.flags:
            return
        self.provisional = (grant, combo, score)
        if self.provisional == previous:
            self.before, self.bonus, self.credited = old, grant, new
            self.combo, self.settled = combo, f

    def public(self):
        return {k: v for k, v in asdict(self).items() if k not in ("sampling", "provisional", "changes")}


class Points:
    def __init__(self):
        self.rows = []
        self.personal = self.credits = self.thanks = self.continued = None

    @property
    def latest(self):
        return self.rows[-1] if self.rows else None

    def begin(self, f):
        if self.latest and not self.latest.settled:
            self.latest.warn("no_confirmed_bonus")
        self.rows.append(RoundScore(len(self.rows) + 1, f))

    def observe(self, f, score, *, down=False, sampled=False, screen=None):
        if self.latest is None:
            return
        self.latest.observe(f, score, down=down, sampled=sampled, screen=screen)
        if not down or not screen:
            return
        kind = screen.get("kind")
        if kind == "personal" and self.personal is None and _number(screen.get("total")):
            self.personal = dict(at=f, total=screen["total"], combo=screen.get("combo"))
        if kind == "credits" and self.credits is None:
            self.credits = f
        if kind == "thanks" and self.thanks is None:
            self.thanks = f

    @property
    def confirmed(self):
        return bool(
            self.rows
            and self.personal
            and all(t.settled and not t.flags for t in self.rows)
            and self.personal["total"] == self.latest.credited
        )

    def report(self):
        return dict(
            confirmed=self.confirmed,
            personal=self.personal,
            credits=self.credits,
            thanks=self.thanks,
            rounds=[t.public() for t in self.rows],
        )
