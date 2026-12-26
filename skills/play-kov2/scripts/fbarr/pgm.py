"""Private local commands for the static FBA-RR v007 PGM host. Python 3.10+."""
import hashlib
import json
import os
from pathlib import Path
from struct import pack, unpack
import subprocess
from zipfile import ZipFile
from zlib import crc32, compress

SIZE = (448, 224)
RAM_BASE = 0x800000
RAM_SIZE = 0x20000
VIDEO_BYTES = SIZE[0] * SIZE[1] * 4
PCM_BYTES = 735 * 2 * 2  # 44100 Hz at 60 fps, signed 16-bit stereo
PRACTICE_LIMIT = 8 * 1024 * 1024
GAME = tuple(range(12))
BIOS = (0x80, 0x81, 0x82)
TREE_SHA256 = "152b8193536c47cb8432bfc9855a5759ca1cd92d8c933c48153374efc70d00a4"
KEYS = {key: 1 << i for i, key in enumerate("coin start up down left right a b c d".split())}
COIN, START, UP, DOWN, LEFT, RIGHT, A, B, C, D = KEYS.values()


def keymask(value):
    """Translate one seat's held buttons. No keys carry over to the next step."""
    if isinstance(value, str):
        mask = 0
        value = value.strip().lower()
        if value not in ("", "-"):
            for key in value.split("+"):
                if key not in KEYS:
                    raise ValueError(f"Unknown button {key!r}")
                mask |= KEYS[key]
    elif type(value) is int and 0 <= value <= 1023:
        mask = value
    else:
        raise ValueError("Expected button names or an integer mask between 0 and 1023")
    if (mask & UP and mask & DOWN) or (mask & LEFT and mask & RIGHT):
        raise ValueError("Opposing directions on one seat")
    return mask


def png(raw):
    """Encode a single, unscaled BGRX frame as a PNG using only the standard library."""
    w, h = SIZE
    if len(raw) != w * h * 4:
        raise ValueError("Wrong frame length")
    out = bytearray(w * h * 3)
    for idx in range(3):
        out[idx::3] = raw[2 - idx::4]
    rows = b"".join(b"\0" + out[i:i + 3 * w] for i in range(0, len(out), 3 * w))

    def chunk(tag, data):
        return pack(">I", len(data)) + tag + data + pack(">I", crc32(tag + data))

    header = pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", compress(rows, 3)) + chunk(b"IEND", b""))


def verified_binary(exe):
    choice = exe or os.environ.get("KOV2_PGM_EXE")
    if not choice:
        raise ValueError("Specify your local build via exe= or KOV2_PGM_EXE")
    path = Path(choice).resolve(strict=True)
    if path.name != "kov2pgm.exe" or not path.is_file():
        raise ValueError("Expected a local kov2pgm.exe built with build.py")
    info = json.loads(path.with_name("build.json").read_text(encoding="ascii"))
    if (info.get("protocol") != "PGM007A" or info.get("source_sha256") != TREE_SHA256
            or info.get("exe_sha256") != hashlib.sha256(path.read_bytes()).hexdigest()):
        raise ValueError("Unexpected host or build metadata. Rebuild from the verified sources.")
    return path


def realtime_binary(exe):
    """Check the build manifest before launching a new realtime instance."""
    path = verified_binary(exe)
    features = json.loads(path.with_name("build.json").read_text("ascii")).get("features")
    if not isinstance(features, list) or not all(k in features for k in ("duo-motion-v2", "av-60-v2")):
        raise ValueError("实时模式需用新版 build.py 在新目录编译前端。原前端可继续分步练习")
    return path


def decode_motion(raw, *, party=False):
    slots = range(28, 40) if party else (28, 36, 37)
    words = unpack("<60I" if party else "<15I", raw)
    out = {}
    for i, slot in enumerate(slots):
        x, y, height, mode, group = words[5*i:5*i+5]
        if max(x, y, height, mode) > 65535 or group > 6 or (slot >= 36 and group):
            raise ValueError("Unexpected motion packet")
        out[slot] = dict(world_x=x, world_y=y, vertical_offset=(height ^ 32768) - 32768,
                         mode=mode, attack_group=group)
    return out


