# DeckyDSH 多服务商版 · 改动摘要

> 状态：**最终稿（1.1.1，2026-12-19 重新打包）**。所有数字来自 2026-12-19 本地实测输出；逐条验收矩阵见 `C:\Users\Administrator\projects\DeckyDSH\docs\release-checklist.md`。未实机验证项在「已知限制」如实列出。1.1.0 的发布记录保留在 `docs/release-checklist.md` §0.1。

## 发布信息

| 项目 | 值 |
|---|---|
| 版本 | `1.1.1`（`C:\Users\Administrator\projects\DeckyDSH\package.json` 与 ZIP 内 `DeckyDSH/package.json` 一致） |
| 构建输入（`git rev-parse HEAD`） | 发布提交 `9e773bf0e0658412501ac52fc8445f78cd07542d`（`feat: 首次向导多服务商改造并发布 1.1.1`），已推送 `origin/feat/multi-provider`；改动基于 `49a85f9c1805d9f6bd50479425bd74a1f171afcb`（`docs: 记录 Steam Deck 1.1.0 安装复核结果`）的工作区构建，ZIP 构建时源码未变；`docs/security-checklist.md` 为规范组并行修改，未纳入本次提交 |
| 发布日期 | 2026-12-19 |
| ZIP | `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.1.zip` |
| 文件数 / 大小 | 43 个文件 / 218839 字节（ZIP 条目 62） |
| SHA-256 | `b88ac46391be2aae6c9f6ae7611153f104d0af35b2c6263adc8dc0616ed2055d` |
| 校验 | `verify_release.py` exit 0；`python -m zipfile -t` exit 0（`Done testing`）；`Get-FileHash` 同哈希 |

## 改动范围

`git diff --stat`（已跟踪文件）：`14 files changed, 693 insertions(+), 113 deletions(-)`；另有 21 个新文件；合计 35 个文件。发布提交 `3137d4e9362fa2154cceda430d3f1e2f2d324437`（`feat: 多服务商改造 1.1.0`）：`35 files changed, 5494 insertions(+), 113 deletions(-)`，已推送 `origin/feat/multi-provider`，工作区干净。

**1.1.1（2026-12-19 重新打包）**：本轮只改前端 7 个文件、`package.json`（仅 `version` 由 `1.1.0` 改为 `1.1.1`）和发布文档，**未改**后端、`main.py`、`py_modules/`、`scripts/`、`skills/`、`tests/backend/`。发布提交 `9e773bf0e0658412501ac52fc8445f78cd07542d`（`feat: 首次向导多服务商改造并发布 1.1.1`）：`12 files changed, 859 insertions(+), 255 deletions(-)`，已推送 `origin/feat/multi-provider`。提交前工作区 10 个已修改文件（`git diff --stat` = `10 files changed, 697 insertions(+), 127 deletions(-)`），其中 `docs/security-checklist.md` 为规范组并行修改、未纳入本次提交；提交后 `git status --short` 仅剩该文件。上列 1.1.0 的 35 文件统计与下方后端段落保持不变（1.1.0 已发布）。

### 后端（Python）

- 服务商预设、协议与 Base URL 规范化（`py_modules/providers.py`，7 预设、4 协议）。
- 模型列表拉取、鉴权、错误分类（`py_modules/models.py`）与模型列表缓存（`py_modules/plugin_settings.py`、`main.py`）。
- Key 存储、按 provider 分行、0600 原子写与脱敏（`py_modules/api_key.py`）；子进程环境沿用 `installer.dsh_environment()` 既有最小白名单，仅注入当前 provider 的一个 Key 变量（`py_modules/chat.py`）。
- 动态生成 `acp.patch.yml`、旧配置迁移与 `vision_enabled` 行为（`py_modules/chat.py`、`py_modules/plugin_settings.py`、`py_modules/providers.py`）。
- Decky RPC 与插件入口（`main.py`）：`get_settings`、`save_settings`、`fetch_models`、`test_connection`、`save_api_key`、`clear_api_key`、`check_api_key` 等。
- 安全收尾：跨源重定向剥离 Key 头（`py_modules/net.py`）、手机 Key 交接按当前 provider 校验与可用性判断（`py_modules/key_handoff.py`、`main.py`）。
- 后端 mock 单测（`tests/backend/`）。

