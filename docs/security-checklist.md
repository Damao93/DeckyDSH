# DeckyDSH 多服务商版 · 凭据与配置安全清单

> 审查人：Decky规范组
> 复核：S1/S4/S5/S6 收尾（后端组修复后，由规范组独立复核源码、测试断言与实跑结果）；S2 收尾（前端组修复后，由规范组独立复核前端向导、脱敏路径与实跑结果）；方案 B 安全复核（后端组/前端组交付后，由规范组独立复核草稿 target 全链路、二维码保存与空 Key 探针边界）；1.1.3 安全复核（Key 校验结果细分、拒绝非 ASCII、设置页扫码入口；由规范组独立复核源码、测试断言与实跑结果）
> 审查基线：分支 `feat/multi-provider`，当前提交 `755693f`（`docs: 更正 1.1.3 掌机上传状态`，与 `origin/feat/multi-provider` 同步）；1.1.3 发布提交 `48348c0`（`feat: 区分 Key 校验与默认显示二维码并发布 1.1.3`，18 文件：后端 3、前端 6（含新增 `src/views/PhoneHandoff.tsx`）、测试 6、`package.json`、`docs/install-and-rollback.md`、`handoff.md`）；其后 `4ac84e3`（docs 回填）与 `755693f`（仅 `handoff.md`）；`4ac84e3..755693f` 仅 `handoff.md` 变更；本清单的 1.1.3 复核改动由主理人单独提交（不改代码与发布包）；测试已在 `755693f` 复跑；1.1.2 发布提交 `94f2b0b`、其后的清单复核提交 `82f5e2f` 为前一轮基线；1.1.1 发布提交 `9e773bf`、1.1.0 发布提交 `3137d4e` 更早
> 依据：`C:\Users\Administrator\projects\DeckyDSH-REQUIREMENTS.md` 第 3 条、项目 `AGENTS.md`「密钥红线」、`docs/change-plan.md` §8/§10
> 说明：本清单只记录**已核实**的事实与**明确标注**的缺口；每条给 `py_modules/...:<行号>` 证据。未运行到的验证写在「待验证」里，不冒充通过。

## 0. 结论摘要

