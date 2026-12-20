(() => {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const LOCALE_KEY = 'opencodefree2api.locale';
  const THEME_KEY = 'opencodefree2api.theme';
  const MAX_LOG_ENTRIES = 500;

  const I18N = {
    'zh-CN': {
      'meta.title': 'opencodefree2api · 本地免费模型网关',
      'app.subtitle': '本地免费模型网关',
      'loading.connecting': '正在连接本地网关…',
      'common.loading': '加载中…',
      'topbar.language': '切换语言',
      'topbar.refresh': '刷新状态与模型',
      'topbar.themeToDark': '切换到深色模式',
      'topbar.themeToLight': '切换到浅色模式',
      'hero.title': '把 OpenCode 的免费模型，接入你的工作流。',
      'hero.support': '仅暴露 OpenCode 中可用的免费聊天 LLM。同一个 FastAPI 进程同时提供 OpenAI 兼容 API 与这份管理界面，只监听 127.0.0.1。',
      'status.installedDetecting': 'OpenCode 已安装 · 检测中…',
      'status.serveDetecting': 'serve 运行中 · 检测中…',
      'status.gatewayDetecting': '网关运行中 · 检测中…',
      'status.installedWithVersion': 'OpenCode 已安装 · v{version}',
      'status.installed': 'OpenCode 已安装',
      'status.notInstalled': 'OpenCode 未安装',
      'status.serveRunning': 'serve 运行中 · 127.0.0.1:{port}',
      'status.serveStopped': 'serve 未运行',
      'status.serveUnavailable': 'serve 不可用',
      'status.gatewayRunning': '网关运行中 · 127.0.0.1:{port}',
      'status.gatewayDisconnected': '网关未连接',
      'hero.metaLoading': '正在读取本机状态…',
      'hero.statusLabel': '运行状态',
      'hero.meta': 'API: {api} · 免费模型 {count} 个 · {instance}',
      'hero.gatewayDisconnected': '网关未连接',
      'hero.instanceManaged': '受管实例',
      'hero.instanceExternal': '复用外部实例',
      'hero.instanceStopped': 'OpenCode 未运行',
      'hero.instanceUnknown': 'OpenCode 状态未知',
      'limit.title': '功能边界',
      'limit.body': '本工具只处理 OpenCode 的免费聊天 LLM：不支持工具调用透传（tools / functions）与多模态输入，也不提供 /v1/responses、/v1/messages。',
      'quota.title': '限额提示',
      'quota.message': 'OpenCode 免费模型每日有限额；如果达到限额，可以使用代理更换 IP（OpenCode 限额不看账号，看 IP）。',
      'quota.author': '作者',
      'quota.repo': '仓库',
      'control.title': 'OpenCode 控制',
      'control.descLoading': '正在读取状态…',
      'control.modeManaged': '本程序管理',
      'control.modeExternal': '复用外部实例',
      'control.modeStopped': '未运行',
      'control.modeUnknown': '状态未知',
      'control.descUnreachable': '无法连接本地网关。请确认 app.py 仍在运行，然后刷新页面。',
      'control.descNotInstalled': '未检测到 OpenCode。请先安装 OpenCode（桌面版或 CLI），并完成 opencode auth login。',
      'control.descManaged': '由本程序启动并管理（127.0.0.1:{port}，PID {pid}）。退出本程序时会自动清理这个子进程。',
      'control.descExternal': '正在复用已有 OpenCode 实例（127.0.0.1:{port}，版本 {version}）。它不是本程序启动的，停止和重启已禁用，避免误杀。',
      'control.descStopped': 'OpenCode 当前未运行。点击“启动”后会优先复用已有实例；没有可用实例时，会在 127.0.0.1:{port} 启动（端口占用则自动换空闲端口）。',
      'control.hintBusy': '正在处理，请稍候…',
      'control.hintNotInstalled': '启动按钮不可用：请先安装 OpenCode。',
      'control.hintExternal': '外部实例：停止 / 重启不可用，请在 OpenCode 客户端中操作。',
      'control.hintManaged': '可停止或重启由本程序启动的 OpenCode；关闭本程序时也会自动清理。',
      'control.hintStopped': '启动后会等待 OpenCode 就绪（最长约 20 秒）；若已有实例会直接复用。',
      'control.hintUnreachable': '网关恢复后，状态会自动更新。',
      'buttons.start': '启动',
      'buttons.stop': '停止',
      'buttons.restart': '重启',
      'access.title': '接入信息',
      'access.gatewayPill': '网关 :{port}',
      'access.baseUrl': 'Base URL',
      'access.copyKey': '复制主 API Key',
      'access.copyBase': '复制 Base URL',
      'access.headerPrefix': '请求头使用 ',
      'access.headerSuffix': '。',
      'access.keyLoadFailed': '读取失败，请刷新重试',
      'keys.primary': '主 API Key（固定）',
      'keys.extraTitle': '附加 Key',
      'keys.count': '共 {count} 个',
      'keys.empty': '暂无附加 Key。主 Key 固定可用，也可以添加随机或自定义 Key。',
      'keys.addRandom': '添加随机 Key',
      'keys.addCustom': '添加自定义 Key',
      'keys.copyExtra': '复制这个 Key',
      'keys.deleteExtra': '删除这个 Key',
      'keys.customTitle': '添加自定义 Key',
      'keys.customDesc': '输入 6–200 个字符的自定义 API Key，不能包含空格。添加后立即生效。',
      'keys.customLabel': '自定义 Key',
      'keys.customConfirm': '添加',
      'keys.customEmpty': '请输入自定义 API Key。',
      'keys.customLength': '自定义 API Key 长度必须在 6–200 个字符之间。',
      'keys.customWhitespace': '自定义 API Key 不能包含空格或控制字符。',
      'keys.duplicate': '该 API Key 已存在。',
      'keys.addedRandom': '已添加随机 API Key。',
      'keys.addedCustom': '已添加自定义 API Key。',
      'keys.deleteTitle': '删除这个 Key？',
      'keys.deleteBody': '删除后，使用该 Key 的客户端会立即收到 401。',
      'keys.deleteConfirm': '删除',
      'keys.deleted': '已删除该 API Key；使用它的客户端会立即收到 401。',
      'settings.title': '设置',
      'settings.stateSynced': '已同步',
      'settings.stateUnsaved': '未保存',
      'settings.gatewayPort': '网关端口',
      'settings.opencodePort': 'OpenCode 端口',
      'settings.timeout': '请求超时（秒）',
      'settings.autoStart': '自动启动 OpenCode',
      'settings.autoStartDesc': '启动本程序时，如无可用实例则自动拉起',
      'settings.save': '保存设置',
      'settings.saving': '保存中…',
      'settings.hintDefault': '端口修改需重启本程序后生效；OpenCode 端口在下次启动/重启 OpenCode 时使用。',
      'settings.hintRestartGateway': '网关端口已改为 {configPort}，重启本程序后生效（当前仍为 {runningPort}）。',
      'settings.saved': '设置已保存。',
      'settings.savedGatewayRestart': '设置已保存。网关端口将在重启本程序后变为 {port}。',
      'settings.savedOpenCodeRestart': '设置已保存。OpenCode 端口将在下次重启 OpenCode 时生效。',
      'settings.portGatewayInvalid': '网关端口必须是 1–65535 之间的整数。',
      'settings.portOpencodeInvalid': 'OpenCode 端口必须是 1–65535 之间的整数。',
      'settings.portsSame': '网关端口和 OpenCode 端口不能相同。',
      'settings.timeoutInvalid': '请求超时必须是 10–3600 之间的整数（秒）。',
      'models.title': '免费模型列表',
      'models.count': '{count} 个',
      'models.refresh': '刷新免费模型',
      'models.desc': '只列出 OpenCode 中识别为免费的聊天模型，按发布时间从新到旧排列。每个模型会标出可用的思考强度；点击模型可更新下方客户端配置。',
      'models.listLabel': '免费模型列表',
      'models.loading': '加载中…',
      'models.emptyStopped': 'OpenCode 未运行。启动后这里会显示可用的免费聊天模型。',
      'models.emptyNone': '暂无免费模型。请确认已执行 opencode auth login，并能在 OpenCode 中看到免费模型。',
      'models.titleAttr': '点击选择此模型',
      'models.badgeFree': '免费',
      'models.context': '{value} 上下文',
      'models.refreshed': '已刷新，共 {count} 个免费模型。',
      'models.notReady': 'OpenCode 未就绪，暂无免费模型。',
      'models.testButton': '测试模型可用性',
      'models.testing': '测试中…',
      'models.testOk': '可用 · {seconds}s',
      'models.testFail': '不可用',
      'models.testingToast': '正在测试 {count} 个免费模型的可用性…',
      'models.testDone': '测试完成：{available} 个可用，{unavailable} 个不可用。',
      'models.testEmpty': '当前没有可测试的免费模型。',
      'models.effortLabel': '思考强度：',
      'models.effortNone': '仅默认',
      'snippets.title': '客户端配置片段',
      'snippets.noModel': '未选择模型',
      'snippets.tabsLabel': '客户端类型',
      'snippets.copy': '复制片段',
      'snippets.hintNoModel': '请先从模型列表选择一个模型，这里会自动替换 model id。',
      'snippets.currentModel': '当前模型：{model}。点击模型列表中的其他模型可切换，配置片段会自动更新。',
      'snippets.currentModelEffort': '当前模型：{model}，思考强度：{effort}。点击模型或思考强度可切换，配置片段会自动更新。',
      'snippets.copyBlocked': '请先从模型列表选择一个模型，再复制配置片段。',
      'snippets.clineComment': '# Cline（OpenAI Compatible）',
      'snippets.clineToolHint': '# 提示：本工具只处理免费聊天 LLM，不支持工具调用透传；Cline 的读写文件 / 执行命令等工具能力不可用。',
      'snippets.reasoningComment': '# 思考强度：{effort}（OpenAI 兼容客户端可在请求中传 reasoning_effort）',
      'snippets.continueReasoningComment': '# 思考强度：{effort}（Continue 是否发送 reasoning_effort 取决于其版本）',
      'snippets.sdkSampleSystem': '你是一个简洁的中文助手。',
      'snippets.sdkSampleUser': '你好，请介绍一下你自己。',
      'snippets.copyLabel': '配置片段',
      'effort.label': '思考强度',
      'effort.auto': '默认',
      'effort.none': '关闭',
      'effort.minimal': '极低',
      'effort.low': '低',
      'effort.medium': '中',
      'effort.high': '高',
      'effort.xhigh': '极高',
      'effort.max': '最高',
      'effort.default': '默认',
      'effort.noneAvailable': '该模型没有可选思考强度档位，将使用默认设置。',
      'effort.autoTitle': '使用 OpenCode 默认档位',
      'effort.variantTitle': 'OpenCode 模型变体：{effort}',
      'logs.title': '实时日志',
      'logs.liveConnecting': '连接中…',
      'logs.autoScroll': '自动滚动',
      'logs.clear': '清空显示',
      'logs.empty': '暂无日志。',
      'logs.live': '实时',
      'logs.reconnecting': '重连中…',
      'logs.clearToast': '日志显示已清空（服务器仍保留最近 500 条）。',
      'footer.left': 'opencodefree2api · 仅处理 OpenCode 免费聊天 LLM',
      'footer.right': '仅监听 127.0.0.1 · 日志保留最近 500 条 · 配置保存在 config.json',
      'dialog.cancel': '取消',
      'errors.gatewayUnreachable': '无法连接本地网关，请确认 app.py 仍在运行，然后刷新页面。',
      'errors.requestFailed': '请求失败（HTTP {status}）',
      'errors.copyNotAllowed': '浏览器不允许写入剪贴板',
      'errors.copyFailed': '复制失败：{message}',
      'errors.apiKeyNotLoaded': 'API Key 尚未加载，请稍后重试。',
      'errors.configNotLoaded': '配置尚未加载，请稍后重试。',
      'errors.initFailed': '初始化失败：{message}',
      'errors.partialInit': '部分初始化失败：{message}',
      'errors.refreshFailed': '刷新失败：无法连接本地网关。',
      'toast.copied': '{label}已复制到剪贴板。',
      'toast.statusRefreshed': '状态与免费模型列表已刷新。',
      'copy.apiKey': '主 API Key ',
      'copy.baseUrl': 'Base URL ',
      'copy.snippet': '配置片段',
      'copy.extraKey': 'API Key ',
      'actions.starting': '正在启动 OpenCode，最长等待约 20 秒…',
      'actions.stopping': '正在停止由本程序启动的 OpenCode…',
      'actions.restarting': '正在重启 OpenCode…',
      'actions.processing': '正在处理…',
      'actions.startDone': 'OpenCode 已启动并就绪。',
      'actions.alreadyRunning': 'OpenCode 已在运行。',
      'actions.reusedExternal': '已复用已有的 OpenCode 实例。',
      'actions.stopDone': '已停止由本程序启动的 OpenCode。',
      'actions.restarted': 'OpenCode 已重启。',
    },
    'zh-TW': {
      'meta.title': 'opencodefree2api · 本機免費模型閘道',
      'app.subtitle': '本機免費模型閘道',
      'loading.connecting': '正在連線本機閘道…',
      'common.loading': '載入中…',
      'topbar.language': '切換語言',
      'topbar.refresh': '重新整理狀態與模型',
      'topbar.themeToDark': '切換至深色模式',
      'topbar.themeToLight': '切換至淺色模式',
      'hero.title': '把 OpenCode 的免費模型，接入你的工作流程。',
      'hero.support': '僅暴露 OpenCode 中可用的免費聊天 LLM。同一個 FastAPI 程序同時提供 OpenAI 相容 API 與這份管理介面，只監聽 127.0.0.1。',
      'status.installedDetecting': 'OpenCode 已安裝 · 偵測中…',
      'status.serveDetecting': 'serve 執行中 · 偵測中…',
      'status.gatewayDetecting': '閘道執行中 · 偵測中…',
      'status.installedWithVersion': 'OpenCode 已安裝 · v{version}',
      'status.installed': 'OpenCode 已安裝',
      'status.notInstalled': 'OpenCode 未安裝',
      'status.serveRunning': 'serve 執行中 · 127.0.0.1:{port}',
      'status.serveStopped': 'serve 未執行',
      'status.serveUnavailable': 'serve 無法使用',
      'status.gatewayRunning': '閘道執行中 · 127.0.0.1:{port}',
      'status.gatewayDisconnected': '閘道未連線',
      'hero.metaLoading': '正在讀取本機狀態…',
      'hero.statusLabel': '執行狀態',
      'hero.meta': 'API: {api} · 免費模型 {count} 個 · {instance}',
      'hero.gatewayDisconnected': '閘道未連線',
      'hero.instanceManaged': '受管實例',
      'hero.instanceExternal': '重用外部實例',
      'hero.instanceStopped': 'OpenCode 未執行',
      'hero.instanceUnknown': 'OpenCode 狀態未知',
      'limit.title': '功能邊界',
      'limit.body': '本工具只處理 OpenCode 的免費聊天 LLM：不支援工具呼叫透傳（tools / functions）與多模態輸入，也不提供 /v1/responses、/v1/messages。',
      'quota.title': '限額提示',
      'quota.message': 'OpenCode 免費模型每日有限額；如果達到限額，可以使用代理更換 IP（OpenCode 限額不看帳號，看 IP）。',
      'quota.author': '作者',
      'quota.repo': '倉庫',
      'control.title': 'OpenCode 控制',
      'control.descLoading': '正在讀取狀態…',
      'control.modeManaged': '本程式管理',
      'control.modeExternal': '重用外部實例',
      'control.modeStopped': '未執行',
      'control.modeUnknown': '狀態未知',
      'control.descUnreachable': '無法連線本機閘道。請確認 app.py 仍在執行，然後重新整理頁面。',
      'control.descNotInstalled': '未偵測到 OpenCode。請先安裝 OpenCode（桌面版或 CLI），並完成 opencode auth login。',
      'control.descManaged': '由本程式啟動並管理（127.0.0.1:{port}，PID {pid}）。結束本程式時會自動清理這個子程序。',
      'control.descExternal': '正在重用已有 OpenCode 實例（127.0.0.1:{port}，版本 {version}）。它不是本程式啟動的，停止和重新啟動已停用，避免誤關。',
      'control.descStopped': 'OpenCode 目前未執行。點擊「啟動」後會優先重用已有實例；沒有可用實例時，會在 127.0.0.1:{port} 啟動（連接埠占用則自動改用空閒連接埠）。',
      'control.hintBusy': '正在處理，請稍候…',
      'control.hintNotInstalled': '啟動按鈕不可用：請先安裝 OpenCode。',
      'control.hintExternal': '外部實例：停止 / 重新啟動不可用，請在 OpenCode 用戶端中操作。',
      'control.hintManaged': '可停止或重新啟動由本程式啟動的 OpenCode；關閉本程式時也會自動清理。',
      'control.hintStopped': '啟動後會等待 OpenCode 就緒（最長約 20 秒）；若已有實例會直接重用。',
      'control.hintUnreachable': '閘道恢復後，狀態會自動更新。',
      'buttons.start': '啟動',
      'buttons.stop': '停止',
      'buttons.restart': '重新啟動',
      'access.title': '連線資訊',
      'access.gatewayPill': '閘道 :{port}',
      'access.baseUrl': 'Base URL',
      'access.copyKey': '複製主 API Key',
      'access.copyBase': '複製 Base URL',
      'access.headerPrefix': '請求標頭使用 ',
      'access.headerSuffix': '。',
      'access.keyLoadFailed': '讀取失敗，請重新整理重試',
      'keys.primary': '主 API Key（固定）',
      'keys.extraTitle': '附加 Key',
      'keys.count': '共 {count} 個',
      'keys.empty': '尚無附加 Key。主 Key 固定可用，也可以新增隨機或自訂 Key。',
      'keys.addRandom': '新增隨機 Key',
      'keys.addCustom': '新增自訂 Key',
      'keys.copyExtra': '複製這個 Key',
      'keys.deleteExtra': '刪除這個 Key',
      'keys.customTitle': '新增自訂 Key',
      'keys.customDesc': '輸入 6–200 個字元的自訂 API Key，不能包含空格。新增後立即生效。',
      'keys.customLabel': '自訂 Key',
      'keys.customConfirm': '新增',
      'keys.customEmpty': '請輸入自訂 API Key。',
      'keys.customLength': '自訂 API Key 長度必須在 6–200 個字元之間。',
      'keys.customWhitespace': '自訂 API Key 不能包含空格或控制字元。',
      'keys.duplicate': '該 API Key 已存在。',
      'keys.addedRandom': '已新增隨機 API Key。',
      'keys.addedCustom': '已新增自訂 API Key。',
      'keys.deleteTitle': '刪除這個 Key？',
      'keys.deleteBody': '刪除後，使用該 Key 的用戶端會立即收到 401。',
      'keys.deleteConfirm': '刪除',
      'keys.deleted': '已刪除該 API Key；使用它的用戶端會立即收到 401。',
      'settings.title': '設定',
      'settings.stateSynced': '已同步',
      'settings.stateUnsaved': '未儲存',
      'settings.gatewayPort': '閘道連接埠',
      'settings.opencodePort': 'OpenCode 連接埠',
      'settings.timeout': '請求逾時（秒）',
      'settings.autoStart': '自動啟動 OpenCode',
      'settings.autoStartDesc': '啟動本程式時，如無可用實例則自動啟動',
      'settings.save': '儲存設定',
      'settings.saving': '儲存中…',
      'settings.hintDefault': '連接埠修改需重新啟動本程式後生效；OpenCode 連接埠在下次啟動/重新啟動 OpenCode 時使用。',
      'settings.hintRestartGateway': '閘道連接埠已改為 {configPort}，重新啟動本程式後生效（目前仍為 {runningPort}）。',
      'settings.saved': '設定已儲存。',
      'settings.savedGatewayRestart': '設定已儲存。閘道連接埠將在重新啟動本程式後變為 {port}。',
      'settings.savedOpenCodeRestart': '設定已儲存。OpenCode 連接埠將在下次重新啟動 OpenCode 時生效。',
      'settings.portGatewayInvalid': '閘道連接埠必須是 1–65535 之間的整數。',
      'settings.portOpencodeInvalid': 'OpenCode 連接埠必須是 1–65535 之間的整數。',
      'settings.portsSame': '閘道連接埠和 OpenCode 連接埠不能相同。',
      'settings.timeoutInvalid': '請求逾時必須是 10–3600 之間的整數（秒）。',
      'models.title': '免費模型列表',
      'models.count': '{count} 個',
      'models.refresh': '重新整理免費模型',
      'models.desc': '只列出 OpenCode 中識別為免費的聊天模型，依發布時間從新到舊排列。每個模型會標出可用的思考強度；點擊模型可更新下方用戶端設定。',
      'models.listLabel': '免費模型列表',
      'models.loading': '載入中…',
      'models.emptyStopped': 'OpenCode 未執行。啟動後這裡會顯示可用的免費聊天模型。',
      'models.emptyNone': '暫無免費模型。請確認已執行 opencode auth login，並能在 OpenCode 中看到免費模型。',
      'models.titleAttr': '點擊選擇此模型',
      'models.badgeFree': '免費',
      'models.context': '{value} 上下文',
      'models.refreshed': '已重新整理，共 {count} 個免費模型。',
      'models.notReady': 'OpenCode 尚未就緒，暫無免費模型。',
      'models.testButton': '測試模型可用性',
      'models.testing': '測試中…',
      'models.testOk': '可用 · {seconds}s',
      'models.testFail': '不可用',
      'models.testingToast': '正在測試 {count} 個免費模型的可用性…',
      'models.testDone': '測試完成：{available} 個可用，{unavailable} 個不可用。',
      'models.testEmpty': '目前沒有可測試的免費模型。',
      'models.effortLabel': '思考強度：',
      'models.effortNone': '僅預設',
      'snippets.title': '用戶端設定片段',
      'snippets.noModel': '未選擇模型',
      'snippets.tabsLabel': '用戶端類型',
      'snippets.copy': '複製片段',
      'snippets.hintNoModel': '請先從模型列表選擇一個模型，這裡會自動替換 model id。',
      'snippets.currentModel': '目前模型：{model}。點擊模型列表中的其他模型可切換，設定片段會自動更新。',
      'snippets.currentModelEffort': '目前模型：{model}，思考強度：{effort}。點擊模型或思考強度可切換，設定片段會自動更新。',
      'snippets.copyBlocked': '請先從模型列表選擇一個模型，再複製設定片段。',
      'snippets.clineComment': '# Cline（OpenAI Compatible）',
      'snippets.clineToolHint': '# 提示：本工具只處理免費聊天 LLM，不支援工具呼叫透傳；Cline 的讀寫檔案 / 執行命令等工具能力不可用。',
      'snippets.reasoningComment': '# 思考強度：{effort}（OpenAI 相容用戶端可在請求中傳 reasoning_effort）',
      'snippets.continueReasoningComment': '# 思考強度：{effort}（Continue 是否傳送 reasoning_effort 取決於其版本）',
      'snippets.sdkSampleSystem': '你是一個簡潔的中文助手。',
      'snippets.sdkSampleUser': '你好，請介紹一下你自己。',
      'snippets.copyLabel': '設定片段',
      'effort.label': '思考強度',
      'effort.auto': '預設',
      'effort.none': '關閉',
      'effort.minimal': '極低',
      'effort.low': '低',
      'effort.medium': '中',
      'effort.high': '高',
      'effort.xhigh': '極高',
      'effort.max': '最高',
      'effort.default': '預設',
      'effort.noneAvailable': '該模型沒有可選思考強度檔位，將使用預設設定。',
      'effort.autoTitle': '使用 OpenCode 預設檔位',
      'effort.variantTitle': 'OpenCode 模型變體：{effort}',
      'logs.title': '即時日誌',
      'logs.liveConnecting': '連線中…',
      'logs.autoScroll': '自動捲動',
      'logs.clear': '清除顯示',
      'logs.empty': '暫無日誌。',
      'logs.live': '即時',
      'logs.reconnecting': '重新連線中…',
      'logs.clearToast': '日誌顯示已清除（伺服器仍保留最近 500 筆）。',
      'footer.left': 'opencodefree2api · 僅處理 OpenCode 免費聊天 LLM',
      'footer.right': '僅監聽 127.0.0.1 · 日誌保留最近 500 筆 · 設定儲存在 config.json',
      'dialog.cancel': '取消',
      'errors.gatewayUnreachable': '無法連線本機閘道，請確認 app.py 仍在執行，然後重新整理頁面。',
      'errors.requestFailed': '請求失敗（HTTP {status}）',
      'errors.copyNotAllowed': '瀏覽器不允許寫入剪貼簿',
      'errors.copyFailed': '複製失敗：{message}',
      'errors.apiKeyNotLoaded': 'API Key 尚未載入，請稍後重試。',
      'errors.configNotLoaded': '設定尚未載入，請稍後重試。',
      'errors.initFailed': '初始化失敗：{message}',
      'errors.partialInit': '部分初始化失敗：{message}',
      'errors.refreshFailed': '重新整理失敗：無法連線本機閘道。',
      'toast.copied': '{label}已複製到剪貼簿。',
      'toast.statusRefreshed': '狀態與免費模型列表已重新整理。',
      'copy.apiKey': '主 API Key ',
      'copy.baseUrl': 'Base URL ',
      'copy.snippet': '設定片段',
      'copy.extraKey': 'API Key ',
      'actions.starting': '正在啟動 OpenCode，最長等待約 20 秒…',
      'actions.stopping': '正在停止由本程式啟動的 OpenCode…',
      'actions.restarting': '正在重新啟動 OpenCode…',
      'actions.processing': '正在處理…',
      'actions.startDone': 'OpenCode 已啟動並就緒。',
      'actions.alreadyRunning': 'OpenCode 已在執行。',
      'actions.reusedExternal': '已重用已有的 OpenCode 實例。',
      'actions.stopDone': '已停止由本程式啟動的 OpenCode。',
      'actions.restarted': 'OpenCode 已重新啟動。',
    },
    en: {
      'meta.title': 'opencodefree2api · Local free model gateway',
      'app.subtitle': 'Local free model gateway',
      'loading.connecting': 'Connecting to the local gateway…',
      'common.loading': 'Loading…',
      'topbar.language': 'Change language',
      'topbar.refresh': 'Refresh status and models',
      'topbar.themeToDark': 'Switch to dark mode',
      'topbar.themeToLight': 'Switch to light mode',
      'hero.title': "Bring OpenCode's free models into your workflow.",
      'hero.support': 'Exposes only the free chat LLMs available in OpenCode. One FastAPI process serves both the OpenAI-compatible API and this admin UI, bound to 127.0.0.1 only.',
      'status.installedDetecting': 'OpenCode installed · checking…',
      'status.serveDetecting': 'serve running · checking…',
      'status.gatewayDetecting': 'Gateway running · checking…',
      'status.installedWithVersion': 'OpenCode installed · v{version}',
      'status.installed': 'OpenCode installed',
      'status.notInstalled': 'OpenCode not installed',
      'status.serveRunning': 'serve running · 127.0.0.1:{port}',
      'status.serveStopped': 'serve not running',
      'status.serveUnavailable': 'serve unavailable',
      'status.gatewayRunning': 'Gateway running · 127.0.0.1:{port}',
      'status.gatewayDisconnected': 'Gateway disconnected',
      'hero.metaLoading': 'Reading local status…',
      'hero.statusLabel': 'Runtime status',
      'hero.meta': 'API: {api} · {count} free models · {instance}',
      'hero.gatewayDisconnected': 'Gateway disconnected',
      'hero.instanceManaged': 'managed instance',
      'hero.instanceExternal': 'reusing external instance',
      'hero.instanceStopped': 'OpenCode not running',
      'hero.instanceUnknown': 'OpenCode status unknown',
      'limit.title': 'Scope',
      'limit.body': 'This tool handles only free chat LLMs from OpenCode: tool pass-through (tools / functions) and multimodal input are not supported, and /v1/responses and /v1/messages are not provided.',
      'quota.title': 'Quota notice',
      'quota.message': 'OpenCode free models have a daily quota. If you hit the limit, use a proxy to change your IP. OpenCode limits are IP-based, not account-based.',
      'quota.author': 'Author',
      'quota.repo': 'Repository',
      'control.title': 'OpenCode control',
      'control.descLoading': 'Reading status…',
      'control.modeManaged': 'Managed here',
      'control.modeExternal': 'External instance',
      'control.modeStopped': 'Not running',
      'control.modeUnknown': 'Status unknown',
      'control.descUnreachable': 'Cannot reach the local gateway. Make sure app.py is still running, then refresh the page.',
      'control.descNotInstalled': 'OpenCode was not found. Install OpenCode (desktop or CLI) and run opencode auth login first.',
      'control.descManaged': 'Started and managed by this app (127.0.0.1:{port}, PID {pid}). This child process is cleaned up when the app exits.',
      'control.descExternal': 'Reusing an existing OpenCode instance (127.0.0.1:{port}, version {version}). It was not started by this app, so stop and restart are disabled to avoid killing it.',
      'control.descStopped': 'OpenCode is not running. “Start” reuses an existing instance when possible; otherwise it starts one on 127.0.0.1:{port} (or the next free port if that port is taken).',
      'control.hintBusy': 'Working, please wait…',
      'control.hintNotInstalled': 'Start is unavailable: install OpenCode first.',
      'control.hintExternal': 'External instance: stop / restart are unavailable. Use your OpenCode client instead.',
      'control.hintManaged': 'You can stop or restart the OpenCode instance started by this app; it is also cleaned up when the app exits.',
      'control.hintStopped': 'Starting waits up to about 20 seconds for OpenCode to become ready; an existing instance is reused directly.',
      'control.hintUnreachable': 'Status will update automatically when the gateway is back.',
      'buttons.start': 'Start',
      'buttons.stop': 'Stop',
      'buttons.restart': 'Restart',
      'access.title': 'Connection',
      'access.gatewayPill': 'Gateway :{port}',
      'access.baseUrl': 'Base URL',
      'access.copyKey': 'Copy primary API key',
      'access.copyBase': 'Copy Base URL',
      'access.headerPrefix': 'Send ',
      'access.headerSuffix': ' in the request header.',
      'access.keyLoadFailed': 'Failed to load. Refresh and try again.',
      'keys.primary': 'Primary API key (fixed)',
      'keys.extraTitle': 'Additional keys',
      'keys.count': '{count} total',
      'keys.empty': 'No additional keys yet. The primary key is always available; add a random or custom key if you need one.',
      'keys.addRandom': 'Add random key',
      'keys.addCustom': 'Add custom key',
      'keys.copyExtra': 'Copy this key',
      'keys.deleteExtra': 'Delete this key',
      'keys.customTitle': 'Add custom key',
      'keys.customDesc': 'Enter a custom API key of 6–200 characters with no spaces. It takes effect immediately.',
      'keys.customLabel': 'Custom key',
      'keys.customConfirm': 'Add',
      'keys.customEmpty': 'Enter a custom API key.',
      'keys.customLength': 'A custom API key must be 6–200 characters long.',
      'keys.customWhitespace': 'A custom API key cannot contain spaces or control characters.',
      'keys.duplicate': 'That API key already exists.',
      'keys.addedRandom': 'Random API key added.',
      'keys.addedCustom': 'Custom API key added.',
      'keys.deleteTitle': 'Delete this key?',
      'keys.deleteBody': 'Clients using this key will immediately start receiving 401.',
      'keys.deleteConfirm': 'Delete',
      'keys.deleted': 'API key deleted. Clients using it will immediately receive 401.',
      'settings.title': 'Settings',
      'settings.stateSynced': 'Saved',
      'settings.stateUnsaved': 'Unsaved',
      'settings.gatewayPort': 'Gateway port',
      'settings.opencodePort': 'OpenCode port',
      'settings.timeout': 'Request timeout (s)',
      'settings.autoStart': 'Start OpenCode automatically',
      'settings.autoStartDesc': 'Start it on launch when no usable instance exists',
      'settings.save': 'Save settings',
      'settings.saving': 'Saving…',
      'settings.hintDefault': 'Port changes take effect after restarting this app; the OpenCode port is used the next time OpenCode starts or restarts.',
      'settings.hintRestartGateway': 'Gateway port is set to {configPort}; restart this app to apply it (currently still {runningPort}).',
      'settings.saved': 'Settings saved.',
      'settings.savedGatewayRestart': 'Settings saved. The gateway port will become {port} after you restart this app.',
      'settings.savedOpenCodeRestart': 'Settings saved. The OpenCode port will be used the next time OpenCode restarts.',
      'settings.portGatewayInvalid': 'Gateway port must be an integer from 1 to 65535.',
      'settings.portOpencodeInvalid': 'OpenCode port must be an integer from 1 to 65535.',
      'settings.portsSame': 'Gateway port and OpenCode port must be different.',
      'settings.timeoutInvalid': 'Request timeout must be an integer from 10 to 3600 seconds.',
      'models.title': 'Free model list',
      'models.count': '{count}',
      'models.refresh': 'Refresh free models',
      'models.desc': 'Lists only chat models recognized as free in OpenCode, newest first. Each model shows its available reasoning effort levels; select a model to update the client snippets below.',
      'models.listLabel': 'Free model list',
      'models.loading': 'Loading…',
      'models.emptyStopped': 'OpenCode is not running. Available free chat models will appear here after it starts.',
      'models.emptyNone': 'No free models found. Make sure opencode auth login is complete and free models are visible in OpenCode.',
      'models.titleAttr': 'Select this model',
      'models.badgeFree': 'Free',
      'models.context': '{value} context',
      'models.refreshed': 'Refreshed: {count} free models.',
      'models.notReady': 'OpenCode is not ready; no free models available.',
      'models.testButton': 'Test model availability',
      'models.testing': 'Testing…',
      'models.testOk': 'Available · {seconds}s',
      'models.testFail': 'Unavailable',
      'models.testingToast': 'Testing availability of {count} free models…',
      'models.testDone': 'Test complete: {available} available, {unavailable} unavailable.',
      'models.testEmpty': 'There are no free models to test.',
      'models.effortLabel': 'Reasoning effort: ',
      'models.effortNone': 'Default only',
      'snippets.title': 'Client snippets',
      'snippets.noModel': 'No model selected',
      'snippets.tabsLabel': 'Client type',
      'snippets.copy': 'Copy snippet',
      'snippets.hintNoModel': 'Select a model in the list and the model id here will update automatically.',
      'snippets.currentModel': 'Current model: {model}. Select another model in the list to update the snippet.',
      'snippets.currentModelEffort': 'Current model: {model}; reasoning effort: {effort}. Change the model or effort to update the snippet.',
      'snippets.copyBlocked': 'Select a model from the list before copying the snippet.',
      'snippets.clineComment': '# Cline (OpenAI Compatible)',
      'snippets.clineToolHint': '# Note: this tool handles free chat LLMs only and does not pass tools through; Cline file editing and command tools will not work.',
      'snippets.reasoningComment': '# Reasoning effort: {effort} (OpenAI-compatible clients can send reasoning_effort in the request)',
      'snippets.continueReasoningComment': '# Reasoning effort: {effort} (whether Continue sends reasoning_effort depends on its version)',
      'snippets.sdkSampleSystem': 'You are a concise assistant.',
      'snippets.sdkSampleUser': 'Hello, please introduce yourself.',
      'snippets.copyLabel': 'Snippet',
      'effort.label': 'Reasoning effort',
      'effort.auto': 'Default',
      'effort.none': 'Off',
      'effort.minimal': 'Minimal',
      'effort.low': 'Low',
      'effort.medium': 'Medium',
      'effort.high': 'High',
      'effort.xhigh': 'Extra high',
      'effort.max': 'Max',
      'effort.default': 'Default',
      'effort.noneAvailable': 'This model has no selectable reasoning effort levels; the default setting will be used.',
      'effort.autoTitle': 'Use the OpenCode default variant',
      'effort.variantTitle': 'OpenCode model variant: {effort}',
      'logs.title': 'Live logs',
      'logs.liveConnecting': 'Connecting…',
      'logs.autoScroll': 'Auto-scroll',
      'logs.clear': 'Clear view',
      'logs.empty': 'No logs yet.',
      'logs.live': 'Live',
      'logs.reconnecting': 'Reconnecting…',
      'logs.clearToast': 'Log view cleared (the server still keeps the latest 500 entries).',
      'footer.left': 'opencodefree2api · Free chat LLMs from OpenCode only',
      'footer.right': 'Bound to 127.0.0.1 · last 500 logs kept · settings stored in config.json',
      'dialog.cancel': 'Cancel',
      'errors.gatewayUnreachable': 'Cannot reach the local gateway. Make sure app.py is still running, then refresh the page.',
      'errors.requestFailed': 'Request failed (HTTP {status})',
      'errors.copyNotAllowed': 'The browser blocked clipboard access',
      'errors.copyFailed': 'Copy failed: {message}',
      'errors.apiKeyNotLoaded': 'API key has not loaded yet. Try again shortly.',
      'errors.configNotLoaded': 'Settings have not loaded yet. Try again shortly.',
      'errors.initFailed': 'Initialization failed: {message}',
      'errors.partialInit': 'Partially failed to initialize: {message}',
      'errors.refreshFailed': 'Refresh failed: cannot reach the local gateway.',
      'toast.copied': '{label} copied to the clipboard.',
      'toast.statusRefreshed': 'Status and free model list refreshed.',
      'copy.apiKey': 'Primary API key ',
      'copy.baseUrl': 'Base URL ',
      'copy.snippet': 'Snippet ',
      'copy.extraKey': 'API key ',
      'actions.starting': 'Starting OpenCode; waiting up to about 20 seconds…',
      'actions.stopping': 'Stopping the OpenCode instance started by this app…',
      'actions.restarting': 'Restarting OpenCode…',
      'actions.processing': 'Working…',
      'actions.startDone': 'OpenCode is running and ready.',
      'actions.alreadyRunning': 'OpenCode is already running.',
      'actions.reusedExternal': 'Reusing the existing OpenCode instance.',
      'actions.stopDone': 'Stopped the OpenCode instance started by this app.',
      'actions.restarted': 'OpenCode restarted.',
    },
  };

  const state = {
    status: null,
    config: null,
    configError: false,
    models: [],
    modelsReady: false,
    modelsMessage: '',
    modelsLoading: false,
    modelsRequestId: 0,
    selectedModel: null,
    selectedEffort: 'auto',
    modelTests: new Map(),
    testingModels: false,
    activeTab: 'sdk',
    currentSnippet: '',
    logs: new Map(),
    logOrder: [],
    logSource: null,
    logOnline: false,
    pollBusy: false,
    busy: false,
    settingsDirty: false,
    locale: 'zh-CN',
    theme: 'light',
    pendingDeleteKey: null,
  };

  const $ = (id) => document.getElementById(id);

  // ------------------------------------------------------------------ 语言与主题

  function storageGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (_) {
      return null;
    }
  }

  function storageSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (_) {
      // 隐私模式等场景下 localStorage 不可用，不影响功能。
    }
  }

  function detectLocale() {
    const saved = storageGet(LOCALE_KEY);
    if (saved && I18N[saved]) return saved;
    const nav = String(navigator.language || 'zh-CN').toLowerCase();
    if (nav.startsWith('zh-tw') || nav.startsWith('zh-hk') || nav.startsWith('zh-mo') || nav.startsWith('zh-hant')) return 'zh-TW';
    if (nav.startsWith('zh')) return 'zh-CN';
    return 'en';
  }

  function detectTheme() {
    const saved = storageGet(THEME_KEY);
    if (saved === 'dark' || saved === 'light') return saved;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function t(key, vars = {}) {
    const dict = I18N[state.locale] || I18N['zh-CN'];
    let text = Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : I18N['zh-CN'][key];
    if (text === undefined) text = key;
    return String(text).replace(/\{(\w+)\}/g, (match, name) => (Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : match));
  }

  function applyStaticTranslations() {
    document.documentElement.lang = state.locale;
    document.title = t('meta.title');
    document.querySelectorAll('[data-i18n]').forEach((element) => {
      element.textContent = t(element.dataset.i18n);
    });
    document.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
      element.setAttribute('aria-label', t(element.dataset.i18nAriaLabel));
    });
    document.querySelectorAll('[data-i18n-title]').forEach((element) => {
      element.setAttribute('title', t(element.dataset.i18nTitle));
    });
  }

  function updateLanguageMenu() {
    document.querySelectorAll('#languageMenu .menu-item').forEach((button) => {
      button.setAttribute('aria-checked', button.dataset.locale === state.locale ? 'true' : 'false');
    });
  }

  function applyTheme(theme, persist = true) {
    state.theme = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.dataset.theme = state.theme;
    if (persist) storageSet(THEME_KEY, state.theme);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', state.theme === 'dark' ? '#1C1B1F' : '#FFFBFE');
    const use = $('themeIconUse');
    if (use) use.setAttribute('href', state.theme === 'dark' ? '#i-light-mode' : '#i-dark-mode');
    const button = $('btnTheme');
    if (button) {
      const label = t(state.theme === 'dark' ? 'topbar.themeToLight' : 'topbar.themeToDark');
      button.setAttribute('aria-label', label);
      button.setAttribute('title', label);
    }
  }

  function applyLocale(locale, persist = true) {
    state.locale = I18N[locale] ? locale : 'zh-CN';
    if (persist) storageSet(LOCALE_KEY, state.locale);
    applyStaticTranslations();
    updateLanguageMenu();
    // 静态文本应用后，重新渲染会被语言影响的动态区域。
    renderStatus();
    renderKeys();
    renderModels();
    renderEffortChips();
    renderSnippets();
    updateSettingsPill();
    renderSettingsHint();
    setLogStreamState(state.logOnline);
    if (state.logs.size === 0) emptyLogWindow();
    applyTheme(state.theme, false);
  }

  // ------------------------------------------------------------------ 通用工具

  function showToast(message, type = 'info', duration = 4200) {
    const stack = $('toastStack');
    if (!stack) return;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    stack.appendChild(toast);
    window.setTimeout(() => {
      toast.classList.add('out');
      window.setTimeout(() => toast.remove(), 260);
    }, duration);
  }

  async function fetchJson(url, options = {}) {
    let response;
    try {
      response = await fetch(url, { cache: 'no-store', ...options });
    } catch (_) {
      throw new Error(t('errors.gatewayUnreachable'));
    }
    let data = null;
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (_) {
        data = null;
      }
    }
    if (!response.ok) {
      let message = t('errors.requestFailed', { status: response.status });
      if (data) {
        if (typeof data.error === 'string') message = data.error;
        else if (data.error && typeof data.error.message === 'string') message = data.error.message;
        else if (typeof data.detail === 'string') message = data.detail;
      }
      const error = new Error(message);
      error.status = response.status;
      error.data = data;
      throw error;
    }
    return data;
  }

  async function copyText(text, label) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const area = document.createElement('textarea');
        area.value = text;
        area.setAttribute('readonly', '');
        area.style.position = 'fixed';
        area.style.top = '-1000px';
        area.style.opacity = '0';
        document.body.appendChild(area);
        area.focus();
        area.select();
        const ok = document.execCommand('copy');
        area.remove();
        if (!ok) throw new Error(t('errors.copyNotAllowed'));
      }
      showToast(t('toast.copied', { label }), 'success');
    } catch (error) {
      showToast(t('errors.copyFailed', { message: error.message || '—' }), 'error');
    }
  }

  function getBaseUrl() {
    const port = (state.status && state.status.gateway && state.status.gateway.port)
      || (state.config && state.config.gateway_port)
      || 6767;
    return `http://127.0.0.1:${port}/v1`;
  }

  function formatContext(value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number <= 0) return '';
    let size;
    if (number >= 1000000) {
      const millions = number / 1000000;
      size = `${Number.isInteger(millions) ? millions : millions.toFixed(1)}M`;
    } else if (number >= 1024) {
      size = `${Math.round(number / 1024)}K`;
    } else {
      size = String(number);
    }
    return t('models.context', { value: size });
  }

  function formatTime(value) {
    if (!value) return '';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '';
    return date.toTimeString().slice(0, 8);
  }

  function createSvgIcon(iconId, className = 'icon') {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', className);
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(SVG_NS, 'use');
    use.setAttribute('href', `#${iconId}`);
    svg.appendChild(use);
    return svg;
  }

  function makeIconButton(iconId, label, onClick) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'icon-button';
    button.setAttribute('aria-label', label);
    button.title = label;
    button.appendChild(createSvgIcon(iconId));
    button.addEventListener('click', onClick);
    return button;
  }

  // ------------------------------------------------------------------ 状态区

  function setChip(id, tone, text) {
    const chip = $(id);
    if (!chip) return;
    chip.classList.remove('pending', 'ok', 'warn', 'off');
    chip.classList.add(tone);
    const textNode = $(`${id}Text`);
    if (textNode) textNode.textContent = text;
  }

  function updateSettingsPill() {
    const pill = $('settingsState');
    if (!pill) return;
    pill.textContent = t(state.settingsDirty ? 'settings.stateUnsaved' : 'settings.stateSynced');
    pill.classList.toggle('external', state.settingsDirty);
  }

  function renderSettingsHint() {
    const hint = $('settingsHint');
    if (!hint) return;
    const configPort = state.config && state.config.gateway_port;
    const runningPort = state.status && state.status.gateway && state.status.gateway.port;
    if (configPort && runningPort && Number(configPort) !== Number(runningPort)) {
      hint.textContent = t('settings.hintRestartGateway', { configPort, runningPort });
    } else {
      hint.textContent = t('settings.hintDefault');
    }
  }

  function renderHeroMeta() {
    const node = $('heroMetaText');
    if (!node) return;
    const data = state.status;
    const oc = data && data.opencode;
    const gw = data && data.gateway;
    if (!gw) {
      node.textContent = t('hero.gatewayDisconnected');
      return;
    }
    let instanceKey = 'hero.instanceUnknown';
    if (oc) {
      if (oc.running) instanceKey = oc.managed ? 'hero.instanceManaged' : 'hero.instanceExternal';
      else instanceKey = 'hero.instanceStopped';
    }
    node.textContent = t('hero.meta', {
      api: getBaseUrl(),
      count: state.models.length,
      instance: t(instanceKey),
    });
  }

  function renderStatus() {
    const data = state.status;
    const oc = data && data.opencode;
    const gw = data && data.gateway;
    const versionBadge = $('appVersion');
    if (versionBadge && data && data.version) versionBadge.textContent = `v${data.version}`;
    const btnStart = $('btnStart');
    const btnStop = $('btnStop');
    const btnRestart = $('btnRestart');
    const modePill = $('modePill');
    const gatewayPill = $('gatewayPill');
    const baseNode = $('baseUrlValue');
    baseNode.textContent = getBaseUrl();

    if (!data || !oc) {
      setChip('chipInstalled', 'pending', t('status.installedDetecting'));
      setChip('chipServe', 'pending', t('status.serveDetecting'));
      setChip('chipGateway', 'off', t('status.gatewayDisconnected'));
      modePill.textContent = t('control.modeUnknown');
      modePill.className = 'assist-chip off';
      gatewayPill.textContent = t('status.gatewayDisconnected');
      gatewayPill.className = 'assist-chip off';
      $('controlDesc').textContent = t('control.descUnreachable');
      $('controlHint').textContent = t('control.hintUnreachable');
      btnStart.disabled = true;
      btnStop.disabled = true;
      btnRestart.disabled = true;
      $('btnRefreshModels').disabled = true;
      $('btnTestModels').disabled = true;
      renderSettingsHint();
      renderHeroMeta();
      return;
    }

    setChip('chipInstalled', oc.installed ? 'ok' : 'off', oc.installed
      ? (oc.version ? t('status.installedWithVersion', { version: oc.version }) : t('status.installed'))
      : t('status.notInstalled'));

    if (oc.running) {
      setChip('chipServe', 'ok', t('status.serveRunning', { port: oc.port }));
      modePill.textContent = t(oc.managed ? 'control.modeManaged' : 'control.modeExternal');
      modePill.className = `assist-chip ${oc.managed ? 'managed' : 'external'}`;
    } else {
      setChip('chipServe', oc.installed ? 'warn' : 'off', oc.installed ? t('status.serveStopped') : t('status.serveUnavailable'));
      modePill.textContent = t('control.modeStopped');
      modePill.className = 'assist-chip off';
    }

    if (gw && gw.running) {
      setChip('chipGateway', 'ok', t('status.gatewayRunning', { port: gw.port }));
      gatewayPill.textContent = t('access.gatewayPill', { port: gw.port });
      gatewayPill.className = 'assist-chip';
    } else {
      setChip('chipGateway', 'off', t('status.gatewayDisconnected'));
      gatewayPill.textContent = t('status.gatewayDisconnected');
      gatewayPill.className = 'assist-chip off';
    }

    if (!oc.installed) {
      $('controlDesc').textContent = t('control.descNotInstalled');
    } else if (oc.running && oc.managed) {
      $('controlDesc').textContent = t('control.descManaged', { port: oc.port, pid: oc.pid || '—' });
    } else if (oc.running) {
      $('controlDesc').textContent = t('control.descExternal', { port: oc.port, version: oc.version || '—' });
    } else {
      $('controlDesc').textContent = t('control.descStopped', { port: oc.configured_port });
    }

    if (state.busy) {
      $('controlHint').textContent = t('control.hintBusy');
    } else if (!oc.installed) {
      $('controlHint').textContent = t('control.hintNotInstalled');
    } else if (oc.running && !oc.managed) {
      $('controlHint').textContent = t('control.hintExternal');
    } else if (oc.running) {
      $('controlHint').textContent = t('control.hintManaged');
    } else {
      $('controlHint').textContent = t('control.hintStopped');
    }

    btnStart.disabled = state.busy || !oc.installed || oc.running;
    btnStop.disabled = state.busy || !oc.running || !oc.managed;
    btnRestart.disabled = state.busy || !oc.running || !oc.managed;
    $('btnRefreshModels').disabled = state.modelsLoading || !oc.running;
    $('btnTestModels').disabled = state.testingModels || state.modelsLoading || !oc.running || state.models.length === 0;
    renderSettingsHint();
    renderHeroMeta();
  }

  async function loadStatus(silent = false, rethrow = false) {
    if (state.pollBusy) return;
    state.pollBusy = true;
    try {
      const data = await fetchJson('/api/status');
      const previous = state.status;
      state.status = data;
      renderStatus();
      if (previous && previous.opencode.running !== data.opencode.running) {
        loadModels();
      }
    } catch (error) {
      if (!silent) {
        state.status = null;
        renderStatus();
      }
      if (rethrow) throw error;
    } finally {
      state.pollBusy = false;
    }
  }

  // ------------------------------------------------------------------ 配置、Key 与设置

  function renderConfigForm() {
    const cfg = state.config;
    if (!cfg) return;
    $('inputGatewayPort').value = cfg.gateway_port;
    $('inputOpencodePort').value = cfg.opencode_port;
    $('inputTimeout').value = cfg.request_timeout;
    $('inputAutoStart').checked = Boolean(cfg.auto_start);
    state.settingsDirty = false;
    updateSettingsPill();
    renderSettingsHint();
    $('baseUrlValue').textContent = getBaseUrl();
  }

  async function loadConfig() {
    try {
      state.config = await fetchJson('/api/config');
      state.configError = false;
      renderConfigForm();
      renderKeys();
      renderSnippets();
    } catch (error) {
      state.configError = true;
      renderKeys();
      throw error;
    }
  }

  function renderKeys() {
    const cfg = state.config;
    const keys = cfg && Array.isArray(cfg.api_keys) ? cfg.api_keys : [];
    const primary = (cfg && cfg.api_key) || '';
    $('apiKeyValue').textContent = primary || (state.configError ? t('access.keyLoadFailed') : t('common.loading'));
    $('keysCount').textContent = t('keys.count', { count: keys.length });

    const list = $('extraKeysList');
    list.replaceChildren();
    const extras = keys.filter((key) => key !== primary);
    if (extras.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'key-empty';
      empty.textContent = t('keys.empty');
      list.appendChild(empty);
      return;
    }
    extras.forEach((key) => {
      const item = document.createElement('div');
      item.className = 'key-item';
      const code = document.createElement('code');
      code.textContent = key;
      const copyButton = makeIconButton('i-copy', t('keys.copyExtra'), () => copyText(key, t('copy.extraKey')));
      const deleteButton = makeIconButton('i-delete', t('keys.deleteExtra'), () => openDeleteKeyDialog(key));
      item.append(code, copyButton, deleteButton);
      list.appendChild(item);
    });
  }

  function markSettingsDirty() {
    if (!state.config) return;
    state.settingsDirty = true;
    updateSettingsPill();
  }

  async function saveSettings(event) {
    event.preventDefault();
    if (!state.config) {
      showToast(t('errors.configNotLoaded'), 'error');
      return;
    }
    const gatewayPort = Number($('inputGatewayPort').value);
    const opencodePort = Number($('inputOpencodePort').value);
    const timeout = Number($('inputTimeout').value);
    const autoStart = $('inputAutoStart').checked;
    if (!Number.isInteger(gatewayPort) || gatewayPort < 1 || gatewayPort > 65535) {
      showToast(t('settings.portGatewayInvalid'), 'error');
      return;
    }
    if (!Number.isInteger(opencodePort) || opencodePort < 1 || opencodePort > 65535) {
      showToast(t('settings.portOpencodeInvalid'), 'error');
      return;
    }
    if (gatewayPort === opencodePort) {
      showToast(t('settings.portsSame'), 'error');
      return;
    }
    if (!Number.isInteger(timeout) || timeout < 10 || timeout > 3600) {
      showToast(t('settings.timeoutInvalid'), 'error');
      return;
    }
    const button = $('btnSaveSettings');
    const label = $('btnSaveSettingsText');
    const previous = state.config;
    button.disabled = true;
    label.textContent = t('settings.saving');
    try {
      const result = await fetchJson('/api/config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gateway_port: gatewayPort,
          opencode_port: opencodePort,
          auto_start: autoStart,
          request_timeout: timeout,
        }),
      });
      state.config = result.config;
      state.settingsDirty = false;
      renderConfigForm();
      renderKeys();
      const gatewayChanged = Number(previous.gateway_port) !== Number(result.config.gateway_port);
      const opencodeChanged = Number(previous.opencode_port) !== Number(result.config.opencode_port);
      let message = t('settings.saved');
      if (gatewayChanged) message = t('settings.savedGatewayRestart', { port: result.config.gateway_port });
      else if (opencodeChanged) message = t('settings.savedOpenCodeRestart');
      showToast(message, 'success', 5200);
      await loadStatus(true);
      renderSnippets();
    } catch (error) {
      showToast(error.message, 'error', 5200);
    } finally {
      button.disabled = false;
      label.textContent = t('settings.save');
    }
  }

  function showCustomKeyError(message) {
    const node = $('customKeyError');
    if (node) node.textContent = message || '';
  }

  function openCustomKeyDialog() {
    if (!state.config) {
      showToast(t('errors.configNotLoaded'), 'error');
      return;
    }
    const dialog = $('customKeyDialog');
    $('customKeyInput').value = '';
    showCustomKeyError('');
    if (dialog && typeof dialog.showModal === 'function') {
      dialog.showModal();
      window.setTimeout(() => $('customKeyInput').focus(), 40);
    }
  }

  function closeCustomKeyDialog() {
    const dialog = $('customKeyDialog');
    if (dialog && dialog.open) dialog.close();
  }

  async function addRandomKey() {
    if (!state.config) {
      showToast(t('errors.configNotLoaded'), 'error');
      return;
    }
    const button = $('btnAddRandomKey');
    button.disabled = true;
    try {
      const result = await fetchJson('/api/keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      });
      state.config = result.config;
      renderKeys();
      showToast(t('keys.addedRandom'), 'success', 4200);
    } catch (error) {
      showToast(error.message, 'error', 5200);
    } finally {
      button.disabled = false;
    }
  }

  async function submitCustomKey() {
    if (!state.config) {
      showCustomKeyError(t('errors.configNotLoaded'));
      return;
    }
    const input = $('customKeyInput');
    const value = input.value.trim();
    if (!value) {
      showCustomKeyError(t('keys.customEmpty'));
      input.focus();
      return;
    }
    if (value.length < 6 || value.length > 200) {
      showCustomKeyError(t('keys.customLength'));
      input.focus();
      return;
    }
    if (/[\s\u0000-\u001f\u007f]/.test(value)) {
      showCustomKeyError(t('keys.customWhitespace'));
      input.focus();
      return;
    }
    if ((state.config.api_keys || []).includes(value)) {
      showCustomKeyError(t('keys.duplicate'));
      input.focus();
      return;
    }
    const button = $('customKeyConfirm');
    button.disabled = true;
    try {
      const result = await fetchJson('/api/keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ custom_key: value }),
      });
      state.config = result.config;
      closeCustomKeyDialog();
      renderKeys();
      showToast(t('keys.addedCustom'), 'success', 4200);
    } catch (error) {
      showCustomKeyError(error.message);
    } finally {
      button.disabled = false;
    }
  }

  function openDeleteKeyDialog(key) {
    state.pendingDeleteKey = key;
    $('deleteKeyPreview').textContent = key;
    const dialog = $('confirmDeleteDialog');
    if (dialog && typeof dialog.showModal === 'function') dialog.showModal();
  }

  function closeDeleteKeyDialog() {
    state.pendingDeleteKey = null;
    const dialog = $('confirmDeleteDialog');
    if (dialog && dialog.open) dialog.close();
  }

  async function deletePendingKey() {
    const key = state.pendingDeleteKey;
    if (!key) return;
    const button = $('deleteKeyConfirm');
    button.disabled = true;
    try {
      const result = await fetchJson('/api/keys', {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: key }),
      });
      state.config = result.config;
      closeDeleteKeyDialog();
      renderKeys();
      showToast(t('keys.deleted'), 'success', 5000);
    } catch (error) {
      showToast(error.message, 'error', 5200);
    } finally {
      button.disabled = false;
    }
  }

  // ------------------------------------------------------------------ 模型列表与思考强度

  async function loadModels(options = {}) {
    const notify = Boolean(options.notify);
    const requestId = ++state.modelsRequestId;
    state.modelsLoading = true;
    renderStatus();
    try {
      const data = await fetchJson('/api/models');
      if (requestId !== state.modelsRequestId) return;
      // 后端已经只返回免费聊天模型，前端再过滤一次，确保不会展示付费模型。
      state.models = (Array.isArray(data.models) ? data.models : []).filter((model) => model && model.free === true);
      if (!state.testingModels) state.modelTests = new Map();
      state.modelsReady = Boolean(data.ready);
      state.modelsMessage = data.message || '';
      if (state.selectedModel && !state.models.some((model) => model.id === state.selectedModel)) {
        state.selectedModel = null;
        state.selectedEffort = 'auto';
      }
      if (!state.selectedModel && state.models.length > 0) {
        state.selectedModel = state.models[0].id;
        state.selectedEffort = 'auto';
      }
      const selected = state.models.find((model) => model.id === state.selectedModel);
      const efforts = selected && Array.isArray(selected.reasoning_efforts) ? selected.reasoning_efforts : [];
      if (state.selectedEffort !== 'auto' && !efforts.includes(state.selectedEffort)) {
        state.selectedEffort = 'auto';
      }
      renderModels();
      renderEffortChips();
      renderSnippets();
      renderHeroMeta();
      if (notify) {
        if (data.ready) showToast(t('models.refreshed', { count: state.models.length }), 'success');
        else showToast(data.message || t('models.notReady'), 'info', 5000);
      }
    } catch (error) {
      if (requestId !== state.modelsRequestId) return;
      state.models = [];
      if (!state.testingModels) state.modelTests = new Map();
      state.modelsReady = false;
      state.modelsMessage = error.message;
      state.selectedModel = null;
      state.selectedEffort = 'auto';
      renderModels();
      renderEffortChips();
      renderSnippets();
      renderHeroMeta();
      if (notify) showToast(error.message, 'error', 5000);
    } finally {
      if (requestId === state.modelsRequestId) {
        state.modelsLoading = false;
        renderStatus();
      }
    }
  }

  function renderModels() {
    const list = $('modelsList');
    const count = $('modelsCount');
    if (!list || !count) return;
    list.replaceChildren();
    count.textContent = t('models.count', { count: state.models.length });

    if (state.models.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-state body-medium';
      if (state.status && !state.status.opencode.running) {
        empty.textContent = t('models.emptyStopped');
      } else {
        empty.textContent = state.modelsMessage || t('models.emptyNone');
      }
      list.appendChild(empty);
      return;
    }

    for (const model of state.models) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = `model-item${state.selectedModel === model.id ? ' selected' : ''}`;
      button.dataset.modelId = model.id;
      button.setAttribute('role', 'radio');
      button.setAttribute('aria-checked', state.selectedModel === model.id ? 'true' : 'false');
      button.title = t('models.titleAttr');

      const radio = document.createElement('span');
      radio.className = 'model-radio';
      radio.setAttribute('aria-hidden', 'true');
      const main = document.createElement('span');
      main.className = 'model-main';
      const name = document.createElement('span');
      name.className = 'model-name';
      name.textContent = model.name || model.model_id || model.id;
      const idNode = document.createElement('span');
      idNode.className = 'model-id';
      idNode.textContent = model.id;
      const effortValues = Array.isArray(model.reasoning_efforts)
        ? model.reasoning_efforts.filter((value) => value !== 'auto' && value !== 'default')
        : [];
      const effortNode = document.createElement('span');
      effortNode.className = 'model-efforts';
      effortNode.textContent = t('models.effortLabel')
        + (effortValues.length > 0
          ? ['auto', ...effortValues].map((value) => effortLabel(value)).join(' · ')
          : t('models.effortNone'));
      main.append(name, idNode, effortNode);

      const side = document.createElement('span');
      side.className = 'model-side';
      const badge = document.createElement('span');
      badge.className = 'badge free';
      badge.textContent = t('models.badgeFree');
      side.appendChild(badge);
      const contextText = formatContext(model.context_length);
      if (contextText) {
        const context = document.createElement('span');
        context.className = 'model-context';
        context.textContent = contextText;
        side.appendChild(context);
      }
      const test = state.modelTests.get(model.id);
      if (test) {
        const testNode = document.createElement('span');
        const status = test.status || 'pending';
        testNode.className = `test-badge ${status === 'ok' ? 'ok' : status === 'fail' ? 'fail' : 'pending'}`;
        if (status === 'testing') {
          testNode.textContent = t('models.testing');
        } else if (status === 'ok') {
          testNode.textContent = t('models.testOk', { seconds: ((Number(test.latency_ms) || 0) / 1000).toFixed(1) });
        } else {
          testNode.textContent = t('models.testFail');
        }
        if (test.message) testNode.title = test.message;
        side.appendChild(testNode);
      }

      button.append(radio, main, side);
      button.addEventListener('click', () => {
        if (state.selectedModel !== model.id) {
          state.selectedModel = model.id;
          state.selectedEffort = 'auto';
        }
        renderModels();
        renderEffortChips();
        renderSnippets();
      });
      list.appendChild(button);
    }
  }

  async function runModelAvailabilityTest() {
    if (state.testingModels) return;
    if (!state.models.length) {
      showToast(t('models.testEmpty'), 'info', 3200);
      return;
    }
    state.testingModels = true;
    state.modelTests = new Map(state.models.map((model) => [model.id, { status: 'testing' }]));
    renderModels();
    renderStatus();
    showToast(t('models.testingToast', { count: state.models.length }), 'info', 3000);
    try {
      const data = await fetchJson('/api/models/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      });
      const results = new Map();
      for (const item of data.results || []) {
        results.set(item.id, {
          status: item.ok ? 'ok' : 'fail',
          latency_ms: item.latency_ms || 0,
          message: item.message || '',
        });
      }
      state.modelTests = results;
      const available = Number(data.available || 0);
      const unavailable = Number(data.unavailable || 0);
      showToast(t('models.testDone', { available, unavailable }), unavailable > 0 ? 'info' : 'success', 6500);
    } catch (error) {
      state.modelTests = new Map();
      showToast(error.message, 'error', 6500);
    } finally {
      state.testingModels = false;
      renderModels();
      renderStatus();
    }
  }

  function effortLabel(value) {
    const key = `effort.${value}`;
    const label = t(key);
    return label === key ? value : label;
  }

  function renderEffortChips() {
    const wrap = $('effortChips');
    if (!wrap) return;
    wrap.replaceChildren();
    const selected = state.models.find((model) => model.id === state.selectedModel) || null;
    const efforts = selected && Array.isArray(selected.reasoning_efforts)
      ? selected.reasoning_efforts.filter((value) => value !== 'auto' && value !== 'default')
      : [];
    if (!selected) {
      const note = document.createElement('span');
      note.className = 'effort-empty';
      note.textContent = t('snippets.hintNoModel');
      wrap.appendChild(note);
      return;
    }
    const options = ['auto', ...efforts];
    options.forEach((value) => {
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'effort-chip';
      chip.setAttribute('role', 'radio');
      chip.setAttribute('aria-checked', state.selectedEffort === value ? 'true' : 'false');
      chip.dataset.effort = value;
      chip.title = value === 'auto' ? t('effort.autoTitle') : t('effort.variantTitle', { effort: value });
      if (state.selectedEffort === value) chip.appendChild(createSvgIcon('i-check'));
      chip.appendChild(document.createTextNode(effortLabel(value)));
      chip.addEventListener('click', () => {
        state.selectedEffort = value;
        renderEffortChips();
        renderSnippets();
      });
      wrap.appendChild(chip);
    });
    if (efforts.length === 0) {
      const note = document.createElement('span');
      note.className = 'effort-empty';
      note.textContent = t('effort.noneAvailable');
      wrap.appendChild(note);
    }
  }

  // ------------------------------------------------------------------ 客户端配置片段

  function getCurrentSnippet() {
    return state.currentSnippet || '';
  }

  function renderSnippets() {
    const selected = state.models.find((model) => model.id === state.selectedModel) || null;
    const baseUrl = getBaseUrl();
    const key = (state.config && state.config.api_key) || '<API Key>';
    const modelId = selected ? selected.id : '<providerID/modelID>';
    const modelName = selected ? (selected.name || selected.model_id || selected.id) : t('snippets.noModel');
    const yamlName = modelName.replace(/'/g, "''");
    const availableEfforts = selected && Array.isArray(selected.reasoning_efforts) ? selected.reasoning_efforts : [];
    const effort = selected && state.selectedEffort !== 'auto' && availableEfforts.includes(state.selectedEffort)
      ? state.selectedEffort
      : null;
    const effortText = effort ? effortLabel(effort) : t('effort.auto');
    let snippet;

    if (state.activeTab === 'cline') {
      snippet = [
        t('snippets.clineComment'),
        'API Provider : OpenAI Compatible',
        `Base URL     : ${baseUrl}`,
        `API Key      : ${key}`,
        `Model ID     : ${modelId}`,
        t('snippets.reasoningComment', { effort: effortText }),
        '',
        t('snippets.clineToolHint'),
        '',
      ].join('\n');
    } else if (state.activeTab === 'continue') {
      snippet = [
        'name: OpenCode Free',
        'version: 1.0.0',
        'schema: v1',
        t('snippets.continueReasoningComment', { effort: effortText }),
        'models:',
        `  - name: '${yamlName}'`,
        '    provider: openai',
        `    model: ${modelId}`,
        `    apiBase: ${baseUrl}`,
        `    apiKey: ${key}`,
        '    roles:',
        '      - chat',
        '      - edit',
        '      - apply',
        '',
      ].join('\n');
    } else {
      const lines = [
        'from openai import OpenAI',
        '',
        'client = OpenAI(',
        `    base_url="${baseUrl}",`,
        `    api_key="${key}",`,
        ')',
        '',
        'response = client.chat.completions.create(',
        `    model="${modelId}",`,
      ];
      if (effort) lines.push(`    reasoning_effort="${effort}",`);
      lines.push(
        '    messages=[',
        `        {"role": "system", "content": "${t('snippets.sdkSampleSystem')}"},`,
        `        {"role": "user", "content": "${t('snippets.sdkSampleUser')}"},`,
        '    ],',
        ')',
        '',
        'print(response.choices[0].message.content)',
        '',
      );
      snippet = lines.join('\n');
    }

    state.currentSnippet = snippet;
    $('snippetCode').textContent = snippet;
    $('selectedModelPill').textContent = selected ? modelName : t('snippets.noModel');
    $('selectedModelPill').title = selected ? selected.id : '';
    $('snippetHint').textContent = selected
      ? (effort
        ? t('snippets.currentModelEffort', { model: selected.id, effort: effortText })
        : t('snippets.currentModel', { model: selected.id }))
      : t('snippets.hintNoModel');
  }

  function setActiveTab(tab) {
    state.activeTab = tab;
    document.querySelectorAll('.tab').forEach((button) => {
      const active = button.dataset.tab === tab;
      button.classList.toggle('active', active);
      button.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    renderSnippets();
  }

  // ------------------------------------------------------------------ 实时日志

  function normalizeLevel(level) {
    const value = String(level || 'INFO').toLowerCase();
    if (value.startsWith('warn')) return 'warn';
    if (value.startsWith('err')) return 'error';
    return 'info';
  }

  function scrollLogsToBottom() {
    const windowNode = $('logWindow');
    if (windowNode) windowNode.scrollTop = windowNode.scrollHeight;
  }

  function addLogEntry(entry) {
    if (!entry || entry.id === undefined || entry.id === null || state.logs.has(entry.id)) return;
    const windowNode = $('logWindow');
    if (!windowNode) return;
    state.logs.set(entry.id, entry);
    state.logOrder.push(entry.id);

    const empty = windowNode.querySelector('.log-empty');
    if (empty) empty.remove();

    const row = document.createElement('div');
    row.className = `log-line level-${normalizeLevel(entry.level)}`;
    const time = document.createElement('span');
    time.className = 'log-time';
    time.textContent = entry.time || formatTime(entry.ts) || '--:--:--';
    const level = document.createElement('span');
    level.className = 'log-level';
    level.textContent = String(entry.level || 'INFO').toUpperCase();
    const source = document.createElement('span');
    source.className = 'log-source';
    source.textContent = `[${entry.source || 'system'}]`;
    const message = document.createElement('span');
    message.className = 'log-message';
    message.textContent = entry.message || '';
    row.append(time, level, source, message);
    windowNode.appendChild(row);

    while (state.logOrder.length > MAX_LOG_ENTRIES) {
      const oldId = state.logOrder.shift();
      state.logs.delete(oldId);
      const first = windowNode.querySelector('.log-line');
      if (first) first.remove();
    }
    if ($('autoScrollLogs').checked) scrollLogsToBottom();
  }

  function emptyLogWindow() {
    const windowNode = $('logWindow');
    if (!windowNode) return;
    const empty = document.createElement('div');
    empty.className = 'log-empty';
    empty.textContent = t('logs.empty');
    windowNode.replaceChildren(empty);
  }

  async function loadLogs() {
    const data = await fetchJson('/api/logs?limit=300');
    state.logs.clear();
    state.logOrder = [];
    emptyLogWindow();
    for (const entry of (data && data.logs) || []) addLogEntry(entry);
  }

  function clearLogsDisplay() {
    state.logs.clear();
    state.logOrder = [];
    emptyLogWindow();
    showToast(t('logs.clearToast'), 'info', 2800);
  }

  function setLogStreamState(online) {
    state.logOnline = Boolean(online);
    const pill = $('logStreamState');
    if (!pill) return;
    pill.classList.toggle('online', state.logOnline);
    pill.classList.toggle('offline', !state.logOnline);
    const dot = document.createElement('span');
    dot.className = 'dot';
    dot.setAttribute('aria-hidden', 'true');
    pill.replaceChildren(dot, document.createTextNode(t(state.logOnline ? 'logs.live' : 'logs.reconnecting')));
  }

  function openLogStream() {
    if (state.logSource) {
      state.logSource.close();
      state.logSource = null;
    }
    const source = new EventSource('/api/logs/stream');
    state.logSource = source;
    source.onopen = () => setLogStreamState(true);
    source.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data && data.type === 'log' && data.entry) addLogEntry(data.entry);
      } catch (_) {
        // 忽略无法解析的心跳或扩展消息。
      }
    };
    source.onerror = () => setLogStreamState(false);
  }

  // ------------------------------------------------------------------ OpenCode 操作

  async function runOpenCodeAction(action) {
    if (state.busy) return;
    const wasRunning = Boolean(state.status && state.status.opencode && state.status.opencode.running);
    const wasManaged = Boolean(state.status && state.status.opencode && state.status.opencode.managed);
    state.busy = true;
    renderStatus();
    showToast(t(`actions.${action === 'start' ? 'starting' : action === 'stop' ? 'stopping' : 'restarting'}`), 'info', 2200);
    try {
      const data = await fetchJson(`/api/opencode/${action}`, { method: 'POST' });
      let message = t('actions.processing');
      if (action === 'start') {
        if (wasRunning) message = t('actions.alreadyRunning');
        else if (data && data.status && data.status.mode === 'external') message = t('actions.reusedExternal');
        else message = t('actions.startDone');
      } else if (action === 'stop') {
        message = t('actions.stopDone');
      } else {
        message = wasRunning && wasManaged ? t('actions.restarted') : t('actions.startDone');
      }
      showToast(message, 'success', 4500);
      await loadStatus(true);
      await loadModels();
    } catch (error) {
      showToast(error.message, 'error', 6000);
      await loadStatus(true);
    } finally {
      state.busy = false;
      renderStatus();
    }
  }

  // ------------------------------------------------------------------ 初始化与事件绑定

  function closeLanguageMenu() {
    const menu = $('languageMenu');
    const button = $('btnLanguage');
    if (menu) menu.hidden = true;
    if (button) button.setAttribute('aria-expanded', 'false');
  }

  function toggleLanguageMenu() {
    const menu = $('languageMenu');
    const button = $('btnLanguage');
    if (!menu || !button) return;
    const willOpen = menu.hidden;
    menu.hidden = !willOpen;
    button.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
  }

  function bindEvents() {
    $('btnTopRefresh').addEventListener('click', async () => {
      const button = $('btnTopRefresh');
      button.disabled = true;
      try {
        await loadStatus(true);
        await loadModels();
        if (state.status) showToast(t('toast.statusRefreshed'), 'success', 2600);
        else showToast(t('errors.refreshFailed'), 'error', 4200);
      } finally {
        button.disabled = false;
      }
    });
    $('btnTheme').addEventListener('click', () => applyTheme(state.theme === 'dark' ? 'light' : 'dark', true));
    $('btnLanguage').addEventListener('click', (event) => {
      event.stopPropagation();
      toggleLanguageMenu();
    });
    document.querySelectorAll('#languageMenu .menu-item').forEach((button) => {
      button.addEventListener('click', () => {
        closeLanguageMenu();
        applyLocale(button.dataset.locale, true);
      });
    });
    document.addEventListener('click', (event) => {
      const anchor = document.querySelector('.menu-anchor');
      if (anchor && !anchor.contains(event.target)) closeLanguageMenu();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') closeLanguageMenu();
    });

    $('btnStart').addEventListener('click', () => runOpenCodeAction('start'));
    $('btnStop').addEventListener('click', () => runOpenCodeAction('stop'));
    $('btnRestart').addEventListener('click', () => runOpenCodeAction('restart'));
    $('btnRefreshModels').addEventListener('click', async () => {
      await loadModels({ notify: true });
    });
    $('btnTestModels').addEventListener('click', runModelAvailabilityTest);
    $('btnCopyKey').addEventListener('click', () => {
      const key = state.config && state.config.api_key;
      if (!key) {
        showToast(t('errors.apiKeyNotLoaded'), 'error');
        return;
      }
      copyText(key, t('copy.apiKey'));
    });
    $('btnCopyBase').addEventListener('click', () => copyText(getBaseUrl(), t('copy.baseUrl')));
    $('btnAddRandomKey').addEventListener('click', addRandomKey);
    $('btnAddCustomKey').addEventListener('click', openCustomKeyDialog);
    $('customKeyCancel').addEventListener('click', closeCustomKeyDialog);
    $('customKeyConfirm').addEventListener('click', submitCustomKey);
    $('customKeyInput').addEventListener('input', () => showCustomKeyError(''));
    $('customKeyInput').addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        submitCustomKey();
      }
    });
    $('customKeyDialog').addEventListener('cancel', (event) => {
      event.preventDefault();
      closeCustomKeyDialog();
    });
    $('customKeyDialog').addEventListener('click', (event) => {
      if (event.target === $('customKeyDialog')) closeCustomKeyDialog();
    });
    $('deleteKeyCancel').addEventListener('click', closeDeleteKeyDialog);
    $('deleteKeyConfirm').addEventListener('click', deletePendingKey);
    $('confirmDeleteDialog').addEventListener('cancel', (event) => {
      event.preventDefault();
      closeDeleteKeyDialog();
    });
    $('confirmDeleteDialog').addEventListener('click', (event) => {
      if (event.target === $('confirmDeleteDialog')) closeDeleteKeyDialog();
    });

    $('settingsForm').addEventListener('submit', saveSettings);
    ['inputGatewayPort', 'inputOpencodePort', 'inputTimeout'].forEach((id) => {
      $(id).addEventListener('input', markSettingsDirty);
    });
    $('inputAutoStart').addEventListener('change', markSettingsDirty);
    document.querySelectorAll('.tab').forEach((button) => {
      button.addEventListener('click', () => setActiveTab(button.dataset.tab));
    });
    $('btnCopySnippet').addEventListener('click', () => {
      if (!state.selectedModel) {
        showToast(t('snippets.copyBlocked'), 'info', 3600);
        return;
      }
      copyText(getCurrentSnippet(), t('copy.snippet'));
    });
    $('btnClearLogs').addEventListener('click', clearLogsDisplay);
    $('autoScrollLogs').addEventListener('change', () => {
      if ($('autoScrollLogs').checked) scrollLogsToBottom();
    });
    window.addEventListener('beforeunload', () => {
      if (state.logSource) state.logSource.close();
    });
  }

  async function init() {
    state.locale = detectLocale();
    state.theme = detectTheme();
    applyTheme(state.theme, false);
    applyLocale(state.locale, false);
    bindEvents();
    try {
      const results = await Promise.allSettled([loadStatus(false, true), loadConfig(), loadLogs()]);
      const failed = results.find((result) => result.status === 'rejected');
      if (failed) showToast(t('errors.partialInit', { message: failed.reason.message }), 'error', 6500);
      await loadModels();
    } catch (error) {
      showToast(t('errors.initFailed', { message: error.message }), 'error', 6500);
      renderStatus();
    } finally {
      $('loadingOverlay').classList.add('hidden');
      openLogStream();
      window.setInterval(() => loadStatus(true), 1500);
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
