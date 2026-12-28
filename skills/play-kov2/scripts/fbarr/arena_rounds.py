"""One seated fighter, one or two opponents per encounter. No controller or frame scheduling."""

from dataclasses import asdict, dataclass, field

if __package__:
    from .boss_guard import GRID
else:
    from boss_guard import GRID

SELECTABLE = frozenset(role for row in GRID for role in row)
MOUNT = 42
UNMOUNTED = 45
EXTRA = frozenset((40, 46))
OFFICERS = SELECTABLE | EXTRA | {MOUNT}


def officers(combat):
    """Player transformations and summoned wooden soldiers cannot open a round."""
    for i in range(28, 36):
        actor = combat.get(i, {})
        role, hp = actor.get("role"), actor.get("hp")
        if (
            type(role) is int
            and role in OFFICERS
            and role == actor.get("form")
            and type(hp) is int
            and hp >= 0
        ):
            yield i, role, hp


@dataclass
class Body:
    role: int
    start: int
    first: int
    hp: int
    last: int
    zero: int | None = None
    falls: int = 0
    recovery: int = 0
    missing: int = 0

    def mark(self, frame, current):
        if current > self.hp:
            self.recovery += current - self.hp
        self.falls += max(0, self.hp - current)
        self.last, self.hp = frame, current
        if current == 0 and self.zero is None:
            self.zero = frame
        elif current:
            self.zero = None


@dataclass
class Round:
    number: int
    index: int | None
    start: int
    initial: dict
    tracks: dict
    end: int | None = None
    flags: list = field(default_factory=list)
    switched: bool = False

    def warn(self, event):
        if event not in self.flags:
            self.flags.append(event)


@dataclass(frozen=True)
class Reading:
    began: dict | None = None
    finished: bool = False
    pickup: bool = False
    defend: bool = False


