"""One window, one 60 Hz clock. Optional pygame-ce is imported only for live play."""
from array import array
import ctypes
import os
from pathlib import Path
from time import perf_counter, sleep

try:
    import audioop  # stdlib through 3.12, audioop-lts on newer Python
except ImportError:
    audioop = None

if __package__:
    from .pgm import PCM_BYTES, VIDEO_BYTES, SIZE
else:
    from pgm import PCM_BYTES, VIDEO_BYTES, SIZE


MAX_SCALE = 8


def fit_scale(desktop):
    """Reserve space for the frame, title and taskbar on the primary desktop."""
    w, h = desktop
    return max(1, min(MAX_SCALE, (w - 16) // SIZE[0], (h - 88) // SIZE[1]))


def media_modules():
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    if os.name == "nt":
        # Keep SDL pixels aligned with display pixels on high-DPI desktops.
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    try:
        import pygame as pg
        from pygame import _sdl2 as sdl
        if not getattr(pg, "IS_CE", False) or not hasattr(sdl, "AudioDevice"):
            raise ImportError
    except ImportError as exc:
        raise RuntimeError("实时窗口需要 pygame-ce。请在运行本命令的 Python 环境中安装") from exc
    return pg, sdl


def mix(pcm, level, adjust):
    """Keep a stereo pair together while correcting sustained clock drift."""
    if not adjust and level == 100:
        return pcm
    if level == 0:
        return bytes(PCM_BYTES + 4 * adjust)
    if audioop is not None:
        if adjust:
            last = PCM_BYTES // 4 - 1
            pcm, _ = audioop.ratecv(pcm, 2, 2, last, last + adjust, None)
        return audioop.mul(pcm, 2, level / 100)
    samples = array("h", pcm)
    if not adjust:
        return array("h", (int(v * level / 100) for v in samples)).tobytes()
    last = PCM_BYTES // 4 - 1
    end = last + adjust
    # Endpoints are preserved across packet boundaries. Only the local playback
    # stream changes length. The host always produces exactly 735 stereo pairs.
    scaled = array("h")
    for n in range(end):
        base, frac = divmod(n * last, end)
        a = base * 2
        scaled.append(int(((end-frac)*samples[a] + frac*samples[a+2]) * level / (100*end)))
        scaled.append(int(((end-frac)*samples[a+1] + frac*samples[a+3]) * level / (100*end)))
    scaled.extend(int(v * level / 100) for v in samples[-2:])
    return scaled.tobytes()


class PlaybackTask:
    """Temporary MMCSS registration for the calling thread only, never global."""

    def __init__(self, role):
        self.role = role
        self.handle = None
        self.registered = False

    def __enter__(self):
        if os.name != "nt":
            return self
        try:
            avrt = ctypes.WinDLL("avrt.dll", winmode=0x800)  # System32 only
            join = avrt.AvSetMmThreadCharacteristicsW
            join.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
            join.restype = ctypes.c_void_p
            self.revert = avrt.AvRevertMmThreadCharacteristics
            self.revert.argtypes = [ctypes.c_void_p]
            self.revert.restype = ctypes.c_int
            self.handle = join(self.role, ctypes.byref(ctypes.c_uint32(0)))
            self.registered = bool(self.handle)
        except (AttributeError, OSError):
            self.handle = None
        return self

    def __exit__(self, *exc):
        if self.handle:
            self.revert(self.handle)
            self.handle = None


class _Spec(ctypes.Structure):
    # SDL2 SDL_AudioSpec. Zero callback selects the native queued-audio API.
    _fields_ = [("freq", ctypes.c_int), ("format", ctypes.c_uint16),
                ("channels", ctypes.c_uint8), ("silence", ctypes.c_uint8),
                ("samples", ctypes.c_uint16), ("padding", ctypes.c_uint16),
                ("size", ctypes.c_uint32), ("callback", ctypes.c_void_p),
                ("userdata", ctypes.c_void_p)]


class Speaker:
    """Queue PCM in the same SDL2 runtime that pygame-ce already initialized.

    Restrict DLL loading to the Windows wheel's own SDL2. Never call Python
    from the device thread, especially while closing or pausing the window.
    """

    def __init__(self, pg, sdl):
        folder = Path(pg.__file__).resolve().parent
        path = (folder / "SDL2.dll").resolve(strict=True)
        if path.parent != folder or pg.get_sdl_version()[0] != 2:
            raise RuntimeError("请使用带 SDL2 的 Windows 版 pygame-ce")
        dll = ctypes.CDLL(str(path))
        u32, number, data = ctypes.c_uint32, ctypes.c_int, ctypes.c_void_p

        def api(name, result, *args):
            fn = getattr(dll, name)
            fn.restype, fn.argtypes = result, args
            return fn

        self._error = api("SDL_GetError", ctypes.c_char_p)
        self._pause = api("SDL_PauseAudioDevice", None, u32, number)
        self._clear = api("SDL_ClearQueuedAudio", None, u32)
        self._size = api("SDL_GetQueuedAudioSize", u32, u32)
        self._send = api("SDL_QueueAudio", number, u32, ctypes.c_char_p, u32)
        self._close = api("SDL_CloseAudioDevice", None, u32)
        open_device = api("SDL_OpenAudioDevice", u32, ctypes.c_char_p, number,
                          ctypes.POINTER(_Spec), data, number)
        sdl.init_subsystem(sdl.INIT_AUDIO)
        spec = _Spec(freq=44100, format=sdl.AUDIO_S16LSB, channels=2, samples=512)
        self.id = open_device(None, 0, ctypes.byref(spec), None, 0)
        if not self.id:
            raise RuntimeError(self._error().decode("utf8", "replace"))

    def pause(self, paused):
        self._pause(self.id, int(paused))

    def clear(self):
        self._clear(self.id)

    def size(self):
        return self._size(self.id)

    def send(self, block):
        if self._send(self.id, block, len(block)):
            raise RuntimeError(self._error().decode("utf8", "replace"))

    def close(self):
        if self.id:
            self._close(self.id)
            self.id = 0


class AudioQueue:
    """Only the main thread submits blocks. SDL drains the bounded queue."""

    def __init__(self, prime=3):
        self.prime = prime
        self.running = self.muted = False
        self.underruns = self.overruns = self.blocks = 0
        self.level = self.prime + .25
        self.adjust = 0

    def clear(self, device):
        if device is not None:
            device.pause(True)
            device.clear()
        self.running = False
        self.level = self.prime + .25
        self.adjust = 0

    def feed(self, device, pcm, volume=100):
        if len(pcm) != PCM_BYTES:
            raise ValueError("每帧需要 735 对立体声样本")
        block = mix(pcm, 0 if self.muted else volume, self.adjust)
        queued = device.size()
        if self.running and not queued:
            self.underruns += 1
            self.clear(device)
        if queued + len(block) > 8 * PCM_BYTES:
            self.overruns += 1
            self.clear(device)
            queued = 0
        device.send(block)
        self.blocks += 1
        fill = (queued + len(block)) / PCM_BYTES
        if not self.running and fill >= self.prime:
            device.pause(False)
            self.running = True
        # Smooth over callback boundaries. A slow audio clock cannot slow play.
        if self.running:
            self.level += .08 * (fill - self.level)
            error = self.level - (self.prime + .25)
            correction = max(0, abs(error) - .30) * 20
            # React faster near the limits without tracking individual
            # hardware reads when the queue is healthy.
            if fill > self.prime + 1.5:
                correction = max(correction, 32 + 18 * (fill - self.prime - 1.5))
                error = 1
            elif fill < self.prime - 1.5:
                correction = max(correction, 32 + 18 * (self.prime - 1.5 - fill))
                error = -1
            self.adjust = min(56, round(correction)) * (-1 if error > 0 else 1)
        return fill


class View:
    depth = 5

    def __init__(self, scale=2, sound=True, *, lineup="普通孔明 × 血赵云", smooth=False):
        self.lineup = lineup
        self.pg, self.sdl = media_modules()
        self.audio = AudioQueue(self.depth)
        self.playback_task = PlaybackTask("Playback")
        self.game_task = PlaybackTask("Games")
        self.device = None
        self.audio_error = None
        self.scale = scale
        self.smooth = smooth
        self.passes = []
        self.sound = sound
        self.paused = self.closed = False
        self.volume = 50
        self.frames = self.gaps = self.pauses = 0
        self.max_gap = self.elapsed = 0.0
        self.gap_count = 0
        self.reset_clock()

    def reset_clock(self):
        self.due = self.last = None
        self.sent = 0
        self.audio.clear(self.device)

    def __enter__(self):
        pg, sdl = self.pg, self.sdl
        try:
            pg.display.init()
            if self.scale == "auto":
                desktops = pg.display.get_desktop_sizes()
                self.scale = fit_scale(desktops[0]) if desktops else 1
            self.window = pg.display.set_mode(tuple(a * self.scale for a in SIZE))
            self.source = pg.Surface(SIZE, depth=32, masks=(0xff0000, 0xff00, 0xff, 0))
            self.smooth = self.smooth and self.scale > 1
            self.passes.clear()
            if self.sound:
                try:
                    self.device = Speaker(pg, sdl)
                except (pg.error, RuntimeError, OSError, AttributeError) as exc:
                    self.audio_error = str(exc)
            self.caption("正在启动")
            return self
        except BaseException:
            self.close()
            raise

    def caption(self, label):
        audio = ("静音" if self.audio.muted else f"音量 {self.volume}%") if self.device else "无声"
        state = "暂停" if self.paused else label
        pixels = "平滑" if self.smooth else "原像素"
        mode = f"{self.scale}× {pixels} · F2 切换" if self.scale > 1 else "原尺寸"
        self.pg.display.set_caption(
            f"群雄争霸 204  ·  {self.lineup}  |  {mode}  |  {state}  |  {audio}  |  空格 暂停   M 静音   Esc 结束")

    def pump(self, label):
        pg = self.pg
        while not self.closed:
            for event in pg.event.get():
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    self.closed = True
                    return False
                if event.type != pg.KEYDOWN:
                    continue
                if event.key == pg.K_SPACE:
                    self.paused = not self.paused
                    self.pauses += int(self.paused)
                    self.reset_clock()
                elif event.key == pg.K_F2 and self.scale > 1:
                    self.smooth = not self.smooth
                    if self.paused and self.frames:
                        self.draw()
                        pg.display.flip()
                elif event.key == pg.K_m:
                    self.audio.muted = not self.audio.muted
                    self.audio.clear(self.device)
                    self.sent = 0
                elif event.key in (pg.K_UP, pg.K_DOWN):
                    self.volume = max(0, min(100, self.volume + (5 if event.key == pg.K_UP else -5)))
                self.caption(label)
            if not self.paused:
                return True
            sleep(.012)
        return False

    def submit_audio(self, frames):
        # Match the surviving blocks to their pictures. If the device clock
        # has jumped, re-prime with exactly the frames still on screen/deck.
        pending = len(frames) - self.sent
        queued = self.device.size()
        expected = pending * (PCM_BYTES + self.audio.adjust * 4)
        starved = self.audio.running and not queued
        full = queued + expected > 8 * PCM_BYTES
        if starved or full:
            self.audio.underruns += int(starved)
            self.audio.overruns += int(full)
            self.audio.clear(self.device)
            self.sent = 0
        for block in frames[self.sent:]:
            self.audio.feed(self.device, block, self.volume)
        self.sent = len(frames) - 1

    def draw(self):
        """Render only the last source image, without advancing game or audio."""
        source = self.source
        if self.smooth:
            # Allocate intermediate surfaces once. Limit the work to two passes,
            # including on large desktops, then scale to the exact window size.
            if not self.passes:
                for factor in (2, 4):
                    if factor > self.scale:
                        break
                    size = tuple(n * factor for n in SIZE)
                    target = self.window if factor == self.scale else self.pg.Surface(
                        size, depth=32, masks=self.source.get_masks())
                    self.passes.append(target)
            for target in self.passes:
                self.pg.transform.scale2x(source, target)
                source = target
        if source is not self.window:
            self.pg.transform.scale(source, self.window.get_size(), self.window)

    def present(self, pixels, pcm, label, *, ahead=()):
        if len(pixels) != VIDEO_BYTES or len(pcm) != PCM_BYTES:
            raise ValueError("音画数据长度错误")
        self.source.get_buffer().write(pixels)
        self.draw()
        now = perf_counter()
        if self.due is None:
            self.due = now
        if self.due > now:
            sleep(self.due - now)
        self.pg.display.flip()
        now = perf_counter()
        if self.last is not None:
            gap = now - self.last
            self.elapsed += gap
            self.gap_count += 1
            self.max_gap = max(self.max_gap, gap)
            self.gaps += int(gap > .03334)
        self.last = now
        self.frames += 1
        if self.frames % 30 == 1:
            self.caption(label)
        if self.device:
            try:
                self.submit_audio((pcm, *ahead))
            except (OSError, RuntimeError) as exc:
                self.audio_error = str(exc)
                self.device.close()
                self.device = None
        self.due = max(self.due + 1 / 60, now - 1 / 60)

    def stats(self):
        fps = round(self.gap_count / self.elapsed, 2) if self.elapsed else None
        return dict(presented=self.frames, fps=fps, gap_over_33ms=self.gaps, max_gap_ms=round(self.max_gap * 1000, 2),
                    display_scale=self.scale, display_size=[a * self.scale for a in SIZE],
                    display_filter="scale2x" if self.smooth else "pixel",
                    scheduled_display=self.playback_task.registered, scheduled_control=self.game_task.registered,
                    pauses=self.pauses, audio_blocks=self.audio.blocks, underruns=self.audio.underruns,
                    overruns=self.audio.overruns, audio_error=self.audio_error)

    def close(self):
        if self.device is not None:
            self.device.close()
            self.device = None
        self.pg.quit()
        self.closed = True

    def __exit__(self, *exc):
        self.close()
