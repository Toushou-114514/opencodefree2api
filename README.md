# <div align=center> opencodefree2api </div>


將本機 OpenCode 的**免費聊天 LLM** 包裝成 OpenAI 相容本機 API，附 Material Design 3 管理介面。

僅支援免費聊天模型；不處理付費/非聊天模型、tools 透傳、多模態輸入、`/v1/responses`、`/v1/messages`。

**繁體中文**|[簡體中文](README.zh.md)|[English](README.en.md)

## 安裝
來到[releases](https://github.com/Toushou-114514/opencodefree2api/releases)介面
下載最新版發佈包`opencodefree2api.zip`
解壓即可

## 啟動

環境：Windows、Python 3.10+、OpenCode。

後端必須有一個正在運行的 Opencode 程序。

雙擊 `run.bat`：自動建立 `.venv`、按需安裝依賴（優先清華鏡像，失敗回退 PyPI）、啟動並開啟瀏覽器。

- 管理介面：`http://127.0.0.1:6767/`
- Base URL：`http://127.0.0.1:6767/v1`
- 主 API Key（固定）：`sk-opencode-free-6767`
- 附加 Key：介面「新增隨機 Key / 新增自訂 Key」，可刪除，主 Key 不可刪

>手動啟動：`py -3 -m venv .venv` → `.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.venv\Scripts\python.exe app.py`。

## 接入

模型 id 為 `providerID/modelID`，請求帶 `Authorization: Bearer <key>`。

```bash
curl -H "Authorization: Bearer sk-opencode-free-6767" http://127.0.0.1:6767/v1/models

curl -H "Authorization: Bearer sk-opencode-free-6767" -H "Content-Type: application/json" \
 -d "{\"model\":\"opencode/deepseek-v4.1-flash-free\",\"messages\":[{\"role\":\"user\",\"content\":\"你好\"}],\"reasoning_effort\":\"high\"}" \
 http://127.0.0.1:6767/v1/chat/completions
```

串流加 `"stream": true`，以 `data: [DONE]` 結束。`/v1/models` 只回傳 10 個免費基礎模型並附帶 `reasoning_efforts`，不拆分模型 id。


## 介面與設定

| 介面 | 說明 |
| --- | --- |
| `GET /v1/models` | 免費模型列表（Bearer 鑑權） |
| `POST /v1/chat/completions` | 串流/非串流對話（Bearer 驗證） |
| `GET /api/status` | 運行狀態 |
| `POST /api/opencode/start\|stop\|restart` | 啟停/重啟（外部實例返回 409） |
| `GET/PUT /api/config` | 讀取/儲存設定 |
| `GET/POST/DELETE /api/keys` | 檢視/新增/刪除 Key |
| `GET /api/models`、`POST /api/models/test` | 免費基礎模型、測試全部模型可用性 |
| `GET /api/logs`、`GET /api/logs/stream` | 日誌查詢、即時 SSE |
| `POST /api/key/regenerate` | 相容舊客戶端，只傳回固定主 Key |

`config.json` 首次啟動自動產生（已 `.gitignore`）：`gateway_port`（預設 6767）、`opencode_port`（4096）、`auto_start`（true）、`api_key`（固定主 Key）、`api_keys`（全部 Key）、`request_timeout`（300 秒）。連接埠修改需重啟本程式；OpenCode 連接埠佔用時自動換空閒連接埠。

常用環境變數：`OPENCODE_BIN`、`OPENCODE_SERVER_PASSWORD`、`OPENCODE_SERVICE_STATE`、`OPENCODE2API_NO_REUSE=1`、`OPENCODE2API_NO_BROWSER=1`。

## 限制

**Opencode中免費模型有使用限制，如果達到限制可以掛梯子換個ip（opencode的限制看ip而不看帳號）**

- 外部實例只復用不殺；受管實例由本程式啟停並在退出時清理（`taskkill /F /T` + Windows Job Object）。
- `tools`/`functions` 忽略並記 WARN，回應不傳回 `tool_calls`；`image_url` 等多模態傳回 400。
- 不轉發 `temperature`、`max_tokens` 等取樣參數；system 與歷史訊息拼進單次 prompt。
- 模型列表快取 4 秒、後台每 8 秒重新整理；DSH 設定不會自動同步。
- 可用性測試會真實呼叫模型並消耗額度，結果只代表當時狀態。
- 僅監聽 `127.0.0.1`；不打包 exe、無資料庫、無多使用者、不直連 Zen 上游；後端日誌和原始 API 錯誤保持中文。

## 介面
啟動`run.bat`自動跳轉到管理介面（web）

M3 baseline 淺色/深色，支援簡體中文 / 繁體中文 / English。免費模型列表全部平鋪，每行顯示思考強度摘要；「測試模型可用性」逐行顯示可用耗時或不可用；提供 OpenAI SDK / Cline / Continue 配置片段、Key 管理、即時日誌。

## 關於與其他

製作 [Toushou](https://github.com/Toushou-114514)



如果有問題請在[issues](/issues)中提出

此工具與[opencode](https://github.com/anomalyco/opencode)無任何關係