"""Run from the checkout with the AstrBot interpreter. No QQ login required."""

import base64
import importlib
import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageSequence
from astrbot.api import AstrBotConfig
from astrbot.api.message_components import At, Plain
from astrbot.api.platform import AstrBotMessage, MessageMember, MessageType, PlatformMetadata
from astrbot.core.platform.sources.aiocqhttp.aiocqhttp_message_event import (
    AiocqhttpMessageEvent,
)
from astrbot.core.star.star_handler import star_handlers_registry

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root.parent))
plugin = importlib.import_module(f"{root.name}.main")
animation = importlib.import_module(f"{root.name}.animation")


def make_event(platform="aiocqhttp", kind=MessageType.GROUP_MESSAGE):
    msg = AstrBotMessage()
    msg.type = kind
    msg.sender = MessageMember("11111", "测试用户")
    msg.message = [Plain("抽 "), At(qq="123456"), Plain(" ")]
    msg.self_id = "22222"
    msg.group_id = "33333"
    meta = PlatformMetadata(platform, "test", "test")
    return AiocqhttpMessageEvent("抽", msg, meta, "33333", None)


def blue_avatar():
    data = BytesIO()
    Image.new("RGB", (320, 160), "blue").save(data, "PNG")
    return data.getvalue()


class PluginTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.addCleanup(setattr, plugin.WhipFilter, "plugin_config", None)

    def test_whitelist_config_roundtrip(self):
        schema = json.loads((root / "_conf_schema.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "plugin_config.json")
            config = AstrBotConfig(config_path=path, schema=schema)
            self.assertEqual(config["qq_whitelist"], ["2132223011"])
            parts = [Plain("抽"), At(qq=2132223011)]
            self.assertIsNone(plugin.target_qq(parts, config))
            config.save_config({"qq_whitelist": []})
            reloaded = AstrBotConfig(config_path=path, schema=schema)
            self.assertEqual(plugin.target_qq(parts, reloaded), "2132223011")

    async def test_whitelist_in_filter_and_handler(self):
        config = {"qq_whitelist": [" 123456 ", 234567, "123456"]}
        bot = plugin.Whip(None, config)
        handler, = star_handlers_registry.get_handlers_by_module_name(plugin.__name__)
        event = make_event()

        def matches(target):
            event.message_obj.message = [Plain("抽 "), At(qq=target)]
            return all(f.filter(event, {}) for f in handler.event_filters)

        with patch.object(plugin, "fetch_avatar") as fetch:
            for target in (123456, "234567"):
                self.assertFalse(matches(target))
                self.assertEqual([r async for r in bot.whip(event)], [])
            fetch.assert_not_awaited()
        self.assertTrue(matches("2132223011"))
        self.assertTrue(matches("1234567"))
        config["qq_whitelist"] = []
        self.assertTrue(matches("123456"))
        with patch.object(plugin, "fetch_avatar", side_effect=TimeoutError) as fetch:
            result, = [r async for r in bot.whip(event)]
        self.assertTrue(result.is_stopped())
        fetch.assert_awaited_once_with("123456")

    def test_mentions(self):
        for text in ["抽", "抽 ", "  抽　"]:
            self.assertEqual(plugin.target_qq([Plain(text), At(qq=123456)]), "123456")
        for parts in [
            [], [Plain("抽")], [Plain("抽@小明")], [Plain("抽"), At(qq="all")],
            [Plain("抽"), At(qq="12345&")], [At(qq=123456), Plain("抽")],
            [Plain("抽"), At(qq=123456), At(qq=234567)],
            [Plain("抽"), At(qq=123456), Plain("再来")],
            [Plain("抽奖"), At(qq=123456)],
            [Plain("拍"), At(qq=123456)],
            [Plain("踩"), At(qq=123456)],
            [Plain("撞"), At(qq=123456)],
        ]:
            with self.subTest(parts=parts):
                self.assertIsNone(plugin.target_qq(parts))

    def test_registered_filters(self):
        handler, = star_handlers_registry.get_handlers_by_module_name(plugin.__name__)

        def matches(event):
            return all(f.filter(event, {}) for f in handler.event_filters)

        self.assertTrue(matches(make_event()))
        self.assertFalse(matches(make_event("telegram")))
        self.assertFalse(matches(make_event(kind=MessageType.FRIEND_MESSAGE)))
        event = make_event()
        event.message_obj.message = [Plain("抽奖")]
        self.assertFalse(matches(event))

    async def test_protected_target_is_silent(self):
        for qq in ("2132223011", 2132223011):
            with self.subTest(qq=qq):
                event = make_event()
                event.message_obj.message = [Plain("抽 "), At(qq=qq)]
                self.assertIsNone(plugin.target_qq(event.get_messages()))
                self.assertFalse(plugin.WhipFilter().filter(event, {}))
                with patch.object(plugin, "fetch_avatar") as fetch:
                    results = [r async for r in plugin.Whip(None).whip(event)]
                fetch.assert_not_awaited()
                self.assertEqual(results, [])

    async def test_protected_sender_can_whip_other_members(self):
        event = make_event()
        event.message_obj.sender = MessageMember("2132223011", "测试用户")
        event.message_obj.message = [Plain("抽"), At(qq="2132223012")]
        self.assertTrue(plugin.WhipFilter().filter(event, {}))
        with patch.object(plugin, "fetch_avatar", return_value=blue_avatar()) as fetch:
            result, = [r async for r in plugin.Whip(None).whip(event)]
        fetch.assert_awaited_once_with("2132223012")
        self.assertTrue(result.is_stopped())

    async def test_onebot_image(self):
        event = make_event()
        with patch.object(plugin, "fetch_avatar", return_value=blue_avatar()) as fetch:
            result, = [r async for r in plugin.Whip(None).whip(event)]
        fetch.assert_awaited_once_with("123456")
        self.assertTrue(result.is_stopped())
        segment, = await event._parse_onebot_json(result)
        self.assertEqual(segment["type"], "image")
        encoded = segment["data"]["file"]
        self.assertTrue(encoded.startswith("base64://"))
        with Image.open(BytesIO(base64.b64decode(encoded[9:]))) as gif:
            self.assertEqual(gif.format, "GIF")
            self.assertEqual(gif.size, (282, 178))
            self.assertEqual(gif.info["loop"], 0)
            self.assertEqual(gif.n_frames, 4)
            for frame in ImageSequence.Iterator(gif):
                self.assertEqual(frame.info["duration"], 30)
                rgba = frame.convert("RGBA")
                self.assertEqual(rgba.getchannel("A").getextrema(), (255, 255))
                self.assertGreater(rgba.getpixel((60, 119))[2], 230)
                self.assertLess(rgba.getpixel((60, 119))[0], 25)

    def test_original_actor_and_whip(self):
        photo = animation._portrait(blue_avatar())
        with Image.open(animation.TEMPLATE) as gif:
            for i, source in enumerate(ImageSequence.Iterator(gif)):
                original = source.convert("RGB")
                frame = animation._frame(original, photo, i)
                reference = original.resize(frame.size, Image.Resampling.LANCZOS)
                diff = ImageChops.difference(reference, frame)
                self.assertIsNone(diff.crop((170, 0, 282, 178)).getbbox())
                # Only the contact frame should draw the whip over the portrait.
                pixel = frame.getpixel((88, 108))
                if i == 2:
                    self.assertLess(max(pixel), 65)
                else:
                    self.assertGreater(pixel[2], 230)

    def test_squash_and_rebound(self):
        heights = []
        with Image.open(BytesIO(animation.render_gif(blue_avatar()))) as gif:
            for frame in ImageSequence.Iterator(gif):
                column = frame.convert("RGB").crop((60, 0, 61, frame.height))
                heights.append(sum(
                    1 for y in range(column.height)
                    if column.getpixel((0, y))[2] - column.getpixel((0, y))[0] > 180
                ))
        rest, raised, hit, recoil = heights
        self.assertGreater(rest, 90)
        self.assertLess(hit, 0.85 * min(rest, raised))
        self.assertTrue(hit < recoil < rest)

    async def test_timeout(self):
        with patch.object(plugin, "fetch_avatar", side_effect=TimeoutError):
            result, = [r async for r in plugin.Whip(None).whip(make_event())]
        self.assertIn("头像", result.chain[0].text)

    def test_invalid_avatar(self):
        with self.assertRaises(OSError):
            plugin.render_gif(b"<html>error</html>")
