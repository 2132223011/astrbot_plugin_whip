# 熊猫人抽抽

在 QQ 群输入 **抽**，再 **@ 一位群成员**。熊猫人扬起鞭子，啪的一声，对方头像就弹起来了。

![熊猫人挥鞭抽打示例头像的循环动图](preview.gif)

[安装指南](INSTALL.md) · [下载 ZIP](https://github.com/2132223011/astrbot_plugin_panda_whip/archive/refs/heads/main.zip)

## 快速安装

适用于 AstrBot 4.16 至 4.x，使用 NapCat 等 OneBot v11 实现接入 QQ 群。已在 AstrBot 4.30.5 环境验证消息处理和 GIF 编码。

在 AstrBot 管理面板打开「插件 → 已安装 → ＋ 安装插件 → 从链接安装」，粘贴以下地址。

```text
https://github.com/2132223011/astrbot_plugin_panda_whip
```

启用后发送 `抽@群成员` 或 `抽 @群成员`。要从 QQ 成员列表中选人。无需额外 @机器人、配置模型或填写密钥。私聊、纯文本昵称、多人和全体提及均不触发。

## 工作方式

- 从 OneBot 消息段读取目标 QQ 号，向腾讯头像服务 `q1.qlogo.cn` 请求头像。
- 用 Pillow 将 [12 个熊猫人姿势](poses.png)、鞭子的轨迹和头像合成 424 × 308 的 20 帧循环 GIF。预览中的橘猫是示例头像。
- 插件在内存中处理图片，通过 OneBot 图片消息发回原群。插件自身不保存头像或动图。请在群友愿意参与时使用。

## v1.1.0 动画更新

新版重新绘制了熊猫人。每个姿势都包含肩膀、手臂、握拳和鞭柄，鞭绳从柄尖甩出。头像在鞭梢落下时压扁、弹起，再落回原位。

升级请使用面板的插件更新功能或上传完整 ZIP，保留与 `animation.py` 同目录的 `poses.png`。

## 开发测试

在已安装 AstrBot 和 [依赖](requirements.txt) 的 Python 环境中，于项目根目录执行以下命令。测试使用模拟的群聊消息和头像，无需登录 QQ。

```shell
python -m unittest discover -s tests -v
```