### 前端（TypeScript / React）

- 设置页服务商区域：预设、协议、Base URL、脱敏 Key、获取模型、模型下拉/手填、支持看图、测试连接（`src/views/ProviderSettings.tsx`、`src/utils/providerForm.ts`、`src/utils/providers.ts`）。
- **1.1.1 新增**：首次设置向导的服务商 + Key 步骤（`src/views/SetupPage.tsx`）：预设/协议/Base URL、获取模型或手填模型、测试连接、支持看图；需 Key 的预设为「检查并保存」+「稍后再填」，Ollama 严格免 Key（无输入、无二维码），custom 可选 Key（默认免 Key 可直接继续，展开后可手填或扫码）。按钮与 Key 输入判定抽为纯函数（`src/utils/providers.ts` 的 `providerKeyReady`、`keyStepHeaderButtons`），只依据已保存的服务商与展开状态，不受 `dirty` 影响；保存 Key 按钮仍由 `dirty` 控制禁用（`SetupPage.tsx` 的 `saveKeyDisabled`）；`src/utils/providerForm.ts` 的 `providerHandoffKey` 用于手机扫码交接。三语文案新增 7 个 key：`keyOptionalNote`、`keyCustomOptionalNote`、`keyOptionalShow`、`keyOptionalHide`、`doneKeyNotNeeded`、`doneProvider`、`providerKeyFetchFirst`。
- 聊天页视觉开关提示（`src/views/Chat.tsx`，仅新增 `visionEnabled` 与 `chatVisionUnsupported` 提示，无删除）。
- 设置页集成（`src/views/Pages.tsx`）与 RPC 类型（`src/utils/backend.ts`）。
- 三语文案（`src/utils/locales.ts`）与前端测试（`tests/frontend/providers.test.mjs`）。

### 文档、脚本与发布物

- `docs/dsh-provider-spec.md`、`docs/security-checklist.md`、`docs/change-plan.md`（实现/规范组）。
- `docs/install-and-rollback.md`、`docs/release-checklist.md`、`docs/change-summary.md`（测试发布组）。
- `scripts/package_release.py`、`scripts/verify_release.py`（打包与校验）。
- `out/DeckyDSH.1.1.1.zip`（当前）与 `out/DeckyDSH.1.1.0.zip`（历史，保留）及各自 SHA-256。

### 文件清单

已修改（14）：`main.py`、`package.json`（仅 `version`）、`py_modules/api_key.py`、`py_modules/chat.py`、`py_modules/key_handoff.py`、`py_modules/net.py`、`py_modules/plugin_settings.py`、`scripts/package_release.py`、`src/utils/backend.ts`、`src/utils/locales.ts`、`src/views/Chat.tsx`、`src/views/Pages.tsx`、`tests/backend/test_chat.py`、`tests/backend/test_key_handoff.py`。

新增（21）：`docs/change-plan.md`、`docs/change-summary.md`、`docs/dsh-provider-spec.md`、`docs/install-and-rollback.md`、`docs/release-checklist.md`、`docs/security-checklist.md`、`handoff.md`、`py_modules/models.py`、`py_modules/providers.py`、`scripts/verify_release.py`、`src/utils/providerForm.ts`、`src/utils/providers.ts`、`src/views/ProviderSettings.tsx`、`tests/backend/test_api_key_v2.py`、`tests/backend/test_main.py`、`tests/backend/test_models.py`、`tests/backend/test_net.py`、`tests/backend/test_provider_spec.py`、`tests/backend/test_providers.py`、`tests/backend/test_settings_v2.py`、`tests/frontend/providers.test.mjs`。