| 检查项 | 状态 | 一句话依据 |
| --- | --- | --- |
| Key 只存 `DSH_HOME/.env`，不写入 settings.json | PASS | `api_key.py:26-27,107-114`；`plugin_settings.py:84` 只保存 `provider` 字段，无 Key 字段 |
| `.env` 以 0600 临时文件 + `os.replace` 写入 | PASS（POSIX；Windows 仅尽力） | `api_key.py:139-147` |
| 按 provider 分行、保留其他 provider 的行 | PASS | `api_key.py:107-114`；`read(env_name)` `:90-96` |
| 子进程只注入当前 provider 的一个 Key | PASS | `chat.py:205-219`；基线 env `installer.py:43-54` 不含任何 Key |
| `apiKeyEnv` 仅在「预设需要 Key 且已存 Key」时写入 | PASS | `providers.py:443-444`；`ollama` 的 `env_name=None` `:117`；`custom` 空 Key 省略 |
| Base URL 拒绝 userinfo / 查询串 / 片段 / 控制字符 | PASS | `providers.py:151-172` |
| `/models` 响应有 4 MiB 上限与 15s 超时 | PASS | `models.py:17-18,168,184-185`；`api_key.py:23,68` |
| 日志脱敏（Bearer、`sk-`、敏感字段名、URL 查询串） | PASS（既有能力） | `plugin_log.py:29-47` |
| 前端只拿脱敏值、可清除当前 Key | PASS | `main.py:246-253` 清除当前 env；`main.py:302-308` 返回 `has_api_key` 与 `api_key_masked` |
| Key 保存/清除按当前 provider 的 env 名 | PASS | `main.py:54-58,235-253` |
| `check_api_key` 按当前 provider 校验 | PASS（S1 已关闭） | `main.py:229-233` 按 preset 分流并传 `protocol/base_url`；`api_key.py:47-87`；用例 `tests/backend/test_main.py:145,152,170` |
| 首次设置的手机 Key 交接按当前 provider 校验/保存 | PASS（S6 已关闭） | `main.py:61-83,86-91` 注入 check/save/available；`key_handoff.py:61-75,77-109,192-216`；用例 `tests/backend/test_key_handoff.py:106,119,128`、`tests/backend/test_main.py:170,180,190,198` |
| `vision_enabled=false` 时跳过截图环境变量 | PASS | `chat.py:208-211` 在合并 `agent_context.environment()` 后 `pop("DSH_SCREENSHOT_DIR")` |
| settings.json 写盘权限 | PASS（S4 已关闭；POSIX 0600，Windows 仅验证调用参数） | `plugin_settings.py:88-95`；用例 `tests/backend/test_settings_v2.py:189,197,211,220` |
| HTTP 重定向时 Key 头可能被带到重定向目标 | PASS（S5 已关闭） | `net.py:32-71` 跨源重定向剥离敏感头；用例 `tests/backend/test_net.py:73,80,88` |
| 首次设置页的多服务商向导（S2） | PASS（S2 已关闭） | 向导内嵌服务商选择/协议/Base URL/模型拉取/测试（`src/views/SetupPage.tsx:409-542`）；Key 校验走 `checkApiKey`（`SetupPage.tsx:341-354`、`main.py:229-233`）；就绪判定只看已保存服务商（`SetupPage.tsx:46,116,626`、`src/utils/providers.ts:118-119`）；Header 按钮由纯函数决定（`providers.ts:174-179`、`SetupPage.tsx:368,394-401`）；custom 可选 Key、Ollama 严格免 Key（`providers.ts:69-78,129-156`、`SetupPage.tsx:334,359,438-447,487-505`）；二维码按草稿 target 展示（`SetupPage.tsx:370-375,448-463`，方案 B，见 §10 与 §11）；三语文案已中性化（`src/utils/locales.ts:57-78,351-367,643-659`）；用例 `tests/frontend/providers.test.mjs:233,269,288,307,325,345,359,515`；不泄露 Key |
| 手机二维码给未保存的草稿服务商存 Key（方案 B） | PASS（1.1.2 新增复核） | target 仅三字段严格校验（`providers.py:359-383`）；交接按 target 校验/保存且换 target 即失效（`key_handoff.py:77-143,192-216`）；`_saved_key` 仅在同协议同端点时用已保存的草稿 Key（`main.py:94-118`）；用例 `tests/backend/test_providers.py:173-237`、`tests/backend/test_key_handoff.py:290-457`、`tests/backend/test_main.py:260-338`、`tests/frontend/providers.test.mjs:399-528`；详见 §11（当前行号）与 §10（1.1.2 背景） |
| Key 字符规则两处一致、拒绝非 ASCII（1.1.3） | PASS | `api_key.clean` 与 `models._valid_key` 都拒绝 `ord > 126`、控制字符、引号/`#`/`$`/反引号/反斜杠与超过 256 字符（`api_key.py:30-38`、`models.py:29-35`）；空 Key 只在 `models` 侧允许（本地免 Key 服务），`check` 对非空 Key 一律先 `clean`，直接 `models.fetch` 由 `_valid_key` 拦截（`api_key.py:61-64`、`models.py:152-154`）；用例 `tests/backend/test_api_key_v2.py:155-190`、`tests/backend/test_models.py:127,136` |
| `api_key.check` 固定五结果并原样透传（1.1.3） | PASS | 固定返回 `ok/invalid/malformed/unsupported/network`（`api_key.py:47-87`）；空 Key 默认/DeepSeek 路径→`invalid`、协议路径允许空 Key 探测本地服务；clean 失败→`malformed`；2xx 非 JSON/形状不符→`unsupported`；401/403→`invalid`；传输异常→`network`；协议路径 `models.fetch` 结果原样透传（`:81-87`）；`main.py` 的 `check_api_key` 与 `_handoff_check` 直接透传（`main.py:61-72,229-233`）；用例 `tests/backend/test_api_key_v2.py:202-277`、`tests/backend/test_main.py:170,198`、`tests/backend/test_provider_spec.py:343-363` |
| 扫码页三语与设置页脱敏、空 Key 探针（1.1.3） | PASS | `_receive` 仅 `ok`/`unsupported` 保存并触发 `on_saved`，`unsupported` 返回 `saved_unverified`，其余结果不保存（`key_handoff.py:192-216`）；扫码页三语 `PAGES` 新增文案、JS 把 `saved_unverified` 当成功、`messages` 只含 8 个静态键、服务商名清洗并转义、快照仅 `{phase,url}`（`key_handoff.py:149-150,280-320,373-396`）；设置页二维码 target 跟随草稿、`PhoneHandoff` 不接触明文 Key、`keyCheckOutcome` 语义与 `draftKeyReady` 空 Key 探针守卫（`ProviderSettings.tsx:112,309-312,315-316,361-377`、`PhoneHandoff.tsx:22-35`、`providerForm.ts:17-23`、`SetupPage.tsx:370-375,455-461`）；用例 `tests/backend/test_key_handoff.py:96-135,171-265,345-354`、`tests/backend/test_main.py:207-237`、`tests/frontend/providers.test.mjs:147-232,515-528` |

## 1. Key 的存储边界

### 1.1 只进 `DSH_HOME/.env`

- `api_key.env_file()` 固定返回 `paths.DSH_HOME / ".env"`：`py_modules/api_key.py:26-27`。
- `api_key.save(key, env_name)` 先删除该 env 名的旧行，再追加新行，其他 provider 的行原样保留：`py_modules/api_key.py:107-114`。
- 默认 env 名是 `DEEPSEEK_API_KEY`（兼容旧调用）：`py_modules/api_key.py:19,90,99,103,107`。
- env 名只接受 `^[A-Z][A-Z0-9_]*$`，避免把任意字符串拼进 `.env`：`py_modules/api_key.py:20,39-42`。
- Key 内容拒绝空白、控制字符、非 ASCII（`ord > 126`）、引号、`#`、`$`、反引号、反斜杠，长度上限 256：`py_modules/api_key.py:30-38`。
- settings.json 的 `provider` 块只保存 `preset/protocol/base_url/model/models/models_fetched_at/vision_enabled`，没有 Key 字段：`py_modules/providers.py:348-356`；`plugin_settings.py:84-86`。
- settings.json 旧版迁移只把顶层 `model` 变成 DeepSeek 的 `model`，不迁移也不写入 Key：`py_modules/providers.py:386-395`；`plugin_settings.py:30-45`。

### 1.2 0600 与原子替换

- 写 `.env` 使用固定临时名 `.env.tmp`，以 `0o600` 创建，写完后 `chmod 0o600`，再 `os.replace`：`py_modules/api_key.py:139-147`。
- settings.json 同样以 `0o600` 临时文件 + `os.replace` 写入：`py_modules/plugin_settings.py:88-95`；Windows 上只能验证调用参数（`tests/backend/test_settings_v2.py:211,220`）。
- 读取失败（文件不存在）返回 `None`，不抛异常：`py_modules/api_key.py:150-154`。
- **验证边界**：POSIX 上 0600 有效；Windows 上 `os.chmod` 只影响只读位，不能保证 ACL。测试在 Windows 跳过权限位断言，在 Deck/Linux 上必须保留该断言。

