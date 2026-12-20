"""OpenCode 的检测、外部实例复用、受管子进程启停与健康检查。"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import psutil

from .config import ROOT_DIR, ConfigStore
from .logbuf import LogBuffer

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
HEALTH_INTERVAL = 4.0
START_TIMEOUT = 20.0


class OpenCodeError(RuntimeError):
    """OpenCode 不可用或不允许的操作。"""

    def __init__(self, message: str, status_code: int = 503, code: str = "opencode_unavailable") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


@dataclass
class Instance:
    base_url: str
    password: str | None
    api_version: str
    port: int
    version: str | None
    managed: bool
    pid: int | None = None


# ---------------------------------------------------------------------------
# Windows Job Object：应用异常退出时由系统清理受管子进程树
# ---------------------------------------------------------------------------

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_ulonglong),
            ("WriteOperationCount", ctypes.c_ulonglong),
            ("OtherOperationCount", ctypes.c_ulonglong),
            ("ReadTransferCount", ctypes.c_ulonglong),
            ("WriteTransferCount", ctypes.c_ulonglong),
            ("OtherTransferCount", ctypes.c_ulonglong),
        ]

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _KERNEL32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _KERNEL32.CreateJobObjectW.restype = wintypes.HANDLE
    _KERNEL32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    _KERNEL32.SetInformationJobObject.restype = wintypes.BOOL
    _KERNEL32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _KERNEL32.AssignProcessToJobObject.restype = wintypes.BOOL
    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    _KERNEL32.CloseHandle.restype = wintypes.BOOL


def _assign_to_kill_on_close_job(proc: subprocess.Popen[bytes], logs: LogBuffer) -> Any:
    """把子进程放进 Job Object；应用进程消失时句柄关闭，子进程树随之结束。"""
    if not IS_WINDOWS:
        return None
    job = None
    try:
        job = _KERNEL32.CreateJobObjectW(None, None)
        if not job:
            raise OSError(ctypes.get_last_error(), "CreateJobObjectW 失败")
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _KERNEL32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise OSError(ctypes.get_last_error(), "SetInformationJobObject 失败")
        if not _KERNEL32.AssignProcessToJobObject(job, int(proc._handle)):  # type: ignore[attr-defined]
            raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject 失败")
        return job
    except Exception as exc:  # noqa: BLE001 - 失败时退回普通清理，不影响启动
        if job:
            with suppress(Exception):
                _KERNEL32.CloseHandle(job)
        logs.log("WARN", "opencode", f"无法为 OpenCode 设置退出自动清理（将使用常规停止流程）：{exc}")
        return None


def _close_job(job: Any) -> None:
    if IS_WINDOWS and job:
        with suppress(Exception):
            _KERNEL32.CloseHandle(job)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _is_local_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in {"127.0.0.1", "localhost", "::1"}


def _probe_v2(base_url: str, password: str | None, timeout: float = 2.0) -> dict[str, Any] | None:
    """请求 /api/info 确认是 OpenCode v2 HTTP API。"""
    auth = ("opencode", password) if password else None
    try:
        with httpx.Client(timeout=httpx.Timeout(timeout, connect=1.0), trust_env=False) as client:
            resp = client.get(base_url.rstrip("/") + "/api/info", auth=auth)
        if resp.status_code != 200:
            return None
        data = resp.json()
        if isinstance(data, dict) and "version" in data and ("urls" in data or "pid" in data):
            return data
    except (httpx.HTTPError, ValueError, OSError):
        return None
    return None


class OpenCodeManager:
    """管理 OpenCode 的安装检测、外部实例复用和本程序启动的实例。"""

    def __init__(
        self,
        config: ConfigStore,
        logs: LogBuffer,
        reuse_external: bool = True,
    ) -> None:
        self.config = config
        self.logs = logs
        self.reuse_external = reuse_external
        self._lock = asyncio.Lock()
        self._health_task: asyncio.Task[None] | None = None
        self._instance: Instance | None = None
        self._healthy = False
        self._proc: subprocess.Popen[bytes] | None = None
        self._job: Any = None
        self._installed = False
        self._binary: str | None = None
        self._version: str | None = None
        self._install_checked = 0.0
        self._install_warned = False
        self._password: str | None = None
        self._printed_url: str | None = None
        self._output_tail: deque[str] = deque(maxlen=30)
        self._active_port: int | None = None
        self._last_error: str | None = None
        self._probe_failures = 0
        self._shutdown = False

    # ------------------------------------------------------------------ 状态属性

    @property
    def running(self) -> bool:
        return self._instance is not None and self._healthy

    @property
    def managed(self) -> bool:
        return bool(self._instance and self._instance.managed and self._healthy)

    @property
    def installed(self) -> bool:
        return self._installed

    @property
    def instance(self) -> Instance | None:
        return self._instance if self._healthy else None

    def status(self) -> dict[str, Any]:
        cfg = self.config.get()
        inst = self._instance if self._healthy else None
        if inst is not None:
            port = inst.port
        else:
            port = self._active_port or cfg["opencode_port"]
        return {
            "installed": self._installed,
            "running": inst is not None,
            "port": port,
            "version": self._version,
            "managed": bool(inst and inst.managed),
            "mode": "managed" if inst and inst.managed else ("external" if inst else None),
            "api_version": inst.api_version if inst else None,
            "pid": inst.pid if inst else None,
            "binary": self._binary,
            "configured_port": cfg["opencode_port"],
            "auto_start": cfg["auto_start"],
            "last_error": self._last_error,
        }

    # ------------------------------------------------------------------ 安装检测

    @staticmethod
    def _candidate_bins() -> list[str]:
        home = Path.home()
        local = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
        roaming = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        program_data = Path(os.environ.get("ProgramData", r"C:\ProgramData"))
        out: list[str] = []
        env_bin = os.environ.get("OPENCODE_BIN", "").strip().strip('"')
        if env_bin:
            out.append(env_bin)
        for name in ("opencode", "opencode.cmd", "opencode.exe", "opencode-cli.exe"):
            found = shutil.which(name)
            if found:
                out.append(found)

        # OpenCode 桌面版自带的 CLI（优先使用版本目录中的最新版）。
        cli_root = roaming / "ai.opencode.desktop" / "cli"
        if cli_root.is_dir():
            try:
                version_dirs = sorted((p for p in cli_root.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True)
            except OSError:
                version_dirs = []
            for folder in version_dirs:
                out.append(str(folder / "opencode-cli.exe"))
        out.append(str(local / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe"))

        out.extend(
            [
                str(roaming / "npm" / "opencode.cmd"),
                str(home / ".bun" / "bin" / "opencode.exe"),
                str(home / ".bun" / "bin" / "opencode"),
                str(home / "scoop" / "shims" / "opencode.exe"),
                str(home / "scoop" / "shims" / "opencode.cmd"),
                str(program_data / "chocolatey" / "bin" / "opencode.exe"),
                str(local / "Programs" / "opencode" / "opencode.exe"),
                str(local / "opencode" / "opencode.exe"),
                str(home / ".opencode" / "bin" / "opencode.exe"),
                str(home / ".opencode" / "bin" / "opencode"),
                str(home / ".local" / "bin" / "opencode"),
                "/usr/local/bin/opencode",
                "/usr/bin/opencode",
            ]
        )
        seen: set[str] = set()
        result: list[str] = []
        for path in out:
            normalized = os.path.normcase(os.path.abspath(path))
            if normalized not in seen:
                seen.add(normalized)
                result.append(path)
        return result

    @staticmethod
    def _version_of(binary: str) -> str | None:
        if binary.lower().endswith((".cmd", ".bat")):
            cmd = ["cmd", "/c", binary, "--version"] if IS_WINDOWS else [binary, "--version"]
        else:
            cmd = [binary, "--version"]
        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
                creationflags=CREATE_NO_WINDOW if IS_WINDOWS else 0,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0:
            return None
        match = re.search(r"(\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?)", (completed.stdout or "") + " " + (completed.stderr or ""))
        return match.group(1) if match else None

    def _refresh_installed_sync(self, force: bool = False) -> bool:
        now = time.monotonic()
        if not force:
            if self._installed and now - self._install_checked < 30:
                return True
            if not self._installed and now - self._install_checked < 15:
                return False
        self._install_checked = now
        for candidate in self._candidate_bins():
            if not os.path.isfile(candidate):
                continue
            version = self._version_of(candidate)
            if version:
                changed = (not self._installed) or candidate != self._binary
                self._installed = True
                self._binary = candidate
                self._version = version
                self._install_warned = False
                if changed:
                    self.logs.log("INFO", "opencode", f"检测到 OpenCode v{version}：{candidate}")
                return True
        if self._installed:
            self.logs.log("WARN", "opencode", "OpenCode 已不在原路径，转为未安装状态。")
        self._installed = False
        self._binary = None
        self._version = None
        if not self._install_warned:
            self.logs.log("WARN", "opencode", "未检测到 OpenCode。请先安装 OpenCode 并执行 opencode auth login。")
            self._install_warned = True
        return False

    async def refresh_installed(self, force: bool = False) -> bool:
        return await asyncio.to_thread(self._refresh_installed_sync, force)

    # ------------------------------------------------------------------ 外部实例发现

    @staticmethod
    def _service_state_paths() -> list[Path]:
        override = os.environ.get("OPENCODE_SERVICE_STATE", "").strip()
        if override:
            return [Path(override)]
        return [Path.home() / ".local" / "state" / "opencode" / "service.json"]

    def _read_service_state(self) -> dict[str, Any] | None:
        for path in self._service_state_paths():
            try:
                if not path.is_file():
                    continue
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict) and isinstance(data.get("url"), str) and _is_local_url(data["url"]):
                return data
        return None

    @staticmethod
    def _config_service_password() -> str | None:
        path = Path.home() / ".config" / "opencode" / "service.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return None
        password = data.get("password") if isinstance(data, dict) else None
        return password if isinstance(password, str) and password else None

    @staticmethod
    def _listening_opencode_ports(exclude: set[int]) -> list[int]:
        ports: set[int] = set()
        try:
            connections = psutil.net_connections(kind="tcp")
        except (psutil.Error, OSError):
            return []
        for conn in connections:
            try:
                if conn.status != psutil.CONN_LISTEN or not conn.laddr or not conn.pid:
                    continue
                ip = conn.laddr.ip
                port = int(conn.laddr.port)
                if ip not in {"127.0.0.1", "0.0.0.0", "::1", "::"} or port in exclude:
                    continue
                name = (psutil.Process(conn.pid).name() or "").lower()
            except (psutil.Error, OSError, ValueError):
                continue
            if "opencode" in name:
                ports.add(port)
        return sorted(ports)

    def _discover_external_sync(self) -> Instance | None:
        """发现已有 OpenCode：优先官方后台服务状态文件，再扫描本机监听端口。"""
        if not self.reuse_external:
            return None
        state = self._read_service_state()
        cfg = self.config.get()
        passwords: list[str] = []
        for candidate in (
            os.environ.get("OPENCODE_SERVER_PASSWORD"),
            state.get("password") if state else None,
            self._config_service_password(),
        ):
            if isinstance(candidate, str) and candidate and candidate not in passwords:
                passwords.append(candidate)

        if state and state.get("url"):
            url = state["url"].rstrip("/")
            info = _probe_v2(url, state.get("password") if isinstance(state.get("password"), str) else None)
            if info:
                parsed = urlparse(url)
                return Instance(
                    base_url=url,
                    password=state.get("password") if isinstance(state.get("password"), str) else None,
                    api_version="v2",
                    port=int(parsed.port or 80),
                    version=info.get("version"),
                    managed=False,
                    pid=info.get("pid") or state.get("pid"),
                )

        exclude = {int(cfg["gateway_port"])}
        candidate_ports: list[int] = [int(cfg["opencode_port"])]
        if 4096 not in candidate_ports:
            candidate_ports.append(4096)
        candidate_ports.extend(self._listening_opencode_ports(exclude))
        tried: set[tuple[int, str | None]] = set()
        for port in candidate_ports:
            if port in exclude:
                continue
            url = f"http://127.0.0.1:{port}"
            for password in [None, *passwords]:
                if (port, password) in tried:
                    continue
                tried.add((port, password))
                info = _probe_v2(url, password)
                if info:
                    return Instance(
                        base_url=url,
                        password=password,
                        api_version="v2",
                        port=port,
                        version=info.get("version"),
                        managed=False,
                        pid=info.get("pid"),
                    )
        return None

    # ------------------------------------------------------------------ 受管子进程

    def _pump_output(self, proc: subprocess.Popen[bytes]) -> None:
        stream = proc.stdout
        if stream is None:
            return
        try:
            for raw in iter(stream.readline, b""):
                text = raw.decode("utf-8", "replace").rstrip("\r\n")
                if not text:
                    continue
                self._output_tail.append(text)
                match = re.search(r"server password\s+(\S+)", text)
                if match:
                    self._password = match.group(1)
                    self.logs.log("INFO", "opencode", "已读取 OpenCode 本地服务密码（不写入日志）。")
                    continue
                match = re.search(r"server listening on (http://\S+)", text)
                if match:
                    self._printed_url = match.group(1)
                    self.logs.log("INFO", "opencode", f"OpenCode 服务正在监听 {self._printed_url}")
                    continue
                level = "WARN" if "error" in text.lower() else "INFO"
                self.logs.log(level, "opencode", f"OpenCode: {text[:1000]}")
        except (OSError, ValueError):
            pass
        finally:
            with suppress(Exception):
                stream.close()

    def _wait_managed_ready(self, proc: subprocess.Popen[bytes], port: int, timeout: float) -> Instance | None:
        deadline = time.monotonic() + timeout
        default_url = f"http://127.0.0.1:{port}"
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                return None
            url = (self._printed_url or default_url).rstrip("/")
            info = _probe_v2(url, self._password, timeout=1.0)
            if info:
                parsed = urlparse(url)
                return Instance(
                    base_url=url,
                    password=self._password,
                    api_version="v2",
                    port=int(parsed.port or port),
                    version=info.get("version") or self._version,
                    managed=True,
                    pid=info.get("pid") or proc.pid,
                )
            time.sleep(0.25)
        return None

    def _startup_error_detail(self, proc: subprocess.Popen[bytes]) -> str:
        tail = " | ".join(list(self._output_tail)[-3:])
        if tail:
            # 密码行即使混入尾部也不外泄。
            tail = re.sub(r"server password\s+\S+", "server password ***", tail)
            return tail[:400]
        return f"进程退出码 {proc.returncode}"

    def _stop_managed_sync(self) -> None:
        proc = self._proc
        job = self._job
        try:
            if proc is not None and proc.poll() is None:
                if IS_WINDOWS:
                    with suppress(Exception):
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                            capture_output=True,
                            timeout=10,
                            creationflags=CREATE_NO_WINDOW,
                        )
                else:
                    with suppress(ProcessLookupError, PermissionError):
                        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        with suppress(ProcessLookupError, PermissionError):
                            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                with suppress(subprocess.TimeoutExpired, OSError):
                    proc.wait(timeout=5)
        finally:
            _close_job(job)
            self._proc = None
            self._job = None

    def _launch_managed(self, port: int) -> Instance:
        assert self._binary is not None
        cmd = [self._binary, "serve", "--port", str(port), "--hostname", "127.0.0.1"]
        self._password = None
        self._printed_url = None
        self._output_tail.clear()
        kwargs: dict[str, Any] = {}
        if IS_WINDOWS:
            kwargs["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(ROOT_DIR),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                **kwargs,
            )
        except OSError as exc:
            raise OpenCodeError(f"无法启动 OpenCode：{exc}", 503, "opencode_start_failed") from exc
        self._proc = proc
        self._job = _assign_to_kill_on_close_job(proc, self.logs)
        self._active_port = port
        threading.Thread(target=self._pump_output, args=(proc,), name="opencode-output", daemon=True).start()
        instance = self._wait_managed_ready(proc, port, START_TIMEOUT)
        if instance is None:
            exited = proc.poll() is not None
            detail = self._startup_error_detail(proc)
            self._stop_managed_sync()
            if exited:
                raise OpenCodeError(
                    f"OpenCode 启动失败：{detail}。请确认已执行 opencode auth login，并检查日志。",
                    503,
                    "opencode_start_failed",
                )
            raise OpenCodeError(
                f"OpenCode 启动超时（{int(START_TIMEOUT)} 秒内未就绪）：{detail}。请检查日志或手动运行 opencode serve。",
                503,
                "opencode_start_timeout",
            )
        return instance

    async def _start_locked(self) -> dict[str, Any]:
        if self._instance is not None and self._healthy:
            return self.status()
        if self._instance is not None and not self._healthy:
            if self._instance.managed:
                await asyncio.to_thread(self._stop_managed_sync)
            self._instance = None
        await self.refresh_installed(force=True)
        if not self._installed:
            self._last_error = "未找到 OpenCode。"
            raise OpenCodeError(
                "未找到 OpenCode。请先安装 OpenCode 桌面版或 CLI，并执行 opencode auth login。",
                503,
                "opencode_not_installed",
            )
        if self.reuse_external:
            existing = await asyncio.to_thread(self._discover_external_sync)
            if existing is not None:
                self._instance = existing
                self._healthy = True
                self._last_error = None
                self._probe_failures = 0
                self.logs.log(
                    "INFO",
                    "opencode",
                    f"检测到已有 OpenCode 实例（{existing.base_url}，版本 {existing.version or '未知'}），直接复用，不会停止它。",
                )
                return self.status()

        configured = int(self.config.get()["opencode_port"])
        port = configured if _port_is_free(configured) else _free_port()
        if port != configured:
            self.logs.log("WARN", "opencode", f"端口 {configured} 已被占用，自动改用空闲端口 {port}。")
        self.logs.log("INFO", "opencode", f"正在启动 OpenCode：{self._binary} serve --port {port} --hostname 127.0.0.1")
        try:
            instance = await asyncio.to_thread(self._launch_managed, port)
        except OpenCodeError as exc:
            self._last_error = exc.message
            self.logs.log("ERROR", "opencode", exc.message)
            raise
        self._instance = instance
        self._healthy = True
        self._last_error = None
        self._probe_failures = 0
        self.logs.log(
            "INFO",
            "opencode",
            f"OpenCode 已就绪（端口 {instance.port}，版本 {instance.version or '未知'}，v2 API）。",
        )
        return self.status()

    async def discover_existing(self) -> dict[str, Any]:
        """只复用已有实例，不启动新进程（auto_start=false 时使用）。"""
        async with self._lock:
            if self._instance is not None and self._healthy:
                return self.status()
            await self.refresh_installed(force=True)
            if self.reuse_external:
                existing = await asyncio.to_thread(self._discover_external_sync)
                if existing is not None:
                    self._instance = existing
                    self._healthy = True
                    self._last_error = None
                    self._probe_failures = 0
                    self.logs.log(
                        "INFO",
                        "opencode",
                        f"检测到已有 OpenCode 实例（{existing.base_url}，版本 {existing.version or '未知'}），直接复用，不会停止它。",
                    )
            return self.status()

    async def _stop_locked(self) -> dict[str, Any]:
        if self._instance is None and self._proc is None:
            self._healthy = False
            return self.status()
        if self._instance is not None and not self._instance.managed:
            raise OpenCodeError(
                "当前复用的是外部 OpenCode 实例，本程序不会停止它。请在你的 OpenCode 客户端中操作。",
                409,
                "external_instance",
            )
        await asyncio.to_thread(self._stop_managed_sync)
        self._instance = None
        self._healthy = False
        self._last_error = None
        self._probe_failures = 0
        self.logs.log("INFO", "opencode", "已停止由本程序启动的 OpenCode。")
        return self.status()

    async def start(self) -> dict[str, Any]:
        async with self._lock:
            return await self._start_locked()

    async def stop(self) -> dict[str, Any]:
        async with self._lock:
            return await self._stop_locked()

    async def restart(self) -> dict[str, Any]:
        async with self._lock:
            if self._instance is not None and not self._instance.managed:
                raise OpenCodeError(
                    "当前复用的是外部 OpenCode 实例，本程序不能重启它。请在你的 OpenCode 客户端中操作。",
                    409,
                    "external_instance",
                )
            if self._instance is not None or self._proc is not None:
                await self._stop_locked()
            return await self._start_locked()

    # ------------------------------------------------------------------ 健康检查

    async def check_health(self) -> None:
        async with self._lock:
            inst = self._instance
            if inst is None:
                if not self._installed:
                    await self.refresh_installed(force=False)
                return
            if inst.managed:
                proc = self._proc
                if proc is None or proc.poll() is not None:
                    code = proc.returncode if proc is not None else None
                    self.logs.log("ERROR", "opencode", f"由本程序启动的 OpenCode 进程已退出（退出码 {code}）。")
                    _close_job(self._job)
                    self._proc = None
                    self._job = None
                    self._instance = None
                    self._healthy = False
                    self._probe_failures = 0
                    self._last_error = "OpenCode 进程已退出。"
                    return
            info = await asyncio.to_thread(_probe_v2, inst.base_url, inst.password, 1.5)
            if info:
                if not self._healthy:
                    self.logs.log("INFO", "opencode", "OpenCode 健康检查已恢复。")
                self._healthy = True
                self._last_error = None
                self._probe_failures = 0
            else:
                self._probe_failures += 1
                if self._probe_failures >= 3 and self._healthy:
                    self._healthy = False
                    self._last_error = "OpenCode 健康检查连续失败。"
                    self.logs.log("ERROR", "opencode", "OpenCode 健康检查连续 3 次失败，已标记为未就绪。")

    async def _health_loop(self) -> None:
        while not self._shutdown:
            try:
                await asyncio.sleep(HEALTH_INTERVAL)
                await self.check_health()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - 健康检查线程不能退出
                self.logs.log("ERROR", "opencode", f"OpenCode 健康检查异常：{exc}")

    def start_health_loop(self) -> None:
        if self._health_task is None or self._health_task.done():
            self._shutdown = False
            self._health_task = asyncio.create_task(self._health_loop(), name="opencode-health")

    async def shutdown(self) -> None:
        """应用退出：只清理本程序启动的子进程，绝不触碰外部实例。"""
        self._shutdown = True
        task = self._health_task
        self._health_task = None
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        async with self._lock:
            if self._proc is not None or (self._instance is not None and self._instance.managed):
                await asyncio.to_thread(self._stop_managed_sync)
                self._instance = None
                self._healthy = False
                self.logs.log("INFO", "system", "应用退出：已清理本程序启动的 OpenCode 子进程。")