1.1.1 修改（12）：`package.json`（仅 `version`）、`src/utils/locales.ts`、`src/utils/providerForm.ts`、`src/utils/providers.ts`、`src/views/Panel.tsx`、`src/views/ProviderSettings.tsx`、`src/views/SetupPage.tsx`、`tests/frontend/providers.test.mjs`、`docs/change-summary.md`、`docs/install-and-rollback.md`、`docs/release-checklist.md`、`handoff.md`。`docs/security-checklist.md` 为规范组并行修改，未纳入本次提交。

## 接口与行为变化

### 设置 schema v2

- 顶层 `model` 迁移到 `provider.model`；新增 `schema_version`、`provider`（预设、协议、Base URL、模型、模型缓存、`vision_enabled`）。
- 旧 `settings.json` 首次读取自动迁移；`load()` 只读，`save()` 写回 v2；保存使用 0600 临时文件 + `os.replace`。
- Key 永不进入 `settings.json`；前端只接收 `has_api_key` 与脱敏值（如 `sk-****abcd`）。

### Base URL 与模型列表

- Base URL 规范化：去首尾空白；拒绝查询串、片段、userinfo、非法端口；缺 scheme 时 `localhost`/`127.0.0.1`/`[::1]` 补 `http`，其余补 `https`；host 小写并去掉默认端口；合并重复 `/`、去掉尾部 `/`；去掉已知接口结尾（`/chat/completions`、`/completions`、`/responses`、`/messages`、`/models`）。
- 模型接口拼接不会产生 `/v1/v1/models`：OpenAI 类在 base 后拼 `/models`；Anthropic 若 base 以 `/v1` 结尾先去掉再拼 `/v1/models?limit=1000`；Gemini 拼 `/models?pageSize=1000`。注：规范化不会折叠重复的 `/v1` 路径段，防重复由接口拼接逻辑保证。
- 模型列表按 `protocol + 规范化 Base URL + api_key` 拉取；OpenAI 类 `Authorization: Bearer`，Anthropic `x-api-key` + `anthropic-version: 2023-06-01`，Gemini `x-goog-api-key`。401/403→invalid；404/405/501/非 JSON→unsupported；超时/DNS/TLS/5xx→network；空列表→empty。
- 成功拉取后缓存模型列表与时间；仅在 `protocol + 规范化 Base URL` 与已保存 provider 一致时复用已存 Key 并写缓存，避免把已存 Key 发往新地址；失败不缓存、不重启聊天。
- DeepSeek 官方预设：`models` 为默认且 origin 为 `https://api.deepseek.com` 时，服务端列表与内置两模型按 id 合并、无别名映射；未列出的 id 原样透传。官方 `/models` 实际返回 id 未联网证实。

### RPC

- 新增/调整：`get_settings` 返回 `SettingsView`（含 Key 脱敏信息）、`save_settings` 接受 `provider` 块、`clear_api_key`、`fetch_models`、`test_connection`、`check_api_key` 按当前 provider 传参。
- 保留：`chat_list/new/snapshot/prepare/send/update/delete/release/cancel/answer`、`voice_status/install_start/install_cancel/install_state/start/stop/preview/levels/cancel`、`skills_list/set_enabled/delete`、`key_handoff_start/state/stop`、`get_log/clear_log/get_log_export_directory/export_log` 等；回归测试通过。

### `acp.patch.yml` 与子进程环境

- DeepSeek 官方预设保持 `- id: acp` 的 `provider: deepseek-official`，不生成 `llm-pi-ai` 段，行为与原版一致。
- 其他预设按 route 生成 `llm-pi-ai` 配置，`acp.provider` 与 route 一致；一个 provider 只使用一种协议。
- 无 Key 的本地服务省略 `apiKeyEnv`，不写假 Key；子进程只透传当前 provider 的一个 Key 变量，不传其他 provider 的 Key。
- `vision_enabled=false` 时，非 DeepSeek 模型 `input` 只写 `text`，聊天跳过截图；DeepSeek 官方无法逐模型关闭视觉能力时，聊天页隐藏截图入口并提示，界面如实保留说明。

### 掌机功能

