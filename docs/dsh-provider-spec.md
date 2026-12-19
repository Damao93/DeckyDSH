# dsh 多服务商配置规范（acp.patch.yml / llm-pi-ai / acp）

> 适用版本：`runtime/manifest.json` 固定的 dsh `0.2.2-rc.2`（子模块 `dsh/`）。
> 编写：Decky规范组（T1）。证据全部来自本仓库 `dsh/` 源码与随包文档，行号即当前检出内容。
> 本文是后端 `py_modules/providers.py`、`py_modules/models.py` 与前端设置页的契约依据；实现与本文不一致时以本文证据为准并报主理人。

## 0. 结论摘要（先看这里）

| # | 问题 | 结论 |
|---|---|---|
| 1 | patch 合并语义；Models 页与 `--patch` 谁生效 | **整份替换，不深合并**。行内 `config` 整个被替换；`--patch` 是最高层，`- id: acp`、`- id: llm-pi-ai`、`- id: system-prompt` 都必须写全要保留的字段。dsh web Models 页只写 profile 层，遇到被 home patch/命令行覆盖的行会**直接报错拒绝**；即使写入也赢不了 `--patch`。 |
| 2 | `- id: acp` 的 config 合并 | 同上，**整份替换**。`acp` 行必须同时给 `provider` 与 `model`，不能只写一个。`system-prompt` 必须整份重述 `personaPrefix`。 |
| 3 | 未知 route `decky-*` 显式 `api`+`baseURL`+`models` | **合法**。`providers` 是普通 dict，键就是 route id，无白名单；未知 route 没有内置模型，必须显式列 `models`，每个模型还必须有 `api` 与 `baseURL`（route 级或模型级），否则严格校验报错。四种协议之外的值直接拒绝。 |
| 4 | 聊天附图链路与 `vision_enabled=false` | dsh 的 ACP 在初始化时按**当前 provider/model 的 `inputModalities` 是否含 `image`** 决定是否宣告支持图片；缺省模态是 `['text']`。Decky 当前 `Chat.tsx:278` 截图按钮本就 `disabled`，`chat.py:77-84,378` 只取 `type=="text"` 并丢弃图片块。因此 `vision=false` 时应：非 DeepSeek 预设写 `input: [text]`；后端不注入 `DSH_SCREENSHOT_DIR`（`chat.py:208-211`）；前端保持禁用/提示。DeepSeek 官方预设的 `deepseek-flash` 内置含 `image`，无法在 DeepSeek 预设下逐模型关图，只能前端提示，**不得谎称已禁用**。 |
| 5 | ZIP 版本号 | `plugin.json` 无 `version`；`scripts/package_release.py` 与 `scripts/verify_release.py` 都以 `package.json.version` 为准，ZIP 名 `out/DeckyDSH.<version>.zip`。建议本次升 `1.1.0` → `out/DeckyDSH.1.1.0.zip`。 |
| 6 | DeepSeek 官方 `/models` 返回 id 与目录 id | 插件自带 `/models` 跟随（仅当 models 为默认且 origin 为 `https://api.deepseek.com`，用 `x-api-key`），把服务端列表与内置两模型按 id 合并；**没有别名映射**，未列出的 id 原样透传。官方 `/models` 实际是否返回 `deepseek-flash`/`deepseek-v4-pro` 本次**未联网证实**；DeepSeek 预设应展示内置两模型并允许手填，不得声称已拉取。 |

---

## 1. 配置层序与 patch 语义

### 1.1 层序（低 → 高）

证据：`dsh/apps/cli/README.zh.md:41-44`。

1. bundle 自带 patch（base bundle、acp-app bundle）
2. profile 目录的 `cordis.patch.yml`（Decky 的 acp profile 里由 dsh 的 profile 目录承载）
3. `$DSH_HOME/cordis.patch.yml`（home patch）
4. `--patch <file>` 命令行覆盖层（Decky 传的就是 `acp.patch.yml`）

组合入口：`dsh/packages/boot/app-boot/src/profile-context.ts:74-80` 的 `readProfilePatches` 按 bundle → profile → home → `context.overlays` 读取；`dsh/packages/boot/app-boot/src/profile.ts:754-760` 用 `applyEntryPatches([], structuredClone(layers.flat()), warn)` 合成。Decky 启动参数见 `py_modules/chat.py:32`（`PATCH_FILE = paths.DATA_DIR / "acp.patch.yml"`）与 `py_modules/chat.py:220`（`--profile acp --patch <PATCH_FILE>`），因此 Decky 的 patch 位于最高层。

### 1.2 行级语义：整份替换

