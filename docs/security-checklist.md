# DeckyDSH 多服务商版 · 凭据与配置安全清单

> 审查人：Decky规范组
> 复核：S1/S4/S5/S6 收尾（后端组修复后，由规范组独立复核源码、测试断言与实跑结果）；S2 收尾（前端组修复后，由规范组独立复核前端向导、脱敏路径与实跑结果）；方案 B 安全复核（后端组/前端组交付后，由规范组独立复核草稿 target 全链路、二维码保存与空 Key 探针边界）
> 审查基线：分支 `feat/multi-provider`，当前提交 `585ff58`（`docs: 回填 1.1.2 发布提交与推送状态`）；1.1.2 发布提交 `94f2b0b`（`feat: 草稿扫码交接与扫码页服务商名并发布 1.1.2`，含方案 B 后端 3 文件、前端 `src/` 6 文件、测试 4 文件、`package.json` 版本号、3 份并行 docs 与 `handoff.md`）；本清单的方案 B 复核改动由主理人单独提交（不改代码与发布包）；测试已在当前提交复跑；1.1.1 发布提交 `9e773bf`、1.1.0 发布提交 `3137d4e` 为前几轮基线
> 依据：`C:\Users\Administrator\projects\DeckyDSH-REQUIREMENTS.md` 第 3 条、项目 `AGENTS.md`「密钥红线」、`docs/change-plan.md` §8/§10
> 说明：本清单只记录**已核实**的事实与**明确标注**的缺口；每条给 `py_modules/...:<行号>` 证据。未运行到的验证写在「待验证」里，不冒充通过。

## 0. 结论摘要

| 检查项 | 状态 | 一句话依据 |
| --- | --- | --- |
| Key 只存 `DSH_HOME/.env`，不写入 settings.json | PASS | `api_key.py:26-27,94-101`；`plugin_settings.py:84` 只保存 `provider` 字段，无 Key 字段 |
| `.env` 以 0600 临时文件 + `os.replace` 写入 | PASS（POSIX；Windows 仅尽力） | `api_key.py:126-134` |
| 按 provider 分行、保留其他 provider 的行 | PASS | `api_key.py:94-101`；`read(env_name)` `:77-83` |
| 子进程只注入当前 provider 的一个 Key | PASS | `chat.py:205-219`；基线 env `installer.py:43-54` 不含任何 Key |
| `apiKeyEnv` 仅在「预设需要 Key 且已存 Key」时写入 | PASS | `providers.py:443-444`；`ollama` 的 `env_name=None` `:117`；`custom` 空 Key 省略 |
| Base URL 拒绝 userinfo / 查询串 / 片段 / 控制字符 | PASS | `providers.py:151-172` |
| `/models` 响应有 4 MiB 上限与 15s 超时 | PASS | `models.py:17-18,168,184-185`；`api_key.py:23,60` |
| 日志脱敏（Bearer、`sk-`、敏感字段名、URL 查询串） | PASS（既有能力） | `plugin_log.py:29-47` |
| 前端只拿脱敏值、可清除当前 Key | PASS | `main.py:246-253` 清除当前 env；`main.py:302-308` 返回 `has_api_key` 与 `api_key_masked` |
| Key 保存/清除按当前 provider 的 env 名 | PASS | `main.py:54-58,235-253` |
| `check_api_key` 按当前 provider 校验 | PASS（S1 已关闭） | `main.py:229-233` 按 preset 分流并传 `protocol/base_url`；`api_key.py:45-74`；用例 `tests/backend/test_main.py:145,152` |
| 首次设置的手机 Key 交接按当前 provider 校验/保存 | PASS（S6 已关闭） | `main.py:61-83,86-91` 注入 check/save/available；`key_handoff.py:61-75,77-109,192-215`；用例 `tests/backend/test_key_handoff.py:106,121`、`tests/backend/test_main.py:170,180,188` |
| `vision_enabled=false` 时跳过截图环境变量 | PASS | `chat.py:208-211` 在合并 `agent_context.environment()` 后 `pop("DSH_SCREENSHOT_DIR")` |
| settings.json 写盘权限 | PASS（S4 已关闭；POSIX 0600，Windows 仅验证调用参数） | `plugin_settings.py:88-95`；用例 `tests/backend/test_settings_v2.py:189,197,211,220` |
| HTTP 重定向时 Key 头可能被带到重定向目标 | PASS（S5 已关闭） | `net.py:32-71` 跨源重定向剥离敏感头；用例 `tests/backend/test_net.py:73,80,88` |
| 首次设置页的多服务商向导（S2） | PASS（S2 已关闭） | 向导内嵌服务商选择/协议/Base URL/模型拉取/测试（`src/views/SetupPage.tsx:395-481`）；Key 校验走 `checkApiKey`（`SetupPage.tsx:337-344`、`main.py:229-233`）；就绪判定只看已保存服务商（`SetupPage.tsx:47`、`src/utils/providers.ts:118-120`）；Header 按钮由纯函数决定（`providers.ts:174-179`、`SetupPage.tsx:361,384`）；custom 可选 Key、Ollama 严格免 Key（`providers.ts:69-74,129-145`、`SetupPage.tsx:353-367,531-545`）；二维码按草稿 target 展示（方案 B，见 §10）；三语文案已中性化（`src/utils/locales.ts:57-77,347-367,635-655`）；用例 `tests/frontend/providers.test.mjs:295-347`；不泄露 Key |
| 手机二维码给未保存的草稿服务商存 Key（方案 B） | PASS（1.1.2 新增复核） | target 仅三字段严格校验（`providers.py:359-383`）；交接按 target 校验/保存且换 target 即失效（`key_handoff.py:77-143,192-215`）；`_saved_key` 仅在同协议同端点时用已保存的草稿 Key（`main.py:94-118`）；用例 `tests/backend/test_providers.py:173-237`、`tests/backend/test_key_handoff.py:227-370`、`tests/backend/test_main.py:209-338`、`tests/frontend/providers.test.mjs:389-497`；详见 §10 |

