"""Rebuild the fire-fan pose classifier without any game or emulator dependency.

The input is sorted by binned pose. There are no frame numbers, input streams,
saves, team scores or absolute X coordinates. Group is used only for the
cross-check. Check the committed model by default. Write it with --write.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from math import log2
from pathlib import Path


HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "data" / "fan-poses.csv"
OUTPUT = HERE.parent / "skills" / "play-kov2" / "assets" / "fan-tactics.json"
FIELDS = ("dual", "line", "look", "near", "rear", "stuck") + tuple(
    prefix + "_" + name for prefix in ("main", "other")
    for name in ("dx", "dy", "height", "mode", "rise", "speed")
)


def samples(path=SAMPLES):
    with path.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        if sorted(rows.fieldnames or []) != sorted((*FIELDS, "action", "group")):
            raise ValueError("Expected only binned poses, group and action")
        return [({key: int(row[key]) for key in FIELDS}, row["action"], row["group"])
                for row in rows]


def loss(counts):
    n = sum(counts.values())
    return n * log2(n) - sum(v * log2(v) for v in counts.values() if v)


def fit(data, depth=0):
    counts = Counter(label for _, label, _ in data)
    if len(counts) == 1 or depth >= 24:
        return counts.most_common(1)[0][0]
    best = None
    for key in FIELDS:
        buckets = defaultdict(Counter)
        for pose, action, _ in data:
            buckets[pose[key]][action] += 1
        left, right = Counter(), counts.copy()
        for value in sorted(buckets)[:-1]:
            left.update(buckets[value])
            right.subtract(buckets[value])
            balance = min(sum(left.values()), sum(right.values()))
            # Ignore tiny platform-dependent differences and prefer balanced splits.
            candidate = (round(loss(left) + loss(right), 6), -balance, key, value)
            if best is None or candidate < best:
                best = candidate
    if best is None:
        return counts.most_common(1)[0][0]
    _, _, key, value = best
    children = ([], [])
    for row in data:
        children[row[0][key] > value].append(row)
    low, high = (fit(child, depth + 1) for child in children)
    return low if low == high else [key, value, low, high]


def correct(tree, data):
    def infer(pose):
        node = tree
        while isinstance(node, list):
            key, value, low, high = node
            node = low if pose[key] <= value else high
        return node

    return sum(infer(x) == y for x, y, _ in data)


def model(data):
    return dict(type="fire fan · relative pose · 204", observations=len(data),
                encounters=len({group for _, _, group in data}), bins=[12, 5, 12],
                line=10, tree=fit(data))


def encode(policy):
    return (json.dumps(policy, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update only the pose classifier")
    args = parser.parse_args()
    data = samples()
    policy = model(data)
    print(f"Training action agreement {correct(policy['tree'], data)}/{len(data)}")
    for group in sorted({row[2] for row in data}):
        other = fit([row for row in data if row[2] != group])
        test = [row for row in data if row[2] == group]
        print(f"Held-out {group} action agreement {correct(other, test)}/{len(test)}")
    encoded = encode(policy)
    if args.write:
        OUTPUT.write_bytes(encoded)
    elif encoded != OUTPUT.read_bytes():
        raise SystemExit("The pose classifier differs from the training set")
    print(f"Verified {OUTPUT.name}")


if __name__ == "__main__":
    main()