- `dsh/vendor/include/src/patch.ts:47-48`：先 `structuredClone` 每个补丁。
- `dsh/vendor/include/src/patch.ts:62-84`：`insert` 追加新行（无 `id` 直接 `push`；有 `id` 进 group config）。
- `dsh/vendor/include/src/patch.ts:97-100`：按 `id` 找行，找不到就跳过。
- `dsh/vendor/include/src/patch.ts:102-105`：`for (const [key, value] of Object.entries(overrides)) target[key] = value` —— **对每个顶层键赋值**。传 `config` 就是整个 `config` 替换，不递归合并 `config` 内部。
- 文档同义：`dsh/packages/boot/app-boot/README.zh.md:65`（「替换某个条目的整个配置（重述你要保留的字段）」）、`:210`（「用户 patch 会替换匹配到的整个配置——按 id 定位的 patch 不做深度合并」）。
- bundle 自带说明：`dsh/packages/bundle/base/cordis.patch.yml:1-10`（「last write winning per row」「A patch replaces the targeted row's whole `config` rather than merging into it」）。
- `dsh/packages/bundle/base/README.zh.md:76,90,137` 与 `dsh/packages/bundle/acp-app/README.zh.md` 同样说明。

**推论**：

- 写 `- id: acp` 时，base/acp-app 里的 `provider`、`model` 会被整块覆盖；只写 `model` 会丢掉 `provider`，反之亦然。Decky 的生成器（`py_modules/providers.py:422`）两者都写，正确。
- 写 `- id: llm-pi-ai` 时，`config.providers` 是整块替换，不是「按 route 合并」。Decky 只生成一个 route（`providers.<route>`），所以不会误删其他 route；但若未来同时写多个 route，必须在同一份 patch 中写全。
- 写 `- id: system-prompt` 时，`personaPrefix` 必须带全（`providers.py:389` 用 JSON 字符串整份写入，正确）。
- 写 `- id: permission` 时，`presets` 必须重述（`providers.py:383-386` 已重述三种预设）。

### 1.3 dsh web Models 页写哪里、谁生效

- Models/设置页的写入走 config-editor：`dsh/packages/settings/settings/src/index.ts:289-296`（`writable`、`documentPath` 转发 config-editor），`:302-310`（`describe` 读 `configEditor.configuration()`），`:383-391`（保存时调用 `configEditor.edit`）。
- config-editor 的文档路径是 **profile patch**：`dsh/packages/boot/config-editor/src/index.ts:34`；读取 `readProfilePatches`（`:95`）；写 profile 层（`:116-127`）。
- 写入后校验实际生效值：`config-editor/src/index.ts:134-140`，`effective = flatten(composeEntries([patches])).find(id)`；与期望不一致就抛 `Configuration for "<id>" is overridden by a home patch or command-line overlay`。
- 原子写 profile 文件并设 0600：`config-editor/src/index.ts:141`。

**结论**：Decky 的 `--patch` 在最高层。用户在 dsh web 的 Models 页改同名 route（`- id: llm-pi-ai`）或 `- id: acp` 时，因为整份替换，profile 层写入不会生效；config-editor 会检测到被覆盖并报错，**不会悄悄生效**。因此 Decky 模式下服务商配置的唯一来源是 Decky 自己的设置页与生成的 `acp.patch.yml`，dsh web 的 Models 页不能作为配置入口（可以在 UI 文案中提示用户去 Decky 设置页）。

---

## 2. acp profile 结构与 Decky 需要写的行

acp profile = base bundle + acp-app bundle：

- base bundle（`dsh/packages/bundle/base/cordis.patch.yml`）包含：`llm-pi-ai`（`:135-136`，无 config）、`llm-deepseek`（`:546-547`，`@deepseek-ai/dsh-llm-deepseek-api-key`）、`agent-default-model`（`:90-94`，默认 `deepseek-official` / `deepseek-flash`）、`permission`（`:264-276`）、`system-prompt`（`:525-528`，默认空）、`session-log-deepseek`（`:43-44`）等。
- acp-app bundle（`dsh/packages/bundle/acp-app/cordis.patch.yml`，共 23 行）：
  - `:3-6` `system-prompt.config.personaPrefix = "You are a coding agent powered by the {{model}} model."`
  - `:8-9` `session-title-llm disabled: true`
  - `:11-13` insert `acp-app-startup`
  - `:15-20` insert `acp`（`@deepseek-ai/dsh-acp`，`inject: [acpAppStartup]`，`config: {provider: deepseek-official, model: deepseek-v4-flash}`）
  - `:22-23` `hmr disabled: true`

Decky 的 `acp_patch`（`py_modules/providers.py:380-423`）生成：