## 1. Key 的存储边界

### 1.1 只进 `DSH_HOME/.env`

- `api_key.env_file()` 固定返回 `paths.DSH_HOME / ".env"`：`py_modules/api_key.py:26-27`。
- `api_key.save(key, env_name)` 先删除该 env 名的旧行，再追加新行，其他 provider 的行原样保留：`py_modules/api_key.py:94-101`。
- 默认 env 名是 `DEEPSEEK_API_KEY`（兼容旧调用）：`py_modules/api_key.py:19,77,86,94,104`。
- env 名只接受 `^[A-Z][A-Z0-9_]*$`，避免把任意字符串拼进 `.env`：`py_modules/api_key.py:20,39-42`。
- Key 内容拒绝空白、控制字符、引号、`#`、`$`、反引号、反斜杠，长度上限 256：`py_modules/api_key.py:30-36`。
- settings.json 的 `provider` 块只保存 `preset/protocol/base_url/model/models/models_fetched_at/vision_enabled`，没有 Key 字段：`py_modules/providers.py:348-356`；`plugin_settings.py:84-86`。
- settings.json 旧版迁移只把顶层 `model` 变成 DeepSeek 的 `model`，不迁移也不写入 Key：`py_modules/providers.py:386-395`；`plugin_settings.py:30-45`。

### 1.2 0600 与原子替换

- 写 `.env` 使用固定临时名 `.env.tmp`，以 `0o600` 创建，写完后 `chmod 0o600`，再 `os.replace`：`py_modules/api_key.py:126-134`。
- settings.json 同样以 `0o600` 临时文件 + `os.replace` 写入：`py_modules/plugin_settings.py:88-95`；Windows 上只能验证调用参数（`tests/backend/test_settings_v2.py:211,220`）。
- 读取失败（文件不存在）返回 `None`，不抛异常：`py_modules/api_key.py:137-141`。
- **验证边界**：POSIX 上 0600 有效；Windows 上 `os.chmod` 只影响只读位，不能保证 ACL。测试在 Windows 跳过权限位断言，在 Deck/Linux 上必须保留该断言。

### 1.3 删除与切换

- `api_key.remove(env_name)` 只删指定 env 名那一行，返回是否真的删了：`py_modules/api_key.py:104-114`。
- 切换预设时是否清理旧 Key 属于产品决策；当前 `providers.py` 的 `acp_patch` 只在当前预设 `env_name` 存在且已存 Key 时写 `apiKeyEnv`，不会把旧 provider 的 Key 写进 patch：`py_modules/providers.py:443-444`。

## 2. 子进程环境变量最小白名单

### 2.1 基线环境

- `installer.dsh_environment()` 只从 `os.environ` 取 `PATH/LANG/LC_ALL/TZ`，再补 `HOME/DSH_HOME`，以及存在时的 `XDG_RUNTIME_DIR/DBUS_SESSION_BUS_ADDRESS`：`py_modules/installer.py:43-54`。
- 因此基线 env **不含**任何 `*_API_KEY`；`agent_context.environment()` 只返回技能目录、截图目录、存档备份目录、活动目录：`py_modules/agent_context.py:252-261`。

### 2.2 当前 provider 的单个 Key

- `chat.py` 启动 dsh 前先取基线 env 和 `agent_context.environment(workspace)`，再按当前 `provider.preset` 找到唯一 `env_name`：`py_modules/chat.py:205-219`。
- 只有 `api_key.read(env_name)` 非空才写入 `env[env_name]`：`py_modules/chat.py:212-219`。
- 旧版无条件注入 `DEEPSEEK_API_KEY` 的写法已删除（当前文件中不再出现该字面量，见 `chat.py` 全文搜索结果）。
- `chat.py` 不再自行拼 YAML，而是委托 `providers.acp_patch(values)`；失败转 `ChatError("start_failed", ...)`：`py_modules/chat.py:45-52`。
- dsh 启动参数使用 `--profile acp --patch <DATA_DIR>/acp.patch.yml`：`py_modules/chat.py:32,220`；patch 文件不含 Key 值，只含 env 名（`apiKeyEnv: OPENAI_API_KEY` 这类）：`py_modules/providers.py:439-445`。
- `vision_enabled=false` 时，在合并 `agent_context.environment()` 之后删除 `DSH_SCREENSHOT_DIR`：`py_modules/chat.py:208-211`。`agent_context.py:252-261` 本身仍无条件返回该变量，但最终传给 dsh 的 env 已不含它，故该需求缺口闭合。

### 2.3 `apiKeyEnv` 省略规则

- 仅当预设的 `env_name` 非空且已存 Key 时才输出 `apiKeyEnv`：`py_modules/providers.py:443-444`。
- `ollama` 的 `env_name=None`，永远省略：`py_modules/providers.py:111-122`。
- `custom` 的 `needs_key=False`，空 Key 时省略；有 Key 且 `env_name=DECKYDSH_CUSTOM_API_KEY` 已存时才写：`py_modules/providers.py:123-134,443-444`。
- `deepseek` 预设不生成 `llm-pi-ai` 段，只写 `- id: acp` 的 `provider: deepseek-official`：`py_modules/providers.py:425-427`；这与 dsh 官方路由的 Key 发现规则配套，patch 里不出现 `apiKeyEnv`。

## 3. 日志、异常与前端脱敏

### 3.1 前端可见值

- `api_key.mask(key)`：空值返回 `""`；长度 ≤8 返回 `****`；`sk-` 开头返回 `sk-****` + 末 4 位；其他返回 `****` + 末 4 位：`py_modules/api_key.py:117-123`。
- `api_key.has(env_name)` / `has_key()` 只返回布尔：`py_modules/api_key.py:86-87,90-91`。
- `main.py:302-308` 的 `get_settings` 返回 `has_api_key` 与 `api_key_masked`，前端 `src/utils/backend.ts:84-88` 按这两个字段读取；`main.py:246-253` 提供 `clear_api_key`，前端 `src/utils/backend.ts:109` 已声明（`check_api_key` 声明在 `:106`）。
- `get_status` 只返回 `has_api_key` 布尔值（`main.py:208-218`），不返回脱敏值；首次设置页的 Key 步骤就绪判定使用该布尔值（`src/views/SetupPage.tsx:47`、`src/utils/providers.ts:118-120`），不接触明文。

