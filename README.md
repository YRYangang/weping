# wechat-task-notify

在运行任务的机器上用命令行向自己的微信发送文字和图片通知。需要 Python 3.8 或更高版本。

## 安装

```sh
python -m pip install https://github.com/YRYangang/wechat-task-notify/releases/download/v0.4.0/wechat_task_notify-0.4.0-py3-none-any.whl
```

## 使用

```sh
wechat login
wechat test
wechat send "训练完成"
wechat send --image "runs/exp42/loss.png"
```

首次登录时，用微信扫码并向机器人发送一条私聊。运行 `wechat test` 会向已绑定账号发送一条测试消息。用 `wechat status` 查看本地绑定状态，`wechat logout` 退出。

[安装、升级与绑定说明](WECHAT.md)
