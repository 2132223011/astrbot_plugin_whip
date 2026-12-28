"""抽抽群友 · AstrBot / OneBot v11."""

import asyncio
import json
import re
from pathlib import Path

import aiohttp
from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import At, Image, Plain
from astrbot.api.star import Context, Star

from .animation import render_gif

MAX_BYTES = 2 * 1024 * 1024
DEFAULT_WHITELIST = json.loads(
    Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8")
)["qq_whitelist"]["default"]


def _is_protected(qq: str, config: AstrBotConfig | None) -> bool:
    entries = (config or {}).get("qq_whitelist", DEFAULT_WHITELIST)
    if not isinstance(entries, list):
        entries = DEFAULT_WHITELIST
    return any(str(item).strip() == qq for item in entries)


def target_qq(segments, config: AstrBotConfig | None = None) -> str | None:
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
            if not re.fullmatch(r"[1-9][0-9]{4,11}", target):
                return None
        else:
            return None
    if target is not None and _is_protected(target, config):
        return None
    return target


class WhipFilter(filter.CustomFilter):
    # AstrBot 在导入时注册过滤器。filter 的 cfg 是会话配置，插件配置由构造函数注入。
    plugin_config: AstrBotConfig | None = None

    def filter(self, event: AstrMessageEvent, cfg) -> bool:
        return target_qq(event.get_messages(), self.plugin_config) is not None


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
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.config = config
        WhipFilter.plugin_config = config
        self.slots = asyncio.Semaphore(2)

    @filter.platform_adapter_type(filter.PlatformAdapterType.AIOCQHTTP)
    @filter.event_message_type(filter.EventMessageType.GROUP_MESSAGE)
    @filter.custom_filter(WhipFilter, False)
    async def whip(self, event: AstrMessageEvent):
        """抽 @群成员"""
        qq = target_qq(event.get_messages(), self.config)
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
