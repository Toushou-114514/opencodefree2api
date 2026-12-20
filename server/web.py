"""FastAPI 应用：/v1 网关、/api 管理接口与静态管理界面。"""

from __future__ import annotations

import asyncio
import json
import secrets
import time
import uuid
from contextlib import asynccontextmanager, suppress
from typing import Any, AsyncIterator

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import DEFAULT_API_KEY, ROOT_DIR, ConfigError, ConfigStore
from .engine import GatewayError, OpenCodeEngine, StreamSession, sse_data, zero_usage
from .logbuf import LogBuffer, monotonic_ms
from .opencode import OpenCodeError, OpenCodeManager
from .version import __version__

WEB_DIR = ROOT_DIR / "web"
SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}
MODEL_TEST_TIMEOUT = 45.0
MODEL_TEST_CONCURRENCY = 3


class NoCacheStaticFiles(StaticFiles):
    """静态资源禁用缓存，避免升级后浏览器继续使用旧的管理界面。"""

    async def get_response(self, path: str, scope: Any) -> Any:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response


def _extract_text(content: Any, index: int, role: str) -> str:
    """提取纯文本内容；遇到 image_url 等多模态片段直接返回明确的中文 400。"""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        raise GatewayError(
            f"messages[{index}] 的 content 必须是字符串或文本片段数组。",
            400,
            "invalid_request_error",
            "invalid_content",
            "messages",
        )
    texts: list[str] = []
    for part in content:
        if isinstance(part, str):
            texts.append(part)
            continue
        if isinstance(part, dict) and part.get("type") in ("text", "input_text"):
            texts.append(str(part.get("text") or ""))
            continue
        raise GatewayError(
            f"本版不支持多模态内容（messages[{index}]，角色 {role}）。请把 content 改为纯文本字符串后重试。",
            400,
            "invalid_request_error",
            "unsupported_multimodal",
            "messages",
        )
    return "".join(texts)


def parse_chat_messages(
    messages: Any,
    logs: LogBuffer,
    model_id: str,
    stream: bool,
) -> tuple[str, list[tuple[str, str]], str]:
    """拆分 system / 历史 / 最后一条 user 消息。tools 相关角色会被忽略并记警告。"""
    if not isinstance(messages, list) or not messages:
        raise GatewayError(
            "messages 必须是非空数组。",
            400,
            "invalid_request_error",
            "invalid_messages",
            "messages",
        )
    system_parts: list[str] = []
    events: list[tuple[str, str]] = []
    skipped_tool_messages = 0
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            raise GatewayError(
                f"messages[{index}] 必须是对象。",
                400,
                "invalid_request_error",
                "invalid_messages",
                "messages",
            )
        role = message.get("role")
        if role in ("system", "developer"):
            text = _extract_text(message.get("content"), index, str(role))
            if text.strip():
                system_parts.append(text.strip())
        elif role in ("user", "assistant"):
            events.append((str(role), _extract_text(message.get("content"), index, str(role))))
        elif role in ("tool", "function"):
            skipped_tool_messages += 1
        else:
            raise GatewayError(
                f"messages[{index}] 的角色“{role}”不受支持。支持 system、user、assistant；tools 相关消息会被忽略。",
                400,
                "invalid_request_error",
                "invalid_role",
                "messages",
            )
    if skipped_tool_messages:
        logs.log(
            "WARN",
            "gateway",
            f"已忽略 {skipped_tool_messages} 条 tool/function 消息：本版不支持工具调用透传（模型：{model_id or '未指定'}）。",
            model=model_id,
            stream=stream,
        )
    if not events:
        raise GatewayError(
            "messages 中至少需要一条 user 消息。",
            400,
            "invalid_request_error",
            "missing_user_message",
            "messages",
        )
    if events[-1][0] != "user":
        raise GatewayError(
            "最后一条消息必须是 user 消息（assistant/tool 不能作为当前提问）。",
            400,
            "invalid_request_error",
            "last_message_not_user",
            "messages",
        )
    prompt = events[-1][1]
    if not prompt.strip():
        raise GatewayError(
            "最后一条 user 消息的文本内容不能为空。",
            400,
            "invalid_request_error",
            "empty_user_message",
            "messages",
        )
    return "\n\n".join(system_parts), events[:-1], prompt


