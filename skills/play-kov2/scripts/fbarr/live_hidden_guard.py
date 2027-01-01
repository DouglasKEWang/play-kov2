"""A spear guard from the boat can linger across rooms in the hurt pose."""
if __package__:
    from .live_throw import positioned
else:
    from live_throw import positioned


def hidden_guards(owner, s, c, m):
    """Sample once per decision. Only exclude an unchanging, unseen hurt pose."""
    visible = {e.get("slot") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
    previous = getattr(owner, "airborne_guards", {})
    owner.airborne_guards = {}
    hidden = set()
    for i in range(28, 36):
        guard, body = c.get(i, {}), m.get(i, {})
        if (i-27 in visible or guard.get("role") != 59 or guard.get("form", 59) != 59
                or not guard.get("hp") or not positioned(body) or body["mode"] != 8
                or body["vertical_offset"] > 0):
            continue
        pose = i, guard["hp"], body["world_x"], body["world_y"], body["vertical_offset"]
        count = owner.airborne_guards[pose] = previous.get(pose, 0) + 1
        # A grounded guard can still threaten a nearby player even when
        # clipped. A motionless guard suspended in midair cannot be falling.
        if count > 75 and (body["vertical_offset"] < 0 or all(
                positioned(m.get(j, {})) and abs(m[j]["world_x"]-body["world_x"]) > 220
                for j in (36, 37))):
            hidden.add(i)
    return hidden
