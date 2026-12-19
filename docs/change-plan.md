# DeckyDSH 多服务商改造 · 改动方案与任务分解

> 版本：v1（2026-12-19）｜负责人：DeckyDSH主理人
> 依据：`C:\Users\Administrator\projects\DeckyDSH-REQUIREMENTS.md`、dsh 0.2.2-rc.2 源码（子模块 `dsh/`）、`runtime/manifest.json`。
> 本文是执行契约：接口、字段、文件域、验收口径以本文为准；与实现冲突时先改文档再改代码。

## 1. 目标

把「仅支持 DeepSeek 官方 API」的 DeckyDSH 改成通用多服务商版，同时**完整保留**原有掌机功能（快捷菜单聊天、按 X 本地 SenseVoice 语音、游戏截图、存档备份等内置技能、手动审批、手机扫码交 Key）。

核心能力（对应需求原文）：

1. 服务商预设 + 自定义（OpenAI 兼容中转站）。
2. 协议可选：`openai-completions` / `openai-responses` / `anthropic-messages` / `google-generative-ai`。
3. Base URL 规范化。
4. 「获取模型」自动拉取 `/models` 并缓存；失败给原因并允许手填模型 ID。
5. 动态生成 `acp.patch.yml`（DeepSeek 官方仍走官方路由，行为不变）。
6. 旧 `settings.json` 自动迁移。
7. API Key 安全：只进 `DSH_HOME/.env`（0600），按 provider 分行；日志/前端只出现脱敏值；子进程环境变量最小白名单。
8. 「支持看图」开关：关闭时模型声明为纯文本，并跳过聊天截图/给出友好提示。
9. Decky 设置页 UI：预设、协议、Base URL、脱敏 Key、「获取模型」、模型下拉 + 手填兜底、「支持看图」、「测试连接」，适配窄屏与手柄导航。
10. 全量测试、标准 ZIP、SHA-256、改动摘要、安装与回滚步骤。

## 2. 已核实的 dsh 规范结论（详见 `docs/dsh-provider-spec.md`）

- acp profile = base bundle + acp-app；base bundle 已内置 `llm-pi-ai`、`llm-deepseek`（`deepseek-official`）、`llm`、`agent-default-model`。
- pi-ai 路由 id（`providers` 字典的 key）= harness provider id；acp 的 `provider` 填同一个 id。一个 provider 只能用一种协议。
- `apiKeyEnv`：写了但环境变量缺失/为空 → `MISSING_CREDENTIAL` 直接报错；**不写**则交给 pi-ai 原生发现（仅对内置 catalog provider 成立；`decky-*` 自定义 route 省略即不带认证）。→ 无 Key 的本地服务必须**省略 `apiKeyEnv`**，不得写假 Key。
- 协议字符串仅四种：`openai-completions`、`openai-responses`、`anthropic-messages`、`google-generative-ai`。
- 模型列表接口（`discovery.ts`）：
  - OpenAI 类：`GET {baseURL去尾斜杠}/models`，`Authorization: Bearer <key>`；
  - Gemini：`GET {base}/models?pageSize=1000`，`x-goog-api-key: <key>`；
  - Anthropic：`GET {root}/v1/models?limit=1000`，`x-api-key` + `anthropic-version: 2023-06-01`（root = base 去尾斜杠，若以 `/v1` 结尾则去掉 `/v1`，仅列表用）；
  - 响应体上限 4 MiB；解析接受 `data` 数组与 `models` map。
- Decky 自有扩展（与 dsh 的差异，见 `docs/dsh-provider-spec.md` §8）：`models` 数组与顶层数组也接受；Gemini 不按 `generateGenerationMethods` 过滤；空列表返回独立 `empty` 状态。
- DeepSeek 官方路由（`llm-deepseek`）自带 `/models` 跟随（仅当 models 为默认且 origin 为 `https://api.deepseek.com`，用 `x-api-key`），服务端列表与内置两模型按 id 合并、**无别名映射**，未列出的 id 原样透传；官方 `/models` 实际返回 id 未联网证实（`deepseek-flash`、`deepseek-v4-pro`）。DeepSeek 预设保持 `provider: deepseek-official`，不写 `llm-pi-ai` 段。
- **patch 是整份替换，不深合并**（`dsh/vendor/include/src/patch.ts:102-105`）：`- id: acp` 必须同时写 `provider` 与 `model`；`- id: system-prompt` 必须重述 `personaPrefix`；`- id: permission` 必须重述 `presets`。`--patch` 位于最高层；dsh web Models 页写 profile 层，遇同名 route 被覆盖时直接报错（`config-editor/src/index.ts:134-140`），不会静默生效。

