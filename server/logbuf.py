"""环形日志缓冲与 SSE 订阅。"""

from __future__ import annotations

import asyncio
import sys
import threading
import time
from collections import deque
from datetime import datetime
from typing import Any

MAX_LOGS = 500


def _now_text() -> tuple[str, str]:
    now = datetime.now()
    return now.isoformat(timespec="milliseconds"), now.strftime("%H:%M:%S")


class LogBuffer:
    """保留最近 500 条日志，并把新日志推给所有 SSE 订阅者。"""

    def __init__(self, capacity: int = MAX_LOGS) -> None:
        self._items: deque[dict[str, Any]] = deque(maxlen=capacity)
        self._subscribers: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]] = set()
        self._lock = threading.Lock()
        self._next_id = 1

    def log(self, level: str, source: str, message: str, **extra: Any) -> dict[str, Any]:
        """写入一条日志；可从任意线程调用。"""
        ts, clock = _now_text()
        with self._lock:
            entry: dict[str, Any] = {
                "id": self._next_id,
                "ts": ts,
                "time": clock,
                "level": level.upper(),
                "source": source,
                "message": message,
            }
            entry.update(extra)
            self._next_id += 1
            self._items.append(entry)
            subscribers = list(self._subscribers)
        line = f"[{clock}] [{entry['level']}] [{source}] {message}"
        try:
            print(line, flush=True)
        except (OSError, UnicodeError):
            pass
        for loop, queue in subscribers:
            try:
                loop.call_soon_threadsafe(self._offer, queue, entry)
            except RuntimeError:
                # 事件循环已关闭，订阅者会自行清理。
                pass
        return entry

    @staticmethod
    def _offer(queue: asyncio.Queue, entry: dict[str, Any]) -> None:
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(entry)
        except asyncio.QueueFull:
            pass

    def recent(self, limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), MAX_LOGS))
        with self._lock:
            return list(self._items)[-limit:]

    def subscribe(self) -> tuple[asyncio.AbstractEventLoop, asyncio.Queue]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue(maxsize=300)
        with self._lock:
            self._subscribers.add((loop, queue))
        return loop, queue

    def unsubscribe(self, subscriber: tuple[asyncio.AbstractEventLoop, asyncio.Queue]) -> None:
        with self._lock:
            self._subscribers.discard(subscriber)

    def configure_console(self) -> None:
        """尽量让 Windows 控制台按 UTF-8 输出中文。"""
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
            except (AttributeError, OSError, ValueError):
                pass


def monotonic_ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)
