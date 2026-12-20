"""OpenAI 请求 ↔ OpenCode v2 HTTP API 的转换引擎。"""

from __future__ import annotations

import asyncio
import json
import time
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any, AsyncIterator
from urllib.parse import quote

import httpx

from .config import ConfigStore
from .logbuf import LogBuffer
from .opencode import Instance, OpenCodeManager


class GatewayError(Exception):
    """可直接映射为 OpenAI 风格错误 JSON 的异常。"""

    def __init__(
        self,
        message: str,
        status_code: int = 502,
        error_type: str = "upstream_error",
        code: str | None = None,
        param: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        self.code = code
        self.param = param

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": {
                "message": self.message,
                "type": self.error_type,
                "param": self.param,
                "code": self.code,
            }
        }


def zero_usage() -> dict[str, int]:
    return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


def sse_data(payload: Any) -> str:
    return "data: " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n\n"


@dataclass
class ChatResult:
    content: str
    reasoning_content: str
    finish_reason: str
    usage: dict[str, int]


@dataclass
class StreamSession:
    engine: "OpenCodeEngine"
    client: httpx.AsyncClient
    response: httpx.Response
    session_id: str
    model: dict[str, Any]
    model_id: str
    completion_id: str
    created: int
    deadline: float
    started_at: float
    include_usage: bool = False
    variant: str | None = None
    finish_reason: str = "stop"
    usage: dict[str, int] | None = None
    closed: bool = False
    _close_task: asyncio.Task[None] | None = field(default=None, repr=False)

    async def aclose(self) -> None:
        if self.closed:
            return
        self.closed = True
        with suppress(Exception):
            await self.engine._delete_session(self.client, self.session_id)
        with suppress(Exception):
            await self.response.aclose()
        with suppress(Exception):
            await self.client.aclose()