## 3. 服务商预设（`py_modules/providers.py` 的 `PRESETS`）

| preset | 显示名 | 路由 id | 默认协议 | 默认 Base URL | Key 环境变量 | 需 Key |
|---|---|---|---|---|---|---|
| `deepseek` | DeepSeek 官方 | `deepseek-official`（官方路由） | 官方路由（不可选） | `https://api.deepseek.com`（固定） | `DEEPSEEK_API_KEY` | 是 |
| `openai` | OpenAI | `decky-openai` | `openai-completions`（可切 `openai-responses`） | `https://api.openai.com/v1` | `OPENAI_API_KEY` | 是 |
| `openrouter` | OpenRouter | `decky-openrouter` | `openai-completions` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | 是 |
| `gemini` | Google Gemini | `decky-gemini` | `google-generative-ai` | `https://generativelanguage.googleapis.com/v1beta` | `GEMINI_API_KEY` | 是 |
| `siliconflow` | 硅基流动 SiliconFlow | `decky-siliconflow` | `openai-completions` | `https://api.siliconflow.cn/v1` | `SILICONFLOW_API_KEY` | 是 |
| `ollama` | 本地 Ollama / llama.cpp | `decky-ollama` | `openai-completions` | `http://127.0.0.1:11434/v1` | **无**（省略 `apiKeyEnv`） | 否 |
| `custom` | 自定义 OpenAI 兼容中转站 | `decky-custom` | `openai-completions`（四种可选） | 用户填写 | `DECKYDSH_CUSTOM_API_KEY` | 可选 |

说明：

- 预设的 `base_url` 允许用户覆盖（用于反向代理），但 `deepseek` 预设固定官方地址；想用 DeepSeek 兼容中转站请选 `custom`。
- 除 `deepseek` 外，预设的默认模型为空：由「获取模型」或手填产生；`deepseek` 默认 `deepseek-flash`，缓存列表初始为 `deepseek-flash` / `deepseek-v4-pro`。
- `ollama` / `custom` 允许空 Key；`custom` 空 Key 时同样省略 `apiKeyEnv`。

## 4. 数据结构：settings.json v2

```json
{
  "schema_version": 2,
  "default_permission": "workspace-write",
  "workspace": "C:\\Users\\Administrator\\...",
  "risk_accepted": true,
  "live_voice_text": true,
  "record_activity": true,
  "disabled_skills": [],
  "notify_on_reply": false,
  "provider": {
    "preset": "deepseek",
    "protocol": "openai-completions",
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-flash",
    "models": [
      {"id": "deepseek-flash", "name": "DeepSeek-V4.1-Flash"},
      {"id": "deepseek-v4-pro", "name": "DeepSeek-V4-Pro"}
    ],
    "models_fetched_at": null,
    "vision_enabled": true
  }
}
```

规则：

- 顶层 `model` 键**移除**（迁移到 `provider.model`）。其余原有键保持不变。
- `provider.model` 必须是**非空字符串**，字符集 `[A-Za-z0-9._:/@+~-]`，长度 ≤ 200；不再有固定白名单。
- `provider.preset` ∈ PRESETS；`provider.protocol` ∈ 四种协议（`deepseek` 预设忽略该字段，固定为 `openai-completions` 占位）；`provider.base_url` 经规范化后存储。
- `provider.models`：`[{id, name?}]`，`id` 去重、保持拉取顺序、最多 500 条。
- `provider.models_fetched_at`：ISO-8601 UTC 字符串或 `null`。
- `provider.vision_enabled`：布尔，默认 `true`。
- **Key 永远不进 settings.json**。

### 旧配置迁移（`plugin_settings.load`）

