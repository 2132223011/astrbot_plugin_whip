# 抽抽群友

在 QQ 群输入 **抽**，再 **@ 一位群成员**。机器人会发回一张循环动图，右侧的白色手绘小人挥鞭抽打左侧的群友头像。

![手绘小人挥鞭抽打左侧的橘猫示例头像](preview.gif)

[安装指南](INSTALL.md) · [下载 ZIP](https://github.com/2132223011/astrbot_plugin_whip/archive/refs/heads/main.zip)

**从旧版迁移**　v1.3.0 起插件标识改为 `astrbot_plugin_whip`。已安装 v1.2.0 或更早版本的用户，请先卸载旧版，再从下方地址安装。直接点击旧版的「更新」会因标识不同而失败。

## 快速安装

适用于 AstrBot 4.16 至 4.x，使用 NapCat 等 OneBot v11 实现接入 QQ 群。已在 AstrBot 4.30.5 环境验证消息处理和 GIF 编码。

在 AstrBot 管理面板打开「插件 → 已安装 → ＋ 安装插件 → 从链接安装」，粘贴以下地址。

```text
https://github.com/2132223011/astrbot_plugin_whip
```

启用后发送 `抽@群成员` 或 `抽 @群成员`。要从 QQ 成员列表中选人。无需额外 @机器人、配置模型或填写密钥。私聊、纯文本昵称、多人和全体提及均不触发。

**受保护的目标**　当被 @ 的 QQ 号为 `2132223011` 时，插件会忽略这条指令，不请求头像，也不回复。该账号仍可对其他成员使用指令。此规则由 [main.py](main.py) 中的 `PROTECTED_QQ` 控制。

## 工作方式

- 从 OneBot 消息段读取目标 QQ 号，向腾讯头像服务 `q1.qlogo.cn` 请求头像。
- 用 Pillow 把头像合成到[原始动画](template.gif)的左侧，保留全部 4 帧和每帧 30 毫秒的节奏。生成时将画面放大至原尺寸的两倍，输出 282 × 178 的循环 GIF。
- 插件在内存中处理图片，通过 OneBot 图片消息发回原群。插件自身不保存头像或动图。请在群友愿意参与时使用。

## 开发测试

在已安装 AstrBot 和 [依赖](requirements.txt) 的 Python 环境中，于项目根目录执行以下命令。测试使用模拟的群聊消息和头像，无需登录 QQ。

```shell
python -m unittest discover -s tests -v
```
