# DeckyDSH 多服务商版 · 独立验收与发布清单

> 状态：**已完成（1.1.2，2026-12-19 重新打包）**。执行日期：2026-12-19；勾选框与证据栏已按本地实测填写；未实机验证项在 §5、§6、§8 如实标注。
> 执行人：Decky测试发布组
> 仓库：`C:\Users\Administrator\projects\DeckyDSH`
> 分支：`feat/multi-provider`

## 0. 发布信息（1.1.2 当前发布包）

| 项目 | 值 |
|---|---|
| 发布日期 | 2026-12-19 |
| 版本（`package.json.version`） | `1.1.2` |
| 构建输入（`git rev-parse HEAD`） | 发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba`（`feat: 草稿扫码交接与扫码页服务商名并发布 1.1.2`），已推送 `origin/feat/multi-provider`；改动基于 `eb2d07f3b9df00c2de2d553d940a919e25fafa52`（`docs: 关闭安全清单 S2 并同步 1.1.1 handoff`）的工作区构建，ZIP 构建时源码未变；`docs/security-checklist.md` 由规范组并行复核，未纳入本次提交 |
| ZIP 路径 | `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.2.zip` |
| ZIP 大小 | 221041 字节 |
| ZIP 文件数 | 43 个文件（ZIP 条目 62） |
| SHA-256 | `238744b87b818fb967e63b2528f3285d9e8942c7492b9f4be692b3b613a90750` |
| `pnpm run typecheck` | exit 0 |
| `pnpm test` | exit 0；前端 40/40，后端 303，skipped 3 |
| `python -m unittest discover -s tests -q` | exit 0；303，skipped 3 |
| `pnpm run build` | exit 0；`dist/index.js` 301211 字节，`created dist in 5.3s` |

### 0.1 历史发布记录（1.1.1、1.1.0，保留）

| 项目 | 值 |
|---|---|
| 版本 | `1.1.1` |
| 构建输入 | 发布提交 `9e773bf0e0658412501ac52fc8445f78cd07542d`（`feat: 首次向导多服务商改造并发布 1.1.1`），基线 `49a85f9c1805d9f6bd50479425bd74a1f171afcb`（`docs: 记录 Steam Deck 1.1.0 安装复核结果`） |
| ZIP | `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.1.zip` |
| 文件数 / 大小 / 条目 | 43 个文件 / 218839 字节 / 62 条目 |
| SHA-256 | `b88ac46391be2aae6c9f6ae7611153f104d0af35b2c6263adc8dc0616ed2055d` |
| 测试 | 前端 32/32；后端 265，skipped 3；`dist/index.js` 298778 字节，`created dist in 6.1s` |

| 项目 | 值 |
|---|---|
| 版本 | `1.1.0` |
| 构建输入 | 发布提交 `3137d4e9362fa2154cceda430d3f1e2f2d324437`（`feat: 多服务商改造 1.1.0`），基线 `992536d891554b72c160ee008d29c0f4ff572ccb`（`Release v1.0.3`） |
| ZIP | `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.0.zip` |
| 文件数 / 大小 / 条目 | 43 个文件 / 214822 字节 / 62 条目 |
| SHA-256 | `70578612151331a80475e948a275e2ed12140d51c8edead077e3bbd71797910b` |
| 测试 | 前端 24/24；后端 265，skipped 3；`dist/index.js` 281929 字节，`created dist in 5.2s` |

## 1. 发布门禁

- [x] 工作分支为 `feat/multi-provider`，提交历史可追溯；没有把无关提交混入发布。
  证据：`git branch --show-current` 输出 `feat/multi-provider`；发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba`（`feat: 草稿扫码交接与扫码页服务商名并发布 1.1.2`），已推送 `origin/feat/multi-provider`；提交后 `git status --short` 仅剩规范组并行复核的 `docs/security-checklist.md`（未纳入本次发布）。基线为 `eb2d07f`（`docs: 关闭安全清单 S2 并同步 1.1.1 handoff`），上一发布为 `9e773bf`（1.1.1），再上一发布为 `3137d4e`（1.1.0）。
- [x] 三个全量命令全绿：`pnpm run typecheck`、`pnpm test`、`pnpm run build`。
  证据：三条命令 exit 0；日志见 §2。
- [x] 单独执行 Python 后端测试并通过，结果与 `pnpm test` 的后端部分一致。
  证据：`python -m unittest discover -s tests -q` exit 0，`Ran 303 tests in 13.051s` / `OK (skipped=3)`；`pnpm test` 的后端部分同为 303 tests / skipped 3（`Ran 303 tests in 13.920s`）。
- [x] 后端 mock 单测覆盖：URL 规范化、`/models` 拉取、401/404/超时、旧配置迁移、`acp.patch.yml` 生成、Key 脱敏。
  证据：测试名见 §2.1；303 个后端用例全部通过（Windows 跳过 3 个 POSIX 用例）。