- 无 `provider` 块（旧版）时：以旧 `model`（无则 `deepseek-flash`）构造 `provider = {preset: "deepseek", protocol: "openai-completions", base_url: "https://api.deepseek.com", model: 旧值, models: [默认两个], models_fetched_at: null, vision_enabled: true}`，`schema_version = 2`，丢弃顶层 `model`。
- 旧 `model` 不在旧白名单内也原样保留（不再强制回落 `MODELS[0]`）。
- `load()` 只读不写盘；`save()` 落盘 v2。首次保存后文件升级为 v2。
- 旧 `.env` 的 `DEEPSEEK_API_KEY` 无需迁移，天然对应 `deepseek` 预设。

## 5. Base URL 规范化（`providers.normalize_base_url`）

1. 去首尾空白；长度 ≤ 2048；不得含空白/控制字符；不得含 `?` 或 `#`；不得含 userinfo（`@`）。
2. 无 scheme 时：主机为 `localhost`/`127.0.0.1`/`[::1]` → 补 `http://`，否则补 `https://`。
3. scheme 小写，仅允许 `http`/`https`；host 小写；去掉默认端口（`:80` http / `:443` https）；路径折叠重复 `/`。
4. 去掉末尾 `/`。
5. 若路径以已知端点结尾，去掉该端点段（保留 `/v1`）：`/chat/completions`、`/completions`、`/responses`、`/messages`、`/models`。
6. 结果不得为空主机；失败抛 `ValueError`（中文可读原因），由 RPC 返回给前端。

## 6. acp.patch.yml 生成（`providers.acp_patch(values)`，由 `chat.profile_patch` 调用）

保持现有骨架不变：权限预设、`- id: session-log-deepseek`（disabled）、`- id: system-prompt`（personaPrefix）、`- id: acp`。

### DeepSeek 预设（与现状完全一致）

```yaml
- id: acp
  config:
    provider: deepseek-official
    model: <model>
```

不写 `llm-pi-ai` 段。

### 其他预设（示例：openai 预设，vision 开）

```yaml
- id: llm-pi-ai
  config:
    providers:
      decky-openai:
        displayName: OpenAI
        api: openai-completions
        baseURL: https://api.openai.com/v1
        apiKeyEnv: OPENAI_API_KEY
        models:
          - id: gpt-4o
            input: [text, image]
- id: acp
  config:
    provider: decky-openai
    model: gpt-4o
```

- `apiKeyEnv`：仅当该预设「需要 Key」且 `.env` 里存了 Key 时写；`ollama` 或空 Key 的 `custom` **不写**。
- `models`：来自 `provider.models`（拉取缓存），若为空则只放当前 `provider.model` 一条。
- `input`：`vision_enabled=true` → `[text, image]`；`false` → `[text]`。
- 字符串安全转义：YAML 双引号包裹，转义 `\` `"` 及控制字符；`base_url` 已通过规范化白名单。
- 生成结果必须可被 `yaml.safe_load` 解析（测试用 `yaml` 仅在测试环境可用则跳过；**实现不依赖 PyYAML**）。

### 环境变量（`chat.ChatService._start`）

- 基础：`installer.dsh_environment()`（PATH/LANG/LC_ALL/TZ/HOME/DSH_HOME/XDG_RUNTIME_DIR/DBUS_SESSION_BUS_ADDRESS）+ `agent_context.environment(workspace)`。
- Key：仅注入当前 provider 的 env 名对应的一个 Key（`api_key.read(env_name)` 非空才注入）。**删除**原来无条件注入 `DEEPSEEK_API_KEY` 的写法。
- 不注入任何其他 provider 的 Key；不把 Key 写进日志/异常信息。

## 7. `py_modules/api_key.py`