1. `- id: permission`：三种预设 + `defaultPreset`。
2. `- id: session-log-deepseek`：`disabled: true`（关掉会话日志上传）。
3. `- id: system-prompt`：`personaPrefix` = 掌机人格（JSON 字符串）。
4. 预设为 `deepseek`：只写 `- id: acp`（`provider: deepseek-official` + `model`），**不写 `llm-pi-ai`**，保持原版行为。
5. 其他预设：先写 `- id: llm-pi-ai`（`config.providers.<route>` 一条），再写 `- id: acp`（`provider: <route>` + `model`）。

### 2.1 `- id: acp` 字段

- `dsh/packages/acp/acp/src/index.ts:73-83`：`AcpConfig` 为 `provider?: string`、`model?: string`、`sessionListPageSize?: number`、`stream?`。
- `:85-89`：schema 里 `provider`、`model` 都是普通 `Schema.string()`，**无枚举、无默认值**。
- `dsh/packages/acp/acp/README.md:36`：每个会话用这里配置的 provider/model；两者都可省略，以便请求方提供；`:41-42` 示例 `provider: deepseek-official` / `model: deepseek-v4-pro`；`:47-48` 字段表。
- `:64`：图片 prompt 只在附件存储与配置的精确路由都支持时才开放；`:82`：会话配置从 live LLM catalog 取不透明的 provider/model 选项。

**契约**：`acp.provider` 必须等于 `llm-pi-ai` 中写的 route 键；Decky 的 `providers.py:422` 与 `PRESETS[*]["route"]` 一致。`model` 必须是该 route 的 `models` 里列出的 id（dsh 的 Models 目录只会展示已声明的模型；未列出的 id 在 ACP 选择器中可能不可选，见 `dsh/packages/llm/llm-deepseek/README.zh.md:53`）。Decky 的 `acp_patch` 在 `models` 为空时用当前 `model` 兜底生成一条（`providers.py:411`）。

### 2.2 `- id: llm-pi-ai` 与 route

- `dsh/packages/llm/llm-pi-ai/src/config.ts:383-385`：`providers: z.dict(profile)`，键就是 route id，无白名单、无保留名；空串 route 名被拒（`:452`）。
- `:355-380` 的 `profile` 字段包括 `apiKeyEnv`、`displayName`、`api`、`baseURL`、`models`、`modelOverrides`、`defaultInput`、`defaultContextWindow`、`defaultMaxTokens`、`headers` 等。
- `:332-350` 模型条目字段：`id`（必填）、`name`、`contextWindow`、`maxTokens`、`input`（模态数组）、`reasoningEfforts`、`compat`。
- Decky 只写最小集合：`displayName`、`api`、`baseURL`、可选 `apiKeyEnv`、`models[].id` 与 `models[].input`（`providers.py:412-421`）。合法，其余字段走默认值。

---

## 3. 四种协议与未知 route 校验

### 3.1 协议字符串（仅四种）

`dsh/packages/llm/llm-pi-ai/src/provider.ts:48-53` 的 `PROTOCOLS`：

| 协议字符串 | 说明 |
|---|---|
| `openai-completions` | OpenAI Chat Completions 风格 |
| `openai-responses` | OpenAI Responses API |
| `anthropic-messages` | Anthropic Messages API |
| `google-generative-ai` | Gemini Generative Language API |

`provider.ts:62-63` 的 `supportedProtocols()` 就是这四个键。`config.ts:358` 用 `z.union(supportedProtocols())` 校验，其他字符串在配置 schema 层就被拒绝。

### 3.2 未知 route 的校验路径

- `provider.ts:168-193` `buildProvider`：`api` 不在四种内 → 抛 `PiAiCatalogError`「names api "<api>", which this build cannot serve; supported protocols are ...」（`:178-184`）；否则 `createProvider(...)`。
- `config.ts:395-399` `assertServiceable` 只对发生变化的 provider 调 `resolveProfiles(changed)`；`resolveProfiles` 默认 `validation='strict'`（`:441-444`）。
- `catalog.ts:858-987` `resolveRouteModels`：
  - `:901-904` 未知 route 没有默认模型时，必须显式 `models`，否则报「resolves no models; the installed catalog does not describe this route, so its models must be listed in configuration」。
  - `:918-922` 每个模型缺 `api` → 「needs an api; ... set the route's api to the wire protocol its endpoint speaks」。
  - `:923-926` 缺 `baseURL` → 「needs a baseURL; ...」。
  - `:931-938` `contextWindow`/`maxTokens` 回退到 route 的 `defaultContextWindow`/`defaultMaxTokens`（默认 `1_000_000` / `128_000`，`config.ts:78,81`）。
  - `:954` `input` 回退到 `defaultInput`（默认 `['text']`，`config.ts:93`）。
  - `:875-878` `modelOverrides` 引用未知模型会报错。
- `config.ts:453-458`：空 `baseURL`、空 `displayName` 被拒；`:493-496` 显式空 `defaultInput` 被拒。

