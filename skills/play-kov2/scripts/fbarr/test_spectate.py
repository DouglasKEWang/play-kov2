"""观战窗口离线测试。无需游戏文件，所有 Tk 测试均保持窗口隐藏。"""
from contextlib import redirect_stderr
import io
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import spectate as s
else:
    import spectate as s


def game(frame=10600):
    return SimpleNamespace(frame=frame, fps=60,
                           screen=Mock(return_value=b"\x31\x25\x17\xab" * (448*224)),
                           ram=Mock(return_value=b"fake snapshot"))


class OfflineTest(unittest.TestCase):
    def test_inventory_does_not_label_an_artifact_as_an_attack(self):
        self.assertEqual(s.ITEMS["0x0214"], "朱雀神器")
        self.assertNotIn("子龙朱雀", s.ITEMS.values())

    def test_each_known_menu_icon_has_a_label(self):
        from kov2_state import HUD_ICONS
        self.assertEqual(set(HUD_ICONS.values()) - set(s.ITEMS), set())
        self.assertEqual([s.ITEMS[k] for k in ("0x0218", "0x0223", "0x0227")],
                         ["民兵策", "水兵策", "刀兵策"])
        self.assertEqual(s.ITEMS["0x021C"], "威灵仙")
        self.assertEqual(s.ITEMS["0x025C"], "真方天画戟")
        self.assertEqual(s.ITEMS["0x023A"], "将军印（曹仁）")
        self.assertEqual(s.ITEMS["0x0239"], "虎符")
        self.assertEqual(s.ITEMS["0x023B"], "令旗")

    def test_banner_label_distinguishes_spent_from_selected(self):
        full = dict(slot=1, id="0x023B", count=1)
        self.assertEqual(s._bag(dict(item_candidates=[full], hud_item_id="0x023B")), "▸令旗×1")
        bag = dict(item_candidates=[dict(slot=2, id="0x0239", count=2)], hud_item_id="0x0239",
                   spent_seals=[dict(full, count=0)])
        self.assertEqual(s._bag(bag), "令旗×0   ▸虎符×2")

    def test_picture_and_geometry(self):
        raw = game().screen()
        ppm = s._ppm(raw)
        self.assertEqual(ppm, b"P6\n448 224\n255\n" + b"\x17\x25\x31" * (448*224))
        with self.assertRaises(ValueError):
            s._ppm(raw[:-1])
        for n in range(1, 5):
            self.assertEqual(s._scale(448*n+28, 224*n+228), n)
        self.assertEqual(s._scale(1372, 675), 1)
        self.assertEqual(s._clock(18651), "05:10")

    def test_independent_keys_and_unknowns(self):
        self.assertEqual(s._keys("left+c"), "← + C")
        self.assertEqual(s._keys(136), "↓ + B")
        self.assertEqual(s._keys(0), "松手")
        with self.assertRaises(ValueError):
            s._keys("left+right")
        self.assertEqual(s._ratio(0, 80), ("0/80", 0))
        self.assertEqual(s._ratio(None, 80), ("—", 0))
        self.assertEqual(s._ratio(81, 80), ("—", 0))
        self.assertEqual(s._bag({}), "—")
        self.assertEqual(s._bag({"hud_item_id": "0x021B", "item_candidates": [
            {"id": "0x021B", "count": 1}, {"id": "0x02FF", "count": 2}
        ]}), "▸神龙古水×1   02FF×2")

    def test_exhausted_seal_in_slot_order(self):
        player = dict(item_candidates=[dict(id="0x0234", slot=8, count=1)], hud_item_id="0x0234",
                      spent_seals=[dict(id="0x0233", slot=5, count=0)])
        self.assertEqual(s._bag(player), "张郃×0   ▸牛金×1")
        self.assertEqual(len(player["item_candidates"]), 1)

    def test_cli_routes_match_recordings(self):
        for name, lesson in s.LESSONS.items():
            argv = ["roms", "--speed", "max", "--start-at", str(lesson.end)]
            args = s._args(argv + (["--"+name] if name else []))
            self.assertEqual(args.lesson, lesson)
            self.assertIsNone(args.speed)
            opts = (lesson.flag == key for key in ("chapter_two", "combo", "room", "lightning", "river", "relay"))
            self.assertEqual(lesson.end, s.replay._plan(*opts)[1])
            frames = [f for f, _ in lesson.cues]
            self.assertEqual(frames, sorted(set(frames)))
            self.assertTrue(1 == frames[0] < frames[-1] <= lesson.end)
        with redirect_stderr(io.StringIO()):
            for extra in (["--room", "--lightning"], ["--relay", "--river"], ["--every", "2"], ["--start-at", "-1"],
                          ["--speed", "0"], ["--start-at", "10762"], ["--unknown"]):
                with self.assertRaises(SystemExit):
                    s._args(["roms"] + extra)

    def test_relay_cues_include_controls_without_river_ending(self):
        args = s._args(["roms", "--relay", "--start-at", "34830", "--main-only"])
        self.assertEqual(args.lesson.end, 35226)
        self.assertTrue(args.main_only)
        self.assertIn((34830, "接力对照"), args.lesson.cues)
        self.assertNotIn((33878, "破闸对照"), args.lesson.cues)
        self.assertTrue({34830, 34878, 35058, 35120, 35134, 35160, 35226} <= s.LANDMARKS)

    def test_river_points_and_armor_loot(self):
        route = s._args(["roms", "--river", "--start-at", "33878", "--paused"])
        self.assertEqual(route.lesson.end, 40581)
        self.assertIn((33878, "破闸对照"), route.lesson.cues)
        self.assertTrue({33878, 34078, 34436, 38524, 38833, 40156, 40581} <= s.LANDMARKS)
        self.assertIn("曹仁", s._bag({"item_candidates": [{"id": "0x023A", "count": 1}]}))

    def test_restart_releases_old_host_and_finish_has_no_host(self):
        events = []

        class Host:
            def __enter__(self):
                events.append("open")
                return self

            def __exit__(self, *exc):
                events.append("release")

        view = Mock()
        view.close.side_effect = lambda: events.append("close")
        view.finish.side_effect = lambda: events.append("finish")
        with patch.object(s, "PGM", side_effect=lambda *a, **kw: Host()), \
                patch.object(s, "Spectator", return_value=view), \
                patch.object(s.replay, "replay", side_effect=[s._Restart(), []]) as play:
            s.run(s._args(["roms", "--room", "--main-only", "--every", "4"]))
        self.assertEqual(events, ["open", "release", "open", "release", "finish", "close"])
        self.assertEqual(play.call_args.kwargs, dict(preview=view.preview, every=4,
                                                    compare=False, room=True))

    def test_close_and_failed_crc_always_cleanup(self):
        for error in (s.SpectatorClosed(), RuntimeError("checksum")):
            with patch.object(s, "PGM") as host, patch.object(s, "Spectator") as window, \
                    patch.object(s.replay, "replay", side_effect=error):
                if isinstance(error, RuntimeError):
                    with self.assertRaisesRegex(RuntimeError, "checksum"):
                        s.run(s._args(["roms"]))
                else:
                    s.run(s._args(["roms"]))
                host.return_value.__exit__.assert_called_once()
                window.return_value.close.assert_called_once()
                window.return_value.finish.assert_not_called()