- 保留：`ENV_NAME = "DEEPSEEK_API_KEY"`（兼容旧调用）、`env_file()`、`clean()`、`check()`、`read()`、`has_key()`、`save()`、0600 临时文件 + `os.replace`。
- 新增/调整：
  - `read(env_name=ENV_NAME) -> str`：按行名读取；缺失返回 `""`。
  - `save(key, env_name=ENV_NAME)`：只替换/追加该 env 名的那一行，其余行原样保留。
  - `remove(env_name) -> bool`：删除该行（供切换预设时清理，可选）。
  - `has(env_name=ENV_NAME) -> bool`。
  - `mask(key) -> str`：如 `sk-****abcd`（≤ 8 字符显示为 `****`；仅显示末 4 位，绝不回传完整值）。
  - `check(key, protocol=None, base_url=None, opener=net.open_url)`：DeepSeek 默认行为不变（GET `https://api.deepseek.com/models`）；其他协议由 `models.fetch` 承担，`check` 可委托它。
- 旧签名调用必须继续可用（`api_key.read()`、`api_key.save(key)`、`api_key.check(key)`）。

## 8. `py_modules/models.py`（新增，后端组）

- `fetch(protocol, base_url, api_key="", opener=net.open_url, timeout=15) -> dict`：
  - 返回 `{"status": "ok|invalid|unsupported|network|empty", "models": [{"id", "name"?}], "message": "中文可读"}`。
  - 状态映射：2xx 且解析出 ≥1 个模型 → `ok`；401/403 → `invalid`；404/405/501 或非 JSON/结构不符 → `unsupported`；超时/DNS/TLS/连接失败/5xx → `network`；2xx 但空列表 → `empty`。
  - 响应体上限 4 MiB，超限 → `unsupported`（不截断）。
  - 协议 → URL/头按 §2。
  - **绝不**在 `message`/日志里出现 Key；`base_url` 里的 userinfo 已被规范化拒绝。
- 缓存：由 `main.fetch_models` 在 `ok` 时把 `models` 与 `models_fetched_at` 写入 settings；失败不清空旧缓存。
- `test(protocol, base_url, api_key, model=None)`：同源请求，返回 `{"status", "message", "model_count"?}`；`ok` 时附 `model_count`；若给了 `model` 且不在列表，`message` 提示但状态仍 `ok`（列表可能不含该模型）。

## 9. RPC 契约（`main.py`）

| 方法 | 入参 | 返回 |
|---|---|---|
| `get_status` | — | 现有字段 + `has_api_key`（当前 provider） |
| `get_settings` | — | settings v2 + `has_api_key: bool` + `api_key_masked: str`（无 Key 为 `""`） |
| `save_settings` | `changes: dict`（可含 `provider` 块） | 保存后的 settings v2；校验失败抛异常（消息为中文可读原因） |
| `check_api_key` | `key: str` | `"ok"|"invalid"|"network"`（兼容旧前端；DeepSeek 语义） |
| `save_api_key` | `key: str` | `bool`；写入当前 provider 的 env 名；`CHAT.restart()` |
| `clear_api_key` | — | `bool`；删除当前 provider 的 Key 行；`CHAT.restart()` |
| `fetch_models` | `protocol: str, base_url: str, key: str = ""` | `models.fetch` 结果；`ok` 时写缓存到 settings；`key` 为空时用已存 Key（当前 provider） |
| `test_connection` | `protocol: str, base_url: str, key: str = "", model: str = ""` | `models.test` 结果 |
| 现有 `chat_*` / `voice_*` / `skills_*` / `key_handoff_*` / `log_*` | 不变 | 不变 |

- 任何返回、异常、日志中不得出现 Key 明文；`get_settings` 只返回脱敏值。
- `save_settings` 保存 provider 块后必须 `CHAT.restart()`（现有行为保留）。
- 前端 `src/utils/backend.ts` 按此契约加类型与调用。

## 10. 「支持看图」与截图

- `vision_enabled=false`：`acp.patch.yml` 中模型 `input: [text]`（非 DeepSeek 预设）；DeepSeek 预设无法逐模型关图（官方路由目录自带能力），此时仅前端在聊天页禁用/隐藏截图入口并给友好提示，不谎称已禁用。
- 聊天截图链路现状：`src/views/Chat.tsx:278` 的 `addScreenshot` 按钮 `disabled: true`；`src/utils/activity.ts:84` 监听 `RegisterForScreenshotNotification` 记录游戏截图事件；`agent_context.py:259` 提供 `DSH_SCREENSHOT_DIR`；`chat.py:88` 提取文本时丢弃图片块。→ 前端组/后端组先确认是否存在其它附图路径（如 ACP 附件）；若只有 `DSH_SCREENSHOT_DIR` + 技能读图，则 `vision_enabled=false` 时后端不注入 `DSH_SCREENSHOT_DIR`（或注入空值并提示），前端聊天页提示「当前模型不支持看图」。以实际代码为准，把结论写进 spec 与测试。