**结论**：`decky-openai`、`decky-custom` 等 `decky-*` route 名合法；只要 patch 中给出 `api`（四种之一）、`baseURL`、`models`（至少一个 id），严格校验通过。缺任一项会被拒绝，dsh 启动/重载失败。Decky 的 `providers.py:401-422` 在写 `llm-pi-ai` 前检查了 `base_url` 非空（`:401-402`）并保证 `models` 至少一条（`:411`），协议来自枚举，符合要求。

---

## 4. `apiKeyEnv` 语义

- `config.ts:356`：`apiKeyEnv` 是 `z.string().role('credential-ref')`，值应是**环境变量名**，不是密钥本身；`:107` 注释「Credential reference (environment-variable name) resolved per request through `ctx.credentials`」。
- `provider.ts:100-107`：`namesCredential` 仅由 `apiKeyEnv !== undefined` 决定。
- `provider.ts:132-136` `routeAuth`：
  - 没有 catalog 的未知 route → 用 `harnessApiKeyAuth`（`:133`）；
  - 有 catalog 时保留 catalog 自己的 auth，除非显式给了 `apiKeyEnv`（`:134-135`）。
- `provider.ts:66-86`：`harnessApiKeyAuth` 在凭证解析不到时传空 auth；注释说明「named-but-unresolvable 已在 adapter 层以 `MISSING_CREDENTIAL` 失败；未命名凭据则故意不认证」。
- `index.ts:209-231` `resolveApiKey`：
  - `apiKeyEnv === undefined` → 返回 `undefined`，走 pi-ai 原生环境发现（`:213-219`）；
  - 已定义但缺失/为空 → 抛 `LlmError`，code `MISSING_CREDENTIAL`，消息含 route 名与 ref，并提示可通过 web Models 页写 credentials 或 export（`:226-231`）。

**Decky 契约**：

- 云服务商（deepseek 以外的 openai/openrouter/gemini/siliconflow/custom）**存了 Key 才写 `apiKeyEnv`**；没存就省略，不能写一个空值或假 Key。
- Ollama（`env_name: None`）**永远省略** `apiKeyEnv`（`providers.py:416` 的条件）。
- 对 `decky-*` 这种未知 route，省略 `apiKeyEnv` 并不等于「自动找到 OPENAI_API_KEY」：没有 catalog，`routeAuth` 用 harness 方法，凭证为 undefined → 请求不带认证。对本地无 Key 服务（Ollama）这是正确的；对需要 Key 的云服务，用户必须保存 Key 才会写入 `apiKeyEnv`，否则请求会被服务商 401 拒绝。**「不写则交给 pi-ai 原生发现」只对 catalog 自带 provider 成立，对 `decky-*` 不成立**——这是 `docs/change-plan.md:28` 措辞不严谨之处（见 §8）。

---

## 5. `/models` 发现（三种可列协议）

证据：`dsh/packages/llm/llm-pi-ai/src/discovery.ts`。

### 5.1 支持范围与 URL

- `:31-41` 注释与 `:43-48` `LISTABLE_PROTOCOLS`：四种协议都可列；但 Azure（`api-key` 头 + `api-version`）与 Codex（OAuth）不走这里。
- `:51` `ANTHROPIC_VERSION = '2023-06-01'`。
- `:54` `ANTHROPIC_MODEL_LIMIT = 1000`；`:57` `GEMINI_MODEL_LIMIT = 1000`。
- `:126-132` `listingUrl`：
  - Gemini：`{base}/models?pageSize=1000`（base 去尾斜杠）；
  - Anthropic：`root = base` 去掉尾部 `/v1`，`{root}/v1/models?limit=1000`；
  - 其他（OpenAI 两协议）：`{base}/models`。
- `:120-124` 说明只有列表 URL 会规范化 `/v1`；实际模型请求仍用配置的 `baseURL` 原样。

### 5.2 鉴权头

`discovery.ts:370-381`：

| 协议 | 头 |
|---|---|
| `anthropic-messages` | `anthropic-version: 2023-06-01`；有 Key 时 `x-api-key: <key>` |
| `google-generative-ai` | 有 Key 时 `x-goog-api-key: <key>` |
| `openai-completions` / `openai-responses` | 有 Key 时 `authorization: Bearer <key>` |

所有请求都加 `accept: application/json` 与 attribution 头（`:372,381`）。Key 为空时不带鉴权头，允许匿名探测（`:361-368` 注释）。

### 5.3 解析

