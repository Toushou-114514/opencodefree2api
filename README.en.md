# <div align=center> opencodefree2api </div>


Wrap the **free chat LLM** of the native OpenCode into an OpenAI-compatible local API, accompanied by a Material Design 3 management interface.

Only supports free chat models; does not handle paid/non-chat models, tools transparent transmission, multi-modal input, '/v1/responses', '/v1/messages'.

[繁体中文](README.md)|[简体中文](README.zh.md)|**English**

## Installation
Navigate to the [releases](https://github.com/Toushou-114514/opencodefree2api/releases) page
Download the latest release package `opencodefree2api.zip`
Just unzip it

## Startup

Environment: Windows, Python 3.10+ and OpenCode.

The backend must have a running Opencode process.

Double-click `run.bat`: automatically create `.venv`, install dependencies as needed (prefer Tsinghua University mirror, fallback to PyPI if failed), start and open the browser.

- Management interface: `http://127.0.0.1:6767/`
- Base URL：`http://127.0.0.1:6767/v1`
- Primary API Key (fixed): `sk-opencode-free-6767`
- Additional Key: The interface features "Add Random Key" and "Add Custom Key" options, which can be deleted. However, the primary Key cannot be deleted

Manual startup: `py -3 -m venv .venv` → `.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.venv\Scripts\python.exe app.py`.

## Access

The model id is `providerID/modelID`, and the request should include `Authorization: Bearer <key>`.

```bash
curl -H "Authorization: Bearer sk-opencode-free-6767" http://127.0.0.1:6767/v1/models

curl -H "Authorization: Bearer sk-opencode-free-6767" -H "Content-Type: application/json" \
 -d "{\"model\": \"opencode/deepseek-v4.1-flash-free\", \"messages\": [{\"role\": \"user\", \"content\": \"你好\"}], \"reasoning_effort\": \"high\"}" \
 http://127.0.0.1:6767/v1/chat/completions
```

Stream with `"stream": true` and end with `data: [DONE]`. `/v1/models` only returns 10 free basic models with `reasoning_efforts` and does not split the model id.


## Interface and Configuration

| Interface | Description |
| --- | --- |
| `GET /v1/models` | List of free models (Bearer authentication) |
| `POST /v1/chat/completions` | Streaming/Non-streaming Conversations (Bearer Authentication) |
| `GET /api/status` | Running status |
| `POST /api/opencode/start\|stop\|restart` | Start/stop/restart (external instance returns 409) |
| `GET/PUT /api/config` | Read/Save Settings |
| `GET/POST/DELETE /api/keys` | View/add/delete Keys |
| `GET /api/models`、`POST /api/models/test` | Free basic models, test the availability of all models |
| `GET /api/logs`、`GET /api/logs/stream` | Log query, real-time SSE |
| `POST /api/key/regenerate` | Compatible with legacy clients, only returns a fixed primary key |

`config.json` is automatically generated upon first launch (already in `.gitignore`): `gateway_port` (default 6767), `opencode_port` (4096), `auto_start` (true), `api_key` (fixed primary Key), `api_keys` (all Keys), `request_timeout` (300 seconds). Port modifications require restarting the program; if the OpenCode port is occupied, a free port will be automatically used instead.

Common environment variables: `OPENCODE_BIN`, `OPENCODE_SERVER_PASSWORD`, `OPENCODE_SERVICE_STATE`, `OPENCODE2API_NO_REUSE=1`, `OPENCODE2API_NO_BROWSER=1`.

## Restrictions

**The free models in Opencode have usage limits. If the limit is reached, you can use a VPN to change your IP (Opencode's restrictions are based on IP rather than account)**

- External instances are only reused and not killed; managed instances are started and stopped by this program and cleaned up upon exit (`taskkill /F /T` + Windows Job Object).
- For `tools`/`functions`, ignore and log a WARN, and do not return `tool_calls` in the response; for `image_url` and other multimodal responses, return a 400 status code.
- Do not forward sampling parameters such as `temperature` and `max_tokens`; instead, combine the system and historical messages into a single prompt.
- The model list is cached for 4 seconds and refreshed every 8 seconds in the backend; DSH configuration is not automatically synchronized.
- The usability test will actually invoke the model and consume credits, and the results only represent the status at that time.
- Only listen on `127.0.0.1`; do not package exe, no database, no multi-user, do not directly connect to Zen upstream; backend logs and raw API errors remain in Chinese.

## Interface
Launching `run.bat` automatically redirects to the management interface (web)

M3 baseline comes in light/dark colors and supports Simplified Chinese, Traditional Chinese, and English. The list of free models is displayed in a tiled format, with each row showing a summary of the thinking intensity; "Test Model Availability" displays available or unavailable consumption time row by row; provides OpenAI SDK/Cline/Continue configuration snippets, Key management, and real-time logs.

## About Cooperation with Others

Made by [Toushou](https://github.com/Toushou-114)



If you have any questions, please raise them in [issues](/issues)

This tool has no relationship with [opencode]()