### 3.2 日志

- 持久化日志的 `redact()` 规则：家目录替换为 `~`；URL 查询串替换为 `?***`；`Bearer`/`Basic` 凭据替换为 `***`；`sk-` 开头的长串替换为 `sk-***`；字段名含 `key/token/secret/password/authorization/cookie/signature` 时只保留字段名、值替换为 `***`：`py_modules/plugin_log.py:29-47`。
- 该脱敏由 `RedactingFormatter` 在写盘前执行：`py_modules/plugin_log.py:50-55`；读取旧日志时也再次 `redact`：`py_modules/plugin_log.py:151-152`。
- `models.py` 明确约定 Key 只出现在请求头，不进入结果、消息或日志：`py_modules/models.py:1-7`；请求头只在 `_headers` 中构造：`py_modules/models.py:48-59`。
- 本轮对 `py_modules/*.py`、`main.py` 的 `log/print` 关键字扫描未发现把 Key 写入日志的语句（命令：`Select-String -Path py_modules\*.py,main.py -Pattern 'mask|redact|secret|api_key|Bearer|x-api-key'` 过滤日志行）。

### 3.3 异常与错误消息

- `models.fetch/test` 不因网络或服务商错误抛异常，返回固定中文消息；消息中不含 Key：`py_modules/models.py:144-187,190-200`。
- `api_key.check` 只返回 `ok/invalid/network`，不返回请求细节：`py_modules/api_key.py:45-74`。
- **待核（低风险）**：`chat.py:222-226` 把 dsh 初始化异常原文放进 `ChatError("start_failed", str(error))`；本轮未证实 dsh 的初始化错误文本是否可能包含请求头或环境值。建议主理人/测试发布组在真实启动失败场景检查前端显示与日志。

### 3.4 前端状态

- 前端只声明 `has_api_key`、`api_key_masked` 和 `provider` 设置，没有声明 Key 明文回传字段：`src/utils/backend.ts:84-88,106-118`。
- 本轮已逐行复核：`ProviderSettings.tsx` 的 Key 只存在组件本地 state（`src/views/ProviderSettings.tsx:105`），保存成功后立即清空（`:163-197`，`:188` 的 `setKey("")`），不从 `get_settings` 回填明文；已存 Key 只显示脱敏值（`:346`、`src/views/SetupPage.tsx:519-523`）；输入框以密码类型渲染（`SetupPage.tsx:30-31,508-517`）；用例 `tests/frontend/providers.test.mjs:167`（断言只用 `api_key_masked` 与 bridge RPC）。

## 4. URL 与输入校验

### 4.1 Base URL 规范化

- 拒绝非字符串、空串、超过 2048 字符、空白/控制字符：`py_modules/providers.py:151-159`。
- 拒绝 `?`、`#`、`@`（查询串、片段、userinfo/密码）：`py_modules/providers.py:160-165`。
- 没有 scheme 时自动补：`localhost/127.0.0.1/::1` 用 `http://`，其余用 `https://`：`py_modules/providers.py:166-168`。
- 只允许 `http`/`https`；主机名转小写；去掉 http:80 / https:443 默认端口；去掉路径重复斜杠和尾斜杠；去掉一次端点后缀（`/chat/completions`、`/completions`、`/responses`、`/messages`、`/models`）：`py_modules/providers.py:169-193`。
- 保存时 `normalize_provider(strict=True)` 对 custom 空 Base URL、非法 URL 直接报错，不会静默落盘：`py_modules/providers.py:304-312`。

### 4.2 模型与时间字段

- 模型 ID 字符集 `^[A-Za-z0-9._:/@+~-]+$`，长度 ≤200；模型列表 ≤500，按首次出现顺序去重：`py_modules/providers.py:38-40,196-225,326-329`。
- `models_fetched_at` 只接受 ISO-8601 UTC 时间或 `null`，非 UTC/无时区报错：`py_modules/providers.py:228-241`。
- `vision_enabled` 必须是布尔值：`py_modules/providers.py:343-347`。

## 5. 网络请求与响应上限

- `/models` 请求固定为 GET，请求头由协议决定：Gemini 用 `x-goog-api-key`，Anthropic 用 `x-api-key` + `anthropic-version: 2023-06-01`，OpenAI 类用 `Authorization: Bearer`：`py_modules/models.py:48-59`。
- 响应最多读 `4 MiB + 1` 字节；超过 4 MiB 返回 `unsupported`，不继续解析：`py_modules/models.py:17,166-185`。
- 超时默认 15 秒；超时/连接失败/5xx 返回 `network`；401/403 返回 `invalid`；404/405/501 返回 `unsupported`；非 JSON 或未知结构返回 `unsupported`；空列表返回 `empty`：`py_modules/models.py:17-18,62-69,128-141,158-172`。
- Key 校验失败（空白/控制字符等）在发请求前就返回 `invalid`：`py_modules/models.py:152-154`。
- **已缓解（S5）**：`net.open_url()` 现在使用 `_SafeRedirectHandler`（`py_modules/net.py:32-71`）。它比较重定向前后 URL 的 origin（scheme、host 小写、默认端口归一），跨源时同时从 `redirected.headers` 与 `redirected.unredirected_hdrs` 删除 `Authorization`、`x-api-key`、`x-goog-api-key`，同源保留；`open_url` 通过 `build_opener(..., _SafeRedirectHandler())` 启用（`:66-71`）。用例 `tests/backend/test_net.py:73`（跨源剥离、非敏感头保留）、`:80`（同源保留）、`:88`（origin 比较覆盖 scheme/host/默认端口）。插件发请求均走 `net.open_url`（`api_key.py:45`、`models.py:144,190`）。