### 1.3 删除与切换

- `api_key.remove(env_name)` 只删指定 env 名那一行，返回是否真的删了：`py_modules/api_key.py:117-127`。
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

- `api_key.mask(key)`：空值返回 `""`；长度 ≤8 返回 `****`；`sk-` 开头返回 `sk-****` + 末 4 位；其他返回 `****` + 末 4 位：`py_modules/api_key.py:130-136`。
- `api_key.has(env_name)` / `has_key()` 只返回布尔：`py_modules/api_key.py:99-100,103-104`。
- `main.py:302-308` 的 `get_settings` 返回 `has_api_key` 与 `api_key_masked`，前端 `src/utils/backend.ts:84-88` 按这两个字段读取；`main.py:246-253` 提供 `clear_api_key`，前端 `src/utils/backend.ts:109` 已声明（`check_api_key` 声明在 `:106`）。
- `get_status` 只返回 `has_api_key` 布尔值（`main.py:208-218`），不返回脱敏值；首次设置页的 Key 步骤就绪判定使用该布尔值（`src/views/SetupPage.tsx:46,116,626`、`src/utils/providers.ts:118-119`），不接触明文。

### 3.2 日志

- 持久化日志的 `redact()` 规则：家目录替换为 `~`；URL 查询串替换为 `?***`；`Bearer`/`Basic` 凭据替换为 `***`；`sk-` 开头的长串替换为 `sk-***`；字段名含 `key/token/secret/password/authorization/cookie/signature` 时只保留字段名、值替换为 `***`：`py_modules/plugin_log.py:29-47`。
- 该脱敏由 `RedactingFormatter` 在写盘前执行：`py_modules/plugin_log.py:50-55`；读取旧日志时也再次 `redact`：`py_modules/plugin_log.py:151-152`。
- `models.py` 明确约定 Key 只出现在请求头，不进入结果、消息或日志：`py_modules/models.py:1-7`；请求头只在 `_headers` 中构造：`py_modules/models.py:48-59`。
- 本轮对 `py_modules/*.py`、`main.py` 的 `log/print` 关键字扫描未发现把 Key 写入日志的语句（命令：`Select-String -Path py_modules\*.py,main.py -Pattern 'mask|redact|secret|api_key|Bearer|x-api-key'` 过滤日志行）。

### 3.3 异常与错误消息

- `models.fetch/test` 不因网络或服务商错误抛异常，返回固定中文消息；消息中不含 Key：`py_modules/models.py:144-187,190-200`。
- `api_key.check` 固定返回 `ok|invalid|malformed|unsupported|network`，不返回请求细节：`py_modules/api_key.py:47-87`。协议路径由 `models.fetch` 产出 `ok/empty/invalid/unsupported/network`，`empty` 归并为 `ok`（`:81-84`）；`invalid/unsupported/network` 原样返回（`:85-86`）；其余未知值兜底为 `network`（`:87`）。
- **待核（低风险）**：`chat.py:222-226` 把 dsh 初始化异常原文放进 `ChatError("start_failed", str(error))`；本轮未证实 dsh 的初始化错误文本是否可能包含请求头或环境值。建议主理人/测试发布组在真实启动失败场景检查前端显示与日志。

### 3.4 前端状态

- 前端只声明 `has_api_key`、`api_key_masked` 和 `provider` 设置，没有声明 Key 明文回传字段：`src/utils/backend.ts:84-88,106-118`。
- 本轮已逐行复核：`ProviderSettings.tsx` 的 Key 只存在组件本地 state（`src/views/ProviderSettings.tsx:112`），保存成功后立即清空（`:170-206`，`:194` 的 `setKey("")`），不从 `get_settings` 回填明文；已存 Key 只显示脱敏值（`ProviderSettings.tsx:390`、`src/views/SetupPage.tsx:481-485`）；输入框以密码类型渲染（`SetupPage.tsx:29-30,472`、`ProviderSettings.tsx:381`）；设置页二维码只传草稿 target，不接触明文 Key（`ProviderSettings.tsx:361-377`、`PhoneHandoff.tsx:22-35`）；用例 `tests/frontend/providers.test.mjs:189`（断言只用 `api_key_masked` 与 bridge RPC）、`:530`（脏草稿不显示已存脱敏值）。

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
- Key 校验失败分两种入口：`models.fetch` 的 `_valid_key` 不通过返回 `invalid`（`py_modules/models.py:29-35,152-154`）；`api_key.check` 对非空 Key 先 `clean`，不通过返回 `malformed` 且不发请求（`py_modules/api_key.py:61-64`）。默认/DeepSeek 路径的空 Key 在 `check` 入口返回 `invalid`（`:65-67`）；协议路径允许空 Key 探测本地免 Key 服务（`:81`，用例 `tests/backend/test_api_key_v2.py:271-277`）。`clean` 与 `_valid_key` 都拒绝 `ord > 126`，规则一致（见 §11.1）。
- **已缓解（S5）**：`net.open_url()` 现在使用 `_SafeRedirectHandler`（`py_modules/net.py:32-71`）。它比较重定向前后 URL 的 origin（scheme、host 小写、默认端口归一），跨源时同时从 `redirected.headers` 与 `redirected.unredirected_hdrs` 删除 `Authorization`、`x-api-key`、`x-goog-api-key`，同源保留；`open_url` 通过 `build_opener(..., _SafeRedirectHandler())` 启用（`:66-71`）。用例 `tests/backend/test_net.py:73`（跨源剥离、非敏感头保留）、`:80`（同源保留）、`:88`（origin 比较覆盖 scheme/host/默认端口）。插件发请求均走 `net.open_url`（`api_key.py:47` 的 `opener=net.open_url`、`models.py:144,190`）。

