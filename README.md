# WePing

![WePing · 在命令行里，给自己发微信。](https://raw.githubusercontent.com/YRYangang/weping/main/docs/cover.png)

把终端里的文字和图片发到自己的微信。你可以从服务器给自己发一条备份结果，让定时任务推送每日报表，或在本地把刚导出的设计稿发到手机上看。任何能调用命令行的脚本或工具都可以使用 WePing。

[PyPI](https://pypi.org/project/weping/) · [部署指南](https://github.com/YRYangang/weping/blob/main/WECHAT.md) · Python 3.8+ · Windows / macOS / Linux

## 安装与绑定

```sh
python -m pip install weping
wechat login
```

在运行命令的机器上登录，用微信扫码，再给机器人发一条私聊。终端显示 `Configured` 后，运行 `wechat test` 就能收到第一条测试消息。

## 发文字，发图片

```sh
wechat send "昨晚的备份已完成，归档文件共 3 个。"
wechat send --image "exports/poster-preview.jpg"
```

文字作为一个参数传入。图片支持本地 PNG 和 JPEG。终端显示 `Accepted by WeChat` 表示微信接口已接受请求。

## 从脚本调用

已有脚本可以直接调用 `wechat send`。例如，在每日报表生成后，把当天的摘要发送到手机：

```python
import subprocess
from datetime import date

summary = f"{date.today():%m/%d} 日报已生成"
subprocess.run(["wechat", "send", summary], check=True)
```

用 `wechat status --json` 检查本地绑定状态。换账号时，运行 `wechat logout` 后重新登录。更多参数见 `wechat --help`。

### 从旧包迁移

先在原 Python 环境运行 `python -m pip uninstall wechat-task-notify`，再运行 `python -m pip install weping`。使用 pipx 时，对应命令为 `pipx uninstall wechat-task-notify` 和 `pipx install weping`。已有绑定保存在用户目录，迁移后可用 `wechat status` 确认。