- 通用（非 Gemini）`readListing`（`:191-240`）：
  - 优先 `data` 数组（`:195-198`）；
  - 否则 `models` 必须是对象（`:199-210`），只收对象值，key 作为 id；
  - 两者都没有 → `DISCOVERY_FAILED`（`:200-205`）；
  - id 取 key 再 `entry.id`（`:214`）；name 取 `name`/`display_name`/`displayName`，缺省用 id（`:216`）；容量字段从多个别名读取（`:217-231`）。
- Gemini `readGeminiListing`（`:258-283`）：
  - 必须有 `models` 数组（`:259-265`）；
  - `supportedGenerationMethods` 有值但不含 `generateContent` 的跳过（`:269-270`）；
  - id 为 `name` 去掉 `models/` 前缀（`:271`）；name 用 `displayName`（`:277`）。
- 响应大小：`:66` `MAX_RESPONSE_BYTES = 4 * 1024 * 1024`；`:134-158` `readBounded` 先看声明长度、再按实际读取字节，超限拒绝。
- 错误：`:353-359` 非 LISTABLE 协议抛 `DISCOVERY_UNSUPPORTED`；`:393-398` 非 2xx 抛 `DISCOVERY_FAILED`（401/403 附「check the API key」）；`:411-417` 非 JSON 抛 `DISCOVERY_FAILED`。
- 只读一页：`:53` 与 `:56` 注释明确不跟随 `has_more`/`nextPageToken`。

### 5.4 Decky `models.py` 的对应与差异

`py_modules/models.py` 复现了上面的 URL 与鉴权：

- `:38-45` `_endpoint` 与 `discovery.ts:126-132` 一致（Anthropic 去尾 `/v1`、`limit=1000`；Gemini `pageSize=1000`；其余 `{base}/models`）。
- `:48-59` `_headers` 与 `discovery.ts:370-381` 一致（`x-goog-api-key`、`x-api-key`+`anthropic-version`、`Bearer`），另加 `User-Agent: DeckyDSH`。
- `:144-187` `fetch` 使用 `LIMIT = 4 * 1024 * 1024`（`:17`），读 `LIMIT + 1` 字节判断超限（`:168,184-185`），超限返回 `unsupported`。
- `:78-100` `_entries_from_payload` 支持 `data` 数组、`models` 数组、`models` 对象、顶层数组——比 dsh 宽松（dsh 只认 `data` 数组与 `models` 对象，`models` 数组不认）。这是 Decky 自有兼容扩展。
- `:103-125` `_entry` 支持 Gemini 的 `name` 去 `models/`、`displayName`/`display_name`；**不按 `supportedGenerationMethods` 过滤**，embedding 模型可能进入列表（Decky 差异，见下）。
- 状态映射（Decky 约定，`models.py:62-75,128-141,160-172`）：
  - 401/403 → `invalid`；
  - 404/405/501 → `unsupported`；
  - ≥500 及其他非 2xx → `network`；
  - 超时/URLError/OSError → `network`；
  - 非 JSON、无法识别结构 → `unsupported`；
  - 空列表 → `empty`；
  - 有原始条目但无可用的 id → `unsupported`；
  - 成功 → `ok`。
- `:190-200` `test` 只在 `ok` 时带 `model_count`；模型不在列表只改 message，不失败。
- `:29-35` `_valid_key` 允许空 Key（匿名探测），与 dsh 一致。

**差异清单（需在实现说明/测试中固定）**：

| 项 | dsh | Decky | 依据 |
|---|---|---|---|
| 404/405/501 | 统一 `DISCOVERY_FAILED` | 细分 `unsupported` | `discovery.ts:393-398`；`models.py:65-66` |
| 空列表 | 返回空数组 | 独立 `empty` | `discovery.ts:239`；`models.py:137-139` |
| `models` 数组 | 不认 | 接受 | `discovery.ts:199-210`；`models.py:84-86` |
| 顶层数组 | 不认 | 接受 | `models.py:98-100` |
| Gemini 能力过滤 | 跳过无 `generateContent` 的条目 | 不跳过 | `discovery.ts:269-270`；`models.py:103-125` |
| 大小上限错误码 | `DISCOVERY_FAILED` | `unsupported` | `discovery.ts:66,134-158`；`models.py:184-185` |

这些差异是 Decky 设置页五状态交互（`docs/change-plan.md` §8）需要的自有约定，不违反 dsh；但若未来要求与 dsh 完全一致，需要改 `models.py` 而不是规范。

---

## 6. DeepSeek 官方路由与 `deepseek-official`

- 内置路由：`deepseek-official` 来自 `@deepseek-ai/dsh-llm-deepseek-api-key`（base bundle `:546-547`）。dsh 官方路由自带模型目录：
  - `dsh/packages/llm/llm-deepseek/src/models.ts:5` `OFFICIAL_CONTEXT_WINDOW = 1_048_576`；
  - `:10-13` `deepseek-flash`（显示名 `DeepSeek-V4.1-Flash`，`inputModalities: ['text','image']`）；
  - `:18-21` `deepseek-v4-pro`（显示名 `DeepSeek-V4-Pro`，仅文本）。