class Schedule:
    """Advance only after a confirmed cohort. Keep skipped or unexpected fights out of the count."""

    def __init__(self, order):
        self.order = tuple(tuple(g) for g in order)
        unique = {r for group in self.order for r in group}
        width = len(self.order[0]) if self.order else 0
        if (
            not self.order
            or width not in (1, 2)
            or any(len(g) != width for g in self.order)
            or len(unique) != width * len(self.order)
            or unique - SELECTABLE
        ):
            raise ValueError("手选名单的组数、人数或身份有误")
        self.width = width
        self.rounds = []
        self.next = 0
        self.previous = None
        self.pending = None
        self._copy = self.retired = None
        self.blind = 0

    @property
    def current(self):
        return self.rounds[-1] if self.rounds else None

    @property
    def cleared(self):
        # A live slot after a transition can be the first half of a new pair.
        # Until we identify it, the last recorded zero does not prove a clear.
        return bool(
            self.current
            and self.current.end is not None
            and self.pending is None
            and not self.blind
            and self.next == len(self.order)
        )

    def begin(self, f, actors):
        roles = frozenset(role for role, hp in actors.values())
        extra = bool(roles & EXTRA)
        if (
            len(actors) != self.width
            or len(roles) != self.width
            or (extra and any(t.index is None for t in self.rounds))
            or (extra and roles - EXTRA != ({MOUNT} if self.width == 2 else set()))
        ):
            return None
        if not extra and (self.next == len(self.order) or roles != set(self.order[self.next])):
            return None
        initial = {k: role for k, (role, hp) in actors.items()}
        tracks = {k: [Body(role, f, hp, hp, f)] for k, (role, hp) in actors.items()}
        self.rounds.append(
            Round(len(self.rounds) + 1, None if extra else self.next + 1, f, initial, tracks)
        )
        if not extra:
            self.next += 1
        self.pending = None
        return initial

    def _shadow(self, f, s, observed, motion):
        """Separate the witnessed copy from the two original health bars.

        Only a new 100-HP body born on the casting officer's feet qualifies.
        A copy that leaves the field can remain in the actor array across
        rounds. Preserve that identity only for an uninterrupted, immobile,
        non-attacking record outside play, even across scene coordinates. Never modify the raw observations.
        """
        q = self.current
        was_offstage = self.retired == 30
        gap, self.blind = self.blind, 0
        self.retired = None
        if not q or 30 not in observed:
            self._copy = None
            return
        aux = observed.get(30)
        foot = motion.get(30) or {}
        fields = ("world_x", "world_y", "vertical_offset")
        xyz = tuple(foot.get(k) for k in fields)
        mode, group = foot.get("mode"), foot.get("attack_group")
        if not aux or aux[0] != 23 or not 0 < aux[1] <= 100 or any(type(n) is not int for n in xyz):
            self._copy = None
            return
        signature = aux, xyz, mode, group
        x, y, height = xyz
        view = (s.get("camera") or {}).get("x")
        signed = x - 65536 if 32768 <= x < 65536 else x
        outside = (
            -32768 <= x <= 65535
            and 0 < y < 32768
            and (signed < 0 or type(view) is int and 0 <= view < 32768 and signed - view >= 448)
        )
        # Enemy sprites can have a slot but no position_valid. Any report
        # for this slot vetoes retirement, including a clipped sprite.
        in_view = any(a.get("slot") == 3 for a in s.get("enemies") or ())
        if in_view:
            outside = False
        if self._copy is None:
            own = motion.get(29) or {}
            if (
                s.get("chapter_signal") != 8
                or s.get("transition")
                or not (0 <= x < 32768 and 0 < y < 32768)
                or q.end is not None
                or q.initial != {28: 44, 29: 23}
                or any(t[0].first != 704 for t in q.tracks.values())
                or observed.get(29, (None,))[0] != 23
                or not observed[29][1]
                or aux[1] != 100
                or mode != 1
                or group != 0
                or own.get("mode") != 3
                or own.get("attack_group") != 0
                or xyz != tuple(own.get(k) for k in fields)
                or height != 0
            ):
                return
            self._copy = (q.number, f, signature)
        else:
            number, previous, old = self._copy
            if f != previous + 1:
                self._copy = None
                return
            fixed = signature == old and group == 0 and mode == 2 and height == 0
            # At results the camera signal can blink while a previously off-screen
            # Sima Yi copy remains in slot 30. Preserve the continuity proof only.
            # Never approve loot or a clear until a fresh camera reading confirms it.
            if (
                fixed
                and (was_offstage or gap)
                and gap < 90
                and view is None
                and not outside
                and not in_view
                and (number != q.number or q.end is not None)
            ):
                self.blind = gap + 1
                self._copy = (number, f, signature)
                return 30
            # After two real zeros and a complete new lineup, the old scene's
            # coordinates no longer identify an actor in the new camera. Keep
            # the retirement only if a previously offstage slot stayed fixed
            # without a break, and a fresh visible-actor list has no slot 3.
            actors = s.get("enemies")
            prior_scene = (
                number < q.number
                and (was_offstage or gap)
                and type(view) is int
                and 0 <= view < 32768
                and isinstance(actors, (tuple, list))
                and not in_view
                and self.rounds[number - 1].end is not None
                and set(q.initial) == {28, 29}
            )
            stationary = fixed and (outside or prior_scene)
            if (number != q.number or q.end is not None) and not stationary:
                self._copy = None
                return
            if stationary:
                self.retired = 30
            self._copy = (number, f, signature)
        return 30

    def field(self, combat):
        """For guarded pickups only. Incoming attacks and HUD checks stay in force."""
        return combat if self.retired is None else {k: v for k, v in combat.items() if k != self.retired}

    def observe(self, f, s, combat, motion):
        if type(f) is not int or self.previous is not None and f <= self.previous:
            raise ValueError("观察帧必须递增")
        self.previous = f
        q = self.current
        observed = {i: (r, hp) for i, r, hp in officers(combat)}
        copy = self._shadow(f, s, observed, motion)
        if s.get("chapter_signal") != 8 or s.get("transition"):
            if q is not None and q.end is not None:
                q.switched = True
            return Reading()
        if self.retired is not None:
            observed.pop(self.retired)
        active = {
            i: (r, hp)
            for i, (r, hp) in observed.items()
            if i != copy and hp and motion.get(i, {}).get("mode") not in (None, 0, 11)
        }
        if q is None or q.end is not None:
            if active:
                began = self.begin(f, active)
                if began:
                    return Reading(began=began, defend=True)
                if not self.pending:
                    self.pending = f
                if (
                    q
                    and not q.switched
                    and any(
                        k in q.tracks
                        and (
                            q.tracks[k][-1].role == role
                            or (q.tracks[k][-1].role, role) == (MOUNT, UNMOUNTED)
                        )
                        for k, (role, hp) in active.items()
                    )
                ):
                    q.warn("positive_after_zero")
                    q.end = None
                else:
                    return Reading(defend=True)
            elif not q:
                return Reading()
            else:
                living = any(hp for r, hp in observed.values())
                if self.blind:
                    return Reading()
                return Reading(pickup=not q.switched and not living, defend=living)
        for slot, track in q.tracks.items():
            body = track[-1]
            if slot not in observed:
                if body.zero is None:
                    body.missing += 1
                continue
            role, hp = observed[slot]
            if role == body.role:
                body.mark(f, hp)
            elif body.role == MOUNT and role == UNMOUNTED and hp:
                track.append(Body(role, f, hp, hp, f))
            elif hp and slot in active:
                q.warn("changed_slot")
        if any(k not in q.tracks for k in active):
            q.warn("unassigned_actor")
        # C-mode extra: the rider can stop at one HP until the other boss dies.
        # Require an actual zero for every occupant. Revoke access immediately on return.
        if not active and all(b[-1].zero is not None for b in q.tracks.values()):
            q.end = f
            self.pending = None
            return Reading(finished=True, pickup=not any(hp for _, hp in observed.values()))
        return Reading(defend=True)

    def records(self):
        return [asdict(r) for r in self.rounds]