## 6. 敏感文件与工作区扫描

T1 首轮、S1/S4/S5/S6 收尾复核轮、S2 收尾复核轮、方案 B 安全复核轮与 1.1.3 安全复核轮均执行同一组只读扫描；1.1.3 轮在 `755693f` 上复跑并新增带连字符的短模式：

```powershell
cd C:\Users\Administrator\projects\DeckyDSH
$files = Get-ChildItem -Recurse -File -Force |
  Where-Object { $_.FullName -notmatch '\\\.git\\|\\node_modules\\|\\dsh\\|\\dist\\|\\__pycache__\\' }
$files | Select-String -Pattern 'sk-[A-Za-z0-9_-]{8,}' -Encoding utf8   # 短模式：含连字符
$files | Select-String -Pattern 'sk-[A-Za-z0-9]{20,}' -Encoding utf8     # 长模式：不含连字符
$files | Select-String -Pattern '-----BEGIN [A-Z ]*PRIVATE KEY-----' -Encoding utf8
$files | Where-Object { $_.Name -eq '.env' -or $_.Extension -in '.key','.pem' }
git grep -n -I -E 'sk-[A-Za-z0-9_-]{8,}' -- . ':!dsh'
git grep -n -I -E 'sk-[A-Za-z0-9]{20,}' -- . ':!dsh'
git grep -n -I -e '-----BEGIN [A-Z ]*PRIVATE KEY-----' -- . ':!dsh'
```