def read_entries(archive, indices, manifest):
    """Use v007's exact size/CRC pairs. Never extract filenames or infer missing files."""
    with ZipFile(archive) as z:
        table = {(entry.file_size, entry.CRC): entry for entry in z.infolist()
                 if not entry.is_dir()}
        for i in indices:
            key = manifest[i]
            if key not in table:
                raise ValueError(f"{archive.name} has no file of size {key[0]} with CRC {key[1]:08x}")
            data = z.read(table[key])
            if (len(data), crc32(data)) != key:
                raise ValueError(f"{archive.name} CRC or size mismatch")
            yield data


def _combat_rows(raw):
    """Fixed M204 actor records. Stale records can outlive a visible enemy."""
    words = unpack("<84I", raw)
    rows = {}
    for i in range(12):
        role, form, hp, ice, fire, lightning, blast = words[7*i:7*i+7]
        if role == 255:
            continue
        if (role >= 100 or (form != 255 and form >= 100) or hp > 65535
                or max(ice, fire, lightning, blast) > 255):
            raise ValueError("Unexpected combat data. Check the v007 host build.")
        rows[28+i] = {
            "role": role, "form": form if form != 255 else None, "hp": hp,
            "ice64": ice, "fire64": fire, "lightning64": lightning, "blast64": blast,
        }
    return rows