## 6. 敏感文件与工作区扫描

T1 首轮、S1/S4/S5/S6 收尾复核轮、S2 收尾复核轮与方案 B 安全复核轮均执行了同一组只读扫描，结果一致：

```powershell
cd C:\Users\Administrator\projects\DeckyDSH
$files = Get-ChildItem -Recurse -File -Force |
  Where-Object { $_.FullName -notmatch '\\\.git\\|\\node_modules\\|\\dsh\\|\\dist\\|\\__pycache__\\' }
$files | Select-String -Pattern 'sk-[A-Za-z0-9]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' -Encoding utf8
$files | Where-Object { $_.Name -eq '.env' -or $_.Extension -in '.key','.pem' }
```

- 结果（各轮一致）：唯一命中是测试夹具 `tests/backend/test_log.py:18` 的假值（`sk-` 开头，用于验证日志脱敏，非真实 Key）；本文档不再写该字面量，避免扫描自命中；工作区未发现 `.env`、`.key`、`.pem` 文件。
- 另用 `git grep -n -I -E 'sk-[A-Za-z0-9]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|DEEPSEEK_API_KEY=[^ ]+' -- . ':!dsh'` 扫描已跟踪文件：命中均为测试夹具——`tests/backend/test_log.py:18`、`tests/backend/test_install.py:133-135`、`tests/backend/test_uninstall_cleanup.py:21,43`、`tests/backend/test_api_key_v2.py:72,77`；另有本清单 §6 中记录的命令文本自身命中（模式字面量，非凭据）。
- 交付前要求：测试发布组在打包目录（排除 `dsh/`、`node_modules/`、`dist/`）重复扫描，并把输出写入测试发布报告；不得把真实 `.env` 打进 ZIP。

## 7. 缺口与处置状态

> T1 首轮发现的 S1/S4/S5/S6 由 Decky后端组修复；Decky规范组在本轮独立复核源码、测试断言并复跑聚焦/全量测试，四项均关闭。S2 由 Decky前端组修复（向导多服务商化 + Header 按钮判定修复）；Decky规范组本轮独立复核前端 diff、脱敏路径与实跑测试，S2 已关闭。五项均已关闭。1.1.2 的方案 B 另做独立安全复核，未新增缺口（见 §10）；下表行号已同步到方案 B 后的当前工作树。

| 编号 | 状态 | 证据 | 结论/影响 |
| --- | --- | --- | --- |
| S1 | **已关闭**（后端组修复，规范组独立复核） | 实现：`main.py:229-233`（deepseek 走默认端点，其余传当前 `protocol/base_url`）；`api_key.py:45-74` 已支持这两个参数；手机交接校验同样分流 `main.py:61-72`。测试：`tests/backend/test_main.py:145`（deepseek 只传 key）、`:152`（openai/gemini/custom 传 protocol/base_url） | 首次设置页的 Key 校验与当前服务商一致；设置页通用测试仍走 `test_connection`（`main.py:266-270`） |
| S2 | **已关闭**（前端组修复，规范组独立复核） | 实现：向导内嵌服务商选择/协议/Base URL/模型拉取/测试/vision（`SetupPage.tsx:395-481`）；`useProviderForm` 传入 `checkApiKey` 与 `onKeySaved`（`SetupPage.tsx:337-350`）；就绪判定 `providerKeyReady`（`SetupPage.tsx:47`、`providers.ts:118-120`）；Header 按钮纯函数 `keyStepHeaderButtons`（`providers.ts:174-179`、`SetupPage.tsx:361`），「稍后再填」仅需 Key 预设显示（`SetupPage.tsx:384`）；custom 可选 Key 区与 Ollama 严格免 Key（`providers.ts:69-74,129-145`、`SetupPage.tsx:353-367,531-545`）；二维码跟随草稿 target（`providers.ts:129-136`、`SetupPage.tsx:552-599`，方案 B，见 §10）；三语文案中性化（`locales.ts:57-77,347-367,635-655`）。测试：`tests/frontend/providers.test.mjs:309`（Header 只随已保存预设）、`:295`（Key 步骤文案不再写死 DeepSeek）、`:280`（custom 可选 Key 不自动前进）、`:243`（custom 按需展开、Ollama 永不展开）、`:224`（二维码跟随草稿端点、免 Key 预设无 QR）、`:262`（向导按已保存服务商判定就绪）、`:197`（交接 target 绑定端点、不含模型）、`:188`（已存服务商就绪判定） | 首次设置向导已支持多服务商选择与按当前服务商校验/保存 Key；Key 仍只经 `check_api_key`/`save_api_key` 处理，前端仅显示 `api_key_masked`，不泄露 Key |
| S4 | **已关闭**（后端组修复，规范组独立复核） | 实现：`plugin_settings.py:88-95`（`os.open(..., 0o600)` → 写入 → `chmod 0o600` → `os.replace`）。测试：`tests/backend/test_settings_v2.py:189`（失败不破坏旧文件）、`:197`（临时文件后替换）、`:211`（断言 open 模式与 chmod 参数）、`:220`（POSIX 权限位断言，Windows 跳过） | settings.json 不含 Key；POSIX 上 0600，Windows 上只能验证调用参数，Deck/Linux 发布前需保留该断言 |
| S5 | **已关闭**（后端组修复，规范组独立复核） | 实现：`net.py:32-71`（`_SENSITIVE_HEADERS`、`_origin`、`_same_origin`、`_SafeRedirectHandler`、`open_url`）。测试：`tests/backend/test_net.py:73`（跨源剥离三个敏感头并保留 `x-test`）、`:80`（同源保留）、`:88`（scheme/host/默认端口比较） | 跨源重定向不再转发 Key 头；同源重定向保持原有行为 |
| S6 | **已关闭**（后端组修复，规范组独立复核） | 实现：`key_handoff.py:61-75,77-109`（注入 `available`，`start()` 在绑端口前返回 `unavailable`；方案 B 后带 target 的交接不依赖已保存可用性）、`:192-215`（`_receive` 调注入的 check/save）；`main.py:61-83`（按当前 provider 校验/保存，Ollama 等无 env 的 provider 不可用）；三语文案 `key_handoff.py:239-252` 已中性化。测试：`tests/backend/test_key_handoff.py:106,121`；`tests/backend/test_main.py:170,180,188`；「不绑端口」另由规范组独立探针补证（见 §9） | 手机 Key 交接按当前 provider 校验并写入对应 env；Ollama 等无 Key provider 启动即 `unavailable`，不绑端口、不启动线程/定时器；方案 B 下带草稿 target 的交接按 target 校验，见 §10 |