def create_app(
    config: ConfigStore,
    manager: OpenCodeManager,
    logs: LogBuffer,
    gateway_port: int | None = None,
) -> FastAPI:
    engine = OpenCodeEngine(manager, logs, config)
    runtime_gateway_port = int(gateway_port or config.get()["gateway_port"])

    async def _models_refresher() -> None:
        while True:
            await asyncio.sleep(8)
            if manager.running:
                with suppress(GatewayError):
                    await engine.list_models(force=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logs.log("INFO", "system", f"网关已启动：http://127.0.0.1:{runtime_gateway_port}（管理界面与 /v1 同端口）")
        manager.start_health_loop()
        try:
            if config.get()["auto_start"]:
                if not manager.running:
                    try:
                        await manager.start()
                    except OpenCodeError as exc:
                        logs.log("ERROR", "system", f"自动启动 OpenCode 失败：{exc.message}")
            elif not manager.running:
                await manager.discover_existing()
            if manager.running:
                with suppress(GatewayError):
                    await engine.list_models(force=True)
            refresher = asyncio.create_task(_models_refresher(), name="models-refresher")
            yield
        finally:
            if "refresher" in locals():
                refresher.cancel()
                with suppress(asyncio.CancelledError):
                    await refresher
            await manager.shutdown()

    app = FastAPI(
        title="opencodefree2api",
        description="把本机 OpenCode 的模型包装成 OpenAI 兼容的本地 API。",
        version=__version__,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.config = config
    app.state.manager = manager
    app.state.logs = logs
    app.state.engine = engine
    app.state.gateway_port = runtime_gateway_port

    # ------------------------------------------------------------------ 异常处理

    @app.exception_handler(GatewayError)
    async def gateway_error_handler(_: Request, exc: GatewayError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = str(exc.detail or "请求失败")
        if request.url.path.startswith("/v1/"):
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": {
                        "message": message,
                        "type": "invalid_request_error",
                        "param": None,
                        "code": "not_found" if exc.status_code == 404 else "http_error",
                    }
                },
            )
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=exc.status_code, content={"ok": False, "error": message})
        return JSONResponse(status_code=exc.status_code, content={"detail": message})

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logs.log("ERROR", "system", f"未处理异常：{type(exc).__name__}: {exc}")
        if request.url.path.startswith("/v1/"):
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "message": "网关内部错误，请查看管理界面的实时日志。",
                        "type": "server_error",
                        "param": None,
                        "code": "internal_error",
                    }
                },
            )
        return JSONResponse(status_code=500, content={"ok": False, "error": "服务器内部错误，请查看实时日志。"})

    # ------------------------------------------------------------------ 鉴权

    async def require_api_key(request: Request) -> None:
        header = request.headers.get("authorization", "")
        parts = header.split(None, 1)
        token = parts[1].strip() if len(parts) == 2 and parts[0].lower() == "bearer" else ""
        valid = False
        for key in config.get()["api_keys"]:
            # 遍历全部 Key，避免用 any() 短路带来的时间差。
            valid = secrets.compare_digest(token, str(key)) or valid
        if not token or not valid:
            raise GatewayError(
                "无效或缺失的 API Key。请在 Authorization 请求头中使用 Bearer <key>。",
                401,
                "invalid_request_error",
                "invalid_api_key",
            )

    # ------------------------------------------------------------------ 管理接口

    @app.get("/api/status")
    async def api_status() -> dict[str, Any]:
        return {
            "version": __version__,
            "opencode": manager.status(),
            "gateway": {"host": "127.0.0.1", "port": runtime_gateway_port, "running": True},
            "models_count": engine.cached_models_count,
        }

    @app.get("/api/config")
    async def api_get_config() -> dict[str, Any]:
        return config.get()

    @app.put("/api/config")
    async def api_put_config(request: Request) -> JSONResponse:
        try:
            body = await request.json()
        except (ValueError, json.JSONDecodeError):
            return JSONResponse(status_code=400, content={"ok": False, "error": "请求体不是合法的 JSON。"})
        if not isinstance(body, dict):
            return JSONResponse(status_code=400, content={"ok": False, "error": "请求体必须是 JSON 对象。"})
        editable = {"gateway_port", "opencode_port", "auto_start", "request_timeout"}
        patch = {k: v for k, v in body.items() if k in editable}
        if not patch:
            return JSONResponse(status_code=400, content={"ok": False, "error": "没有可更新的设置字段。"})
        before = config.get()
        try:
            cfg = config.update(patch)
        except ConfigError as exc:
            return JSONResponse(status_code=400, content={"ok": False, "error": str(exc)})
        gateway_changed = cfg["gateway_port"] != runtime_gateway_port
        opencode_changed = cfg["opencode_port"] != before["opencode_port"]
        messages = ["设置已保存。"]
        if gateway_changed:
            messages.append(f"网关端口将在重启本程序后变为 {cfg['gateway_port']}。")
        if opencode_changed and manager.running and manager.managed:
            messages.append("OpenCode 端口将在下次重启 OpenCode 时生效。")
        logs.log(
            "INFO",
            "system",
            f"配置已更新：gateway_port={cfg['gateway_port']}，opencode_port={cfg['opencode_port']}，"
            f"auto_start={cfg['auto_start']}，request_timeout={cfg['request_timeout']}",
        )
        return JSONResponse(
            content={
                "ok": True,
                "config": cfg,
                "restart_required": gateway_changed,
                "message": " ".join(messages),
            }
        )

    @app.post("/api/key/regenerate")
    async def api_regenerate_key() -> dict[str, Any]:
        # 兼容旧客户端：主 Key 现在固定，不再随机重置。
        cfg = config.get()
        return {
            "ok": True,
            "api_key": DEFAULT_API_KEY,
            "keys": cfg["api_keys"],
            "message": f"主 API Key 固定为 {DEFAULT_API_KEY}；如需更多 Key，请使用“添加随机 Key”或“添加自定义 Key”。",
        }

    @app.get("/api/keys")
    async def api_get_keys() -> dict[str, Any]:
        cfg = config.get()
        return {"primary": DEFAULT_API_KEY, "keys": cfg["api_keys"], "count": len(cfg["api_keys"])}

    @app.post("/api/keys")
    async def api_add_key(request: Request) -> JSONResponse:
        try:
            body = await request.json()
        except (ValueError, json.JSONDecodeError):
            body = {}
        if not isinstance(body, dict):
            return JSONResponse(status_code=400, content={"ok": False, "error": "请求体必须是 JSON 对象。"})
        custom_key = body.get("custom_key")
        if custom_key is not None and not isinstance(custom_key, str):
            return JSONResponse(status_code=400, content={"ok": False, "error": "custom_key 必须是字符串。"})
        try:
            key, cfg = config.add_key(custom_key if custom_key is not None else None)
        except ConfigError as exc:
            return JSONResponse(status_code=400, content={"ok": False, "error": str(exc)})
        kind = "自定义" if custom_key is not None else "随机"
        logs.log("INFO", "system", f"已添加{kind} API Key（当前共 {len(cfg['api_keys'])} 个）。")
        return JSONResponse(
            content={
                "ok": True,
                "api_key": key,
                "keys": cfg["api_keys"],
                "config": cfg,
                "message": f"已添加{kind} API Key。",
            }
        )

    @app.delete("/api/keys")
    async def api_delete_key(request: Request) -> JSONResponse:
        try:
            body = await request.json()
        except (ValueError, json.JSONDecodeError):
            body = {}
        if not isinstance(body, dict) or not isinstance(body.get("api_key"), str):
            return JSONResponse(status_code=400, content={"ok": False, "error": "请在请求体中提供 api_key。"})
        try:
            cfg = config.remove_key(body["api_key"])
        except ConfigError as exc:
            return JSONResponse(status_code=400, content={"ok": False, "error": str(exc)})
        logs.log("INFO", "system", f"已删除一个附加 API Key（当前共 {len(cfg['api_keys'])} 个）。")
        return JSONResponse(
            content={
                "ok": True,
                "keys": cfg["api_keys"],
                "config": cfg,
                "message": "已删除该 API Key；使用它的客户端会立即收到 401。",
            }
        )

    @app.get("/api/models")
    async def api_models() -> dict[str, Any]:
        if not manager.running:
            return {"models": [], "count": 0, "ready": False, "message": "OpenCode 未就绪，暂无免费模型。"}
        try:
            models = await engine.list_models()
        except GatewayError as exc:
            return {"models": [], "count": 0, "ready": False, "message": exc.message}
        public = [engine.public_model(model) for model in models]
        return {"models": public, "count": len(public), "ready": True}

    @app.post("/api/models/test")
    async def api_test_models() -> dict[str, Any]:
        """逐个测试所有免费模型能否完成一次最小对话；并发上限 3，单个模型超时 45 秒。"""
        if not manager.running:
            raise GatewayError(
                "OpenCode 未就绪，无法测试模型可用性。请先启动 OpenCode。",
                503,
                "service_unavailable",
                "opencode_unavailable",
            )
        models = await engine.list_models()
        if not models:
            return {"ok": True, "tested": 0, "available": 0, "unavailable": 0, "results": []}
        semaphore = asyncio.Semaphore(MODEL_TEST_CONCURRENCY)

        async def test_one(model: dict[str, Any]) -> dict[str, Any]:
            async with semaphore:
                started = time.monotonic()
                try:
                    result = await engine.complete(model, "只回复：OK", timeout=MODEL_TEST_TIMEOUT)
                    ok = bool(result.content.strip() or result.reasoning_content.strip())
                    message = "" if ok else "模型返回了空内容。"
                    return {
                        "id": model["id"],
                        "name": model.get("name") or model["id"],
                        "ok": ok,
                        "latency_ms": monotonic_ms(started),
                        "message": message,
                    }
                except GatewayError as exc:
                    return {
                        "id": model["id"],
                        "name": model.get("name") or model["id"],
                        "ok": False,
                        "latency_ms": monotonic_ms(started),
                        "message": exc.message[:300],
                    }
                except Exception as exc:  # noqa: BLE001 - 单个模型测试失败不影响其他模型
                    return {
                        "id": model["id"],
                        "name": model.get("name") or model["id"],
                        "ok": False,
                        "latency_ms": monotonic_ms(started),
                        "message": f"{type(exc).__name__}: {exc}"[:300],
                    }

        results = await asyncio.gather(*(test_one(model) for model in models))
        available = sum(1 for item in results if item["ok"])
        unavailable = len(results) - available
        unavailable_ids = [item["id"] for item in results if not item["ok"]]
        logs.log(
            "INFO" if unavailable == 0 else "WARN",
            "gateway",
            f"模型可用性测试完成：{available}/{len(results)} 个可用。"
            + (f" 不可用：{', '.join(unavailable_ids)}" if unavailable_ids else ""),
            model_test=True,
            available=available,
            unavailable=unavailable,
        )
        return {
            "ok": True,
            "tested": len(results),
            "available": available,
            "unavailable": unavailable,
            "results": results,
        }

    @app.get("/api/logs")
    async def api_logs(request: Request) -> dict[str, Any]:
        raw_limit = request.query_params.get("limit", "200")
        try:
            limit = int(raw_limit)
        except ValueError:
            limit = 200
        return {"logs": logs.recent(limit), "total": len(logs.recent(500))}

    @app.get("/api/logs/stream")
    async def api_logs_stream() -> StreamingResponse:
        async def generator() -> AsyncIterator[str]:
            subscriber = logs.subscribe()
            loop, queue = subscriber
            try:
                yield sse_data({"type": "hello", "message": "已连接实时日志"})
                for entry in logs.recent(100):
                    yield sse_data({"type": "log", "entry": entry})
                while True:
                    try:
                        entry = await asyncio.wait_for(queue.get(), timeout=15)
                    except asyncio.TimeoutError:
                        yield ": keep-alive\n\n"
                        continue
                    yield sse_data({"type": "log", "entry": entry})
            except asyncio.CancelledError:
                raise
            finally:
                logs.unsubscribe(subscriber)

        return StreamingResponse(generator(), media_type="text/event-stream", headers=SSE_HEADERS)

    async def run_opencode_action(action: str) -> JSONResponse:
        was_running = manager.running
        was_managed = manager.managed
        try:
            if action == "start":
                await manager.start()
            elif action == "stop":
                await manager.stop()
            else:
                await manager.restart()
        except OpenCodeError as exc:
            logs.log("WARN", "opencode", f"OpenCode 操作失败：{exc.message}")
            return JSONResponse(
                status_code=exc.status_code,
                content={"ok": False, "error": exc.message, "status": manager.status()},
            )
        if manager.running:
            with suppress(GatewayError):
                await engine.list_models(force=True)
        else:
            engine.invalidate_models()
        current = manager.status()
        if action == "start":
            if was_running:
                message = "OpenCode 已在运行。"
            elif current["mode"] == "external":
                message = "已复用已有的 OpenCode 实例。"
            else:
                message = "OpenCode 已启动并就绪。"
        elif action == "stop":
            message = "已停止由本程序启动的 OpenCode。"
        else:
            message = "OpenCode 已重启。" if was_running and was_managed else "OpenCode 已启动并就绪。"
        return JSONResponse(
            content={
                "ok": True,
                "message": message,
                "status": current,
                "models_count": engine.cached_models_count,
            }
        )

    @app.post("/api/opencode/start")
    async def api_opencode_start() -> JSONResponse:
        return await run_opencode_action("start")

    @app.post("/api/opencode/stop")
    async def api_opencode_stop() -> JSONResponse:
        return await run_opencode_action("stop")

    @app.post("/api/opencode/restart")
    async def api_opencode_restart() -> JSONResponse:
        return await run_opencode_action("restart")

    # ------------------------------------------------------------------ OpenAI 兼容网关

    @app.get("/v1/models", dependencies=[Depends(require_api_key)])
    async def v1_models() -> dict[str, Any]:
        models = await engine.list_models()
        return {"object": "list", "data": [engine.public_model(model) for model in models]}

    def _log_chat_error(model_id: str, stream: bool, started: float, exc: GatewayError) -> None:
        duration_ms = monotonic_ms(started)
        level = "ERROR" if exc.status_code >= 500 else "WARN"
        logs.log(
            level,
            "gateway",
            f"对话失败：{model_id or '未指定'} | {'流式' if stream else '非流式'} | {duration_ms / 1000:.1f}s | {exc.message}",
            model=model_id,
            stream=stream,
            duration_ms=duration_ms,
            usage=zero_usage(),
            status="error",
            error=exc.message,
            http_status=exc.status_code,
        )

    @app.post("/v1/chat/completions", dependencies=[Depends(require_api_key)])
    async def v1_chat_completions(request: Request) -> Response:
        try:
            body = await request.json()
        except (ValueError, json.JSONDecodeError):
            raise GatewayError("请求体不是合法的 JSON。", 400, "invalid_request_error", "invalid_json") from None
        if not isinstance(body, dict):
            raise GatewayError("请求体必须是 JSON 对象。", 400, "invalid_request_error", "invalid_request")
        stream_value = body.get("stream", False)
        if not isinstance(stream_value, bool):
            raise GatewayError("stream 必须是 true 或 false。", 400, "invalid_request_error", "invalid_stream", "stream")
        stream = stream_value
        raw_model = body.get("model")
        model_id = raw_model if isinstance(raw_model, str) else ""
        raw_effort = body.get("reasoning_effort")
        if raw_effort is None and isinstance(body.get("reasoning"), dict):
            # 兼容部分客户端使用的 reasoning: { effort: "high" } 写法。
            raw_effort = body["reasoning"].get("effort")
        started = time.monotonic()

        if body.get("tools") or body.get("functions"):
            logs.log(
                "WARN",
                "gateway",
                f"请求包含 tools/functions：本版不支持工具调用透传，已忽略并按纯文本处理（模型：{model_id or '未指定'}）。",
                model=model_id,
                stream=stream,
            )
        try:
            system_text, history, prompt_text = parse_chat_messages(body.get("messages"), logs, model_id, stream)
            if not model_id.strip():
                raise GatewayError(
                    "缺少 model 字段。模型 id 请使用 providerID/modelID 格式，例如 opencode/deepseek-v4.1-flash-free。",
                    400,
                    "invalid_request_error",
                    "invalid_model",
                    "model",
                )
            model = await engine.resolve_model(model_id)
            variant = engine.resolve_reasoning_effort(model, raw_effort)
            prompt = engine.build_prompt(system_text, history, prompt_text)
            if not stream:
                result = await engine.complete(model, prompt, variant)
                usage = result.usage
                duration_ms = monotonic_ms(started)
                logs.log(
                    "INFO",
                    "gateway",
                    f"对话完成：{model['id']} | 非流式 | 思考强度 {variant or '默认'} | {duration_ms / 1000:.1f}s | tokens {usage['prompt_tokens']}+{usage['completion_tokens']}={usage['total_tokens']}",
                    model=model["id"],
                    stream=False,
                    duration_ms=duration_ms,
                    usage=usage,
                    status="ok",
                    finish_reason=result.finish_reason,
                    reasoning_effort=variant or "auto",
                )
                message: dict[str, Any] = {"role": "assistant", "content": result.content}
                if result.reasoning_content:
                    message["reasoning_content"] = result.reasoning_content
                return JSONResponse(
                    {
                        "id": "chatcmpl-" + uuid.uuid4().hex,
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": model["id"],
                        "choices": [{"index": 0, "message": message, "finish_reason": result.finish_reason}],
                        "usage": usage,
                    }
                )
            stream_options = body.get("stream_options")
            include_usage = bool(stream_options.get("include_usage")) if isinstance(stream_options, dict) else False
            completion_id = "chatcmpl-" + uuid.uuid4().hex
            created = int(time.time())
            session: StreamSession = await engine.prepare_stream(
                model,
                prompt,
                completion_id,
                created,
                include_usage=include_usage,
                variant=variant,
            )
        except GatewayError as exc:
            _log_chat_error(model_id, stream, started, exc)
            raise
        return StreamingResponse(
            engine.stream_chunks(session),
            media_type="text/event-stream",
            headers=SSE_HEADERS,
        )

    # 静态管理界面放在最后，避免覆盖 /api 与 /v1 路由。
    app.mount("/", NoCacheStaticFiles(directory=str(WEB_DIR), html=True), name="web")
    return app