class PGM:
    """One private emulator process. Use a context manager and one controlling thread."""

    def __init__(self, roms, region=0, *, exe=None):
        if type(region) is not int or not 0 <= region <= 5:
            raise ValueError("Expected a v007 region index from 0 to 5")
        roms = Path(roms)
        for name in ("kov2nd.zip", "pgm.zip"):
            if not (roms / name).is_file():
                raise ValueError(f"Missing local file {name}")
        self.region = region
        self.closed = False
        binary = verified_binary(exe)
        features = json.loads(binary.with_name("build.json").read_text("ascii")).get("features", ())
        self.practice_files = "practice-state-v1" in features
        self.party_motion_available = "party-motion-v1" in features
        self.process = subprocess.Popen(
            [str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), close_fds=True
        )
        try:
            self._init(roms)
        except BaseException:
            self.close()
            raise

    def _read(self, size):
        data = self.process.stdout.read(size)
        if len(data) != size:
            raise RuntimeError(f"Unexpected EOF from kov2pgm, status={self.process.poll()}")
        return data

    def _reply(self, expected):
        status, self.frame, size = unpack("<III", self._read(12))
        if status:
            raise RuntimeError(f"kov2pgm command failed with code {status}")
        if size != expected:
            raise RuntimeError(f"Bad response length {size}, expected {expected}")
        return self._read(size)

    def _init(self, roms):
        if self._read(8) != b"PGM007A\n":
            raise RuntimeError("Incompatible PGM build")
        manifest = {}
        for expect in GAME + BIOS:
            index, size, crc = unpack("<III", self._read(12))
            if index != expect or not 0 < size <= 0x800000:
                raise RuntimeError("Invalid ROM manifest")
            manifest[index] = (size, crc)
        stream = self.process.stdin
        stream.write(pack("<I", self.region))
        for name, indices in (("kov2nd.zip", GAME), ("pgm.zip", BIOS)):
            for data in read_entries(roms / name, indices, manifest):
                stream.write(data)
        stream.flush()
        self.fps = unpack("<I", self._reply(4))[0] / 100

    def _command(self, op, *args, expected=0):
        if self.closed:
            raise RuntimeError("PGM is closed")
        cmd = pack("<6I", op, *args, *([0] * (5 - len(args))))
        self.process.stdin.write(cmd)
        self.process.stdin.flush()
        return self._reply(expected)

    def step(self, n=1, p1=0, p2=0, p3=0, p4=0):
        """Run exactly n frames with four independent inputs, then pause."""
        if type(n) is not int or not 0 <= n <= 36000:
            raise ValueError("Expected an integer frame count from 0 to 36000")
        self._command(1, n, *(keymask(v) for v in (p1, p2, p3, p4)))
        return self.frame

    def step_av(self, p1=0, p2=0, p3=0, p4=0):
        """Advance one 60 Hz frame and return its BGRX pixels and stereo s16le samples."""
        if self.fps != 60:
            raise ValueError("Realtime mode requires 60 Hz")
        before = self.frame
        packet = self._command(7, *(keymask(v) for v in (p1, p2, p3, p4)),
                               expected=VIDEO_BYTES + PCM_BYTES)
        if self.frame != before + 1:
            raise RuntimeError("Unexpected AV frame number")
        return packet[:VIDEO_BYTES], packet[VIDEO_BYTES:]

    def motion(self):
        """Read three fixed motion records without advancing or writing game state."""
        return decode_motion(self._command(23, expected=60))

    def party_motion(self):
        """Observe all eight enemy slots and four player slots at the current frame.

        A present motion row alone never proves that a character is still on screen.
        Match its role, health and visible player or opponent before using it.
        """
        if not self.party_motion_available:
            raise ValueError("四席动作需带 party-motion-v1 的前端，原 motion() 仍可使用")
        return decode_motion(self._command(26, expected=240), party=True)

    def diagnostics(self, n=4):
        """Pulse Diagnostics 1 on this private instance, with every seat released."""
        if type(n) is not int or not 1 <= n <= 30:
            raise ValueError("Diagnostic pulse must be 1 to 30 frames")
        self._command(6, n)
        return self.frame

    def screen(self):
        """Return 448x224 BGRX bytes in screen order."""
        return self._command(2, expected=SIZE[0] * SIZE[1] * 4)

    def ram(self):
        """Return a read-only 128 KiB copy of ordinary 68K work RAM in CPU byte order."""
        return self._command(3, expected=RAM_SIZE)

    def combat(self):
        """Read the 12 battle slots without advancing a frame. Available on newer builds."""
        try:
            raw = self._command(20, expected=12 * 7 * 4)
        except RuntimeError as exc:
            if "command failed with code 99" in str(exc):
                raise RuntimeError("Rebuild the v007 host with build.py to use combat()") from exc
            raise
        return _combat_rows(raw)

    def defense(self):
        """Sample M204 armor and opponent modifiers. Does not consume a frame."""
        if __package__:
            from . import defense
        else:
            import defense
        try:
            raw = self._command(21, expected=defense.SIZE)
        except RuntimeError as exc:
            if "command failed with code 99" in str(exc):
                raise RuntimeError("Rebuild the v007 host with build.py to use defense()") from exc
            raise
        return defense.decode(raw)

    def weapon_factors(self):
        """Read fixed M204 weapon factors only. No frame or game inputs consumed."""
        if __package__:
            from . import weapon_data
        else:
            import weapon_data
        try:
            raw = self._command(22, expected=weapon_data.SIZE)
        except RuntimeError as exc:
            if "command failed with code 99" in str(exc):
                raise RuntimeError("Rebuild the v007 host with build.py to use weapon_factors()") from exc
            raise
        return weapon_data.decode(raw)

    def png(self):
        return png(self.screen())

    def snap(self, path):
        image = self.png()
        with Path(path).open("xb") as fp:
            fp.write(image)

    def save(self, slot=0):
        """Keep a native snapshot in this process. Reusing a slot replaces it."""
        if type(slot) is not int or not 0 <= slot < 32:
            raise ValueError("Invalid slot")
        self._command(4, slot)

    def load(self, slot=0):
        if type(slot) is not int or not 0 <= slot < 32:
            raise ValueError("Invalid slot")
        self._command(5, slot)

    def _practice_path(self, path):
        if self.closed or self.region or not self.practice_files:
            raise ValueError("练习快照需新版前端、运行中的大陆 204 实例")
        path = Path(path).resolve()
        if path.suffix != ".kovsave" or path.is_relative_to(Path(__file__).resolve().parents[2]):
            raise ValueError("请在技能目录外使用本机 .kovsave 快照")
        return path

    def save_practice(self, path):
        """Save one intact native checkpoint for this Windows user and exact executable."""
        path = self._practice_path(path)
        self.process.stdin.write(pack("<6I", 24, 0, 0, 0, 0, 0))
        self.process.stdin.flush()
        status, frame, size = unpack("<III", self._read(12))
        if status or frame != self.frame or not 0 < size <= PRACTICE_LIMIT:
            raise RuntimeError("未能保存本机练习快照")
        sealed = self._read(size)
        with path.open("xb") as stream:
            stream.write(sealed)

    def load_practice(self, path):
        """Restore a complete local practice file. No raw state or memory write API."""
        path = self._practice_path(path)
        with path.open("rb") as stream:
            sealed = stream.read(PRACTICE_LIMIT + 1)
        if not 0 < len(sealed) <= PRACTICE_LIMIT:
            raise ValueError("练习快照长度无效")
        self.process.stdin.write(pack("<6I", 25, len(sealed), 0, 0, 0, 0))
        self.process.stdin.write(sealed)
        self.process.stdin.flush()
        self._reply(0)

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.process.stdin.close()
        except BrokenPipeError:
            pass
        self.process.stdout.close()
        try:
            self.process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
