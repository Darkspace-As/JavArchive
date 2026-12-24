# -*- coding: utf-8 -*-
"""Local control panel. No local web server, cookie access or credential URLs."""

import base64
import ctypes
import io
import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base / "Lib"))

WSL = os.path.join(os.environ["SystemRoot"], "System32", "wsl.exe")
cmd = [
    WSL,
    "-d",
    "JavArchive",
    "-u",
    "root",
    "--cd",
    "/",
    "--",
    "/usr/local/sbin/ja-control",
]
actions = {
    "starting": ("服务启动中", "正在检查 Docker 和数据库，首次启动约需一分钟。"),
    "login": (
        "连接 Tailscale",
        "登录个人账号并授权这台电脑。手机和平板也要登录同一账号。",
    ),
    "approve": ("等待设备批准", "请在 Tailscale 的 Machines 页面批准这台电脑。"),
    "dns": ("需要 MagicDNS", "进入 Tailscale 的 DNS 设置，开启 MagicDNS。"),
    "https": (
        "等待 HTTPS 授权",
        "点击下方按钮，在 Tailscale 确认启用 Serve 和 HTTPS。\n证书会公开随机设备域名。资料库仅在私网内可访问。",
    ),
    "publishing": ("正在连接私网", "正在核对 Tailscale Serve 转发规则。"),
    "tls": (
        "正在验证 HTTPS",
        "正在检查证书和私网服务。首次签发可能需要几分钟，程序会自动重试。请勿忽略证书警告。",
    ),
    "ready": (
        "手机入口已开启",
        "在 iPhone 或 iPad 打开 Tailscale，连接同一账号。\n用相机扫码后在 Safari 打开，再用下方的账号和口令登录。",
    ),
    "offline": ("私网离线", "请检查这台电脑的网络，恢复后会自动重连。"),
    "identity": (
        "设备或账号发生变化",
        "已暂停访问。请确认使用原来的 Tailscale 账号和设备域名。",
    ),
    "backend": ("正在重连服务", "若一直未连接，请停止后重新启动，资料会保留。"),
    "route": ("转发配置需要检查", "未覆盖其他 Tailscale 配置。请检查 Serve 状态。"),
    "error": ("暂时无法读取状态", "请检查 WSL 的 JavArchive 环境，稍后重试。"),
    "stopped": ("服务已停止", "点「启动服务」重新连接，已有资料会保留。"),
    "stopping": ("正在停止服务", "正在关闭手机入口和容器，数据卷会保留。"),
}
links = {
    "https": "https://login.tailscale.com/admin/dns",
    "dns": "https://login.tailscale.com/admin/dns",
    "approve": "https://login.tailscale.com/admin/machines",
}
events = queue.Queue()
busy = set()
state = ""
url = ""
auto = True
hide_timer = None