- `dsh/packages/llm/llm-deepseek/README.zh.md:53`：id 原样传给协议；省略 `models` 公布两默认；官方端点且 models 为默认时改用服务端列表；显式列表替换默认；未列出 id 仍原样通过；GUI 选择需目录条目。`:213` 网关开放 ID 前请求可能 `INVALID_REQUEST`。
- `dsh/packages/llm/llm-deepseek-api-key/README.zh.md`：
  - `:28` `apiKeyEnv` 默认 `DEEPSEEK_API_KEY`；
  - `:40` 仅当 models 等于内置目录且 Messages origin 为 `https://api.deepseek.com` 时请求 `GET https://api.deepseek.com/models`，用 **`x-api-key`**、harness User-Agent、拒绝重定向，无 Key 不请求；其他端点不请求；
  - `:42` `modelsTimeoutMs`/`modelsMaxAgeMs`（默认 10 分钟）、失败保留上一份、未加载时用内置两模型、变化发 `llm/models-updated`、日志 `[llm-deepseek-api-key]` 不记密钥；
  - `:44` 列表与内置按 id 合并、未列出 id 照常透传（**无别名映射**）；
  - `:46` 不同 models 替换整个目录并停列表；`:50-51` 超时 5,000ms / 刷新 600,000ms；`:89` Models 页仍显示内置目录；`:14` 鉴权放 `x-api-key`。
- 解析实现：`dsh/packages/llm/llm-deepseek/src/listed-catalog.ts:103-164`（`:104` 按 id 建 Map，`:120` 合并）；`listing.ts:22-25` URL 为 `new URL('/models', new URL(baseURL).origin).href`。

**与 Decky 的关系**：

- DeepSeek 预设保持 `provider: deepseek-official`、不写 `llm-pi-ai`，因此走上面这套内置逻辑，与原版行为一致。
- Decky 自己的「获取模型」按钮若对 DeepSeek 预设调用 `models.fetch`，用的是 **Bearer** 头（`models.py:57-58`），而 dsh 官方路由用 **`x-api-key`**（README `:40`）；两者都是 `https://api.deepseek.com/models`。是否两者都接受**未联网证实**。为避免误报，DeepSeek 预设应展示内置两模型并允许手填；可以试拉取，但不得把失败当 Key 无效，也不得声称列表与 dsh 目录一致。
- **未证实项**：官方 `/models` 当前实际返回的 id 是否包含 `deepseek-flash`、`deepseek-v4-pro`。已查位置：`dsh/packages/llm/llm-deepseek/src/models.ts`、`README.zh.md`、`listed-catalog.ts`、`listing.ts`；这些只证明合并逻辑，不证明线上响应。

---

## 7. Decky 预设 → patch 映射

`py_modules/providers.py` 的 `PRESETS`（`:50-135`）：

| preset | route | 默认协议 | 默认 Base URL | env_name | needs_key |
|---|---|---|---|---|---|
| deepseek | `deepseek-official` | `openai-completions` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | true |
| openai | `decky-openai` | `openai-completions` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | true |
| openrouter | `decky-openrouter` | `openai-completions` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | true |
| gemini | `decky-gemini` | `google-generative-ai` | `https://generativelanguage.googleapis.com/v1beta` | `GEMINI_API_KEY` | true |
| siliconflow | `decky-siliconflow` | `openai-completions` | `https://api.siliconflow.cn/v1` | `SILICONFLOW_API_KEY` | true |
| ollama | `decky-ollama` | `openai-completions` | `http://127.0.0.1:11434/v1` | 无 | false |
| custom | `decky-custom` | `openai-completions` | 空（用户填） | `DECKYDSH_CUSTOM_API_KEY` | false |

- 每个预设的 `protocols` 限制可选协议；deepseek 固定 `openai-completions` 且 Base URL 固定（`:279-293`）。
- 生成 patch 时 route 取 `PRESETS[preset]["route"]`，`acp.provider` 同值（`:412,422`）；模型列表为 `provider["models"]`，空时用当前模型（`:411`）。
- `vision_enabled` 控制每个模型条目的 `input`：true → `[text, image]`，false → `[text]`（`:421`）。缺省 `input` 是 `[text]`（`config.ts:93`），所以 false 与 dsh 缺省一致。
- `apiKeyEnv` 仅在 `env_name` 存在且已存 Key 时写（`:416-417`）；ollama 的 `env_name` 为 None 恒省略；custom 无 Key 时省略。

---

## 8. 与 `docs/change-plan.md` 的不一致（需主理人改文档）