## 11. 任务分解与文件域

| 任务 | 负责人 | 文件域 | 交付 |
|---|---|---|---|
| T1 规范与安全 | Decky规范组 | `docs/dsh-provider-spec.md`、`docs/security-checklist.md`、`tests/backend/test_provider_spec.py`（仅规范断言/契约测试，不改实现） | 规范文档 + 安全清单 + 约定测试 |
| T2 后端 | Decky后端组 | `py_modules/{api_key,plugin_settings,chat,installer,main}.py`、新增 `py_modules/providers.py`、`py_modules/models.py`、`tests/backend/test_*.py`（新增/更新） | 实现 + mock 单测 |
| T3 前端 | Decky前端组 | `src/**`、`tests/frontend/*.test.mjs`（新增/更新） | 设置页 UI + 三语文案 + 前端测试 |
| T4 测试发布 | Decky测试发布组 | `scripts/package_release.py`（如需）、`docs/install-and-rollback.md`、`docs/change-summary.md`、`out/` 产物 | 独立验证报告、ZIP、SHA-256、安装/回滚文档 |

文件域不重叠；跨域改动先找 DeckyDSH主理人。`src/utils/backend.ts` 的 RPC 类型由前端组按 §9 契约实现；后端 RPC 名以 §9 为准。

## 12. 验收

- 后端：`python -m unittest discover -s tests -v` 全绿，新增用例覆盖：Base URL 规范化（含去端点、补 scheme、拒绝非法）、`/models` 401/403/404/超时/空列表/非 JSON、旧 settings 迁移、模型白名单移除、patch 生成（DeepSeek 与自定义、vision 开/关、无 Key 省略 `apiKeyEnv`）、Key 脱敏、0600 权限、最小 env 白名单。
- 前端：`pnpm run typecheck` + `pnpm test` 全绿；新增 UI 测试覆盖设置页字段渲染与交互。
- 构建：`pnpm run build` 成功。
- 安全：`git status` 无未跟踪密钥文件；敏感文件扫描（`.env`、`*.key`、`sk-` 模式等）结果记录在测试发布报告。
- 发布：`out/DeckyDSH.<version>.zip`，顶层 `DeckyDSH/`，含 `plugin.json`、`main.py`、`dist/index.js`、`py_modules/`、`skills/`、`runtime/`、`agent/`；ZIP 完整性校验通过；SHA-256 写入交付说明。

## 13. 待核实项（T1 规范组已核实，结论见 `docs/dsh-provider-spec.md`）

1. 已核实：patch **整份替换、不深合并**；dsh web Models 页写 profile 层，被 `--patch` 覆盖时直接报错拒绝（spec §1.2–1.3）。
2. 已核实：`- id: acp` 整份替换，必须同时写 `provider` 与 `model`（spec §1.2）。
3. 已核实：`decky-*` 未知 route 合法，必须显式给 `api` + `baseURL` + `models`，缺项严格校验报错（spec §3.2）。
4. 已核实：ACP 按 `inputModalities` 是否含 `image` 宣告；`vision_enabled=false` 时非 DeepSeek 预设写 `input: [text]`、后端不注入 `DSH_SCREENSHOT_DIR`、前端提示；DeepSeek 官方预设无法逐模型关图，不得声称已禁用（spec §0 #4）。
5. 已核实：ZIP 版本取 `package.json.version`（`plugin.json` 无 `version`），本次定 `1.1.0` → `out/DeckyDSH.1.1.0.zip`。
6. 未联网证实：DeepSeek 官方 `/models` 返回 id 与内置 `deepseek-flash`/`deepseek-v4-pro` 是否一致；预设展示内置两模型并允许手填，不得声称已拉取。
