# <div align=center>  opencodefree2api </div>


把本机 OpenCode 的**免费聊天 LLM** 包装成 OpenAI 兼容本地 API，附 Material Design 3 管理界面。

> 仅支持免费聊天模型；不处理付费/非聊天模型、tools 透传、多模态输入、`/v1/responses`、`/v1/messages`。

[繁体中文](README.md)|**简体中文**|[English](README.en.md)

## 安装
来到[releases](https://github.com/Toushou-114514/opencodefree2api/releases)界面
下载最新版发布包`opencodefree2api.zip`
解压即可

## 启动

环境：Windows、Python 3.10+、OpenCode。

后台必须要有opencode的进程

双击 `run.bat`：自动创建 `.venv`、按需安装依赖（优先清华镜像，失败回退 PyPI）、启动并打开浏览器。

- 管理界面：`http://127.0.0.1:6767/`
- Base URL：`http://127.0.0.1:6767/v1`
- 主 API Key（固定）：`sk-opencode-free-6767`
- 附加 Key：界面“添加随机 Key / 添加自定义 Key”，可删除，主 Key 不可删

>手动启动：`py -3 -m venv .venv` → `.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.venv\Scripts\python.exe app.py`。

## 接入

模型 id 为 `providerID/modelID`，请求带 `Authorization: Bearer <key>`。

```bash
curl -H "Authorization: Bearer sk-opencode-free-6767" http://127.0.0.1:6767/v1/models

curl -H "Authorization: Bearer sk-opencode-free-6767" -H "Content-Type: application/json" \
  -d "{\"model\":\"opencode/deepseek-v4.1-flash-free\",\"messages\":[{\"role\":\"user\",\"content\":\"你好\"}],\"reasoning_effort\":\"high\"}" \
  http://127.0.0.1:6767/v1/chat/completions
```

流式加 `"stream": true`，以 `data: [DONE]` 结束。`/v1/models` 只返回 10 个免费基础模型并附带 `reasoning_efforts`，不拆分模型 id。


## 接口与配置

| 接口 | 说明 |
| --- | --- |
| `GET /v1/models` | 免费模型列表（Bearer 鉴权） |
| `POST /v1/chat/completions` | 流式/非流式对话（Bearer 鉴权） |
| `GET /api/status` | 运行状态 |
| `POST /api/opencode/start\|stop\|restart` | 启停/重启（外部实例返回 409） |
| `GET/PUT /api/config` | 读取/保存设置 |
| `GET/POST/DELETE /api/keys` | 查看/添加/删除 Key |
| `GET /api/models`、`POST /api/models/test` | 免费基础模型、测试全部模型可用性 |
| `GET /api/logs`、`GET /api/logs/stream` | 日志查询、实时 SSE |
| `POST /api/key/regenerate` | 兼容旧客户端，只返回固定主 Key |

`config.json` 首次启动自动生成（已 `.gitignore`）：`gateway_port`（默认 6767）、`opencode_port`（4096）、`auto_start`（true）、`api_key`（固定主 Key）、`api_keys`（全部 Key）、`request_timeout`（300 秒）。端口修改需重启本程序；OpenCode 端口占用时自动换空闲端口。

常用环境变量：`OPENCODE_BIN`、`OPENCODE_SERVER_PASSWORD`、`OPENCODE_SERVICE_STATE`、`OPENCODE2API_NO_REUSE=1`、`OPENCODE2API_NO_BROWSER=1`。

## 限制

**Opencode中免费模型有使用限制，如果达到限制可以挂梯子换个ip（opencode的限制看ip而不看账号）**

- 外部实例只复用不杀；受管实例由本程序启停并在退出时清理（`taskkill /F /T` + Windows Job Object）。
- `tools`/`functions` 忽略并记 WARN，响应不返回 `tool_calls`；`image_url` 等多模态返回 400。
- 不转发 `temperature`、`max_tokens` 等采样参数；system 与历史消息拼进单次 prompt。
- 模型列表缓存 4 秒、后台每 8 秒刷新；DSH 配置不会自动同步。
- 可用性测试会真实调用模型并消耗额度，结果只代表当时状态。
- 仅监听 `127.0.0.1`；不打包 exe、无数据库、无多用户、不直连 Zen 上游；后端日志和原始 API 错误保持中文。

## 界面
启动`run.bat`自动跳转到管理界面（web）

M3 baseline 浅色/深色，支持简体中文 / 繁體中文 / English。免费模型列表全部平铺，每行显示思考强度摘要；“测试模型可用性”逐行显示可用耗时或不可用；提供 OpenAI SDK / Cline / Continue 配置片段、Key 管理、实时日志。

## 关于与其他

制作 [Toushou](https://github.com/Toushou-114514)



如果有问题请在[issues](/issues)中提出

此工具与[opencode](https://github.com/anomalyco/opencode)无任何关系