按分工，规范组不改 `docs/change-plan.md`；以下带证据报主理人：

1. **`docs/change-plan.md:36`**：「`- id: acp` 的 config 与 base bundle 同名条目按 config 合并（现有代码已这样覆盖 provider/model/system-prompt）」——**措辞错误**。dsh 是**整份替换**（`vendor/include/src/patch.ts:102-105`、`base/cordis.patch.yml:6-10`、`app-boot/README.zh.md:65,210`）。现有 Decky 代码把 provider/model 都写全，所以结果正确；但「按 config 合并」会误导后续实现只写部分字段。应改为「整份替换，必须写全要保留的字段」。项目 `AGENTS.md` 中同义措辞也建议同步（主理人域）。
2. **`docs/change-plan.md:35`**：「DeepSeek 官方路由自带 `/models` 跟随与 **id 映射**（`deepseek-flash`、`deepseek-v4-pro`）」——**不准确**。dsh 的列表与内置按 **id** 合并，无别名映射（`llm-deepseek-api-key/README.zh.md:44`；`listed-catalog.ts:103-164` 按 id 建 Map）。这两个 id 就是内置目录 id；官方 `/models` 是否返回它们未证实。应改为「按 id 合并、未列出的 id 原样透传」。
3. **`docs/change-plan.md:28`**：「`apiKeyEnv` 不写则交给 pi-ai 原生发现」——只对 catalog 自带 provider 成立；对 `decky-*` 未知 route，省略 `apiKeyEnv` 时 `routeAuth` 用 harness api-key 方法，凭证解析不到则不带认证（`provider.ts:132-135,66-86`；`index.ts:213-231`）。应补充限定语。
4. **`docs/change-plan.md:30-34`** 的发现接口描述与 dsh 一致，但未列出 Decky 的扩展（`models` 数组、顶层数组、Gemini 不按 `generateGenerationMethods` 过滤、空列表独立 `empty`）。建议在 §8 或规范引用处注明「Decky 自有约定」，避免测试发布组按 dsh 行为写反向断言。

---

## 9. 未证实项与已查位置

| 项 | 状态 | 已查位置 |
|---|---|---|
| 官方 `https://api.deepseek.com/models` 实际返回的 id 集合 | **未证实**（不联网） | `dsh/packages/llm/llm-deepseek/src/models.ts`、`README.zh.md`、`listed-catalog.ts`、`listing.ts` |
| 官方 `/models` 是否同时接受 Bearer 与 `x-api-key` | **未证实**（不联网） | `llm-deepseek-api-key/README.zh.md:40`（dsh 用 `x-api-key`）；`models.py:57-58`（Decky 用 Bearer） |
| dsh web Models 页的具体前端组件文件 | **未定位**；以 settings/config-editor 服务与文档措辞为证 | `dsh/packages/settings/settings/src/index.ts:289-310,383-391`；`dsh/packages/boot/config-editor/src/index.ts:34,95,116-141`；`dsh/packages/llm/llm-deepseek-api-key/README.zh.md:89` |
| `dsh web` 是否会在 Decky 的 acp profile 下同时运行 | 不在 Decky 启动路径内（Decky 只启动 `--profile acp --patch`）；不作为前提 | `py_modules/chat.py:220` |

## 10. 参考证据索引

- patch 层序与替换：`dsh/apps/cli/README.zh.md:41-44`；`dsh/vendor/include/src/patch.ts:47-48,62-84,97-105`；`dsh/packages/boot/app-boot/README.zh.md:65,210`；`dsh/packages/boot/app-boot/src/profile-context.ts:74-80`；`dsh/packages/boot/app-boot/src/profile.ts:754-760`；`dsh/packages/bundle/base/cordis.patch.yml:1-10`；`dsh/packages/bundle/acp-app/cordis.patch.yml:1-23`。
- config-editor / Models 页：`dsh/packages/boot/config-editor/src/index.ts:34,95,116-141`；`dsh/packages/settings/settings/src/index.ts:289-310,383-391`。
- acp：`dsh/packages/acp/acp/src/index.ts:73-89`；`dsh/packages/acp/acp/README.md:34-49,64,82`；`dsh/packages/acp/acp/src/content.ts:62-79,89-104`。
- pi-ai：`dsh/packages/llm/llm-pi-ai/src/provider.ts:48-53,66-86,100-107,132-136,168-193`；`config.ts:78-93,104-115,332-385,395-431,441-551`；`catalog.ts:858-987`；`discovery.ts:31-66,120-158,191-283,353-418`；`index.ts:209-231`。
- DeepSeek：`dsh/packages/llm/llm-deepseek/src/models.ts:5-21`；`dsh/packages/llm/llm-deepseek/README.zh.md:53,213`；`dsh/packages/llm/llm-deepseek-api-key/README.zh.md:14,28,40-51,89`；`dsh/packages/llm/llm-deepseek/src/listed-catalog.ts:103-164`；`listing.ts:22-25`。
- Decky 实现：`py_modules/providers.py:18-136,139-225,228-245,248-361,380-423`；`py_modules/models.py:17-200`；`py_modules/api_key.py:19-137`；`py_modules/plugin_settings.py:17-94`；`py_modules/chat.py:32,45-52,77-84,190-230,378`；`src/views/Chat.tsx:278`；`src/utils/activity.ts:84-86`；`py_modules/agent_context.py:254,259`；`tests/backend/test_chat.py:271`。
- 打包：`package.json:3`；`plugin.json`（无 version）；`scripts/package_release.py:4-5,23-28,58,65,76`；`scripts/verify_release.py:48-55,95-107,110,129-137`。