## 8. 逐项审查清单（可勾选）

- [x] Key 不写入 settings.json、patch 文件、日志、前端状态。
- [x] `.env` 使用 0600 临时文件 + `os.replace`，按 env 名分行保留其他行。
- [x] 子进程环境只注入当前 provider 的一个 Key 变量。
- [x] `apiKeyEnv` 只在已存 Key 时输出；Ollama/空 Key custom 省略。
- [x] Base URL 拒绝 userinfo、查询串、片段、控制字符，只允许 http/https。
- [x] `/models` 有 4 MiB 上限、15 秒超时、按协议鉴权、固定错误消息。
- [x] 日志脱敏覆盖 Bearer、`sk-`、敏感字段名、URL 查询串。
- [x] `main.py` 的 Key 保存/清除/脱敏已接当前 provider（`main.py:235-253,302-308`）。
- [x] `check_api_key` 按当前 provider 校验（S1 已关闭：`main.py:229-233`；`tests/backend/test_main.py:145,152`）。
- [x] 手机 Key 交接按当前 provider 校验并保存（S6 已关闭：`main.py:61-83`；`key_handoff.py:61-75,77-109,192-215`；`tests/backend/test_main.py:170,180,188`、`tests/backend/test_key_handoff.py:106,121`）。
- [x] 首次设置向导按已保存服务商选择/校验/保存 Key（S2 已关闭：`SetupPage.tsx:337-350,395-481`；`providers.ts:118-120,174-179`；`tests/frontend/providers.test.mjs:295,309`）。
- [x] 手机二维码把 Key 存给未保存的草稿服务商（方案 B，1.1.2 新增复核：`providers.py:359-383`、`key_handoff.py:77-143,192-215`、`main.py:94-118`；`tests/backend/test_providers.py:173-237`、`tests/backend/test_key_handoff.py:227-370`、`tests/backend/test_main.py:209-338`、`tests/frontend/providers.test.mjs:389-497`；详见 §10）。
- [x] `vision_enabled=false` 时后端跳过截图环境变量（`chat.py:208-211`）。
- [x] `settings.json` 以 0600 临时文件 + `os.replace` 写入（S4 已关闭：`plugin_settings.py:88-95`；`tests/backend/test_settings_v2.py:211,220`，Windows 仅验证调用参数）。
- [ ] 打包前完成敏感文件扫描并记录（**测试发布组待做**；本清单 §6 的工作区扫描不等于发布包扫描）。
- [x] 跨源重定向转发 Key 头已处理（S5 已关闭：`net.py:32-71`；`tests/backend/test_net.py:73,80,88`）。

注：S2 已由前端组修复并经规范组独立复核关闭，依据见 §7；当前五项缺口（S1/S2/S4/S5/S6）全部关闭；1.1.2 方案 B 独立复核未新增缺口，依据见 §10。

## 9. 验证记录

> 以下历史轮次（T1、S1/S4/S5/S6、S2）的测试数量、耗时与行号为当时工作树的记录；当前源码行号以 §7 与 §10 为准。

- T1 首轮（规范契约）：本清单基于当前工作区源码逐行核对。规范契约测试：`python -m unittest tests.backend.test_provider_spec -v` → `Ran 29 tests in 0.072s`，`OK (skipped=1)`，`EXIT=0`；跳过项为 Windows 上无 POSIX 权限位（`POSIX permission bits are not meaningful on Windows`）。
- T1 首轮全量：`cmd /c "python -m unittest discover -s tests -v > test-full.log 2>&1 & echo EXIT=%ERRORLEVEL%"` → `Ran 253 tests in 26.370s`，`OK (skipped=3)`，`EXIT=0`；3 个跳过项为 1 个 POSIX 权限位 + 2 个需要 POSIX shell 的卸载测试。验证后已删除 `test-full.log`。
- S1/S4/S5/S6 收尾复核（本轮，规范组独立复跑）：
  - 聚焦：`cmd /c "python -m unittest tests.backend.test_net tests.backend.test_key_handoff tests.backend.test_main tests.backend.test_settings_v2 -v > %TEMP%\deckydsh-spec-focus.log 2>&1 & echo EXIT=%ERRORLEVEL%"` → `EXIT=0`，`Ran 62 tests in 3.320s`，`OK`（无 skipped）。日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus.log`。
  - 全量：`cmd /c "python -m unittest discover -s tests -q > %TEMP%\deckydsh-spec-full.log 2>&1 & echo EXIT=%ERRORLEVEL%"` → `EXIT=0`，`Ran 265 tests in 13.503s`，`OK (skipped=3)`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-full.log`。尾部有 Python 3.14 `tar.extractall` 的 DeprecationWarning（`skills\game-files\scripts\saves.py:168`），不影响结果。
  - S6「不绑端口」独立探针：在本地用 `tests/support` 桩执行，`KeyHandoff(available=lambda: False, address=lambda: "127.0.0.1", ports=[3832])` 的 `start("en")` 返回 `{'phase': 'unavailable', 'url': None}`，随后同一端口 `bind` 成功（`port still free: 3832`）。与 `key_handoff.py:94-101`（当前行号：可用性检查在 `_bind()` 之前）及 `tests/backend/test_key_handoff.py:106` 相互印证。
  - 独立复核结论：S1/S4/S5/S6 实现与测试断言成立，未发现新的安全缺口。