- 1.1.3 轮结果（`755693f`，只计数不打印内容）：工作区 122 个文件（排除 `\.git\`、`node_modules\`、`dsh\`、`dist\`、`__pycache__\`）；短模式命中 80 行、分布在 6 个文件，全部为测试夹具假值（`tests/backend/test_api_key_v2.py`、`test_key_handoff.py`、`test_log.py`、`test_main.py`、`test_models.py`、`test_provider_spec.py`）；长模式 0 行、私钥头 0 行；按 `.env`/`.key`/`.pem` 过滤得到 0 个文件。被排除的 `dsh/` 子模块内只有 2 个上游模板（`dsh\apps\desktop\.env.macos.example`、`dsh\apps\desktop\.env.windows.example`），无真实 `.env/.key/.pem`。
- 1.1.3 轮已跟踪文件：`git grep` 短模式 80 行（与工作区同 6 个测试文件），长模式 0 行，私钥头 0 行；未跟踪文件 0 个（`git status --short` 在本轮开始复核时无输出）。本文档不写任何命中的假值字面量，避免扫描自命中。
- 交付前要求：测试发布组在打包目录（排除 `dsh/`、`node_modules/`、`dist/`）重复扫描，并把输出写入测试发布报告；不得把真实 `.env` 打进 ZIP。

## 7. 缺口与处置状态

> T1 首轮发现的 S1/S4/S5/S6 由 Decky后端组修复；Decky规范组在本轮独立复核源码、测试断言并复跑聚焦/全量测试，四项均关闭。S2 由 Decky前端组修复（向导多服务商化 + Header 按钮判定修复）；Decky规范组本轮独立复核前端 diff、脱敏路径与实跑测试，S2 已关闭。五项均已关闭。1.1.2 的方案 B 另做独立安全复核，未新增缺口（见 §10）；1.1.3 的 Key 校验细分、非 ASCII 拒绝与设置页扫码入口另做独立安全复核，未新增缺口（见 §11）；下表行号已同步到 1.1.3 后的当前工作树 `755693f`。

| 编号 | 状态 | 证据 | 结论/影响 |
| --- | --- | --- | --- |
| S1 | **已关闭**（后端组修复，规范组独立复核） | 实现：`main.py:229-233`（deepseek 走默认端点，其余传当前 `protocol/base_url`）；`api_key.py:47-87` 已支持这两个参数并固定返回五种结果；手机交接校验同样分流 `main.py:61-72`。测试：`tests/backend/test_main.py:145`（deepseek 只传 key）、`:152`（openai/gemini/custom 传 protocol/base_url）、`:170`（五结果透传） | 首次设置页的 Key 校验与当前服务商一致；设置页通用测试仍走 `test_connection`（`main.py:266-270`） |
| S2 | **已关闭**（前端组修复，规范组独立复核） | 实现：向导内嵌服务商选择/协议/Base URL/模型拉取/测试/vision（`SetupPage.tsx:409-542`）；`useProviderForm` 传入 `checkApiKey` 与 `onKeySaved`（`SetupPage.tsx:341-354`）；就绪判定 `providerKeyReady`（`SetupPage.tsx:46,116,626`、`providers.ts:118-119`）；Header 按钮纯函数 `keyStepHeaderButtons`（`providers.ts:174-179`、`SetupPage.tsx:368,394-401`），「稍后再填」仅需 Key 预设显示（`SetupPage.tsx:401`）；custom 可选 Key 区与 Ollama 严格免 Key（`providers.ts:69-78,129-156`、`SetupPage.tsx:334,359,438-447,487-505`）；二维码跟随草稿 target（`providers.ts:129-142`、`SetupPage.tsx:370-375,448-463`，方案 B，见 §10 与 §11）；三语文案中性化（`locales.ts:57-78,351-367,643-659`）。测试：`tests/frontend/providers.test.mjs:359`（Header 只随已保存预设）、`:345`（Key 步骤文案不再写死 DeepSeek）、`:325`（custom 可选 Key 不自动前进）、`:288`（custom 按需展开、Ollama 永不展开）、`:269`（二维码跟随草稿端点、免 Key 预设无 QR）、`:307`（向导按已保存服务商判定就绪）、`:399`（交接 target 绑定端点、不含模型）、`:233`（已存服务商就绪判定）、`:515`（扫码后空 Key 探针） | 首次设置向导已支持多服务商选择与按当前服务商校验/保存 Key；Key 仍只经 `check_api_key`/`save_api_key` 处理，前端仅显示 `api_key_masked`，不泄露 Key |
| S4 | **已关闭**（后端组修复，规范组独立复核） | 实现：`plugin_settings.py:88-95`（`os.open(..., 0o600)` → 写入 → `chmod 0o600` → `os.replace`）。测试：`tests/backend/test_settings_v2.py:189`（失败不破坏旧文件）、`:197`（临时文件后替换）、`:211`（断言 open 模式与 chmod 参数）、`:220`（POSIX 权限位断言，Windows 跳过） | settings.json 不含 Key；POSIX 上 0600，Windows 上只能验证调用参数，Deck/Linux 发布前需保留该断言 |
| S5 | **已关闭**（后端组修复，规范组独立复核） | 实现：`net.py:32-71`（`_SENSITIVE_HEADERS`、`_origin`、`_same_origin`、`_SafeRedirectHandler`、`open_url`）。测试：`tests/backend/test_net.py:73`（跨源剥离三个敏感头并保留 `x-test`）、`:80`（同源保留）、`:88`（scheme/host/默认端口比较） | 跨源重定向不再转发 Key 头；同源重定向保持原有行为 |
| S6 | **已关闭**（后端组修复，规范组独立复核） | 实现：`key_handoff.py:61-75,77-109`（注入 `available`，`start()` 在绑端口前返回 `unavailable`；方案 B 后带 target 的交接不依赖已保存可用性）、`:192-216`（`_receive` 调注入的 check/save；仅 `ok`/`unsupported` 保存并触发 `on_saved`）；`main.py:61-83`（按当前 provider 校验/保存，Ollama 等无 env 的 provider 不可用）；三语文案 `key_handoff.py:280-320` 已中性化并含 `saved_unverified`。测试：`tests/backend/test_key_handoff.py:106,119,128`；`tests/backend/test_main.py:170,180,190,198`；「不绑端口」另由规范组独立探针补证（见 §9） | 手机 Key 交接按当前 provider 校验并写入对应 env；Ollama 等无 Key provider 启动即 `unavailable`，不绑端口、不启动线程/定时器；方案 B 下带草稿 target 的交接按 target 校验，见 §10 |

## 8. 逐项审查清单（可勾选）

- [x] Key 不写入 settings.json、patch 文件、日志、前端状态。
- [x] `.env` 使用 0600 临时文件 + `os.replace`，按 env 名分行保留其他行。
- [x] 子进程环境只注入当前 provider 的一个 Key 变量。
- [x] `apiKeyEnv` 只在已存 Key 时输出；Ollama/空 Key custom 省略。
- [x] Base URL 拒绝 userinfo、查询串、片段、控制字符，只允许 http/https。
- [x] `/models` 有 4 MiB 上限、15 秒超时、按协议鉴权、固定错误消息。
- [x] 日志脱敏覆盖 Bearer、`sk-`、敏感字段名、URL 查询串。
- [x] `main.py` 的 Key 保存/清除/脱敏已接当前 provider（`main.py:235-253,302-308`）。
- [x] `check_api_key` 按当前 provider 校验（S1 已关闭：`main.py:229-233`；`api_key.py:47-87`；`tests/backend/test_main.py:145,152,170`）。
- [x] 手机 Key 交接按当前 provider 校验并保存（S6 已关闭：`main.py:61-83`；`key_handoff.py:61-75,77-109,192-216`；`tests/backend/test_main.py:170,180,190,198`、`tests/backend/test_key_handoff.py:106,119,128`）。
- [x] 首次设置向导按已保存服务商选择/校验/保存 Key（S2 已关闭：`SetupPage.tsx:341-354,409-542`；`providers.ts:118-119,174-179`；`tests/frontend/providers.test.mjs:307,345,359`）。
- [x] 手机二维码把 Key 存给未保存的草稿服务商（方案 B，1.1.2 新增复核：`providers.py:359-383`、`key_handoff.py:77-143,192-216`、`main.py:94-118`；`tests/backend/test_providers.py:173-237`、`tests/backend/test_key_handoff.py:290-457`、`tests/backend/test_main.py:260-338`、`tests/frontend/providers.test.mjs:399-528`；详见 §11（当前行号）与 §10（1.1.2 背景））。
- [x] Key 字符规则两处一致并拒绝非 ASCII（1.1.3：`api_key.py:30-38`、`models.py:29-35`；`tests/backend/test_api_key_v2.py:155,163,169,175`、`tests/backend/test_models.py:127,136`）。
- [x] `api_key.check` 固定五结果并原样透传（1.1.3：`api_key.py:47-87`、`main.py:61-72,229-233`；`tests/backend/test_api_key_v2.py:202-277`、`tests/backend/test_main.py:170,198`）。
- [x] 扫码页三语、设置页脱敏与空 Key 探针（1.1.3：`key_handoff.py:192-216,280-320,373-396`、`ProviderSettings.tsx:309-312,361-377`、`PhoneHandoff.tsx:22-35`、`providerForm.ts:17-23`、`SetupPage.tsx:370-375,455-461`；`tests/backend/test_key_handoff.py:96-135,171-265,345-354`、`tests/frontend/providers.test.mjs:147-232,515-528`）。
- [x] `vision_enabled=false` 时后端跳过截图环境变量（`chat.py:208-211`）。
- [x] `settings.json` 以 0600 临时文件 + `os.replace` 写入（S4 已关闭：`plugin_settings.py:88-95`；`tests/backend/test_settings_v2.py:211,220`，Windows 仅验证调用参数）。
- [ ] 打包前完成敏感文件扫描并记录（**测试发布组待做**；本清单 §6 的工作区扫描不等于发布包扫描）。
- [x] 跨源重定向转发 Key 头已处理（S5 已关闭：`net.py:32-71`；`tests/backend/test_net.py:73,80,88`）。

注：S2 已由前端组修复并经规范组独立复核关闭，依据见 §7；当前五项缺口（S1/S2/S4/S5/S6）全部关闭；1.1.2 方案 B 与 1.1.3 安全复核均未新增缺口，依据见 §10、§11。

## 9. 验证记录

> 以下历史轮次（T1、S1/S4/S5/S6、S2、1.1.2 方案 B、1.1.3）的测试数量、耗时与行号为当时工作树的记录；当前源码行号以 §7 与 §11 为准（§10 为 1.1.2 复核时行号）。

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
- 1.1.3 安全复核（本轮，规范组独立复跑）：
  - 范围：1.1.3 发布提交 `48348c0` 的 18 文件（后端 `py_modules/api_key.py`、`py_modules/key_handoff.py`、`py_modules/models.py`；前端 `src/` 6 文件含新增 `src/views/PhoneHandoff.tsx`；测试 6 文件；`package.json`、`docs/install-and-rollback.md`、`handoff.md`）；逐行复核 `clean`/`_valid_key`、`check` 五结果、`_receive` 保存边界、扫码页三语与转义、设置页/向导二维码与空 Key 探针。`main.py` 不在该提交内（1.1.2 后未改）。
  - 后端全量：`python -m unittest discover -s tests -q` → `FULL_EXIT=0`，`Ran 323 tests in 13.499s`，`OK (skipped=3)`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-full-113-755.log`。
  - 后端聚焦：`python -m unittest tests.backend.test_api_key_v2 tests.backend.test_key_handoff tests.backend.test_main tests.backend.test_models tests.backend.test_provider_spec -q` → `FOCUS_EXIT=0`，`Ran 157 tests in 0.824s`，`OK (skipped=1)`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus-113-755.log`。
  - 前端：`pnpm run test:frontend` → `FRONTEND_EXIT=0`，`tests 43 / suites 0 / pass 43 / fail 0 / cancelled 0 / skipped 0 / todo 0 / duration_ms 262.0378`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-frontend-113-755.log`。
  - 类型检查：`pnpm run typecheck` → `TYPECHECK_EXIT=0`；日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-typecheck-113-755.log`（stderr 的 PowerShell NativeCommandError 是 tsc 写 stderr 的提示，退出码 0）。
  - 当前 `HEAD` 复跑（`755693f`）：上述四个命令均 exit 0；同一批测试在 `4ac84e3` 上也各跑过一次（同样 323/157/43/exit 0，日志后缀 `-final`），代码与 `48348c0` 一致，`4ac84e3..755693f` 仅 `handoff.md` 变更。
  - 敏感扫描见 §6：工作区 122 文件，短模式 6 文件 80 行（均测试夹具假值），长模式 0、私钥头 0、真实 `.env/.key/.pem` 0；已跟踪短模式 80 行、长模式 0、私钥头 0；未跟踪 0；`dsh/` 子模块内仅 2 个上游 `.env.*.example` 模板。
  - 工作树核对：`git rev-parse --short HEAD` → `755693f`；`git status -sb` → `## feat/multi-provider...origin/feat/multi-provider`；`git status --short` 在本轮开始复核时无输出。主理人此前提交 `48348c0`（1.1.3）、`4ac84e3`、`755693f`；本 Bot 随后只修改 `docs/security-checklist.md`，未改代码、测试、其他 docs 与 `handoff.md`，未 commit/push、未打包、未连接 Steam Deck、未写入任何真实 Key。
  - 独立复核结论：六项验收全部通过，0 个阻塞缺陷，未发现新增安全缺口；逐项证据见 §11。

