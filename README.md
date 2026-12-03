# WePing

![WePing 使用示意图：从终端发送 loss.png，在微信里查看训练曲线。](https://raw.githubusercontent.com/YRYangang/weping/main/docs/weping.png)

在训练脚本或批处理任务结束时，运行一条命令，把文字结果或 PNG、JPEG 图片发到自己的微信。首次扫码绑定后，每次发送都可以独立运行。

**Python 3.8+** · **Windows / macOS / Linux** · [下载发行包](https://github.com/YRYangang/weping/releases/latest) · [部署到远端机器](https://github.com/YRYangang/weping/blob/main/WECHAT.md)

## 安装

```sh
python -m pip install https://github.com/YRYangang/weping/releases/download/v0.4.1/weping-0.4.1-py3-none-any.whl
```

从旧包迁移时，先在原 Python 环境运行 `python -m pip uninstall wechat-task-notify`，再安装 WePing。通过 pipx 安装的用户先运行 `pipx uninstall wechat-task-notify`，再用 `pipx install` 安装上方链接。绑定保存在用户目录，迁移后可直接运行 `wechat status` 检查。

## 第一次发送

在运行任务的机器上执行 `wechat login`，用手机微信扫码，再给机器人发一条私聊。终端显示 `Configured` 后，可以运行：

```sh
wechat test
wechat send "exp42 训练完成，验证集准确率 87.3%"
wechat send --image "runs/exp42/loss.png"
```

`wechat test` 会发送一条测试消息。终端显示 `Accepted by WeChat` 表示微信接口已接受请求。打开手机上的会话即可确认送达。

## 接入脚本

```python
import subprocess

subprocess.run(["wechat", "send", "--image", "runs/exp42/loss.png"], check=True)
```

脚本可以用 `wechat status --json` 读取本地绑定状态。换账号时运行 `wechat logout`，再重新登录。所有命令和参数可用 `wechat --help` 查看。