class OpenCodeEngine:
    """把 OpenAI Chat Completions 请求转换为 OpenCode 会话调用。"""

    MODEL_CACHE_SECONDS = 4.0

    def __init__(self, manager: OpenCodeManager, logs: LogBuffer, config: ConfigStore) -> None:
        self.manager = manager
        self.logs = logs
        self.config = config
        self._models_cache: list[dict[str, Any]] | None = None
        self._models_time = 0.0

    # ------------------------------------------------------------------ 基础工具

    def _timeout(self) -> float:
        return float(self.config.get()["request_timeout"])

    def _require_running(self) -> Instance:
        inst = self.manager.instance
        if inst is None:
            raise GatewayError(
                "OpenCode 未就绪：未检测到可用实例。请先在管理界面启动 OpenCode，或检查 opencode 是否已安装并登录。",
                503,
                "service_unavailable",
                "opencode_unavailable",
            )
        return inst

    def _client(self, inst: Instance, timeout: float | None = None) -> httpx.AsyncClient:
        auth = ("opencode", inst.password) if inst.password else None
        return httpx.AsyncClient(
            base_url=inst.base_url,
            auth=auth,
            timeout=httpx.Timeout(timeout or self._timeout(), connect=5.0),
            trust_env=False,
        )

    @staticmethod
    def _network_error(exc: BaseException, inst: Instance | None) -> GatewayError:
        if isinstance(exc, httpx.TimeoutException):
            return GatewayError(
                "等待 OpenCode 回复超时。可以稍后重试，或在 config.json 中调大 request_timeout。",
                504,
                "upstream_error",
                "upstream_timeout",
            )
        where = f"（{inst.base_url}）" if inst is not None else ""
        return GatewayError(
            f"无法连接 OpenCode{where}：{exc}。请确认 OpenCode 正在运行。",
            503,
            "service_unavailable",
            "opencode_unavailable",
        )

    @staticmethod
    def _extract_error(resp: httpx.Response) -> str:
        try:
            data = resp.json()
        except ValueError:
            text = (resp.text or "").strip()
            return text[:500] if text else f"HTTP {resp.status_code}"
        if isinstance(data, dict):
            error = data.get("error")
            if isinstance(error, dict) and error.get("message"):
                return str(error["message"])[:500]
            if isinstance(error, str) and error:
                return error[:500]
            if data.get("message"):
                return str(data["message"])[:500]
            if data.get("_tag"):
                return f"{data['_tag']}：{json.dumps(data, ensure_ascii=False)[:400]}"
        return json.dumps(data, ensure_ascii=False)[:500]

    def _raise_for_status(self, resp: httpx.Response) -> None:
        if 200 <= resp.status_code < 300:
            return
        detail = self._extract_error(resp)
        if resp.status_code in (401, 403):
            raise GatewayError(
                f"OpenCode 本地服务鉴权失败（HTTP {resp.status_code}）。请尝试重启 OpenCode。",
                502,
                "upstream_error",
                "opencode_auth_failed",
            )
        raise GatewayError(
            f"OpenCode 返回错误（HTTP {resp.status_code}）：{detail}",
            502,
            "upstream_error",
            "upstream_error",
        )

    # ------------------------------------------------------------------ 模型

    @staticmethod
    def _to_model(item: dict[str, Any]) -> dict[str, Any]:
        provider = str(item.get("providerID") or "")
        model_id = str(item.get("modelID") or item.get("id") or "")
        name = str(item.get("name") or model_id)
        costs = item.get("cost") if isinstance(item.get("cost"), list) else []
        zero_cost = bool(costs) and all(
            isinstance(cost, dict)
            and float(cost.get("input") or 0) == 0
            and float(cost.get("output") or 0) == 0
            for cost in costs
        )
        free = zero_cost or "free" in model_id.lower() or "free" in name.lower()
        released = (item.get("time") or {}).get("released") if isinstance(item.get("time"), dict) else None
        created = int(released // 1000) if isinstance(released, (int, float)) and released > 10**11 else int(released or 0)
        limit = item.get("limit") if isinstance(item.get("limit"), dict) else {}
        variants = item.get("variants") if isinstance(item.get("variants"), list) else []
        reasoning_efforts: list[str] = []
        for variant in variants:
            if isinstance(variant, dict) and isinstance(variant.get("id"), str) and variant["id"]:
                if variant["id"] not in reasoning_efforts:
                    reasoning_efforts.append(variant["id"])
        return {
            "id": f"{provider}/{model_id}",
            "object": "model",
            "created": created,
            "owned_by": provider,
            "name": name,
            "provider": provider,
            "model_id": model_id,
            "free": free,
            "is_free": free,
            "context_length": limit.get("context"),
            "max_output_tokens": limit.get("output"),
            "status": item.get("status"),
            "capabilities": item.get("capabilities") or {},
            "reasoning_efforts": reasoning_efforts,
            "supports_reasoning_effort": bool(reasoning_efforts),
            "_api_id": str(item.get("id") or model_id),
        }

    @staticmethod
    def public_model(model: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in model.items() if not k.startswith("_")}

    def invalidate_models(self) -> None:
        self._models_cache = None
        self._models_time = 0.0

    @property
    def cached_models_count(self) -> int:
        if self._models_cache is None or not self.manager.running:
            return 0
        return len(self._models_cache)

    async def list_models(self, force: bool = False) -> list[dict[str, Any]]:
        inst = self._require_running()
        now = time.monotonic()
        if not force and self._models_cache is not None and now - self._models_time < self.MODEL_CACHE_SECONDS:
            return list(self._models_cache)
        data: list[Any] = []
        try:
            async with self._client(inst) as client:
                # OpenCode 启动后模型快照可能稍晚才加载完成，短暂重试几次。
                for attempt in range(4):
                    resp = await client.get("/api/model")
                    self._raise_for_status(resp)
                    payload = resp.json()
                    data = payload.get("data") if isinstance(payload, dict) else []
                    if isinstance(data, list) and data:
                        break
                    if attempt < 3:
                        await asyncio.sleep(0.4 * (attempt + 1))
        except GatewayError:
            raise
        except httpx.HTTPError as exc:
            raise self._network_error(exc, inst) from exc
        # 启动初期的模型快照可能重复或包含非 chat 条目，按公开 id 去重并过滤。
        deduped: dict[str, dict[str, Any]] = {}
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                if item.get("type") not in (None, "chat") or item.get("enabled") is False:
                    continue
                converted = self._to_model(item)
                # 本工具只暴露 OpenCode 中的免费聊天 LLM；付费/非聊天模型一律过滤。
                if not converted["free"]:
                    continue
                deduped[converted["id"]] = converted
        models = list(deduped.values())
        # 仅保留免费模型；新发布的模型优先，方便直接选用当前主推的免费模型。
        models.sort(key=lambda m: (not m["free"], -m["created"], m["name"].lower()))
        self._models_cache = models
        self._models_time = time.monotonic()
        return list(models)

    async def resolve_model(self, model_id: str) -> dict[str, Any]:
        if not isinstance(model_id, str) or not model_id.strip():
            raise GatewayError(
                "缺少 model 字段。模型 id 请使用 providerID/modelID 格式，例如 opencode/deepseek-v4.1-flash-free。",
                400,
                "invalid_request_error",
                "invalid_model",
                "model",
            )
        models = await self.list_models()
        match = next((m for m in models if m["id"] == model_id), None)
        if match is None and "/" not in model_id:
            candidates = [m for m in models if m["model_id"] == model_id]
            if len(candidates) == 1:
                match = candidates[0]
        if match is None:
            raise GatewayError(
                f"模型“{model_id}”不存在或不是 OpenCode 的免费聊天模型。本工具只暴露免费模型，请调用 GET /v1/models 查看可用列表。",
                404,
                "invalid_request_error",
                "model_not_found",
                "model",
            )
        return match

    @staticmethod
    def resolve_reasoning_effort(model: dict[str, Any], effort: Any) -> str | None:
        """把请求的 reasoning_effort 映射为 OpenCode 的 model variant；auto/省略表示默认档位。"""
        if effort is None:
            return None
        if not isinstance(effort, str):
            raise GatewayError(
                "reasoning_effort 必须是字符串，例如 low、medium、high，或 auto 使用默认档位。",
                400,
                "invalid_request_error",
                "invalid_reasoning_effort",
                "reasoning_effort",
            )
        value = effort.strip().lower()
        if not value or value in {"auto", "default"}:
            return None
        available = [str(item) for item in (model.get("reasoning_efforts") or [])]
        lookup = {item.lower(): item for item in available}
        if not lookup:
            raise GatewayError(
                f"模型“{model['id']}”不提供可选的思考强度档位，请移除 reasoning_effort 或使用 auto。",
                400,
                "invalid_request_error",
                "unsupported_reasoning_effort",
                "reasoning_effort",
            )
        if value not in lookup:
            raise GatewayError(
                f"模型“{model['id']}”不支持思考强度“{effort}”。可选值：{', '.join(available)}（或 auto 使用默认档位）。",
                400,
                "invalid_request_error",
                "invalid_reasoning_effort",
                "reasoning_effort",
            )
        return lookup[value]

    # ------------------------------------------------------------------ 提示词组装

    @staticmethod
    def build_prompt(system_text: str, history: list[tuple[str, str]], user_text: str) -> str:
        """OpenCode v2 没有 system/noReply 参数，因此把系统指令与历史记录拼进提示词。"""
        history_lines = [
            f"{'用户' if role == 'user' else '助手'}：{content}"
            for role, content in history
            if content.strip()
        ]
        if not system_text.strip() and not history_lines:
            return user_text
        parts = ["以下是本次对话的上下文。请遵循系统指令，并结合对话历史回复最后一条用户消息。"]
        if system_text.strip():
            parts.append("【系统指令】\n" + system_text.strip())
        if history_lines:
            parts.append("【对话历史】\n" + "\n\n".join(history_lines))
        parts.append("【当前用户消息】\n" + user_text)
        return "\n\n".join(parts)

    # ------------------------------------------------------------------ OpenCode 会话操作

    async def _create_session(
        self,
        client: httpx.AsyncClient,
        model: dict[str, Any],
        variant: str | None = None,
    ) -> str:
        model_ref: dict[str, Any] = {"id": model["_api_id"], "providerID": model["provider"]}
        if variant:
            model_ref["variant"] = variant
        payload = {
            "title": "opencodefree2api",
            "model": model_ref,
        }
        resp = await client.post("/api/session", json=payload)
        self._raise_for_status(resp)
        data = resp.json().get("data") if isinstance(resp.json(), dict) else None
        session_id = data.get("id") if isinstance(data, dict) else None
        if not session_id:
            raise GatewayError("OpenCode 创建会话失败：响应中没有会话 id。", 502, "upstream_error", "upstream_error")
        return str(session_id)

    async def _send_prompt(self, client: httpx.AsyncClient, session_id: str, prompt: str) -> None:
        resp = await client.post(f"/api/session/{quote(session_id, safe='')}/prompt", json={"text": prompt})
        self._raise_for_status(resp)

    async def _wait_session(self, client: httpx.AsyncClient, session_id: str) -> None:
        resp = await client.post(f"/api/experimental/session/{quote(session_id, safe='')}/wait")
        self._raise_for_status(resp)

    async def _get_messages(self, client: httpx.AsyncClient, session_id: str) -> list[dict[str, Any]]:
        resp = await client.get(f"/api/session/{quote(session_id, safe='')}/message")
        self._raise_for_status(resp)
        payload = resp.json()
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise GatewayError("OpenCode 返回的消息列表格式异常。", 502, "upstream_error", "upstream_error")
        return [item for item in data if isinstance(item, dict)]

    async def _delete_session(self, client: httpx.AsyncClient, session_id: str) -> None:
        with suppress(Exception):
            resp = await client.delete(f"/api/session/{quote(session_id, safe='')}", timeout=5.0)
            if resp.status_code not in (200, 204, 404):
                self.logs.log("WARN", "gateway", f"清理 OpenCode 会话 {session_id} 失败：HTTP {resp.status_code}")

    @staticmethod
    def _usage(tokens: Any) -> dict[str, int]:
        if not isinstance(tokens, dict):
            return zero_usage()
        prompt_tokens = int(tokens.get("input") or 0)
        completion_tokens = int(tokens.get("output") or 0)
        return {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }

    @staticmethod
    def _structured_error_text(error: Any) -> str:
        if isinstance(error, str):
            return error[:500]
        if isinstance(error, dict):
            for key in ("message", "name", "type", "code"):
                if error.get(key):
                    return str(error[key])[:500]
            return json.dumps(error, ensure_ascii=False)[:500]
        return str(error)[:500] if error else "未知错误"

    @staticmethod
    def _map_finish(finish: Any) -> str:
        if finish == "length":
            return "length"
        if finish == "content-filter":
            return "content_filter"
        return "stop"

    # ------------------------------------------------------------------ 非流式

    def _parse_messages(self, messages: list[dict[str, Any]]) -> ChatResult:
        assistants = [m for m in messages if m.get("type") == "assistant"]
        assistants.sort(key=lambda m: (m.get("time") or {}).get("created", 0) if isinstance(m.get("time"), dict) else 0)
        idle_failed = any(m.get("type") == "idle" and m.get("outcome") == "failed" for m in messages)
        if not assistants:
            if idle_failed:
                raise GatewayError("OpenCode 执行失败，未返回助手消息。", 502, "upstream_error", "upstream_error")
            raise GatewayError("OpenCode 未返回助手消息。", 502, "upstream_error", "upstream_error")
        texts: list[str] = []
        reasonings: list[str] = []
        error_text: str | None = None
        finish_reason = "stop"
        usage = zero_usage()
        for msg in assistants:
            if msg.get("error"):
                error_text = self._structured_error_text(msg["error"])
            for item in msg.get("content") or []:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text" and item.get("text"):
                    texts.append(str(item["text"]))
                elif item.get("type") == "reasoning" and item.get("text"):
                    reasonings.append(str(item["text"]))
            if msg.get("tokens"):
                usage = self._usage(msg["tokens"])
            if msg.get("finish"):
                finish_reason = self._map_finish(msg["finish"])
        if idle_failed:
            error_text = error_text or "OpenCode 执行失败。"
        if error_text:
            raise GatewayError(f"OpenCode 执行失败：{error_text}", 502, "upstream_error", "upstream_error")
        if not texts and not reasonings:
            raise GatewayError("OpenCode 未返回文本内容。", 502, "upstream_error", "upstream_empty_response")
        return ChatResult(
            content="".join(texts),
            reasoning_content="".join(reasonings),
            finish_reason=finish_reason,
            usage=usage,
        )

    async def complete(
        self,
        model: dict[str, Any],
        prompt: str,
        variant: str | None = None,
        timeout: float | None = None,
    ) -> ChatResult:
        inst = self._require_running()
        try:
            async with self._client(inst, timeout) as client:
                session_id = await self._create_session(client, model, variant)
                try:
                    await self._send_prompt(client, session_id, prompt)
                    await self._wait_session(client, session_id)
                    messages = await self._get_messages(client, session_id)
                finally:
                    await self._delete_session(client, session_id)
        except GatewayError:
            raise
        except httpx.HTTPError as exc:
            raise self._network_error(exc, inst) from exc
        return self._parse_messages(messages)

    # ------------------------------------------------------------------ 流式

    async def prepare_stream(
        self,
        model: dict[str, Any],
        prompt: str,
        completion_id: str,
        created: int,
        include_usage: bool = False,
        variant: str | None = None,
    ) -> StreamSession:
        inst = self._require_running()
        timeout = self._timeout()
        client = self._client(inst)
        sse_resp: httpx.Response | None = None
        session_id: str | None = None
        try:
            session_id = await self._create_session(client, model, variant)
            request = client.build_request("GET", "/api/event")
            sse_resp = await client.send(request, stream=True)
            if sse_resp.status_code != 200:
                await sse_resp.aread()
                self._raise_for_status(sse_resp)
            await self._send_prompt(client, session_id, prompt)
            loop = asyncio.get_running_loop()
            return StreamSession(
                engine=self,
                client=client,
                response=sse_resp,
                session_id=session_id,
                model=model,
                model_id=model["id"],
                completion_id=completion_id,
                created=created,
                deadline=loop.time() + timeout,
                started_at=time.monotonic(),
                include_usage=include_usage,
                variant=variant,
            )
        except BaseException as exc:
            async def cleanup() -> None:
                if sse_resp is not None:
                    with suppress(Exception):
                        await sse_resp.aclose()
                if session_id is not None:
                    await self._delete_session(client, session_id)
                with suppress(Exception):
                    await client.aclose()

            with suppress(BaseException):
                await asyncio.shield(asyncio.create_task(cleanup()))
            if isinstance(exc, (httpx.TimeoutException, httpx.HTTPError)):
                raise self._network_error(exc, inst) from exc
            raise

    async def _iter_events(self, session: StreamSession) -> AsyncIterator[dict[str, Any]]:
        iterator = session.response.aiter_lines().__aiter__()
        loop = asyncio.get_running_loop()
        while True:
            remaining = session.deadline - loop.time()
            if remaining <= 0:
                raise GatewayError(
                    f"等待 OpenCode 回复超时（超过 {int(self._timeout())} 秒）。可以稍后重试，或在 config.json 中调大 request_timeout。",
                    504,
                    "upstream_error",
                    "upstream_timeout",
                )
            try:
                line = await asyncio.wait_for(iterator.__anext__(), timeout=remaining)
            except StopAsyncIteration:
                raise GatewayError(
                    "OpenCode 事件流提前结束，未收到完成事件。",
                    502,
                    "upstream_error",
                    "upstream_stream_closed",
                ) from None
            except asyncio.TimeoutError:
                raise GatewayError(
                    f"等待 OpenCode 回复超时（超过 {int(self._timeout())} 秒）。可以稍后重试，或在 config.json 中调大 request_timeout。",
                    504,
                    "upstream_error",
                    "upstream_timeout",
                ) from None
            except httpx.TimeoutException:
                raise GatewayError(
                    f"等待 OpenCode 回复超时（超过 {int(self._timeout())} 秒）。可以稍后重试，或在 config.json 中调大 request_timeout。",
                    504,
                    "upstream_error",
                    "upstream_timeout",
                ) from None
            if not line or line.startswith(":"):
                continue
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload:
                continue
            try:
                event = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                yield event

    def _log_stream(self, session: StreamSession, level: str, message: str, **extra: Any) -> None:
        duration_ms = int((time.monotonic() - session.started_at) * 1000)
        fields: dict[str, Any] = {
            "model": session.model_id,
            "stream": True,
            "duration_ms": duration_ms,
            "usage": session.usage or zero_usage(),
            "finish_reason": session.finish_reason,
            "reasoning_effort": session.variant or "auto",
        }
        fields.update(extra)
        self.logs.log(level, "gateway", message, **fields)

    @staticmethod
    def _chunk(
        completion_id: str,
        created: int,
        model_id: str,
        delta: dict[str, Any],
        finish_reason: str | None = None,
    ) -> dict[str, Any]:
        return {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model_id,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
        }

    async def stream_chunks(self, session: StreamSession) -> AsyncIterator[str]:
        """把 OpenCode 事件翻译成 OpenAI SSE 分块。"""
        cid, created, model_id = session.completion_id, session.created, session.model_id
        success = False
        try:
            yield sse_data(self._chunk(cid, created, model_id, {"role": "assistant"}))
            async for event in self._iter_events(session):
                event_type = event.get("type")
                data = event.get("data") if isinstance(event.get("data"), dict) else {}
                if data.get("sessionID") != session.session_id:
                    continue
                if event_type == "session.text.delta":
                    delta = data.get("delta")
                    if isinstance(delta, str) and delta:
                        yield sse_data(self._chunk(cid, created, model_id, {"content": delta}))
                elif event_type == "session.reasoning.delta":
                    delta = data.get("delta")
                    if isinstance(delta, str) and delta:
                        yield sse_data(self._chunk(cid, created, model_id, {"reasoning_content": delta}))
                elif event_type == "session.step.ended":
                    if data.get("finish"):
                        session.finish_reason = self._map_finish(data["finish"])
                    if data.get("tokens"):
                        session.usage = self._usage(data["tokens"])
                elif event_type == "session.usage.updated":
                    if data.get("tokens"):
                        session.usage = self._usage(data["tokens"])
                elif event_type == "session.execution.failed":
                    detail = self._structured_error_text(data.get("error"))
                    raise GatewayError(f"OpenCode 执行失败：{detail}", 502, "upstream_error", "upstream_error")
                elif event_type == "session.execution.interrupted":
                    raise GatewayError("OpenCode 执行被中断。", 502, "upstream_error", "upstream_interrupted")
                elif event_type == "session.execution.succeeded":
                    break
            else:
                raise GatewayError(
                    "OpenCode 事件流提前结束，未收到完成事件。",
                    502,
                    "upstream_error",
                    "upstream_stream_closed",
                )
            usage = session.usage or zero_usage()
            await session.aclose()
            yield sse_data(self._chunk(cid, created, model_id, {}, session.finish_reason))
            if session.include_usage:
                yield sse_data(
                    {
                        "id": cid,
                        "object": "chat.completion.chunk",
                        "created": created,
                        "model": model_id,
                        "choices": [],
                        "usage": usage,
                    }
                )
            yield "data: [DONE]\n\n"
            success = True
            self._log_stream(
                session,
                "INFO",
                f"对话完成：{model_id} | 流式 | {int((time.monotonic() - session.started_at) * 1000) / 1000:.1f}s | tokens {usage['prompt_tokens']}+{usage['completion_tokens']}={usage['total_tokens']}",
                status="ok",
            )
        except GatewayError as exc:
            self._log_stream(session, "ERROR", f"对话失败：{model_id} | 流式 | {exc.message}", status="error", error=exc.message)
            if not session.closed:
                yield sse_data({"error": exc.to_dict()["error"]})
                yield "data: [DONE]\n\n"
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            err = self._network_error(exc, self.manager.instance)
            self._log_stream(session, "ERROR", f"对话失败：{model_id} | 流式 | {err.message}", status="error", error=err.message)
            if not session.closed:
                yield sse_data({"error": err.to_dict()["error"]})
                yield "data: [DONE]\n\n"
        except (asyncio.CancelledError, GeneratorExit):
            self._log_stream(session, "WARN", f"客户端断开，已取消流式请求：{model_id}", status="cancelled")
            raise
        finally:
            if not session.closed and session._close_task is None:
                session._close_task = asyncio.create_task(session.aclose())