- [x] `git status` / `git diff` 已检查；无 `.env`、Key、密码、令牌、个人 `settings.json` 进入 git。
  证据：见 §3；本轮（1.1.2）扫描通过；发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba` 后 `git status --short` 仅剩 `docs/security-checklist.md`（规范组并行复核，未提交）。
- [x] 发布 ZIP 已生成并通过结构、完整性、敏感文件检查。
  证据：见 §4；`verify_release.py` exit 0，`zipfile -t` 输出 `Done testing`。
- [x] SHA-256、版本、改动摘要、安装与回滚步骤已写入发布记录。
  证据：`docs/change-summary.md`、`docs/install-and-rollback.md`、本文件。
- [x] `dsh/LICENSE` 与上游署名保留；上游根无 LICENSE 的事实已如实记录。
  证据：ZIP 内 `DeckyDSH/dsh/LICENSE`；`package.json` 保留 author/repository；§8 记录上游根无 LICENSE。
- [x] 本轮（1.1.2 重新打包）未连接、登录、SSH、scp 或操作 Steam Deck。
  证据：本轮只在本机与 GitHub 仓库元数据范围内工作；1.1.0 阶段经用户明确授权曾通过 SSH 复核掌机安装（记录见 `handoff.md`）；1.1.1 已由用户在上一轮覆盖安装到掌机，1.1.2 尚未安装（见 §8）。

## 2. 环境与全量验证

在仓库根执行（PowerShell）：

```powershell
Set-Location C:\Users\Administrator\projects\DeckyDSH
git branch --show-current
git rev-parse HEAD
git status --short
pnpm run typecheck
pnpm test
pnpm run build
python -m unittest discover -s tests -v
```

记录要求：

- 每条命令保留 exit code；失败时保留原始报错，不要只写“失败”。
- `pnpm test` 等于前端 `node --test tests/frontend/*.test.mjs` 加后端 `python -m unittest discover -s tests -v`；记录两部分的用例数与跳过数。
- `pnpm run build` 后确认 `dist/index.js` 已更新，并记录大小/时间。
- 若本机有多个 Python，记录实际使用的解释器（`python --version`、`Get-Command python`）。

### 本次执行记录（2026-12-19）

- 分支：`feat/multi-provider`；发布提交：`94f2b0b54b0e1237aeb70260cbca567606bb54ba`（`feat: 草稿扫码交接与扫码页服务商名并发布 1.1.2`，基线 `eb2d07f`，上一发布 `9e773bf`）；已推送 `origin/feat/multi-provider`；提交后工作区仅剩 `docs/security-checklist.md`。
- 环境：Node `v24.19.0`；pnpm `12.30.1`；Python `3.12.10`（`C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe`）。
- 工作区（1.1.2 提交前）：代码/版本文件 `git diff --stat` = `14 files changed, 988 insertions(+), 124 deletions(-)`；另有 `docs/change-summary.md`、`docs/install-and-rollback.md`、`docs/release-checklist.md`、`handoff.md` 4 份发布文档待提交；无未跟踪文件。其中 `docs/security-checklist.md` 为规范组并行复核改动（含方案 B 复核），未纳入本次提交。本次发布提交纳入 18 个文件（14 个代码/版本文件 + 4 份发布文档）。发布提交统计：`18 files changed, 1123 insertions(+), 238 deletions(-)`。紧随其后的回填提交（`docs: 回填 1.1.2 发布提交与推送状态`）只改 4 份文档。

| 检查 | 结果 | 日志 |
|---|---|---|
| `pnpm run typecheck` | exit 0 | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-typecheck.log` |
| `pnpm test` | exit 0；前端 40/40；后端 303，skipped 3；`Ran 303 tests in 13.920s` | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-pnpm-test.log` |
| `pnpm run build` | exit 0；`created dist in 5.3s`；`dist/index.js` 301211 字节 | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-build.log` |
| `python -m unittest discover -s tests -q` | exit 0；`Ran 303 tests in 13.051s` / `OK (skipped=3)` | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-python-unittest.log` |
| `git diff --check` | exit 0；仅 `py_modules/providers.py`、`src/utils/providerForm.ts`、`src/utils/providers.ts`、`src/views/ProviderSettings.tsx`、`tests/backend/test_main.py`、`tests/backend/test_providers.py`、`tests/frontend/providers.test.mjs` 的 LF→CRLF 警告；提交前最终复核时 4 份发布文档与 `docs/security-checklist.md` 也有同样提示（共 12 个文件） | `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-diff-check.log` |

> PowerShell 会把 pnpm 的正常脚本输出显示为 `NativeCommandError`（例如 `$ rollup -c`、`$ tsc --noEmit -p .`）；这不代表命令失败。上述四条命令均另行记录了 `*_EXIT=0`，并已复跑确认 `$LASTEXITCODE=0`。

### 2.1 后端专项核对

```powershell
python -m unittest discover -s tests -v
```

对照需求第 3 项第 3 条，至少确认测试中存在并实际运行了以下断言：

- [x] Base URL：末尾 `/`、重复 `/`、已有 `/models`/`/chat/completions` 等结尾、缺 scheme、localhost 默认 http、拒绝 userinfo 和查询串。
  证据：`tests/backend/test_providers.py` 的 `test_trailing_slashes_and_duplicate_slashes_are_removed`、`test_endpoint_suffixes_are_stripped`、`test_a_missing_scheme_is_filled_in`、`test_host_is_lower_case_and_default_ports_are_removed`、`test_unusable_urls_are_rejected`、`test_an_oversized_url_is_rejected`；`tests/backend/test_models.py` 的 `test_anthropic_strips_v1_from_the_base_and_uses_x_api_key`、`test_anthropic_keeps_a_base_that_does_not_end_in_v1`。
  说明：模型接口拼接不会产生 `/v1/v1/models`——OpenAI 类在 base 后拼 `/models`，Anthropic 先去掉 base 尾部 `/v1` 再拼 `/v1/models?limit=1000`，Gemini 拼 `/models?pageSize=1000`；规范化本身不折叠重复的 `/v1` 路径段，防重复由接口拼接逻辑保证。
- [x] `/models`：OpenAI 类 Bearer、Gemini `x-goog-api-key`、Anthropic `x-api-key` + `anthropic-version`；401/403、404/405/501、超时/DNS/TLS/5xx、空列表。
  证据：`tests/backend/test_models.py` 的 `test_openai_compatible_requests_base_models_with_bearer_auth`、`test_openai_responses_uses_the_same_models_endpoint`、`test_anthropic_strips_v1_from_the_base_and_uses_x_api_key`、`test_anthropic_keeps_a_base_that_does_not_end_in_v1`、`test_gemini_uses_page_size_and_x_goog_api_key`、`test_401_and_403_make_the_key_invalid`、`test_404_405_and_501_mean_the_endpoint_is_unsupported`、`test_5xx_429_and_other_http_errors_are_network`、`test_timeouts_are_network_with_a_timeout_message`、`test_dns_and_connection_errors_are_network`、`test_an_empty_list_is_reported_as_empty`。
  说明：`test_dns_and_connection_errors_are_network` 覆盖 `URLError`、`ConnectionResetError`、`OSError`；TLS 错误（`ssl.SSLError`）走同一 `OSError` 分支，未单独 mock。
- [x] 旧 `settings.json` 迁移：顶层 `model` → `provider.model`、旧 Key 对应 DeepSeek 官方、`load()` 不写盘、`save()` 写 v2。
  证据：`tests/backend/test_providers.py` 的 `test_a_legacy_top_level_model_is_migrated`、`test_deepseek_keeps_the_official_route_and_writes_no_llm_pi_ai`；`tests/backend/test_settings_v2.py` 的 `test_a_legacy_top_level_model_becomes_the_deepseek_model`、`test_a_legacy_model_outside_the_old_whitelist_is_kept`、`test_a_missing_or_broken_legacy_model_falls_back_to_the_default`、`test_loading_a_legacy_file_does_not_write_it_back`、`test_saving_writes_v2_without_a_top_level_model`、`test_saving_after_a_legacy_load_upgrades_the_file`、`test_any_well_formed_model_id_can_be_saved`。
- [x] `acp.patch.yml`：DeepSeek 官方保持 `deepseek-official` 且不写 `llm-pi-ai`；其他服务商 route 一致；无 Key 本地服务省略 `apiKeyEnv`。
  证据：`tests/backend/test_providers.py` 的 `test_deepseek_keeps_the_official_route_and_writes_no_llm_pi_ai`、`test_a_non_deepseek_provider_gets_its_own_route_and_protocol`、`test_api_key_env_is_omitted_without_a_stored_key_and_always_for_ollama`、`test_a_custom_provider_requires_a_base_url`、`test_the_generated_patch_is_valid_yaml`、`test_scalars_are_quoted_only_when_plain_yaml_would_be_unsafe`。
- [x] Key：`.env` 权限 0600、按 provider 分行、settings/日志/异常/前端不出现明文、子进程只透传当前 provider 的 Key 变量。
  证据：`tests/backend/test_api_key_v2.py` 的 `test_several_providers_live_on_separate_lines`、`test_save_replaces_only_its_own_line_and_keeps_the_rest`、`test_the_file_is_written_with_owner_only_permissions`、`test_saving_replaces_the_file_atomically`、`test_mask_shows_at_most_the_last_four_characters`；`tests/backend/test_chat.py` 的 `test_only_the_current_providers_key_reaches_dsh`、`test_ollama_gets_no_api_key_variable_at_all`、`test_turning_vision_off_keeps_the_screenshot_folder_from_dsh`；`tests/backend/test_log.py` 的 `test_api_key_and_home_never_reach_the_file`；`tests/backend/test_provider_spec.py` 的 `test_only_the_current_provider_key_reaches_the_child_and_vision_off_drops_screenshots`；`tests/frontend/providers.test.mjs` 的 `the settings page keeps the key masked and uses the bridge RPCs`。
  说明：Windows 上 `test_provider_spec.KeyStorageContractTest.test_the_env_file_is_owner_only` 跳过（POSIX 权限位无意义）；0600 写入路径由 `test_api_key_v2` 的 spy 测试覆盖（断言 `os.open`/`os.chmod` 使用 `0o600`）。

## 3. 敏感文件与密钥扫描

### 3.1 git 跟踪文件检查

```powershell
# 不应出现 .env、私钥、个人设置、缓存
git ls-files | Select-String -Pattern '(^|/)\.env($|\.)|\.(key|pem|p12|pfx)$|(^|/)settings\.json$|(^|/)__pycache__/|\.pyc$'

# 工作区改动必须能解释；不要提交 out/、dist/、node_modules/ 等构建物
git status --short
git diff --check
```

`git ls-files` 的扫描结果应为空。若仓库确有 `.env.example` 空白模板，它是允许的，但其中不得有真实 Key。

本次结果（1.1.2 重新打包）：`git ls-files` 禁止模式无输出（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-lsfiles-forbidden.log`）；提交前 `git status --short` 显示 19 个已修改文件（14 个代码/版本文件、3 份发布文档、`handoff.md`，以及规范组并行复核的 `docs/security-checklist.md`）、无未跟踪文件；发布提交只纳入其中 18 个，`docs/security-checklist.md`（含方案 B 复核改动）未纳入本次提交；`git diff --check` exit 0，仅 LF→CRLF 警告（7 个代码/版本文件与 4 份发布文档、`docs/security-checklist.md`，共 12 个文件）。`git diff --stat`（代码/版本文件）：`14 files changed, 988 insertions(+), 124 deletions(-)`。发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba` 后 `git status --short` 仅剩 `docs/security-checklist.md`。

### 3.2 密钥形态扫描（跟踪文件 + 未跟踪的非忽略文件）

任务要求的精确扫描命令（只允许命中测试假值或文档占位，并在证据里逐条说明）：

```powershell
git grep -n -I -E 'sk-[A-Za-z0-9]{16,}|api[_-]?key\s*[:=]\s*[''"][^''"]{8,}'
git grep --untracked -n -I -E 'sk-[A-Za-z0-9]{16,}|api[_-]?key\s*[:=]\s*[''"][^''"]{8,}'
```

第二条命令带 `--untracked`，会把尚未 `git add` 的新文件也纳入扫描；发布前工作区可能仍有未提交的新实现文件，必须用它补盲。被 `.gitignore` 忽略的文件不在 `git grep` 范围内，所以还要检查 `git status --short --untracked-files=all`，并确认本地 `.env`、`settings.json` 不在 ZIP 中。

同一范围的补充扫描（含 GitHub/Google 令牌和私钥块）：

```powershell
$paths = @(git ls-files) + @(git ls-files --others --exclude-standard)
$textFiles = $paths | Where-Object {
  $_ -match '\.(py|ts|tsx|js|mjs|json|md|yml|yaml|txt|toml|cfg|ini|sh|ps1)$' -or $_ -match '(^|/)\.env\.example$'
} | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf }

$hits = $textFiles | Select-String -Pattern 'sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----|api[_-]?key\s*[:=]\s*["''][^"'']{8,}' -ErrorAction SilentlyContinue
if ($hits) { $hits } else { 'No secret-shaped matches in tracked/untracked text files' }
```

该扫描是启发式的，不代替人工检查 `git diff`；测试夹具里的假 Key 如被扫描到，要在证据里说明其来源并确认不是真实凭据。

本次结果（1.1.2 重新打包）：两条 `git grep` 只命中 `tests/backend/test_log.py:18` 的测试假 Key 夹具；该文件中的 `test_api_key_and_home_never_reach_the_file` 断言该假 Key 与主目录不写入日志，不是真实凭据。113 个文本文件补充扫描命中 31 处，全部是测试夹具：`tests/backend/test_key_handoff.py:202`（1 处）、`tests/backend/test_log.py:18`（1 处）、`tests/backend/test_main.py` 27 处、`tests/backend/test_models.py:10`（1 处）、`tests/backend/test_provider_spec.py:34`（1 处）；均为假 Key 字面量，非真实凭据。日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-grep-tracked.log`、`deckydsh-t6-grep-untracked.log`、`deckydsh-t6-text-scan.log`；脚本：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-secret-scan.ps1`。

> 更正：1.1.0 记录的「113 个文本文件补充扫描无命中」是当时脚本把路径当文本搜索（未用 `-LiteralPath`）造成的假 0；1.1.1 已修正脚本并复跑（当时 20 处夹具命中，日志为 `deckydsh-t5-*`），1.1.2 用同一脚本复跑得到上述 31 处夹具命中（新增的 11 处来自 1.1.2 新增测试夹具）。这不改变 1.1.0/1.1.1 的结论——`git grep`（含 `--untracked`）、ZIP 内扫描与 `dist/`+`out/` 扫描均为 0 命中。

### 3.3 本地环境文件

```powershell
Test-Path .env
Test-Path settings.json
```

正常应为 `False`。若开发机上有本地 `.env`，不得读取或复制其值到报告；只需确认它被 `.gitignore` 忽略且不在 ZIP 中。

本次结果（1.1.2）：`Test-Path .env` = `False`；`Test-Path settings.json` = `False`（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-local-env.log`）。

构建产物也不得含真实密钥：

```powershell
$targets = @()
if (Test-Path dist) { $targets += Get-ChildItem dist -Recurse -File }
if (Test-Path out) { $targets += Get-ChildItem out -Recurse -File }
$hits = $targets | Select-String -Pattern 'sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----|api[_-]?key\s*[:=]\s*["''][^"'']{8,}' -ErrorAction SilentlyContinue
if ($hits) { $hits } else { 'No secret-shaped matches in dist/ and out/' }
```

本次结果（1.1.2）：`dist/` + `out/` 共 5 个文件（`dist/index.js`、`dist/index.js.map` 与 3 个历史 ZIP）扫描无命中（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-build-scan.log`）；ZIP 内文本扫描由 `verify_release.py` 通过。

## 4. 打包与 ZIP 校验

确认 `package.json.version` 为本次发布版本。本次由 `Decky测试发布组` 按主理人派工（#249）将 `package.json.version` 由 `1.1.1` 改为 `1.1.2`（仅该字段）。在仓库根执行：

```powershell
pnpm run build
python scripts\package_release.py
python scripts\verify_release.py --zip out\DeckyDSH.1.1.2.zip --version 1.1.2
python -m zipfile -t out\DeckyDSH.1.1.2.zip
Get-FileHash -Algorithm SHA256 out\DeckyDSH.1.1.2.zip
```

预期与检查点：

- `package_release.py` 输出 `Wrote ... (DeckyDSH 1.1.2)`；默认文件名来自 `package.json.version`。
- `verify_release.py` 输出 `OK`、版本、文件数、SHA-256、字节数。
- `zipfile -t` 输出 `Done testing`。
- ZIP 只有一个顶层目录 `DeckyDSH/`。
- 必需项存在：`plugin.json`、`main.py`、`dist/index.js`、`py_modules/`、`skills/`、`runtime/`、`agent/`；另有 `package.json`、`runtime/manifest.json`、`runtime/voice.json`、`dsh/LICENSE`。
- `plugin.json` 不带 Decky 的 `debug` flag。
- ZIP 内无 `.env`、`.env.*`、`*.key`、`*.pem`、`settings.json`、`__pycache__/`、`*.pyc`、符号链接。
- ZIP 内不超过 2 MB 的文本文件通过高置信度密钥形态扫描（`verify_release.py` 的扫描上限；更大的 `dist/index.js` 另行用上面的构建产物扫描覆盖）。
- ZIP 内 `package.json.version` 与 ZIP 文件名版本一致。

### 本次实测（2026-12-19，1.1.2）

- 产物：`C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.2.zip`；221041 字节；43 个文件；ZIP 条目 62；ZIP 生成时间 2026-12-19 22:12:58。
- `python scripts\package_release.py` exit 0，stdout `Wrote C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.2.zip (DeckyDSH 1.1.2)`（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-package.log`）。
- `python scripts\verify_release.py --zip out\DeckyDSH.1.1.2.zip --version 1.1.2` exit 0，日志 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-verify-release.log` 输出：`OK`、`version: 1.1.2`、`files: 43`、`sha256: 238744b87b818fb967e63b2528f3285d9e8942c7492b9f4be692b3b613a90750`、`size: 221041 bytes`。
- `python -m zipfile -t out\DeckyDSH.1.1.2.zip` exit 0，输出 `Done testing`（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-zipfile-test.log`）。
- `Get-FileHash -Algorithm SHA256 out\DeckyDSH.1.1.2.zip` 输出同一 SHA-256（大写显示）。
- ZIP 结构（日志：`C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-inspect-zip.log`）：顶层唯一 `DeckyDSH/`；`plugin.json` 的 `flags` 为 `[]`、无 `version` 字段；`package.json.version` 为 `1.1.2`；`dist/index.js` 301211 字节（SHA-256 `83cf3a3f48bf11c28421b85d7879fe802ce80d4e2321247e062b1ae9089e764a`，与本地构建产物一致）；`py_modules/` 19 个文件；`skills/` 15 个文件；`runtime/manifest.json`、`runtime/voice.json`、`agent/instructions.md`、`dsh/LICENSE` 存在；不含 `docs/`、`scripts/`、`handoff.md`。
- 发布文档回填与发布提交不改变本次 ZIP SHA（ZIP 不含 `docs/`、`scripts/`、`handoff.md`）；回填后复核 SHA-256 仍为 `238744b87b818fb967e63b2528f3285d9e8942c7492b9f4be692b3b613a90750`。若源码或换行变化，必须重新运行 `pnpm run build`、重新打包并更新全部记录。

## 5. 需求逐条验收矩阵

> 说明：下表在最终验收时填写。证据必须能定位到命令输出、测试名、文件与行号；没有证据的“已实现”不算通过。
> 状态用：`通过` / `不通过` / `未验证` / `不适用（附原因）`。

| 编号 | 需求点 | 验证方式与证据 | 状态 |
|---|---|---|---|
| P1 | Fork、克隆、子模块初始化、`feat/multi-provider` 分支 | `git remote -v`：origin=`Damao93/DeckyDSH`、upstream=`Qiming-Liu/DeckyDSH`；`git submodule status`：`ddac96760b6edf8fa0fe17cbdcf0b512f4c12b2c dsh`；`git branch --show-current`：`feat/multi-provider`；发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba`（已推送），基线 `eb2d07f`，上一发布 `9e773bf` | 通过 |
| P2 | 保留上游署名与许可证 | `package.json` 保留 author/repository；ZIP 内 `DeckyDSH/dsh/LICENSE`；上游根无 LICENSE（已核实，不伪造）；`docs/change-summary.md` 许可证段 | 通过 |
| R1.1 | 7 个预设：DeepSeek 官方、OpenAI、OpenRouter、Gemini、SiliconFlow、Ollama/llama.cpp、自定义 | `py_modules/providers.py` 的 `PRESETS`；`test_every_preset_has_one_route_and_one_protocol_family`、`test_a_fresh_provider_block_matches_its_preset`；`tests/frontend/providers.test.mjs` 的 `every preset is listed once and its default protocol is one it offers`、`presets carry the agreed defaults` | 通过 |
| R1.2 | 四种协议可选，且服务商只使用一种协议 | `py_modules/providers.py`、`chat.py` 生成逻辑；`test_every_preset_has_one_route_and_one_protocol_family`、`test_a_non_deepseek_provider_gets_its_own_route_and_protocol`、`test_bad_values_fall_back_when_reading_and_raise_when_saving`；前端 `protocol labels are distinct translated keys` | 通过 |
| R1.3 | Base URL 可编辑与规范化：末尾 `/`、`/v1`、已知接口结尾；拒绝 userinfo/查询串 | `test_trailing_slashes_and_duplicate_slashes_are_removed`、`test_endpoint_suffixes_are_stripped`、`test_a_missing_scheme_is_filled_in`、`test_host_is_lower_case_and_default_ports_are_removed`、`test_unusable_urls_are_rejected`、`test_an_oversized_url_is_rejected`；`test_saving_writes_v2_without_a_top_level_model`；前端 `sameProvider notices every field the backend saves` | 通过 |
| R1.4 | DeepSeek 官方固定官方地址；兼容中转站走自定义 | `test_deepseek_always_uses_its_official_endpoint_and_protocol`、`test_custom_needs_a_base_url_and_any_well_formed_model_id`、`test_a_custom_provider_requires_a_base_url`；前端 `presets carry the agreed defaults`；§6.1 手工抽查 | 通过 |
| R2.1 | 按 `protocol + base_url + api_key` 拉取 `/models`，按协议鉴权 | `py_modules/models.py`；`test_openai_compatible_requests_base_models_with_bearer_auth`、`test_openai_responses_uses_the_same_models_endpoint`、`test_anthropic_strips_v1_from_the_base_and_uses_x_api_key`、`test_gemini_uses_page_size_and_x_goog_api_key`、`test_a_blank_key_sends_no_authorization_header_but_keeps_anthropic_version` | 通过 |
| R2.2 | 模型列表缓存到设置；手动输入模型 ID 兜底 | `test_a_successful_fetch_caches_the_list_and_restarts_the_chat`、`test_a_failed_fetch_is_not_cached_and_does_not_restart`、`test_an_explicit_models_list_is_filtered_and_capped`；前端 `the model dropdown falls back to the typed id and trims it`、`the fetch time is shown as readable UTC` | 通过 |
| R2.3 | 本地服务允许空 Key；无 Key 时不写假 `apiKeyEnv` | `test_api_key_env_is_omitted_without_a_stored_key_and_always_for_ollama`、`test_a_local_provider_fetches_models_without_a_key`、`test_ollama_gets_no_api_key_variable_at_all`、`test_a_local_provider_has_no_key_even_when_other_keys_exist`、`test_save_api_key_on_a_local_provider_is_refused` | 通过 |
| R2.4 | 401/404/超时/空列表等失败可读反馈 | `test_401_and_403_make_the_key_invalid`、`test_404_405_and_501_mean_the_endpoint_is_unsupported`、`test_5xx_429_and_other_http_errors_are_network`、`test_timeouts_are_network_with_a_timeout_message`、`test_an_empty_list_is_reported_as_empty`；前端 `every fetch status has a translated fallback` | 通过 |
| R3.1 | 旧 `settings.json` 迁移，移除模型白名单 | `test_a_legacy_top_level_model_is_migrated`、`test_a_legacy_top_level_model_becomes_the_deepseek_model`、`test_a_legacy_model_outside_the_old_whitelist_is_kept`、`test_any_well_formed_model_id_can_be_saved`、`test_loading_a_legacy_file_does_not_write_it_back` | 通过 |
| R3.2 | 动态生成 `acp.patch.yml`；DeepSeek 官方保持原行为 | `test_deepseek_keeps_the_official_route_and_writes_no_llm_pi_ai`、`test_a_non_deepseek_provider_gets_its_own_route_and_protocol`、`test_the_generated_patch_is_valid_yaml`、`test_scalars_are_quoted_only_when_plain_yaml_would_be_unsafe`；§6.1 手工抽查；`docs/dsh-provider-spec.md` | 通过 |
| R3.3 | Key 只进 0600 的 `DSH_HOME/.env`，按 provider 分行；日志/前端无明文 | `test_the_file_is_written_with_owner_only_permissions`（spy 断言 0o600）、`test_several_providers_live_on_separate_lines`、`test_mask_shows_at_most_the_last_four_characters`、`test_api_key_and_home_never_reach_the_file`、`test_get_settings_reports_the_masked_key_never_the_key`；前端 `the settings page keeps the key masked and uses the bridge RPCs`。POSIX 权限位用例在 Windows 跳过 | 通过 |
| R3.4 | 子进程 env 最小白名单，仅当前 provider 的 Key 变量 | `test_only_the_current_providers_key_reaches_dsh`、`test_ollama_gets_no_api_key_variable_at_all`、`test_only_the_current_provider_key_reaches_the_child_and_vision_off_drops_screenshots`；`installer.dsh_environment()` 既有白名单 | 通过 |
| R3.5 | `vision_enabled` 关闭时跳过截图并友好提示 | `test_turning_vision_off_keeps_the_screenshot_folder_from_dsh`、`test_vision_off_writes_text_only_inputs_for_non_deepseek`、`test_vision_off_sends_text_only_inputs`；`src/views/Chat.tsx` 的 `visionEnabled`/`chatVisionUnsupported`；前端 `providerDefaults keeps vision and does not share the preset model list` | 通过 |
| R4.1 | 设置页：预设、协议、Base URL、脱敏 Key、获取模型、模型下拉/手填、支持看图、测试连接 | `src/views/ProviderSettings.tsx`；`pnpm run typecheck` exit 0；`pnpm run build` exit 0；前端 `the settings page keeps the key masked and uses the bridge RPCs`、`the model dropdown falls back to the typed id and trims it`、`every fetch status has a translated fallback` | 通过 |
| R4.1a | 首次设置向导支持多服务商（1.1.1 新增，1.1.2 增强扫码交接） | `src/views/SetupPage.tsx` 的 Key 步骤改为「服务商和 Key」：预设/协议/Base URL、获取模型或手填模型、测试连接、支持看图；需 Key 的预设显示「检查并保存」+「稍后再填」；Ollama 严格免 Key（不显示 Key 输入与二维码，直接下一步）；custom 可选 Key（默认免 Key 可继续，展开后可手填或扫码）。1.1.2 新增：二维码卡标题与成功提示带服务商名（三语）；二维码跟随草稿 target（预设/协议/Base URL），未保存服务商也可先扫码把 Key 存给它；已保存且无未保存改动、需 Key 时扫码成功才自动下一步，草稿或可选 Key 留在本页；手填「保存 Key」仍要求服务商设置已保存；已保存的脱敏 Key 只在服务商与端点都匹配时显示。证据：`src/utils/providers.ts` 的 `providerKeyTarget`、`providerKeyEntryVisible`、`keyStepHeaderButtons`；`tests/frontend/providers.test.mjs` 的 `the key step header follows the saved preset, never the unsaved edits`、`the QR follows the draft endpoint, not whether it was saved; keyless presets still have no QR`、`a draft handoff stays on the success card; only a saved keyed provider advances` 等 40 个前端用例通过；后端 `test_key_handoff.py`、`test_providers.py`、`test_main.py` 303 项通过；`docs/install-and-rollback.md` §4.1 | 通过（本地；实机见 R4.2） |
| R4.2 | 窄屏与手柄导航适配 | 代码审查：`ProviderSettings.tsx` 的窄屏 grid 与 `Focusable`、`SetupPage.tsx` 的按钮栏布局；`pnpm run typecheck` exit 0、前端 40 个用例通过。**实机视觉与手柄操作未验证**：1.1.1 已由用户在上一轮覆盖安装到掌机（本轮未连接掌机、未复核其界面），1.1.2 尚未安装；1.1.0 的安装复核记录见 `handoff.md` | 未验证 |
| R5 | 保留快捷菜单聊天、按 X 本地 SenseVoice、游戏截图、存档备份等内置技能、手动审批 | `main.py` 的 `chat_*`、`voice_*`、`skills_*` 等 RPC 保留；`test_chat.py` 的 `test_approval_is_answered_once_and_unanswered_ones_expire`、`test_profile_patch_carries_the_approval_default_and_never_uploads_logs`、`test_dsh_starts_with_the_skills_and_device_instructions`、`test_skills_turned_off_in_settings_are_not_given_to_dsh`、`test_turning_vision_off_keeps_the_screenshot_folder_from_dsh`；`test_voice`、`test_skills`、`test_activity`、`test_asr` 通过；`git status` 无 `skills/` 改动 | 通过 |
| T1 | 后端 mock 单测覆盖需求列出的场景 | 303 个后端测试通过（skipped 3）；覆盖清单见 §2.1 | 通过 |
| T2 | `pnpm run typecheck` | exit 0；日志 `deckydsh-t6-typecheck.log` | 通过 |
| T3 | `pnpm test`（前端 + 后端） | exit 0；前端 40/40，后端 303，skipped 3；日志 `deckydsh-t6-pnpm-test.log` | 通过 |
| T4 | `pnpm run build` | exit 0；`dist/index.js` 301211 字节，`created dist in 5.3s`；日志 `deckydsh-t6-build.log` | 通过 |
| T5 | 无敏感文件进入 git | `git ls-files` 禁止模式无命中；`git grep`（含 `--untracked`）仅命中 `test_log.py:18` 假 Key 夹具；113 文件补充扫描命中 31 处，全为测试夹具（见 §3.2）；`dist/`+`out/` 扫描无命中；`Test-Path .env`/`settings.json` 均 False。**发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba` 已执行**，提交后工作区仅剩 `docs/security-checklist.md` | 通过 |
| T6 | 标准 ZIP、完整性、SHA-256 | `verify_release.py` exit 0；`zipfile -t` 输出 `Done testing`；`Get-FileHash` 同哈希；43 文件 / 221041 字节 / 62 条目 | 通过 |
| T7 | 安装与回滚文档 | `docs/install-and-rollback.md` 已回填 1.1.2 版本、SHA-256、构建输入与校验输出；与本清单 §0/§4 一致 | 通过 |

## 6. 手工验收记录（发布时填写）

### 6.1 后端生成物抽查

- [x] 生成 DeepSeek 官方 `acp.patch.yml`，确认 `provider: deepseek-official` 且没有 `llm-pi-ai` 段。
  证据：手工检查脚本 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t4-manual-check.py` 复跑（1.1.2，日志 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t6-manual-check.log`，exit 0）输出 `provider: deepseek-official`、`has_llm_pi_ai: False`；对应单测 `test_deepseek_keeps_the_official_route_and_writes_no_llm_pi_ai`。
- [x] 生成一个自定义 OpenAI 兼容服务商配置，确认 route、`apiKeyEnv`、protocol、baseURL、models 与设置一致。
  证据：手工检查输出 route `decky-custom`、`displayName: "自定义 OpenAI 兼容中转站"`、`api: openai-completions`、`apiKeyEnv: DECKYDSH_CUSTOM_API_KEY`（带已存 Key 的样本）；对应单测 `test_a_non_deepseek_provider_gets_its_own_route_and_protocol`、`test_api_key_env_is_omitted_without_a_stored_key_and_always_for_ollama`。
- [x] 生成一个 Ollama 配置，确认省略 `apiKeyEnv`，子进程环境没有 DeepSeek Key。
  证据：手工检查输出 `has_apiKeyEnv: False`，且环境快照不含 `DEEPSEEK_API_KEY`；对应单测 `test_ollama_gets_no_api_key_variable_at_all`。
- [x] 旧 `settings.json` 样本迁移后，顶层 `model` 消失、`provider.model` 保留原值。
  证据：手工检查输出 `top_level_model_removed: True`、`provider_model: deepseek-v4-pro`、`schema_version: 2`、`file_unchanged_by_load: True`；对应单测 `test_a_legacy_top_level_model_becomes_the_deepseek_model`、`test_loading_a_legacy_file_does_not_write_it_back`。
- [x] 检查日志/错误消息样本，确认 Key 不出现（只出现脱敏值或完全省略）。
  证据：手工检查用一个 `sk-` 开头的 16 位十六进制测试假 Key 调用 `api_key.mask`，输出末四位脱敏值 `sk-****cdef`；`tests/backend/test_log.py` 的 `test_api_key_and_home_never_reach_the_file` 断言假 Key 与主目录不写入日志；`test_models.py` 的错误消息断言不含 Key。

### 6.2 前端与掌机功能回归

- [x] `pnpm run typecheck` 通过。
  证据：exit 0；日志 `deckydsh-t6-typecheck.log`。
- [x] 前端测试通过；设置页与首次向导新增文案三语同步（en / zh-CN / zh-TW）。
  证据：`pnpm test` 前端 40/40；`tests/frontend/providers.test.mjs` 的 `all three catalogs define the same keys and placeholders`、`the provider page has its own wording in every language`、`the key step header follows the saved preset, never the unsaved edits`（覆盖 custom 折叠/展开、Ollama、需 Key 预设的按钮与 Key 输入可见性），以及 1.1.2 新增的 `the phone handoff names the draft provider and carries only its endpoint`、`the QR is shown for a dirty keyed draft and hidden without a target`、`the handoff bridge calls carry the target and never a key or model`、`a scanned draft key lets empty-key model probes through without weakening the guard`、`a dirty draft never shows the saved provider's masked key or key state`、`the new handoff wording exists in all three languages`。
- [x] 快捷菜单聊天入口仍在，旧会话列表/新会话/停止仍可用（以现有回归测试与代码检查为证据）。
  证据：`main.py` 保留 `chat_list/new/snapshot/prepare/send/update/delete/release/cancel/answer`；`test_chat.py`、`test_main.py` 通过；`src/views/Chat.tsx` 仅新增视觉开关提示，未删除入口。
- [x] 按 X 的本地 SenseVoice 语音入口仍在，语音相关 RPC/设置未删除。
  证据：`main.py` 保留 `voice_*` RPC；`tests/backend/test_voice.py` 通过；`git status` 无 `skills/`、语音资源改动。
- [x] 游戏截图、技能开关、存档备份、手动审批的既有测试通过；设置项未被移除。
  证据：`test_chat.py` 的审批/技能/截图测试通过；`test_skills.py`、`test_activity.py`、`test_asr.py` 通过；`skills/` 未改动；`settings.json` 的既有安全/技能设置由 `test_settings_v2.py` 覆盖。
- [x] 实机视觉与手柄操作：**未验证**。原因：1.1.2 尚未安装到掌机（本轮未连接或操作 Steam Deck）；1.1.1 已由用户在上一轮覆盖安装到掌机（本轮未复核其界面），1.1.0 的安装复核记录见 `handoff.md`。发布说明中如实列出该限制。
  证据：本文件 §5 R4.2、§8 与 `docs/change-summary.md` 已知限制均已如实记录。

### 6.3 发布文档

- [x] `docs/install-and-rollback.md` 的版本、SHA-256 已填写，与 ZIP 一致。
- [x] `docs/change-summary.md` 写明改动范围、测试结果、已知限制和许可证说明。
- [x] `handoff.md` 已按项目规则更新（现状 / 证据 / 下一步 / 禁区）。
- [x] 发布说明不包含任何真实 Key、令牌或密码。
  证据：§3 扫描结果；文档中的 Key 仅为脱敏示例或测试假值。

## 7. 失败处理

- 单个失败先保留原始命令输出，定位是测试夹具、实现问题还是环境问题；不要为了让测试变绿而删需求、放宽断言或跳过测试。
- 失败达到 2 次，向 DeckyDSH主理人发送 `[PUA-REPORT]`，包含 `from / task / failure_count / failure_mode / attempts / excluded / next_hypothesis`；L3+ 使用 `[PUA-ESCALATION]`。
- 跨文件域的实现问题只报给主理人/对应实现组，不在本清单任务里改业务实现。

## 8. 已知限制

- **1.1.2 未在 Steam Deck 实机安装验证**：本轮只做本地构建、测试、静态检查、ZIP 校验和代码审查；1.1.1 已由用户在上一轮覆盖安装到掌机（本轮未连接掌机、未复核其界面），1.1.0 的安装复核记录见 `handoff.md`。1.1.2 的覆盖安装、新向导扫码交接流程（草稿 target 先存 Key、扫码页服务商名、自动下一步时机）、手柄按键路径、真实掌机网络/代理、真实 provider 联网和视觉布局仍需用户在掌机上验证。
- **S2（首次向导不支持多服务商）已修复（1.1.1，1.1.2 增强扫码交接）**：向导改为「服务商和 Key」步骤，支持预设/协议/Base URL、获取模型或手填、测试连接、支持看图；需 Key 的服务商为「检查并保存」+「稍后再填」，Ollama 严格免 Key 直达，custom 可选 Key（默认免 Key、展开后可手填或扫码）。1.1.0 曾存在该产品边界；规范组已在 `docs/security-checklist.md` §7 将 S2 标为已关闭（该文件未纳入 1.1.1 发布提交，已由主理人在 1.1.1 之后单独提交，即基线 `eb2d07f`）。1.1.2 起二维码跟随草稿服务商（未保存也可先扫码存 Key），扫码卡标题与成功提示带服务商名。实机验证仍见上一条。
- **非阻塞备注（1.1.2 交接实现）**：① `main.py` 的 `_saved_key` 在已保存服务商的 `env_name` 为空（Ollama）时直接返回空、不再查看已保存的草稿 target；这是方案 B 之前就有的行为，不是 1.1.2 回归。② `KeyHandoff.start()` 在 `phase == "saved"` 且同一 target 再次调用时会重开二维码，但前端 effect 依赖 `targetKey`，正常操作不会重复触发；若后续前端改为手动重开，需要后端补一条保护。
- **DeepSeek 官方 `/models` 实际返回 id 未联网证实**：预设模型 id 为 `deepseek-flash` / `deepseek-v4-pro`；服务端列表与内置两模型按 id 合并、无别名映射，未列出的 id 原样透传。
- **Windows 上跳过 3 个 POSIX 相关用例**：`test_provider_spec.KeyStorageContractTest.test_the_env_file_is_owner_only`（POSIX 权限位）、`test_uninstall_cleanup.UninstallCleanupTest.test_reinstall_keeps_the_downloads` 与 `test_uninstall_cleanup.UninstallCleanupTest.test_uninstall_deletes_the_downloads_and_keeps_the_key`（`needs a POSIX shell`）。0600 写入路径由 `test_api_key_v2` 的 spy 测试覆盖，不等于 POSIX 权限位实测。
- 上游仓库根目录没有 LICENSE 文件；`dsh` 子模块的 `LICENSE` 保留并随 ZIP 分发，不伪造根许可证。
- 运行时和语音模型不在 ZIP 内，首次使用需要联网下载；其版本与 SHA-256 由 `runtime/manifest.json` / `runtime/voice.json` 固定。
- 真实第三方服务商的 Key、网络和计费行为未在本次本地验证中实测；后端以 mock HTTP 单测覆盖 401/403、404/405/501、超时、空列表等分支。
- 系统 `core.autocrlf=true`，本机干净检出会得到 CRLF 工作区；本次 ZIP 基于 1.1.2 工作区（基线 `eb2d07f`，发布提交 `94f2b0b54b0e1237aeb70260cbca567606bb54ba`）的 LF 快照构建。若从干净检出重新 build/打包导致字节变化，需按 §4 重新打包、校验并更新本文件与 `docs/change-summary.md`、`docs/install-and-rollback.md` 的 SHA-256。