- S2 收尾复核（本轮，规范组独立复跑）：
  - 范围：`git diff src/ tests/frontend/` 7 文件（+669/-111），与 `handoff.md` 记录一致；逐行复核 `SetupPage.tsx`、`providers.ts`、`providerForm.ts`、`ProviderSettings.tsx` 及后端 `main.py`/`api_key.py`/`key_handoff.py`/`models.py` 脱敏路径。
  - 前端：`pnpm run test:frontend` → `EXIT=0`，`tests 32 / pass 32 / fail 0 / skipped 0`，`duration_ms 248.1701`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-frontend-s2.log`。新增用例 `tests/frontend/providers.test.mjs:287` 覆盖 custom 折叠/展开（含改 base_url）、Ollama、全部 `keyOptional=false` 预设与源码断言。
  - 后端聚焦：`python -m unittest tests.backend.test_key_handoff tests.backend.test_main tests.backend.test_settings_v2 tests.backend.test_net -v` → `EXIT=0`，`Ran 62 tests in 3.369s`，`OK`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-backend-s2.log`。
  - 后端全量：`python -m unittest discover -s tests -q` → `EXIT=0`，`Ran 265 tests in 13.500s`，`OK (skipped=3)`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-full-s2.log`；尾部 Python 3.14 `tar.extractall` DeprecationWarning（`skills\game-files\scripts\saves.py:168`），不影响。
  - `pnpm run typecheck` → `EXIT=0`；`git diff --check` → `EXIT=0`（仅 LF→CRLF 警告）。
  - 独立复核结论：S2 实现与测试断言成立，首次设置向导已按已保存服务商完成多服务商化，Header 按钮不再受 `dirty` 影响，Key 校验/保存/脱敏路径未发现新的安全缺口；S2 关闭。
- 敏感扫描见 §6：本轮重跑——工作区仅命中 `tests/backend/test_log.py:18` 测试夹具，无 `.env/.key/.pem`；已跟踪文件命中均为测试夹具（新增 `tests/backend/test_api_key_v2.py:72,77`）与本清单命令文本自身。
- 文件域：T1 首轮本 Bot 只改 `docs/dsh-provider-spec.md`、`docs/security-checklist.md`、`tests/backend/test_provider_spec.py`；S1/S4/S5/S6 收尾复核轮只改 `docs/security-checklist.md` 与 `handoff.md`；S2 收尾复核轮只改 `docs/security-checklist.md`，未改 `src/`、`py_modules/`、`main.py`、`tests/`、`scripts/` 及其他 docs，未 commit/push。三轮均未连接 Steam Deck，未写入任何真实 Key。
- 1.1.2 方案 B 安全复核（本轮，规范组独立复跑）：
  - 范围：1.1.2 发布提交 `94f2b0b` 中方案 B 的 13 文件（后端 `main.py`、`py_modules/providers.py`、`py_modules/key_handoff.py`；前端 `src/` 6 文件；测试 4 文件）；逐行复核 `key_target`、target 全链路、二维码与 `_saved_key` 边界。`package.json`、3 份并行 docs 与 `handoff.md` 同在该提交，不属本轮范围。
  - 后端聚焦：`python -m unittest tests.backend.test_providers tests.backend.test_key_handoff tests.backend.test_main -v` → `EXIT=0`，`Ran 96 tests in 1.124s`，`OK`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus-b.log`。
  - 后端全量：`python -m unittest discover -s tests -q` → `EXIT=0`，`Ran 303 tests in 14.837s`，`OK (skipped=3)`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-full-b.log`；尾部 Python 3.14 `tar.extractall` DeprecationWarning（`skills\game-files\scripts\saves.py:168`），不影响。
  - 前端：`pnpm run test:frontend` → `EXIT=0`，`tests 40 / suites 0 / pass 40 / fail 0 / cancelled 0 / skipped 0 / todo 0 / duration_ms 372.2889`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-frontend-b.log`。
  - 类型检查：`pnpm run typecheck` → `EXIT=0`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-typecheck-b.log`。
  - `git diff --check` → `EXIT=0`（仅 LF/CRLF 提示）。
  - 当前 `HEAD` 复跑（`585ff58`）：聚焦 `FOCUS_EXIT=0`（`Ran 96 tests in 0.927s`，`OK`）；全量 `FULL_EXIT=0`（`Ran 303 tests in 13.444s`，`OK (skipped=3)`）；前端 `FRONTEND_EXIT=0`（`tests 40 / pass 40 / fail 0`，`duration_ms 276.3917`）；`TYPECHECK_EXIT=0`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus-c.log`、`deckydsh-spec-full-c.log`、`deckydsh-spec-frontend-c.log`、`deckydsh-spec-typecheck-c.log`。
  - 敏感扫描见 §6：工作区仅命中 `tests/backend/test_log.py:18` 测试夹具；无 `.env/.key/.pem`；已跟踪文件命中为测试夹具与本清单命令文本自身。
  - 工作树核对：测试首跑时 `git rev-parse --short HEAD` → `eb2d07f`；`git status --short` → 18 个 `M` 文件：方案 B 13 文件、`package.json` 1 文件、队友并行 docs 3 文件（`docs/change-summary.md`、`docs/install-and-rollback.md`、`docs/release-checklist.md`）、`handoff.md` 1 文件；当时本清单尚未修改。主理人随后提交 `94f2b0b`（即上述 18 文件），再提交 `585ff58`（docs 回填）。当前 `HEAD` 为 `585ff58`，`git status --short` 仅 ` M docs/security-checklist.md`；本轮本 Bot 只改 `docs/security-checklist.md`。
  - 独立复核结论：方案 B 实现与测试断言成立，未发现阻塞缺陷或新增安全缺口；主理人提出的两个非阻塞备注已在 §10 记录。本 Bot 未改代码、未 commit/push、未打包、未连接 Steam Deck、未写入任何真实 Key。