- 保留快捷菜单聊天、按 X 的本地 SenseVoice 语音、游戏截图、内置技能（含存档备份等）与手动审批。
- `main.py` 仍暴露 `chat_*`、`voice_*`、`skills_*`、`key_handoff_*`、`log_*` 等接口；`git status` 无 `skills/` 改动；`test_chat.py` 的审批默认、skills/设备指令、截图目录断言通过；265 个后端测试含 `test_voice`、`test_skills`、`test_activity`、`test_asr`。

## 测试与验证结果

| 命令 | 结果 | 用例数 / 跳过数 | 证据 |
|---|---|---|---|
| `pnpm run typecheck` | exit 0 | — | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-typecheck.log` |
| `pnpm test` | exit 0 | 前端 32/32；后端 265，skipped 3 | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-pnpm-test.log`；前端 `duration_ms 285.8435`，后端 `Ran 265 tests in 14.273s` |
| `pnpm run build` | exit 0 | — | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-build.log`；`dist/index.js` 298778 字节，`created dist in 6.1s` |
| `python -m unittest discover -s tests -v` | exit 0 | 265，skipped 3 | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-python-unittest.log`；`Ran 265 tests in 13.554s` / `OK (skipped=3)` |
| `python scripts\package_release.py` | exit 0 | — | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-package.log`；stdout `Wrote ...\out\DeckyDSH.1.1.1.zip (DeckyDSH 1.1.1)` |
| `python scripts\verify_release.py --zip out\DeckyDSH.1.1.1.zip --version 1.1.1` | exit 0 | — | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-verify-release.log`；`OK`、`files: 43`、`size: 218839 bytes` |
| `python -m zipfile -t out\DeckyDSH.1.1.1.zip` | exit 0 | — | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t5-zipfile-test.log`；`Done testing` |
| `Get-FileHash -Algorithm SHA256 out\DeckyDSH.1.1.1.zip` | — | — | 同 SHA-256（大写显示） |
| 敏感文件/密钥扫描 | 无真实凭据 | — | `git ls-files` 禁止模式无命中；`git grep`（含 `--untracked`）仅命中 `tests/backend/test_log.py:18` 假 Key 夹具；113 个文本文件补充扫描命中 20 处、全部为测试夹具（`test_log.py:18`、`test_main.py` 17 处、`test_models.py:10`、`test_provider_spec.py:34`）；`dist/`+`out/` 扫描无命中；ZIP 内扫描由 `verify_release.py` 通过 |

> 环境：Node `v24.19.0`、pnpm `12.30.1`、Python `3.12.10`（`C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe`）。PowerShell 将 pnpm 正常脚本输出显示为 `NativeCommandError`，不代表失败；已复跑确认 `$LASTEXITCODE=0`。

> 跳过 3 项：`test_provider_spec.KeyStorageContractTest.test_the_env_file_is_owner_only`（`POSIX permission bits are not meaningful on Windows`）、`test_uninstall_cleanup.UninstallCleanupTest.test_reinstall_keeps_the_downloads` 与 `test_uninstall_cleanup.UninstallCleanupTest.test_uninstall_deletes_the_downloads_and_keeps_the_key`（`needs a POSIX shell`）。0600 写入路径另有 `test_api_key_v2.test_the_file_is_written_with_owner_only_permissions` 通过（spy `os.open`/`os.chmod` 断言 `0o600`）。

> 扫描脚本更正：1.1.0 记录的「113 个文本文件补充扫描无命中」是当时脚本把路径当文本搜索（未用 `-LiteralPath`）造成的假 0；1.1.1 已修正并复跑，命中 20 处夹具，见上表。`git grep`、ZIP 内扫描与构建产物扫描的 0 命中结论不受影响。

独立验证命令、发布门禁和需求逐条矩阵见 `C:\Users\Administrator\projects\DeckyDSH\docs\release-checklist.md`。

## 发布产物

- ZIP：`C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.1.zip`（历史 1.1.0 包 `out\DeckyDSH.1.1.0.zip` 保留，SHA-256 见 `docs/release-checklist.md` §0.1）
- 顶层目录：`DeckyDSH/`（唯一）
- 内容：`plugin.json`（`flags: []`，无 debug flag）、`main.py`、`package.json`（`version: 1.1.1`）、`dist/index.js`（298778 字节，SHA-256 `74864e4a44fe98c2a89e9b4fe656ecba714b9173d8c8add8d6b77e1afdaf5a0d`）、`py_modules/`（19 个文件）、`skills/`（29 个条目）、`runtime/manifest.json`、`runtime/voice.json`、`agent/`、`dsh/LICENSE`。
- 大小 / 文件数 / 条目：218839 字节 / 43 文件 / 62 条目。
- SHA-256：`b88ac46391be2aae6c9f6ae7611153f104d0af35b2c6263adc8dc0616ed2055d`。
- ZIP 不含 `docs/`、`scripts/`、`handoff.md`，因此回填这些文件与发布提交不会改变本次 ZIP SHA；回填后复核 SHA-256 未变；若源码或换行变化，必须重新打包并更新 SHA。

## 已知限制

- **1.1.1 未在 Steam Deck 实机安装验证**：本轮只提供本地构建、测试、静态检查、ZIP 校验与代码审查证据；1.1.0 已由用户安装到掌机（2026-12-19 19:09 完成安装复核，见 `handoff.md`）。1.1.1 的覆盖安装、新向导流程、手柄按键、真实掌机网络/代理、真实 provider 联网和视觉布局仍需用户在掌机上验证。
- **S2（首次向导不支持多服务商）已修复（1.1.1）**：向导改为「服务商和 Key」步骤，支持预设/协议/Base URL、获取模型或手填、测试连接、支持看图；需 Key 的服务商为「检查并保存」+「稍后再填」，Ollama 严格免 Key 直达，custom 可选 Key（默认免 Key、展开后可手填或扫码）。1.1.0 曾存在该产品边界；规范组已在 `docs/security-checklist.md` §7 将 S2 标为已关闭（该文件为并行修改，未纳入本次提交）。实机验证仍见上一条。
- **DeepSeek 官方 `/models` 实际返回 id 未联网证实**：预设模型 id 为 `deepseek-flash` / `deepseek-v4-pro`；服务端列表与内置两模型按 id 合并、无别名映射，未列出的 id 原样透传。
- **Windows 上跳过 3 个 POSIX 相关用例**：`.env` 0600 权限位断言 1 个、卸载清理 POSIX shell 2 个；0600 写入路径由 `test_api_key_v2` 的 spy 测试覆盖，不等于 POSIX 权限位实测。
- 上游仓库根目录没有 LICENSE 文件；不伪造根许可证。`dsh/LICENSE` 保留并随 ZIP 分发。
- dsh 运行时与语音模型不在 ZIP 内，首次使用需要联网下载，版本与 SHA-256 由 `runtime/manifest.json` / `runtime/voice.json` 固定。
- 真实第三方服务商的 Key、网络和计费行为未在本次本地验证中实测；后端以 mock HTTP 单测覆盖 401/403、404/405/501、超时、空列表等分支。
- 系统 `core.autocrlf=true`，本机干净检出会得到 CRLF 工作区；本次 ZIP 基于 1.1.1 工作区（基线 `49a85f9`，发布提交 `9e773bf0e0658412501ac52fc8445f78cd07542d`）的 LF 快照构建。若从干净检出重新 build/打包导致字节变化，需按 `docs/release-checklist.md` §4 重新打包、校验并更新本页与 `docs/install-and-rollback.md`、`docs/release-checklist.md` 的 SHA-256。

## 许可证与署名

- 上游项目：`Qiming-Liu/DeckyDSH`；`package.json` 保留原作者、仓库地址和项目元数据。
- 上游仓库根无 LICENSE（已核实）；不新增或伪造根许可证。
- `dsh` 子模块的 `LICENSE` 随发布 ZIP 分发；其版权与许可证文本以 `dsh/LICENSE` 为准。