## 10. 方案 B 安全复核（1.1.2：手机二维码把 Key 存给未保存的草稿服务商）

> §10 的行号为 1.1.2 复核时工作树（`94f2b0b`）的记录，未随 1.1.3 重新编号；1.1.3 后的当前行号与结论见 §11。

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

## 11. 1.1.3 安全复核（Key 校验结果细分、拒绝非 ASCII、设置页扫码入口）

- **结论：通过，0 个阻塞缺陷，未发现新增安全缺口。** 复核对象为 1.1.3 发布提交 `48348c0` 的 18 个文件（当前 `HEAD` `755693f` 与其后仅 docs/handoff 变更）；本清单的复核改动由主理人单独提交，不改代码与发布包。六项验收逐条如下（行号为 `755693f` 工作树）。
- **实跑**：见 §9 的 1.1.3 记录（`755693f`：后端全量 323、聚焦 157、前端 43、`pnpm run typecheck`，全部 exit 0）；敏感扫描见 §6。
- **文件域**：本 Bot 只改 `docs/security-checklist.md`；未改 `py_modules/`、`main.py`、`src/`、`tests/`、其他 docs、`handoff.md`；未 commit/push、未打包、未连接 Steam Deck、未写入任何真实 Key。

### 11.1 Key 字符规则两处一致，拒绝非 ASCII 与原有规则

