"""config.json 的读取、校验与保存。"""

from __future__ import annotations

import json
import re
import secrets
import threading
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
DEFAULT_API_KEY = "sk-opencode-free-6767"

DEFAULTS: dict[str, Any] = {
    "gateway_port": 6767,
    "opencode_port": 4096,
    "auto_start": True,
    "api_key": DEFAULT_API_KEY,
    "api_keys": [DEFAULT_API_KEY],
    "request_timeout": 300,
}


class ConfigError(ValueError):
    """配置内容不合法。"""


def new_extra_api_key() -> str:
    """生成一个附加 API Key；主 Key 固定，不会改变。"""
    return "sk-opencode-free-" + secrets.token_urlsafe(12)


def normalize_custom_key(value: Any) -> str:
    """校验用户自定义 Key：6–200 个字符，不能包含空白或控制字符。"""
    if not isinstance(value, str):
        raise ConfigError("自定义 API Key 必须是字符串。")
    key = value.strip()
    if not 6 <= len(key) <= 200:
        raise ConfigError("自定义 API Key 长度必须在 6–200 个字符之间。")
    if any(ch.isspace() or ord(ch) < 32 for ch in key):
        raise ConfigError("自定义 API Key 不能包含空格或控制字符。")
    return key


def _as_port(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 65535:
        raise ConfigError(f"{name} 必须是 1–65535 之间的整数。")
    return value


def _as_timeout(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 10 <= value <= 3600:
        raise ConfigError("request_timeout 必须是 10–3600 之间的整数（秒）。")
    return value


def validate_config(raw: dict[str, Any]) -> dict[str, Any]:
    """补全默认值并校验字段，返回规范化后的配置。"""
    cfg = dict(DEFAULTS)
    cfg.update({k: raw[k] for k in DEFAULTS if k in raw})
    cfg["gateway_port"] = _as_port(cfg["gateway_port"], "gateway_port")
    cfg["opencode_port"] = _as_port(cfg["opencode_port"], "opencode_port")
    if cfg["gateway_port"] == cfg["opencode_port"]:
        raise ConfigError("网关端口和 OpenCode 端口不能相同。")
    if not isinstance(cfg["auto_start"], bool):
        raise ConfigError("auto_start 必须是布尔值。")
    cfg["request_timeout"] = _as_timeout(cfg["request_timeout"])

    # 主 Key 固定；附加 Key 来自 api_keys（旧版随机 api_key 会被迁移掉）。
    keys: list[str] = [DEFAULT_API_KEY]
    raw_keys = raw.get("api_keys")
    if isinstance(raw_keys, list):
        for item in raw_keys:
            if isinstance(item, str):
                key = item.strip()
                if key and key not in keys:
                    keys.append(key)
    cfg["api_keys"] = keys
    cfg["api_key"] = DEFAULT_API_KEY
    return cfg


class ConfigStore:
    """线程安全的配置存储；首次运行自动创建 config.json。"""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or CONFIG_PATH
        self._lock = threading.RLock()
        self._data: dict[str, Any] = {}
        self.load()

    def load(self) -> dict[str, Any]:
        with self._lock:
            raw: dict[str, Any] = {}
            if self.path.exists():
                try:
                    loaded = json.loads(self.path.read_text(encoding="utf-8-sig"))
                    if isinstance(loaded, dict):
                        raw = loaded
                except (OSError, json.JSONDecodeError) as exc:
                    raise ConfigError(f"读取 {self.path.name} 失败：{exc}") from exc
            self._data = validate_config(raw)
            self._write_locked()
            return dict(self._data)

    def _write_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def get(self) -> dict[str, Any]:
        with self._lock:
            data = dict(self._data)
            data["api_keys"] = list(self._data["api_keys"])
            return data

    def update(self, patch: dict[str, Any]) -> dict[str, Any]:
        """只允许修改可编辑字段；Key 管理走 add_key / remove_key。"""
        allowed = {"gateway_port", "opencode_port", "auto_start", "request_timeout"}
        with self._lock:
            merged = dict(self._data)
            merged.update({k: v for k, v in patch.items() if k in allowed})
            self._data = validate_config(merged)
            self._write_locked()
            return self.get()

    def add_key(self, custom_key: str | None = None) -> tuple[str, dict[str, Any]]:
        """添加附加 Key：custom_key 为空时生成随机 Key，否则使用自定义 Key。"""
        with self._lock:
            if custom_key is None:
                key = new_extra_api_key()
                while key in self._data["api_keys"]:
                    key = new_extra_api_key()
            else:
                key = normalize_custom_key(custom_key)
            if key in self._data["api_keys"]:
                raise ConfigError("该 API Key 已存在。")
            self._data["api_keys"].append(key)
            self._write_locked()
            return key, self.get()

    def remove_key(self, key: str) -> dict[str, Any]:
        """删除附加 Key；固定的主 Key 不允许删除。"""
        with self._lock:
            value = key.strip() if isinstance(key, str) else ""
            if value == DEFAULT_API_KEY:
                raise ConfigError("主 API Key 固定为 sk-opencode-free-6767，不能删除。")
            if value not in self._data["api_keys"]:
                raise ConfigError("未找到该 API Key。")
            self._data["api_keys"] = [item for item in self._data["api_keys"] if item != value]
            self._write_locked()
            return self.get()
