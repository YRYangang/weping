import argparse
import os
import tempfile
import base64
import hashlib
import io
import json
import secrets
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode, urlparse

import requests
from filelock import FileLock, Timeout as LockTimeout

__version__ = "0.4.0"

ROOT = (Path(os.environ["LOCALAPPDATA"]) / "WeixinTaskNotify" if os.name == "nt"
        else Path.home() / ".local" / "share" / "weixin-notify")
BASE = "https://ilinkai.weixin.qq.com"
STATE = ROOT / "account.json"

def call(base, endpoint, data=None, token=None, params=None):
    url = urlparse(base)
    if url.scheme != "https" or not (url.hostname or "").endswith(".weixin.qq.com"):
        raise ValueError("Unexpected iLink host")
    headers = {"iLink-App-Id": "bot", "iLink-App-ClientVersion": str(0x02040a)}
    if data is not None:
        headers.update(AuthorizationType="ilink_bot_token")
        headers["X-WECHAT-UIN"] = base64.b64encode(str(secrets.randbits(32)).encode()).decode()
    if token:
        headers["Authorization"] = "Bearer " + token
    r = requests.request("GET" if data is None else "POST", base.rstrip("/") + "/ilink/bot/" + endpoint,
                         json=data, headers=headers, params=params, timeout=42, allow_redirects=False)
    if r.status_code != 200:
        raise RuntimeError(f"{endpoint}: HTTP {r.status_code}")
    reply = r.json()
    if reply.get("ret", 0) or reply.get("errcode", 0):
        raise RuntimeError(f"{endpoint}: ret={reply.get('ret')} errcode={reply.get('errcode')}")
    return reply

def save(state):
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False, encoding="utf8") as f:
        json.dump(state, f)
    Path(f.name).replace(STATE)

def login():

    import qrcode
    qr = call(BASE, "get_bot_qrcode", {"local_token_list": []}, params={"bot_type": "3"})
    qrcode.make(qr["qrcode_img_content"]).save(ROOT / "login.png")
    print("Scan with WeChat:", ROOT / "login.png", flush=True)
    terminal_qr = qrcode.QRCode(border=2)
    terminal_qr.add_data(qr["qrcode_img_content"])
    terminal_qr.print_ascii(tty=False, invert=True)
    base = BASE
    params = {"qrcode": qr["qrcode"]}
    while True:
        try:
            reply = call(base, "get_qrcode_status", params=params)
        except requests.Timeout:
            continue
        status = reply["status"]
        if status == "confirmed":
            state = {"token": reply["bot_token"], "base": reply.get("baseurl") or BASE,
                     "owner": reply["ilink_user_id"]}
            if not state["owner"]:
                raise RuntimeError("Missing scanner ID")
            return state
        if status == "scaned_but_redirect":
            base = "https://" + reply["redirect_host"]
        elif status == "need_verifycode":
            print("Enter the pairing code shown by WeChat", flush=True)
            params["verify_code"] = input("Code: ").strip()
        elif status not in {"wait", "scaned"}:
            raise RuntimeError("Login status: " + status)
        time.sleep(1)

def api(state, name, **payload):
    payload["base_info"] = {"channel_version": "2.4.10"}
    return call(state["base"], name, payload, state["token"])

def send(state, text):
    send_item(state, {"type": 1, "text_item": {"text": text}})


def send_item(state, item):
    api(state, "sendmessage", msg={"from_user_id": "", "to_user_id": state["owner"],
        "client_id": uuid.uuid4().hex, "message_type": 2, "message_state": 2,
        "context_token": state["context"], "item_list": [item]})