## 10. 方案 B 安全复核（1.1.2：手机二维码把 Key 存给未保存的草稿服务商）

- **结论：通过，0 个阻塞缺陷，未发现新增安全缺口。** 复核对象为 1.1.2 发布提交 `94f2b0b` 中的方案 B 13 个文件；本清单的复核改动由主理人单独提交，不改代码与发布包。契约按主理人验收口径：target 只含 `preset/protocol/base_url` 三字段，非法输入抛错不静默修正；换 target 换链接与 token，旧 token 返回 403、旧链接失效；`invalidate()` 清 target 且不回退；`saved_target()` 只在 saved 阶段有效；`_saved_key` 只在协议与规范化端点完全匹配时使用草稿 Key，已保存服务商优先，不改 settings、不缓存、不进入 dsh 环境；页面只显示清洗后的服务商名；快照与页面不出现 target/Key/Base URL。
- **表述边界（不是缺陷）**：`_saved_key` 本身只读，`fetch_models` 对草稿端点不缓存、不重启；但 `KEY_HANDOFF` 的 `on_saved=CHAT.restart`（`main.py:86-91`）对所有 target 生效，扫码保存草稿 Key 成功也会重启 chat。重启后只注入当前已保存 provider 的一个 Key 变量（`chat.py:205-219`），草稿 Key 不会进入 dsh 进程。不能把「`_saved_key` 不重启」误读为「扫码保存不重启」。

### 10.1 target 三字段严格校验（后端）

- `providers.key_target(raw)` 只接受字典且键集合严格等于 `{preset, protocol, base_url}`：`py_modules/providers.py:359-383`（集合比较 `:366-369`）。
- 预设必须存在且 `env_name` 非空，Ollama 直接拒绝：`:371-375`；协议必须属于该预设：`:376-377`；Base URL 必须是非空字符串并走 `normalize_base_url`：`:378-380`；固定端点预设只能使用官方 Base URL（DeepSeek 同时被限定为官方协议）：`:381-382`；返回 `{preset, protocol, base_url, env_name}` 四字段：`:383`。预设表与规范化函数：`:50-135`、`:148-193`。
- 测试 `tests/backend/test_providers.py:173-237`：`KeyTargetTest` 五组用例（`:174` 四字段、`:182` 各预设协议、`:193` DeepSeek 尾斜杠、`:199` localhost 补全、`:204` 非法输入）；最后一组含 21 个子用例，覆盖非字典、缺字段、多 `model`/`env_name`、未知预设/协议、Ollama、DeepSeek 换主机/协议、查询串、userinfo、控制字符、超长、`ftp`，全部 `assertRaises(ValueError)`，证明不静默修正。

### 10.2 target 全链路（前端 → 插件入口 → KeyHandoff）

- 前端类型与桥接只带三字段：`src/utils/backend.ts:75-79`（`ProviderKeyTarget`）、`:116-118`（`keyHandoffStart/State/Stop`）；构造见 `src/utils/providers.ts:129-136`（Ollama、折叠 custom、空 URL 返回 `null`；固定端点用官方 URL；去尾斜杠）；向导把草稿 target 传给二维码：`src/views/SetupPage.tsx:363-364,486-500`；`PhoneHandoff` 只把 target 传给 `keyHandoffStart(getLanguage(), provider, target)` 与 `keyHandoffStop(target)`（状态轮询 `keyHandoffState()` 不带参数）：`:552-571`。
- 插件入口只收三字段，非法 start 立即 `invalidate()` 并返回 `unavailable`：`main.py:273-281`；非法 stop 静默忽略：`:286-294`。只有 `key_target` 产出的四字段才进入内部 `KeyHandoff`：`main.py:281`、`py_modules/key_handoff.py:77-109`。校验与保存按 target 的协议和端点：`main.py:61-83`；`KeyHandoff` 接收与保存：`key_handoff.py:192-215`。
- 测试：`tests/backend/test_key_handoff.py:227-370`（`TargetHandoffTest` 10 个用例）与 `tests/backend/test_main.py:209-338`（12 个用例）；前端 `tests/frontend/providers.test.mjs:349-439`。`test_main.py:209-218` 断言入口把三字段规范化为四字段并透传；`:315-323` 断言非法 stop target 不停任何交接。

### 10.3 换 target / token 与保存前二次校验

- 同一 target 且旧服务仍在时复用链接；换 target 先关闭旧交接，再生成新 token：`py_modules/key_handoff.py:87-91,102`。token 用 `secrets.token_urlsafe(18)`，仅 `waiting` 阶段有效，常量时间比较，20 次错误关闭：`:177-190`；保存前在锁内再次核对 `waiting`、token 与 target，旧 token 或旧 target 的请求返回 403：`:200-204`；成功后 `_close("saved")` 并回调：`:212-214`。
- `invalidate()` 关闭服务、清 target、不回退；`saved_target()` 仅在 saved 阶段返回 target：`:131-136,138-143`。`stop_target()` 只停匹配 target，过期清理不会误停新交接：`:116-129`。
- 测试：`tests/backend/test_key_handoff.py:282`（同 target 复用）、`:290`（换 target 换链接与 token，旧 token 403、旧链接失效）、`:310`（非法 target 失效）、`:320`（invalidate）、`:327`（stop 清 target）、`:333`（stop_target 只停匹配）、`:347`（saved_target 仅 saved）；`tests/backend/test_main.py:237`（非法 target 触发 invalidate 并清空可读 Key）、`:308-339`（stop 的新旧行为、非法 target 忽略、只停匹配 target）。

### 10.4 `_saved_key`、模型探测与 dsh 环境边界

