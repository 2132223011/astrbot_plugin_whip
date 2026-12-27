"""抽抽群友 · AstrBot / OneBot v11."""

import asyncio
import re

import aiohttp
from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import At, Image, Plain
from astrbot.api.star import Context, Star

from .animation import render_gif

MAX_BYTES = 2 * 1024 * 1024
PROTECTED_QQ = "2132223011"


def target_qq(segments) -> str | None:
    """Accept 抽 and one actual mention, unless the target is protected."""
    text = ""
    target = None
    for seg in segments:
        if isinstance(seg, Plain):
            if target is not None and seg.text.strip():
                return None
            text += seg.text
        elif isinstance(seg, At) and target is None and text.strip() == "抽":
            target = str(seg.qq)
            if target == PROTECTED_QQ or not re.fullmatch(r"[1-9][0-9]{4,11}", target):
                return None
        else:
            return None
    return target


class WhipFilter(filter.CustomFilter):
    def filter(self, event: AstrMessageEvent, cfg) -> bool:
        return target_qq(event.get_messages()) is not None


async def fetch_avatar(qq: str) -> bytes:
    timeout = aiohttp.ClientTimeout(total=6)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(
            "https://q1.qlogo.cn/g",
            params={"b": "qq", "nk": qq, "s": "640"},
            allow_redirects=False,
        ) as response:
            if response.status != 200:
                raise ValueError(f"avatar HTTP {response.status}")
            data = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                if len(data) + len(chunk) > MAX_BYTES:
                    raise ValueError("avatar too large")
                data.extend(chunk)
            return bytes(data)


class Whip(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self.slots = asyncio.Semaphore(2)

    @filter.platform_adapter_type(filter.PlatformAdapterType.AIOCQHTTP)
    @filter.event_message_type(filter.EventMessageType.GROUP_MESSAGE)
    @filter.custom_filter(WhipFilter, False)
    async def whip(self, event: AstrMessageEvent):
        """抽 @群成员"""
        qq = target_qq(event.get_messages())
        if not qq:
            return
        event.should_call_llm(False)
        if self.slots.locked():
            yield event.plain_result("抽抽正忙，过几秒再试吧。").stop_event()
            return

        async with self.slots:
            try:
                avatar = await fetch_avatar(qq)
                gif = await asyncio.to_thread(render_gif, avatar)
            except FileNotFoundError:
                logger.exception("抽抽群友缺少动画素材，请检查 template.gif")
                result = event.plain_result("缺少挥鞭动图，请重新安装完整插件。")
            except (aiohttp.ClientError, TimeoutError, OSError, ValueError) as exc:
                logger.warning("抽抽群友无法读取头像 (%s)", type(exc).__name__)
                result = event.plain_result("暂时读不到 QQ 头像，稍后再试吧。")
            except Exception:
                logger.exception("抽抽群友动图生成失败")
                result = event.plain_result("动图生成失败，请联系管理员检查插件日志。")
            else:
                result = event.chain_result([Image.fromBytes(gif)])
        yield result.stop_event()