- `api_key.clean`（`py_modules/api_key.py:30-38`）：先 trim；拒绝非字符串、空串、长度 >256、任意 `isspace()` 字符、`ord < 33`、`ord > 126`，以及 `"`、`'`、`#`、`$`、反引号、反斜杠共 6 个特殊字符（`:36-37` 的字符集）。非 ASCII（含中文、全角符号、零宽字符）被 `ord > 126` 拒绝。
- `models._valid_key`（`py_modules/models.py:29-35`）：同样的长度上限与字符规则；空 Key 返回 `True`（`:31-32`，本地免 Key 服务的设计），不 trim（比 `clean` 更严格）。
- 两处一致性由 `tests/backend/test_api_key_v2.py:175` 逐字符对照（`:186-190` 标注空 Key 是唯一有意差异）；非 ASCII 用例 `tests/backend/test_api_key_v2.py:163`、`tests/backend/test_models.py:136`；ASCII 边界与长度 `tests/backend/test_api_key_v2.py:169`。
- 无绕过路径：`api_key.check` 对任何非空 Key 先 `clean`，失败返回 `malformed` 且不发请求（`py_modules/api_key.py:61-64`；用例 `tests/backend/test_api_key_v2.py:226,263`）；直接调用 `models.fetch` 时由 `_valid_key` 拦截（`py_modules/models.py:152-154`）；`api_key.save` 同样先 `clean`，不会把 malformed 写入 `.env`（`py_modules/api_key.py:111`；用例 `tests/backend/test_api_key_v2.py:192`）。`check` 对 falsy 非字符串（如 `None`）跳过 `clean` 并走空 Key 分支，不会作为 Key 发出。

### 11.2 `api_key.check` 固定五结果、空 Key 与透传边界

- 五结果固定为 `ok|invalid|malformed|unsupported|network`（`py_modules/api_key.py:47-57` 的 docstring）；旧两参调用兼容（`:59-60`，用例 `tests/backend/test_api_key_v2.py:279`）。
- 分支：非空 Key `clean` 失败→`malformed`（`:61-64`）；默认/DeepSeek 路径空 Key→`invalid`（`:65-67`，用例 `:233`）；协议路径空 Key 允许，发无 Authorization 的探测请求（`:68-81`，用例 `:271-277`）；401/403→`invalid`，其他 HTTP→`network`（`:72-73`，用例 `:210`）；传输异常→`network`（`:74-75`，用例 `:215`）；2xx 非 JSON→`unsupported`（`:76-79`），形状不符→`unsupported`（`:80`，用例 `:221`）；协议路径 `models.fetch` 结果原样返回（`:81-87`，用例 `:248,279`）；未知结果兜底 `network`（`:87`）。
- `main.py` 的 `check_api_key`（`main.py:229-233`）与 `_handoff_check`（`main.py:61-72`）直接透传返回值，不做折叠或重映射；用例 `tests/backend/test_main.py:170`（check_api_key 五结果）、`:198`（交接五结果）、`tests/backend/test_provider_spec.py:349`（协议路径五结果映射）、`:361-363`（malformed 不发请求）。
- **表述边界（非阻塞）**：默认/DeepSeek 路径空 Key 返回 `invalid`、协议路径允许空 Key 是 1.1.2 已有的有意设计（本地免 Key 服务，如 Ollama）；`clean("")` 拒绝与 `_valid_key("")` 允许是唯一差异，已在 §11.1 说明，不构成绕过。

### 11.3 `_receive` 保存边界与 `on_saved`

- `py_modules/key_handoff.py:192-216`：锁内复制 target（`:194`）；token 失败→403 `"expired"`（`:195-196`）；调 `_check(key, target)`（`:197`）；仅 `ok`/`unsupported` 继续（`:198-199`）；`saved_result = "ok" if result == "ok" else "saved_unverified"`（`:200`）；锁内复核 `waiting`、token、target，失败→403 且不保存（`:201-205`）；保存异常→200 `invalid`（`:206-212`）；`_close("saved")`（`:213`）；锁外触发 `on_saved`（`:214-215`）；返回 `saved_result`（`:216`）。
- 因此 `malformed`/`invalid`/`network` 与过期 token 都不保存、不触发 `on_saved`；`unsupported` 保存并返回 `saved_unverified`、仍触发 `on_saved`。
- 用例：ok `tests/backend/test_key_handoff.py:77`；invalid 不保存 `:96`；malformed 不保存 `:106`；network 不保存 `:119`；unsupported 保存并 `saved_unverified` `:128`；错误 token 不进 check `:138`；超过 20 次关闭 `:143`；target 场景 `:324`（提交 target）、`:345`（unsupported 保存，`:349` saved_unverified、`:350` checked、`:351` saved、`:352` notified、`:353` saved_target、`:354` snapshot）、`:356`（malformed 不保存，`:362` saved 空、`:363` notified 空、`:365` waiting）；`tests/backend/test_main.py:207`（unsupported 草稿保存，`:217-218` saved_unverified）、`:225`（malformed 不保存，`:237` 无 `.env`）。
- `main.py` 的 `check_api_key`/`_handoff_check` 已核对为直接透传（见 §11.2）；`main.py` 不在 1.1.3 提交内。

### 11.4 扫码页三语、`messages` 键、服务商名转义与快照

