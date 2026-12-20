"""opencodefree2api 入口：启动 FastAPI/uvicorn，并在就绪后打开浏览器。"""

from __future__ import annotations

import asyncio
import os
import socket
import sys
import threading
import webbrowser
from typing import Any

import uvicorn

from server.config import ConfigError, ConfigStore
from server.logbuf import LogBuffer
from server.opencode import OpenCodeManager
from server.version import APP_NAME, __version__
from server.web import create_app


def _port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _open_browser(url: str, logs: LogBuffer) -> None:
    try:
        opened = webbrowser.open(url, new=2)
    except Exception as exc:  # noqa: BLE001 - 浏览器失败不影响网关
        logs.log("WARN", "system", f"无法自动打开浏览器：{exc}。请手动访问 {url}")
        return
    if not opened:
        logs.log("WARN", "system", f"未找到可用浏览器，请手动访问 {url}")


async def _serve(app: Any, port: int, url: str, logs: LogBuffer, open_browser: bool) -> None:
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
        lifespan="on",
    )
    server = uvicorn.Server(config)
    serve_task = asyncio.create_task(server.serve(), name="uvicorn")
    # 等 uvicorn 真正绑定端口并完成 lifespan 启动后再打开浏览器。
    for _ in range(300):
        if server.started or serve_task.done():
            break
        await asyncio.sleep(0.05)
    if server.started and open_browser:
        timer = threading.Timer(0.35, _open_browser, args=(url, logs))
        timer.daemon = True
        timer.start()
    await serve_task


def main() -> int:
    logs = LogBuffer()
    logs.configure_console()
    try:
        store = ConfigStore()
    except ConfigError as exc:
        print(f"[错误] {exc}")
        print("请修正或删除项目根目录下的 config.json 后重试。")
        return 1
    cfg = store.get()
    port = int(cfg["gateway_port"])
    if not _port_is_free(port):
        print(f"[错误] 网关端口 {port} 已被占用。请关闭占用该端口的程序，或修改 config.json 中的 gateway_port 后重试。")
        return 1

    reuse_external = os.environ.get("OPENCODE2API_NO_REUSE", "").strip().lower() not in {"1", "true", "yes", "on"}
    manager = OpenCodeManager(store, logs, reuse_external=reuse_external)
    app = create_app(store, manager, logs, gateway_port=port)
    url = f"http://127.0.0.1:{port}/"
    open_browser = os.environ.get("OPENCODE2API_NO_BROWSER", "").strip().lower() not in {"1", "true", "yes", "on"}

    print("=" * 62)
    print(f" {APP_NAME} v{__version__} · 本地 OpenAI 兼容网关")
    print(f" 管理界面   : {url}")
    print(f" API Base   : {url}v1")
    print(" API Key    : 请在管理界面查看（也保存在 config.json）")
    print(" 仅监听 127.0.0.1；按 Ctrl+C 退出并清理本程序启动的 OpenCode。")
    print("=" * 62)
    sys.stdout.flush()

    exit_code = 0
    try:
        asyncio.run(_serve(app, port, url, logs, open_browser))
    except KeyboardInterrupt:
        print("\n收到退出信号，正在清理…")
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        if code:
            print(f"[错误] 服务启动失败（退出码 {code}），请检查端口 {port} 是否被占用。")
        exit_code = code
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