def run(verb):
    return (
        subprocess.run(
            cmd + [verb],
            capture_output=True,
            check=True,
            timeout=110 if verb in ("start", "stop") else 15,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        .stdout.decode("utf-8")
        .strip()
    )


def send(verb):
    if verb in busy:
        return
    busy.add(verb)

    def work():
        try:
            result = run(verb)
            if verb == "status":
                result = json.loads(result)
            events.put((verb, result))
        except Exception:
            events.put((verb, None))

    threading.Thread(target=work, daemon=True).start()


def encode(url):
    import segno

    stream = io.BytesIO()
    scale = max(3, round(root.winfo_fpixels("1i") / 22))
    segno.make_qr(url, error="M").save(stream, kind="png", scale=scale, border=3)
    return tk.PhotoImage(data=base64.b64encode(stream.getvalue()))


def private_url(value):
    return bool(
        re.fullmatch(
            r"https://[a-z0-9][a-z0-9-]*[.][a-z0-9.-]+[.]ts[.]net:8443/", value or ""
        )
    )


def hide():
    global hide_timer
    if hide_timer:
        root.after_cancel(hide_timer)
    hide_timer = None
    secret.set("••••  ••••  ••••  ••••")
    reveal.configure(text="显示口令")


def toggle():
    if hide_timer:
        hide()
    else:
        send("password")


def primary_click():
    if state == "https":
        send("consent")
    elif state in links:
        webbrowser.open(links[state])
    elif state == "login":
        send("login")
    elif state == "ready" and private_url(url):
        root.clipboard_clear()
        root.clipboard_append(url)
        primary.config(text="网址已复制")
        root.after(
            2000, lambda: primary.config(text="复制网址") if state == "ready" else None
        )


def service_click():
    global auto
    auto = False
    if state in ("stopped", "error"):
        render("starting")
        send("start")
    elif state not in ("starting", "stopping"):
        render("stopping")
        send("stop")


def render(stage, address=""):
    global state, url
    if stage not in actions or (stage == "ready" and not private_url(address)):
        stage, address = "error", ""
    if (stage, address) == (state, url):
        return
    state, url = stage, address
    heading.config(
        text=actions[state][0], fg="#136b52" if state == "ready" else "#993f5b"
    )
    note.config(text=actions[state][1])
    for view in (qr, location, primary):
        view.pack_forget()
    if state == "ready":
        qr.image = encode(url)
        qr.config(image=qr.image)
        qr.pack(pady=(6, 2))
        location.config(text=url)
        location.pack(pady=(0, 6))
    if state in links or state in ("ready", "login"):
        primary.config(
            text={
                "ready": "复制网址",
                "login": "登录 Tailscale",
                "approve": "打开设备管理",
                "https": "授权私网 HTTPS",
            }.get(state, "打开 DNS 设置")
        )
        primary.pack(pady=(4, 12), ipadx=14, ipady=2)
    reveal.config(
        state="disabled"
        if state in ("stopped", "starting", "stopping", "error")
        else "normal"
    )
    start.config(
        text="启动服务" if state in ("stopped", "error") else "停止服务",
        state="disabled" if state in ("starting", "stopping") else "normal",
    )
    if state in ("stopped", "stopping", "error"):
        hide()


def process():
    global auto, hide_timer
    while not events.empty():
        verb, result = events.get_nowait()
        busy.discard(verb)
        if verb == "status" and not (busy & {"start", "stop"}):
            result = result or {"stage": "error"}
            current = result.get("stage")
            if auto and current == "stopped":
                render("starting")
                send("start")
            else:
                render(current, result.get("url", ""))
            auto = False
        elif verb == "password" and result and state not in ("stopped", "stopping"):
            secret.set(result)
            reveal.config(text="隐藏口令")
            hide_timer = root.after(30000, hide)
        elif verb == "consent":
            if re.fullmatch(
                r"https://login\.tailscale\.com/f/serve\?node=[a-zA-Z0-9_-]+",
                result or "",
            ):
                webbrowser.open(result)
            elif state == "https":
                webbrowser.open(links["https"])
        elif verb == "login" and re.fullmatch(
            r"https://login\.tailscale\.com/a/[a-zA-Z0-9_-]+", result or ""
        ):
            webbrowser.open(result)
        elif verb in ("start", "stop"):
            if result is None:
                render("error")
            root.after(1800, lambda: send("status"))
    root.after(150, process)


def tick():
    if not busy & {"start", "stop"}:
        send("status")
    root.after(5000, tick)


def panel():
    global root, qr, location, primary, heading, note, start, secret, reveal
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    root = tk.Tk()
    root.title("JavArchive  ·  手机试用")
    root.configure(bg="#f5f3f4")
    root.resizable(False, False)

    def title(parent, text, size, color="#26232a", bold=False, bg="#ffffff"):
        return tk.Label(
            parent,
            text=text,
            font=("Microsoft YaHei UI", size, "bold" if bold else "normal"),
            bg=bg,
            fg=color,
            justify="center",
        )

    def button(parent, text, fn, accent=False):
        return tk.Button(
            parent,
            text=text,
            command=fn,
            font=("Microsoft YaHei UI", 10, "bold"),
            relief="flat",
            bd=0,
            cursor="hand2",
            bg="#993f5b" if accent else "#f5e8ec",
            fg="#ffffff" if accent else "#903555",
            padx=12,
            pady=5,
        )

    title(root, "JavArchive", 20, bold=True, bg="#f5f3f4").pack(pady=(15, 8))
    card = tk.Frame(root, bg="white", padx=20, pady=12)
    card.pack(fill="x", padx=20)
    heading = title(card, "", 14, bold=True)
    heading.pack()
    note = title(card, "", 10, "#57515a")
    note.config(width=65, wraplength=int(root.winfo_fpixels("1i") * 4.3))
    note.pack(pady=(4, 7))
    qr = title(card, "", 10)
    location = title(card, "", 10)
    primary = button(card, "", primary_click, True)
    auth = tk.Frame(root, bg="white", padx=15, pady=10)
    auth.pack(fill="x", padx=20, pady=10)
    title(auth, "试用账号    admin", 11, bold=True).pack(anchor="w")
    row = tk.Frame(auth, bg="white")
    row.pack(fill="x", pady=(6, 0))
    secret = tk.StringVar(value="••••  ••••  ••••  ••••")
    tk.Label(
        row,
        textvariable=secret,
        font=("Consolas", 13, "bold"),
        bg="white",
        fg="#453641",
    ).pack(side="left")
    reveal = button(row, "显示口令", toggle)
    reveal.pack(side="right")
    title(
        root,
        "关闭此窗口不会停止服务。电脑需保持开机、联网和唤醒。\n重启电脑后双击桌面入口即可恢复服务。",
        9,
        "#57515a",
        bg="#f5f3f4",
    ).pack(pady=(0, 8))
    start = button(root, "停止服务", service_click)
    start.pack(pady=(0, 14))
    render("starting")
    root.bind("<Unmap>", lambda e: hide() if e.widget == root else None)
    return root


if __name__ == "__main__":
    panel()
    process()
    tick()
    root.mainloop()