## 11. 实现现状（本轮按当前工作区核对）

> 本节只记录**已读到的当前实现**，作为规范与实现的对照基线；不把「已实现」等同于「已验收」。

### 11.1 配置生成与启动

- 预设表与协议枚举：`py_modules/providers.py:18-23,50-136`；`normalize_provider` 的严格校验在 `:262-356`；`acp_patch` 在 `:380-423`。
- DeepSeek 预设不写 `llm-pi-ai`，只写 `- id: acp` 的 `provider: deepseek-official`（`:398-400` 分支）；其他预设写 `llm-pi-ai`，route 与 `acp.provider` 同为预设的 `route`（`:422`）。
- 空 `model`、custom 空 `base_url` 在严格保存时抛错（`:394-397,401-402`）；`models` 为空时用当前 `model` 兜底（`:411`）；`apiKeyEnv` 仅在预设 `env_name` 非空且已存 Key 时写（`:416-417`）；模型条目的 `input` 由 `vision_enabled` 决定（`:421`）。
- 启动时先写 patch 再启动 dsh：`py_modules/chat.py:198`；参数为 `--profile acp --patch <PATCH_FILE>`（`:220`）；patch 内容由 `profile_patch`（`:45-52`）委托 `providers.acp_patch`。
- 子进程 env 先取 `installer.dsh_environment()`，再合并 `agent_context.environment()`（`:205-206`）；`vision_enabled=false` 时 `pop("DSH_SCREENSHOT_DIR")`（`:208-211`）；只读取当前预设 `env_name` 的一个 Key 写入 env（`:212-219`）。
- 聊天内容只保留文本块，图片块被丢弃：`content_text` 在 `py_modules/chat.py:77-84`，调用点在 `:378`；因此当前即使 dsh 侧宣告支持图片，Decky 也不会把用户附图转成 ACP 图片内容。

### 11.2 RPC 与前端

- `main.py` 的 Key 保存/清除按当前 provider 的 env 名：`_env_name` 在 `:55-59`；`save_api_key` 在 `:192-201`；`clear_api_key` 在 `:203-210`；`get_settings` 只返回 `has_api_key` 与脱敏值（`:245-251`）。
- 模型发现/连接测试走用户当前协议与 Base URL：`fetch_models`（`:212-221`）和 `test_connection`（`:223-227`）均接收 `protocol/base_url`；前端 `ProviderSettings.tsx:169,198` 已按草稿协议/base 调用。
- `check_api_key` 仍只调 `api_key.check(key)`（`main.py:189-190`），未传 `protocol/base_url`；`api_key.check` 本身已支持这两个参数（`py_modules/api_key.py:45-74`）。这是安全清单 S1 的实现缺口，需主理人决定是否修 RPC。
- 首次设置页仍先 `checkApiKey(key)` 再 `saveApiKey(key)`（`src/views/SetupPage.tsx:283-303`），因此非 DeepSeek 预设下首次设置会走到默认 DeepSeek 校验；设置页的 Key 保存（`ProviderSettings.tsx:122-140`）不先校验，连接测试单独走 `test_connection`（`:189-210`）。
- 首次设置的手机 Key 交接仍是 DeepSeek 专用：`main.py:49` 构造 `KeyHandoff(on_saved=CHAT.restart)` 时未注入协议、Base URL 或当前 env 名；`key_handoff.py:43` 的默认 `check`/`save` 分别调用 `api_key.check`/`api_key.save`，`:125,132` 直接使用默认值，保存目标是默认 `DEEPSEEK_API_KEY`；页面文案也固定为 DeepSeek（`:206-228`）。详见 `docs/security-checklist.md` S6。
- 前端截图按钮保持 `disabled`（`src/views/Chat.tsx:278`），`vision_enabled=false` 时显示提示（`:318-319`）；这是当前 vision 链路的实际边界。