- 三语 `PAGES`（`py_modules/key_handoff.py:280-320`）：en `:281-293`、zh-CN `:294-306`、zh-TW `:307-319`，各含 `saved_unverified` 文案（`:286`、`:299`、`:312`）；三语覆盖与中性服务商名用例 `tests/backend/test_key_handoff.py:171,177`，新结果文案 `:190`，中文页 `:204`，JS 成功判定 `:198`。
- 页面模板把 `saved_unverified` 与 `ok` 同等视为成功：`key_handoff.py:368` 的 `const good=r==="ok"||r==="saved_unverified";`；提交时 `key:k.value.trim()`（`:367`）。
- `render_page` 的 `messages` 只注入 8 个静态键（`checking/ok/saved_unverified/malformed/invalid/unsupported/network/expired`，`key_handoff.py:393-395`）；`<` 在 JSON 中转为 `\u003c`（`:395`）。
- 服务商名先由 `_provider_name` 去控制/不可见字符、折叠空白、截断 64 字符（`key_handoff.py:373-383`），`render_page` 再 `html.escape`（`:392`）；用例 `tests/backend/test_key_handoff.py:216`（三语显示）、`:236`（转义）、`:244`（不进 script）、`:251`（控制/零宽）、`:258`（64 字符截断）、`:223,230`（空/非字符串保持中性）。
- 快照只返回 `phase` 与 `url`（`key_handoff.py:149-150`）；用例 `tests/backend/test_key_handoff.py:446-455` 断言快照键仅 `{phase,url}`，且快照与页面都不含 `openrouter.ai`、`openrouter_api_key`、`openai-completions`、`sk-draft` 与 token；页面不含 Key/端点另见 `:263`。

### 11.5 前端设置页二维码、`PhoneHandoff`、`keyCheckOutcome` 与空 Key 探针

- 设置页二维码 target 来自草稿：`ProviderSettings.tsx` 用 `providerKeyTarget(draft, true)` 计算 `keyTarget` 并传给 `PhoneHandoff`（`src/views/ProviderSettings.tsx:315-316,361-377`）；`draftKeyReady` 以草稿 target 是否等于 `handoffSavedKey` 判定（`:309-312`），草稿与已保存服务商不一致时不显示旧脱敏值（`:388-396`），并显示 `keyQrDraftNote`（`:377`）。用例 `tests/frontend/providers.test.mjs:210`（设置页扫码跟随草稿并断言 outcome）、`:189`（设置页脱敏与 RPC）。
- `PhoneHandoff` 不接触明文 Key：props 只有 `{t, provider, target, targetKey, onSaved}`（`src/views/PhoneHandoff.tsx:22-28`）；启动/清理/轮询只传 target 或调用无参 `keyHandoffState()`（`:31-41`）；`saved` 阶段只回调 `onSaved(targetKey)`（`:42`）；成功卡只显示服务商名（`:50-56`）；不调用 `onNext`。用例 `tests/frontend/providers.test.mjs:478`（桥接只带 target，不带 Key/model）。
- `keyCheckOutcome`（`src/utils/providerForm.ts:17-23`）：`ok`→保存、无提示、可推进（`:18`）；`unsupported`→保存、提示 `keyUnsupportedSaved`、不推进（`:19`）；`malformed`→不保存、提示 `keyMalformed`（`:20`）；`invalid`→不保存、提示 `keyInvalid`（`:21`）；其余（`network`）→不保存、提示 `keyNetwork`（`:22`）。类型五值见 `src/utils/backend.ts:31`；用例 `tests/frontend/providers.test.mjs:147`。
- `draftKeyReady` 仅在 target 匹配时放行空 Key 探针：向导既把回调传给 `useProviderForm`（`SetupPage.tsx:345-348`），也以独立 `const draftKeyReady = targetKey !== "" && handoffSavedKey === targetKey`（`:372`）控制提示与空 Key 探针；设置页 `emptyKeyNotice` 仅在无提示时放行（`ProviderSettings.tsx:123-125`），两处空 Key 探针守卫在 `ProviderSettings.tsx:231,260`；用例 `tests/frontend/providers.test.mjs:515-528`（断言两处 `if (!value && emptyKeyNotice)`，且不弱化守卫）、`:530`（脏草稿不显示已存脱敏值）。
- 扫码保存后的自动前进边界：`SetupPage.tsx:455-461` 在 `!dirty && !keyOptional` 时才 `onNext()`（`:460`）；custom 默认展开、可收起、不自动前进（`:334,359,487-505`，用例 `tests/frontend/providers.test.mjs:325`）；Ollama 严格免 Key（`providers.ts:69-78,129-156`，用例 `:288`）。
- 三语文案：新增 `keyMalformed`/`keyUnsupportedSaved`/`settingsKeyQr`/`keyQrDraftNote` 在 en（`locales.ts:72-73,235-236`）、zh-CN（`:366-367,529-530`）、zh-TW（`:658-659,821-822`）；用例 `tests/frontend/providers.test.mjs:540,551`。

### 11.6 清单更新、实跑证据与文件域

- 本清单新增 §11，并同步 1.1.3 后的过期行号（§0、§1、§3、§5、§6、§7、§8、§9）；§10 保留为 1.1.2 背景并加行号说明。基线为 `755693f`；1.1.3 发布提交 `48348c0`；其后 `4ac84e3`、`755693f` 仅 docs/handoff 变更。
- 实跑（`755693f`，规范组独立复跑）：后端全量 `Ran 323 tests in 13.499s`、`OK (skipped=3)`、exit 0；后端聚焦 `Ran 157 tests in 0.824s`、`OK (skipped=1)`、exit 0；前端 `tests 43 / pass 43 / fail 0`、exit 0；`pnpm run typecheck` exit 0。日志见 §9。
- 敏感扫描：见 §6 的 1.1.3 轮结果；工作区与已跟踪文件均无真实 Key/私钥/真实 `.env`；短模式 80 行命中全部为测试夹具假值。
- 工作树：`git status -sb` 为 `## feat/multi-provider...origin/feat/multi-provider`，`git status --short` 在本轮开始复核时无输出，复核结束后仅有 ` M docs/security-checklist.md`（本清单改动，待主理人提交）。本 Bot 未 commit/push、未打包、未连接 Steam Deck、未写入任何真实 Key。
- **逐项验收对应**：①→§11.1；②→§11.2；③→§11.3；④→§11.4；⑤→§11.5；⑥→§11.6（即本节）。六项全部通过，0 个阻塞。