def send_image(state, path):
    from PIL import Image
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    raw = path.read_bytes()
    with Image.open(io.BytesIO(raw)) as image:
        if image.format not in {"PNG", "JPEG"}:
            raise ValueError("Choose a PNG or JPEG image")
        image.verify()

    key = secrets.token_bytes(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(raw) + padder.finalize()
    encryptor = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    encrypted = encryptor.update(padded) + encryptor.finalize()
    filekey = secrets.token_hex(16)
    upload = api(state, "getuploadurl", filekey=filekey, media_type=1,
                 to_user_id=state["owner"], rawsize=len(raw), rawfilemd5=hashlib.md5(raw).hexdigest(),
                 filesize=len(encrypted), no_need_thumb=True, aeskey=key.hex())
    url = (upload.get("upload_full_url") or "").strip()
    if not url:
        if not upload.get("upload_param"):
            raise RuntimeError("getuploadurl returned no upload URL")
        url = "https://novac2c.cdn.weixin.qq.com/c2c/upload?" + urlencode({
            "encrypted_query_param": upload["upload_param"], "filekey": filekey})
    if urlparse(url).scheme != "https":
        raise ValueError("Expected HTTPS CDN upload URL")
    response = requests.post(url, data=encrypted, headers={"Content-Type": "application/octet-stream"},
                             timeout=42, allow_redirects=False)
    if response.status_code != 200:
        raise RuntimeError(f"Image upload: HTTP {response.status_code}")
    download = response.headers.get("x-encrypted-param")
    if not download:
        raise RuntimeError("Image upload returned no download parameter")
    media = {"encrypt_query_param": download, "encrypt_type": 1,
             "aes_key": base64.b64encode(key.hex().encode("ascii")).decode("ascii")}
    send_item(state, {"type": 2, "image_item": {"media": media, "mid_size": len(encrypted)}})


def pairing_state():
    try:
        state = json.loads(STATE.read_text(encoding="utf8"))
    except FileNotFoundError:
        return {}, "logged_out"
    except ValueError:
        return {}, "invalid"
    if not isinstance(state, dict) or not all(isinstance(state.get(k), str) and state[k]
                                              for k in ("owner", "base", "token")):
        return {}, "invalid"
    return state, "ready" if isinstance(state.get("context"), str) and state["context"] else "pending"


def status_message(status):
    return {"ready": "Configured locally", "logged_out": "Logged out. Run: wechat login",
            "pending": "Pairing incomplete. Resume with: wechat login",
            "invalid": "Invalid local pairing. Run: wechat logout, then wechat login"}[status]


def pair_host():
    state, status = pairing_state()
    if status == "ready":
        print("Already configured")
        return 0
    if status == "invalid":
        raise ValueError(status_message(status))
    if status == "logged_out":
        try:
            state = login()
            save(state)
        finally:
            (ROOT / "login.png").unlink(missing_ok=True)
    print("Send a private message to the bot from the WeChat account that scanned the code.", flush=True)
    cursor = ""
    while True:
        try:
            reply = api(state, "getupdates", get_updates_buf=cursor)
        except requests.Timeout:
            continue
        cursor = reply.get("get_updates_buf", cursor)
        for msg in reply.get("msgs", []):
            if msg.get("from_user_id") == state["owner"] and msg.get("context_token"):
                state["context"] = msg["context_token"]
                save(state)
                print("Configured")
                return 0


def main():
    parser = argparse.ArgumentParser(description="Send a task notification to your paired WeChat.")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("login", aliases=["setup"], help="Pair this host or resume pairing")
    commands.add_parser("logout", help="Remove the pairing from this host")
    status = commands.add_parser("status", help="Check local pairing state")
    status.add_argument("--json", action="store_true", help="Print machine-readable status")
    commands.add_parser("test", help="Send one test message to the paired WeChat account")
    send_parser = commands.add_parser("send", help="Send text or a local image")
    content = send_parser.add_mutually_exclusive_group(required=True)
    content.add_argument("message", nargs="?")
    content.add_argument("--image", type=Path, metavar="PATH", help="Send a PNG or JPEG image")
    args = parser.parse_args()
    try:
        os.umask(0o077)
        if args.command in {"login", "setup", "logout"}:
            if args.command == "logout" and not ROOT.exists():
                print("Logged out locally")
                return 0
            ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
            with FileLock(str(ROOT / ".pairing.lock"), timeout=0):
                if args.command == "logout":
                    STATE.unlink(missing_ok=True)
                    (ROOT / "login.png").unlink(missing_ok=True)
                    print("Logged out locally")
                    return 0
                return pair_host()
        state, status = pairing_state()
        ready = status == "ready"
        if args.command == "status":
            if args.json:
                print(json.dumps({"status": status, "ready": ready}))
            else:
                print(status_message(status))
            return 0 if ready else 1
        if not ready:
            parser.exit(1, status_message(status) + "\n")
        if args.command == "test":
            send(state, "微信任务通知测试消息")
        elif args.image is not None:
            send_image(state, args.image)
        else:
            if not args.message.strip():
                parser.error("Message is empty")
            send(state, args.message)
        print("Accepted by WeChat")
        return 0
    except LockTimeout:
        parser.exit(1, "Another login or logout is already running on this host.\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(130, "Pairing or command interrupted.\n")
    except requests.RequestException as exc:
        parser.exit(1, f"WeChat network error: {type(exc).__name__}\n")
    except (RuntimeError, ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"WeChat error: {exc}\n")
