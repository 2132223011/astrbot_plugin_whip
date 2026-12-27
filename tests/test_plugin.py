"""Run from the checkout with the AstrBot interpreter. No QQ login required."""

import base64
import importlib
import math
import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image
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


class PluginTest(unittest.IsolatedAsyncioTestCase):
    def test_mentions(self):
        for text in ["抽", "抽 ", "  抽　"]:
            self.assertEqual(plugin.target_qq([Plain(text), At(qq=123456)]), "123456")
        for parts in [
            [], [Plain("抽")], [Plain("抽@小明")], [Plain("抽"), At(qq="all")],
            [Plain("抽"), At(qq="12345&")], [At(qq=123456), Plain("抽")],
            [Plain("抽"), At(qq=123456), At(qq=234567)],
            [Plain("抽"), At(qq=123456), Plain("再来")],
            [Plain("抽奖"), At(qq=123456)],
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

    async def test_onebot_image(self):
        data = BytesIO()
        Image.new("RGB", (320, 160), "blue").save(data, "PNG")
        event = make_event()
        with patch.object(plugin, "fetch_avatar", return_value=data.getvalue()) as fetch:
            result, = [r async for r in plugin.PandaWhip(None).whip(event)]
        fetch.assert_awaited_once_with("123456")
        self.assertTrue(result.is_stopped())
        segment, = await event._parse_onebot_json(result)
        self.assertEqual(segment["type"], "image")
        encoded = segment["data"]["file"]
        self.assertTrue(encoded.startswith("base64://"))
        with Image.open(BytesIO(base64.b64decode(encoded[9:]))) as gif:
            self.assertEqual(gif.format, "GIF")
            self.assertEqual(gif.size, (424, 308))
            self.assertEqual(gif.info["loop"], 0)
            self.assertEqual(gif.n_frames, 20)
            impact_point = (329, 213)
            self.assertGreater(gif.convert("RGB").getpixel(impact_point)[2], 230)
            self.assertLess(gif.convert("RGB").getpixel(impact_point)[0], 25)
            gif.seek(12)
            self.assertGreater(gif.convert("RGB").getpixel(impact_point)[0], 230)

    def test_lash_attached_to_handle(self):
        # Check the art before compositing, so the stroke cannot mask a gap.
        for i, (_, cel, _) in enumerate(animation.ACTION):
            with self.subTest(frame=i):
                path = animation.lash_path(i)
                x, y = path[0]
                point = (round((x+2)*animation.S), round((y-49)*animation.S))
                self.assertLess(animation.cels()[cel].getpixel(point), 64)
                length = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
                self.assertTrue(230 <= length <= 280)

    def test_single_strike(self):
        contacts = []
        for i in range(len(animation.ACTION)):
            x, y, w, h = animation.REACTION.get(i, animation.REST)
            path = animation.lash_path(i)
            distances = [math.hypot((u-x)/w, (v-y)/h) for u, v in path]
            if min(distances) <= 1:
                self.assertLess(distances[-1], 1)
                contacts.append(i)
        self.assertEqual(contacts, [11, 12])
        self.assertEqual(min(animation.REACTION), contacts[0])

    async def test_timeout(self):
        with patch.object(plugin, "fetch_avatar", side_effect=TimeoutError):
            result, = [r async for r in plugin.PandaWhip(None).whip(make_event())]
        self.assertIn("头像", result.chain[0].text)

    def test_invalid_avatar(self):
        with self.assertRaises(OSError):
            plugin.render_gif(b"<html>error</html>")
