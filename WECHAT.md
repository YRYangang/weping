# 用 wechat 发送任务通知

## 常用命令

- `wechat login` 扫码绑定。扫码确认后若中断，重新运行可继续等待首条私聊。`wechat setup` 是兼容别名。
- `wechat logout` 清除当前系统用户的本地凭据和登录二维码。切换账号时，退出后用新账号重新登录。此命令只在本机生效。
- `wechat status --json` 输出 `status` 和布尔值 `ready`。状态为 `ready` 时退出码为 0，`logged_out`、`pending` 或 `invalid` 时为 1。这个检查不访问微信服务器。
- `wechat test` 向已绑定账号发送一条「微信任务通知测试消息」。微信接口接受请求时输出 `Accepted by WeChat` 并返回 0，绑定不完整、网络异常或接口报错时返回 1。
- `wechat --version` 显示版本。`wechat --help` 列出命令，`wechat send --help` 查看文字和图片用法。

## 给执行任务的 agent

在实际运行任务的 host 和系统用户下执行：

```sh
wechat status
wechat send "训练完成，耗时 2 小时 13 分，结果位于 runs/exp42"
wechat send --image "runs/exp42/loss.png"
```

`status` 只检查本地绑定。已绑定就直接调用 `send`。将完整消息作为一个参数传入。成功时命令输出 `Accepted by WeChat` 并返回 0，表示接口接受了请求。失败时返回非零。出现网络超时可能已有消息送达，避免盲目重发。

发送图片时，用 `--image` 传入本机 PNG 或 JPEG 文件的路径。每次调用发送一条消息。

长任务在实际任务结束后调用一次，成功时发送任务名、耗时和结果位置，失败时发送错误摘要和日志位置。保留任务原本的退出状态。Python 任务可直接调用命令，无需知道工具的安装目录：

```python
import subprocess

subprocess.run(["wechat", "send", "训练完成，结果位于 runs/exp42"], check=True)
```

如在异常处理代码中调用，请单独处理通知错误，以便保留任务的原始异常。

## 新 host 首次安装

将整个分发包解压到新 host。安装包是同目录的 `weping-0.4.1-py3-none-any.whl`。需要 Python 3.8+、可用的 pip 或 pipx，以及访问微信 iLink 的 HTTPS 网络。安装依赖需要访问 Python 包索引或本地镜像。如果机器上已有同名命令，先确认其来源。

在解压目录运行（Linux/macOS/Windows，已安装 pipx）：

```sh
pipx install ./weping-0.4.1-py3-none-any.whl
pipx ensurepath
```

已安装 WePing 时，在解压目录执行 `pipx install --force ./weping-0.4.1-py3-none-any.whl`。

在新终端执行后续步骤。若没有 pipx，Linux 也可以直接使用独立虚拟环境：

```sh
python3 -m venv "$HOME/.local/share/wechat-notify-venv"
"$HOME/.local/share/wechat-notify-venv/bin/python" -m pip install ./weping-0.4.1-py3-none-any.whl
mkdir -p "$HOME/.local/bin"
ln -s "$HOME/.local/share/wechat-notify-venv/bin/wechat" "$HOME/.local/bin/wechat"
export PATH="$HOME/.local/bin:$PATH"
```

把上面的 PATH 设置加入运行 agent 的环境，确保新会话也能找到命令。Windows 也可用 `python -m pip install --user ./weping-0.4.1-py3-none-any.whl`，并确保用户 Python 的 Scripts 目录在 PATH 中。

## 从旧包迁移

先在原 Python 环境运行 `python -m pip uninstall wechat-task-notify`，再运行 `python -m pip install weping`。使用 pipx 时，对应命令为 `pipx uninstall wechat-task-notify` 和 `pipx install weping`。已有绑定保存在用户目录，迁移后可用 `wechat status` 确认。

## 绑定并验收

1. 在远端交互终端运行 `wechat login`。用手机微信扫描终端二维码。终端同时显示 login.png 的路径，必要时可打开图片扫描。
2. 按微信提示确认，然后从扫码的微信账户给机器人发一条私聊消息。终端出现 `Configured` 即可。已绑定的 host 重复运行 login 会直接退出。
3. 运行 `wechat test`，在手机上确认到达。

工具直接调用腾讯微信 iLink。登录参考腾讯微信 OpenClaw 插件 2.4.10 的协议实现，无需运行 OpenClaw。每次发送都是独立命令，绑定完成后无需常驻进程。

凭据保存在当前用户目录。Windows 为 `%LOCALAPPDATA%\WeixinTaskNotify\account.json`，Linux/macOS 为 `~/.local/share/weixin-notify/account.json`。只分发本压缩包，凭据留在绑定机器上。如果接口报告登录或会话过期，需要重新绑定，运行 `wechat logout`，再运行 `wechat login`。

文字通知已在本机验证即时与五分钟延迟的手机送达。多台机器并行绑定同一微信账号，以及静默数小时后的投递，需要在实际 host 验证。
