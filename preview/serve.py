#!/usr/bin/env python3
"""在本地把资产仓起成静态站，用来打开 preview/index.html。

    python preview/serve.py            # http://127.0.0.1:8800/preview/index.html

为什么不用 `python -m http.server`：模型单个 5~19 MB，http.server 默认
HTTP/1.0 且不声明 Content-Length 连续传输，浏览器会在大文件上下到一半时
提前断流（表现为 THREE 报模型解析失败，看上去像文件坏了）。
这里把协议提到 HTTP/1.1、显式给 Content-Type，并关掉缓存，
免得改了 vrma 还在看旧文件。

（这是开发/审阅用的工具，不进镜像。镜像只拷 models/anim/thumbs + 许可声明。）
"""
from __future__ import annotations

import socket
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # = avatar-assets/

EXTRA_TYPES = {
    ".vrm": "application/octet-stream",
    ".vrma": "application/octet-stream",
    ".json": "application/json; charset=utf-8",
}


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def guess_type(self, path):
        suffix = Path(path).suffix.lower()
        if suffix in EXTRA_TYPES:
            return EXTRA_TYPES[suffix]
        return super().guess_type(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


def find_free_port() -> int:
    """让操作系统分配一个当前空闲的 TCP 端口。"""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main(argv: list[str]) -> int:
    preferred_port = int(argv[1]) if len(argv) > 1 else 8800

    port = preferred_port
    try:
        srv = ThreadingHTTPServer(
            ("127.0.0.1", port),
            partial(Handler, directory=str(ROOT)),
        )
    except OSError as exc:
        print(f"端口 {preferred_port} 不可用（{exc}），正在自动寻找空闲端口...")
        port = find_free_port()
        srv = ThreadingHTTPServer(
            ("127.0.0.1", port),
            partial(Handler, directory=str(ROOT)),
        )

    print(f"serving {ROOT} on http://127.0.0.1:{port}/preview/index.html")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