- `_saved_key(protocol, base_url)`：先看已保存服务商，协议相同且规范化端点相同才读其 env（`env_name` 为空时返回空）；否则只在 `saved_target()` 存在、协议相同、规范化端点相同时读草稿 target 的 env：`main.py:94-118`。未保存前的草稿 target 不参与，因为 `saved_target()` 仅在 saved 阶段返回：`py_modules/key_handoff.py:138-143`。
- 只有空 Key 的 `fetch_models`/`test_connection` 会调用 `_saved_key`：`main.py:255-270`。模型列表成功后的 `_cache_models` 只缓存协议与规范化端点都等于已保存服务商的列表，草稿端点不写 settings、不重启：`main.py:125-145`。测试 `tests/backend/test_main.py:281-294` 断言 fetch 收到 target key、`settings.read_bytes()` 未变、`restart.call_count == 0`；`:296-306` 断言 `test_connection` 使用 target key；`:249-256` 断言只在端点匹配时可用；`:258-270` 断言保存前不可用；`:272-279` 断言已保存服务商优先。
- Key 保存到 target 自己的 env 变量：`main.py:75-83`；dsh 子进程只注入当前已保存 provider 的一个 Key 变量：`chat.py:205-219`。草稿 Key 即使已写入 `.env`，在对应服务商未保存前不会进入 dsh 环境。

### 10.5 页面、快照、日志与设置接口不泄漏

- 快照只返回 `phase` 与 `url`，url 只在 waiting 阶段非空：`py_modules/key_handoff.py:149-150`；测试 `tests/backend/test_key_handoff.py:361-370` 断言快照键仅 `phase,url`，页面不含 `openrouter.ai`、`openrouter_api_key`、`openai-completions`、`sk-draft` 与 token。
- 页面上的服务商名只渲染清洗后的值：`key_handoff.py:217-219,363-385`（去控制/不可见字符、折叠空白、≤64 字符、`html.escape`、JSON 中的 `<` 转义）；`SetupPage.tsx:579-585` 保存成功卡只插入服务商名，二维码卡只插入 `state.url`（`:588-598`）。前端 `providerKeyReady`/`providerKeyTarget` 不把 Key 写入 target：`src/utils/providers.ts:118-136`；桥接测试 `tests/frontend/providers.test.mjs:426-439` 断言只传 target，不传 Key/model。
- 服务端日志静默：`key_handoff.py:239-240`；安全响应头：`:242-252`（`Cache-Control: no-store`、`Referrer-Policy: no-referrer`、`X-Content-Type-Options: nosniff`、CSP）；GET 仅接受 `/` + 正确 token：`:254-260`；POST 仅 `/key` 且请求体上限 4096：`:262-276`。
- 设置接口只返回 `has_api_key` 与脱敏 `api_key_masked`：`main.py:302-308`；保存/清除 Key 的接口不返回 Key：`main.py:235-253`。

### 10.6 前端 target 身份与自动前进边界

- `providerTargetKey` 只由 `preset|protocol|base_url` 组成：`src/utils/providerForm.ts:79-80`；模型、vision、缓存等变化不换 target，不重挂交接组件。`SetupPage.tsx` 的 `PhoneHandoff` 以 `targetKey` 为 `key` 并依赖 `[targetKey]`：`:484-500,552-565`；换端点时先清理旧交接，再按新 target 启动。
- Ollama 严格免 Key：`src/utils/providers.ts:118-136` 的 `providerKeyReady`/`providerKeyTarget` 对 Ollama 返回 `null`；折叠的 custom 可选 Key 也不显示二维码，展开后才可扫码：`:129-145,153-156`、`SetupPage.tsx:525-545`。
- 草稿/可选 Key 不自动前进：`SetupPage.tsx:345-349` 只在已保存服务商需要 Key 时 `onNext`；扫码成功 `:493-499` 也仅在 `!dirty && !keyOptional` 时前进。测试 `tests/frontend/providers.test.mjs:441-462`（草稿交接停留成功卡、仅已保存需 Key 自动前进）、`:464-476`（扫码后空 Key 探针放行且不弱化守卫）、`:478-486`（脏草稿不显示已保存脱敏 Key）、`:488-497`（三语文案）。
- 脏草稿才显示二维码、无 target 隐藏：`SetupPage.tsx:484-500`；测试 `providers.test.mjs:410-424`。扫码页只显示草稿服务商名：`SetupPage.tsx:579-585`，测试 `:349-388`。

### 10.7 非阻塞备注（沿用主理人验收口径）

- 已保存服务商协议与端点匹配但 `env_name` 为空（Ollama）时，`_saved_key` 直接返回空，不再查看草稿 target（`main.py:103-109`）。这是方案 B 之前的旧行为，未引入回归，触发路径极罕见。
- `start()` 在 `phase == "saved"` 且同一 target 再次调用时会重开二维码（`key_handoff.py:87-88` 只在旧服务仍存在时复用；saved 阶段已关闭服务）；前端 `PhoneHandoff` 依赖 `[targetKey]`，正常不会触发。不阻塞 1.1.2。
- 除上述两点外，本轮未发现其他安全缺口或需要主理人决策的问题。

### 10.8 实跑与工作树核对

- 见 §9 的 1.1.2 记录：方案 B 提交前同代码工作树与当前 `585ff58` 各跑一次；聚焦后端 96/96、全量后端 303（`OK (skipped=3)`）、前端 40/40、`pnpm run typecheck` 均为 exit 0；`git diff --check` exit 0。当前 `HEAD` 复跑日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus-c.log`、`deckydsh-spec-full-c.log`、`deckydsh-spec-frontend-c.log`、`deckydsh-spec-typecheck-c.log`。
- 敏感扫描见 §6：工作区无 `.env`/`.key`/`.pem`；命中均为测试夹具（`tests/backend/test_log.py:18` 等）与本清单命令文本自身，无真实 Key；另用含连字符的 `sk-` 模式复核，命中 `test_key_handoff.py`、`test_main.py`、`test_provider_spec.py` 中的假值夹具，同样无真实 Key。
- 本轮本 Bot 只修改 `docs/security-checklist.md`；未改 `py_modules/`、`main.py`、`src/`、`tests/`、其他 docs、`handoff.md`；未 commit/push、未打包、未连接 Steam Deck。