@unittest.skipIf(s.tk is None, "Python 未安装 Tk")
class HiddenTkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            root = s.tk.Tk()
        except s.TclError as error:
            raise unittest.SkipTest(f"当前环境无法启动 Tk 窗口系统，{error}") from error
        root.withdraw()
        root.destroy()

    def window(self, **options):
        view = s.Spectator(visible=False, **options)
        self.addCleanup(view.close)
        self.assertEqual(view.root.state(), "withdrawn")
        return view

    def test_picture_badge_controls_and_inventory(self):
        view = self.window(title="合击取流马", mode="回放", lesson=s.LESSONS["room"])
        p = {"score": 278600, "hp_width": 80, "hp_pixels": 69, "gauge_full": 0, "gauge_pixels": 31,
             "item_candidates": [{"id": "0x021B", "count": 1}, {"id": "0x0220", "count": 1}]}
        state = {"chapter": 1, "players": {2: p},
                 "boss": {"name": "夏侯惇", "hp_pixels": 352, "hp_width": 352}}
        g = game()
        with patch.object(s.replay, "read_ram", return_value=state):
            view.preview(g, 0, 0, "对照 · 双方松手")
            self.assertEqual(view._values["mode"], "对照")
            self.assertEqual(view._values["hp1value"], "—")
            self.assertEqual(view._values["hp2value"], "69/80")
            self.assertIn("278,600", view._values["score2"])
            self.assertIn("0 格", view._values["gauge2label"])
            self.assertEqual(view._values["gauge2value"], "31/64")
            self.assertIn("流马×1", view._values["bag2"])
            self.assertIn("夏侯惇", view._values["detail"])
            g.frame = 10560
            view.preview(g, 0, "left+c", "主线防守")
            self.assertEqual(view._values["mode"], "回放")
            self.assertEqual(view._values["keys2"], "← + C")
        for scale in (1, 2, 3, 4):
            view._layout(max(740, 448*scale+28), 224*scale+228)
            self.assertEqual((view.picture.width(), view.picture.height()), (448*scale, 224*scale))
            self.assertEqual(view.picture.get(scale-1, scale-1), (23, 37, 49))
            left, right, base = view._bounds
            self.assertLessEqual(view.bar.winfo_reqwidth(), right-left)
            view._inspect(SimpleNamespace(x=right-1, y=base+100))
            self.assertIn("神龙古水", view._values["lesson"])
            view._inspect(None)
            self.assertEqual(view._values["lesson"], "主线防守")
        self.assertFalse(view.root.winfo_ismapped())

    def test_pause_one_step_and_no_decoder(self):
        view = self.window(paused=True)
        g = game()
        with patch.object(s.replay, "read_ram", None):
            view.root.after_idle(view.step)
            view.preview(g, "a", "left+b", "现场")
            self.assertTrue(view.paused)
            self.assertFalse(view._advance)
            self.assertEqual(view._values["detail"], "仅画面")
            g.frame += 1
            view.root.after_idle(view.toggle)
            view.preview(g, "", "", "现场")
            self.assertFalse(view.paused)
        self.assertEqual(g.screen.call_count, 2)
        g.ram.assert_not_called()
        with self.assertRaises(ValueError):
            view.seek(1)
        view.set_speed(0.5)
        self.assertEqual(view.speed, 0.5)
        view.root.after_idle(view.close)
        view.finish()
        self.assertTrue(view.closed)
        view.close()

    def test_extended_comparison_stays_inside_main_timeline(self):
        view = self.window(lesson=s.LESSONS["relay"], speed=None)
        g = game(35332)
        with patch.object(s.replay, "read_ram", None):
            view.preview(g, 0, 0, "对照 · 25 HIT 追击")
            self.assertEqual(view._values["mode"], "对照")
            self.assertIn("35332", view._values["clock"])
            self.assertIn("延长对照", view._values["clock"])
            self.assertEqual(view.canvas.coords("progress")[2], view._bounds[1])
            with self.assertRaises(ValueError):
                view.seek(35332)
            g.frame = 34831
            view.preview(g, 0, 32, "猛龙出闸")
            self.assertNotIn("延长对照", view._values["clock"])
            self.assertLess(view.canvas.coords("progress")[2], view._bounds[1])

    def test_seek_to_main_branch_and_rewind(self):
        view = self.window(lesson=s.LESSONS[""], start_at=10600, paused=True)
        g = game()
        with patch.object(s.replay, "read_ram", None):
            view.preview(g, 0, 0, "对照 · 双方松手")
            self.assertEqual(view.target, 10600)
            view.root.after_idle(view.toggle)
            view.preview(g, 0, 0, "格挡主线")
            self.assertIsNone(view.target)
            self.assertEqual(view._values["lesson"], "格挡主线")
        view.seek(1856)
        with self.assertRaises(s._Restart):
            view._pump()
        self.assertEqual(view.target, 1856)
        self.assertEqual(view.frame, 0)
        with self.assertRaises(ValueError):
            view.seek(10762)

    def test_fast_preview_drops_only_intermediate_images(self):
        view = self.window(lesson=s.LESSONS["combo"], speed=None)
        g = game(21847)
        with patch.object(s.replay, "read_ram", None), patch.object(s.time, "monotonic", return_value=5):
            view.preview(g, 0, 0, "对照")
            g.frame = 21848
            view.preview(g, 0, 0, "对照")
            self.assertEqual(g.screen.call_count, 1)
            g.frame = 21849
            view.preview(g, 0, 0, "对照")
            self.assertEqual(g.screen.call_count, 2)
            g.frame = 21811
            view.preview(g, 0, 8, "子龙朱雀")
            self.assertEqual(g.screen.call_count, 3)
            self.assertEqual(view._values["keys2"], "↓")

    def test_finish_replay_and_interruption(self):
        view = self.window(lesson=s.LESSONS[""])
        view.frame = view.lesson.end
        view.root.after_idle(view.toggle)
        with self.assertRaises(s._Restart):
            view.finish()
        self.assertEqual(view.target, 1)
        view.root.after_idle(view.close)
        with patch.object(s.replay, "read_ram", None), self.assertRaises(s.SpectatorClosed):
            view.preview(game(1), 0, 0, "开机")
        self.assertTrue(view.closed)
        view.close()


if __name__ == "__main__":
    unittest.main()
