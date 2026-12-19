# handoff.md — DeckyDSH 多服务商改造

## 现状
- 已完成：fork（Damao93/DeckyDSH）、克隆到 `C:\Users\Administrator\projects\DeckyDSH`、子模块 `dsh/` 初始化（`ddac967`，dsh 0.2.2-rc.2）、分支 `feat/multi-provider`（当前 HEAD `3137d4e` 发布提交；基线 `992536d Release v1.0.3`）；`pnpm install` 完成；基线全绿：`pnpm run typecheck` / `pnpm test`（Python 114 tests OK, skipped=2；前端通过）/ `pnpm run build`（`dist/index.js` 251829B）。
- 已完成：读需求原文、dsh 规范、`runtime/manifest.json`；产出 `docs/change-plan.md`（接口契约）、`AGENTS.md`、本文件。
- 已完成（T4 发布 · 最终）：正式包 `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.0.zip`（43 文件 / 214822 字节 / 62 条目，SHA-256 `70578612151331a80475e948a275e2ed12140d51c8edead077e3bbd71797910b`）；`verify_release.py` exit 0、`python -m zipfile -t` 输出 `Done testing`、`Get-FileHash` 同哈希；三份发布文档（`docs/change-summary.md`、`docs/install-and-rollback.md`、`docs/release-checklist.md`）与本文件已回填；`package.json.version` 为 `1.1.0`；发布提交 `3137d4e9362fa2154cceda430d3f1e2f2d324437`（`feat: 多服务商改造 1.1.0`）已推送 `origin/feat/multi-provider`，工作区干净。
- 已完成（T3 前端设置页 UI）：`src/views/ProviderSettings.tsx`（预设/协议/Base URL/密码 Key/脱敏显示/获取模型/模型下拉+手填/测试连接/vision 开关/显式保存/窄屏 grid/Focusable）、`src/utils/providerForm.ts`（纯逻辑：dirty、模型下拉兜底、状态文案、已存 Key 端点校验）、`src/utils/providers.ts`（预设表）、`tests/frontend/providers.test.mjs`（14 个新增用例）；三语文案同步。`pnpm run typecheck` exit 0、`pnpm run test:frontend` 24 pass、`pnpm run build` exit 0。
- 已完成（T2 后端）：`py_modules/providers.py`（7 预设、URL 规范化、provider 校验、acp.patch.yml 生成）、`models.py`（三种协议 `/models`、状态映射、4 MiB 上限）、`api_key.py`（按 env 名分行读写、0600 原子写、脱敏）、`plugin_settings.py`（schema v2、旧顶层 model 迁移、严格保存）、`chat.py`（动态 profile patch、最小 Key 白名单、vision 开关）、`main.py`（`fetch_models`/`test_connection`/`save_api_key`/`clear_api_key` 与按当前服务商读取 Key）；`installer.py` 原有 `dsh_environment` 已是最小白名单，无需改动。
- 已完成（T2 测试）：新增 `tests/backend/test_providers.py`、`test_models.py`、`test_api_key_v2.py`、`test_settings_v2.py`、`test_main.py`，并同步更新 `tests/backend/test_chat.py` 旧断言。
- 已完成（T1 规范与安全）：`docs/dsh-provider-spec.md`（§0-§11，含 §13 六项核实、与 `change-plan.md` 的 4 处不一致、未证实项）、`docs/security-checklist.md`（§0-§9，S1/S4/S5/S6 已关闭，S2 已知产品边界）、`tests/backend/test_provider_spec.py`（29 用例，契约/安全）。规范组未改 `py_modules/`、`src/`、`main.py`、`scripts/`。
- 已完成（T2 收尾 · S1/S4/S5/S6）：S1 `check_api_key` 与手机交接按当前 provider（DeepSeek 预设保持原端点，其他用当前 protocol/base_url）；S4 `settings.json` 以 0600 临时文件 + `chmod` + 原子替换写盘；S5 跨源重定向剥离 `Authorization`/`x-api-key`/`x-goog-api-key`，同源保留；S6 `KeyHandoff` 注入当前 provider 的 check/save/available，无 Key 服务商（Ollama）禁用交接，三语页面改中性文案并保留「发送到掌机」。
- 已完成（规范组独立复核 · S1/S4/S5/S6）：逐项核对 `net.py`、`key_handoff.py`、`plugin_settings.py`、`main.py` 的实现与测试断言，未发现新安全缺口；独立复跑聚焦 62 tests OK、全量 265 tests OK (skipped=3)，S6「不绑端口」另用独立探针补证。`docs/security-checklist.md` §0/§1.2/§3.1/§3.3/§5/§6/§7/§8/§9 已按代码实际状态更新（§7 为五列表：S1/S4/S5/S6 已关闭，S2 已知产品边界）。
- 已完成：T4 阶段 2（`Decky测试发布组`）正式发布包、发布文档与 `handoff.md` 回填；主理人已独立复跑验证并验收（typecheck/test/build exit 0、ZIP 校验 exit 0、敏感扫描仅测试夹具），已提交推送。规范组本轮复核已完成。
- 全量验证（T4 最终）：`pnpm run typecheck` exit 0；`pnpm test` exit 0（前端 24 pass / 0 fail，后端 `Ran 265 tests in 15.293s` / `OK (skipped=3)`）；`pnpm run build` exit 0（`created dist in 5.2s`，`dist/index.js` 281929 字节）；`python -m unittest discover -s tests -v` exit 0（`Ran 265 tests in 13.348s` / `OK (skipped=3)`）；`git diff --check` exit 0（仅 `py_modules/api_key.py`、`py_modules/plugin_settings.py` 的 CRLF 警告）。
- 已知跳过：`test_provider_spec.py` 的 POSIX 0600 权限断言（Windows 无权限位）、`test_uninstall_cleanup.py` 的 2 个 POSIX shell 测试（`needs a POSIX shell`）。
- 进行中（Steam Deck 安装准备）：SSH 专用密钥登录已通（`ssh -i ~/.ssh/decky_deck deck@192.168.31.85`）。掌机 SteamOS 3.9.8（内核 `7.2.15-valve1-nofrl-1-neptune-72-g904927b2f2ed`）；`/` 5.0G 总量、剩 837M（82% 已用），`/home` 458G、剩 151G（68%）。Decky Loader v4.0.0 已装且 `plugin_loader.service` active running；现有 DeckyDSH 1.0.3（`~/homebrew/plugins/DeckyDSH`）；`~/homebrew/settings/DeckyDSH` 无 settings.json，`~/homebrew/data/DeckyDSH` 只有 `activity`，无旧配置待迁移。`out/DeckyDSH.1.1.0.zip` 已 scp 到 `/home/deck/Downloads/DeckyDSH.1.1.0.zip`，本地/掌机 SHA-256 均为 `70578612151331a80475e948a275e2ed12140d51c8edead077e3bbd71797910b`、214822 字节。待用户确认后用 Decky UI「Install Plugin from ZIP」覆盖安装；回滚包 `~/Downloads/DeckyDSH.v1.0.3.zip` 已在掌机。
- 卡住：无。

## 证据
- 需求原文：`C:\Users\Administrator\projects\DeckyDSH-REQUIREMENTS.md`
- 改动方案（契约）：`C:\Users\Administrator\projects\DeckyDSH\docs\change-plan.md`
- 项目规则：`C:\Users\Administrator\projects\DeckyDSH\AGENTS.md`
- 基线命令输出：`pnpm run typecheck`（exit 0）、`pnpm test`（exit 0）、`pnpm run build`（exit 0，dist 产物已生成）
- 关键代码位置：`py_modules/api_key.py`、`plugin_settings.py`、`chat.py`（`PATCH_FILE`、`profile_patch`、`_start` 环境注入）、`installer.py`（`dsh_environment`）、`main.py`（RPC）、`src/views/ProviderSettings.tsx`、`src/views/Pages.tsx`、`src/utils/backend.ts`、`src/utils/locales.ts`
- 上游根目录无 LICENSE 文件（已核实）；`plugin.json` 无 `version` 字段；`package.json` 版本已由 T4 阶段 2 升为 `1.1.0`；Decky Loader 从 `package.json.version` 读取 `DECKY_PLUGIN_VERSION`（已核对 Decky 源码）。
- T4 文档：`C:\Users\Administrator\projects\DeckyDSH\docs\install-and-rollback.md`、`release-checklist.md`、`change-summary.md`；打包/校验脚本：`scripts\package_release.py`、`scripts\verify_release.py`。
- T4 最终发布证据（2026-12-19）：ZIP `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.0.zip`，43 文件 / 214822 字节 / 62 条目，SHA-256 `70578612151331a80475e948a275e2ed12140d51c8edead077e3bbd71797910b`；`verify_release.py` 日志 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t4-verify-release.log`（`OK`、`version: 1.1.0`、`files: 43`、`size: 214822 bytes`）；`zipfile -t` 输出 `Done testing`；`Get-FileHash` 同哈希。ZIP 顶层唯一 `DeckyDSH/`，`plugin.json.flags=[]`，含 `dsh/LICENSE`，不含 `docs/`、`scripts/`、`handoff.md`。`scripts\package_release.py` 的单独 stdout 日志未留存（已在 `docs/release-checklist.md` §4 说明），ZIP 由上述三项独立复核。
- T4 测试/扫描证据：日志 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-t4-typecheck-final.log`、`deckydsh-t4-pnpm-test.log`、`deckydsh-t4-build.log`、`deckydsh-t4-python-unittest.log`、`deckydsh-t4-grep-tracked.log`、`deckydsh-t4-grep-untracked.log`；发布提交 35 个文件 = 14 修改 + 21 新增（`git diff --stat`：693 insertions, 113 deletions；提交统计 5494 insertions, 113 deletions）；`git ls-files` 禁止模式无命中；`git grep`（含 `--untracked`）仅命中 `tests/backend/test_log.py:18` 的测试假 Key；113 个文本文件补充扫描、`dist/`+`out/` 扫描无命中；`Test-Path .env`/`settings.json` 均 False。
- T3 代码：`C:\Users\Administrator\projects\DeckyDSH\src\views\ProviderSettings.tsx`、`src\utils\providerForm.ts`、`src\utils\providers.ts`、`tests\frontend\providers.test.mjs`；集成点 `src\views\Pages.tsx`（`change()` 保存 provider 后重读 SettingsView）、`src\utils\backend.ts`（RPC 类型）、`src\utils\locales.ts`（三语）。
- T3 验证输出（历史，后端 T2 合入前）：`pnpm run typecheck` exit 0；`pnpm run test:frontend` 24 tests / pass 24 / fail 0；`pnpm run build` exit 0；`pnpm test` exit 1（后端 114 tests / failures 1 / skipped 2，旧断言已由 T2 同步更新）；源码扫描无 `sk-...` 明文 Key。
- T2 验证输出：`python -m unittest discover -s tests -v` → `Ran 253 tests in 10.773s` / `OK (skipped=3)`；`pnpm test` → 前端 `tests 24 / pass 24 / fail 0`，后端 `Ran 253 tests in 10.950s` / `OK (skipped=3)`；`pnpm run typecheck` exit 0；`pnpm run build` → `created dist in 4.7s`。
- T2 新测试文件与用例数：`tests/backend/test_providers.py`（24）、`test_models.py`（24）、`test_api_key_v2.py`（17）、`test_settings_v2.py`（23）、`test_main.py`（19）；`test_chat.py` 23 个用例。
- T2 收尾新增/更新测试：`tests/backend/test_net.py` 新增 3 个（跨源重定向剥离头、同源保留头、origin 比较）；`test_key_handoff.py` 新增 2 个（无 Key 服务商不能启动、三语中性文案）；`test_main.py` 新增 5 个（`check_api_key` DeepSeek/当前协议、`KeyHandoff` 当前 provider/DeepSeek/无 Key）；`test_settings_v2.py` 新增 2 个（0600 打开临时文件、保存后权限）。聚焦输出：test_net 3 OK；test_key_handoff 10 OK；test_main 24 OK；test_settings_v2 25 OK。
- T2 安全扫描：`git diff -- main.py py_modules/*.py tests/backend/*.py | Select-String 'sk-[A-Za-z0-9_-]{12,}'` 无输出；非测试源码 `git grep` 同样无 Key 形态字面量；测试内 `sk-...` 均为假 Key 夹具。
- T2 边界说明：S6 已关闭，手机 Key 交接按当前 provider 校验并保存，Ollama 等无 Key 服务商禁用；S2 首次设置页仍为 DeepSeek 文案（主理人已记为已知产品边界，未改前端）；`fetch_models` 仅在 protocol+规范化 Base URL 与已保存 provider 一致时复用已存 Key 并写缓存，避免已存 Key 被发往新地址；Ollama 永不写 `apiKeyEnv`；vision 关闭时非 DeepSeek 模型 `input` 仅 `text` 且聊天跳过截图。
- T1 证据：`docs/dsh-provider-spec.md:273-280` 列出 `change-plan.md:28,30-36` 与 `AGENTS.md`「id 映射」措辞需主理人修正（主理人已修正）；`docs/security-checklist.md` §7 现为 S1/S4/S5/S6 已关闭、S2 已知产品边界的五列表。T1 验证：规范测试 29 tests / 0.072s / OK(skip=1) / EXIT=0；全量 253 tests / 26.370s / OK(skip=3) / EXIT=0。
- T2 收尾验证日志：`$env:TEMP\deckydsh-pnpm-test.log`；`git status --short` 确认本轮只改 `main.py`、`py_modules/key_handoff.py`、`py_modules/net.py`、`py_modules/plugin_settings.py` 与 `tests/backend/test_key_handoff.py`、`test_main.py`、`test_net.py`、`test_settings_v2.py`（其余改动为队友或既有工作）。
- S1/S4/S5/S6 规范组独立复核（本轮）：证据与用例位置见 `C:\Users\Administrator\projects\DeckyDSH\docs\security-checklist.md` §7；聚焦测试 `python -m unittest tests.backend.test_net tests.backend.test_key_handoff tests.backend.test_main tests.backend.test_settings_v2` → `Ran 62 tests in 3.320s` / `OK` / `EXIT=0`；全量 `python -m unittest discover -s tests -q` → `Ran 265 tests in 13.503s` / `OK (skipped=3)` / `EXIT=0`；日志 `C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-focus.log`、`C:\Users\Administrator\AppData\Local\Temp\deckydsh-spec-full.log`。
- S6 不绑端口探针：`KeyHandoff(available=lambda: False, address=lambda: "127.0.0.1", ports=[3832])` 的 `start("en")` 返回 `{'phase': 'unavailable', 'url': None}`，随后同端口 `bind` 成功（`port still free: 3832`）；与 `key_handoff.py:62-66` 的执行顺序、`tests/backend/test_key_handoff.py:106` 相互印证。
- 规范组复核轮只改 `docs/security-checklist.md` 与 `handoff.md`；未改 `py_modules/`、`main.py`、`src/`、`scripts/`、`tests/`；未连接 Steam Deck；未写真实 Key。工作区与 `git grep` 扫描仅命中测试夹具（`tests/backend/test_log.py:18` 等），无 `.env/.key/.pem`。

## 下一步
1. `DeckyDSH主理人`：已完成 T4 验收、独立复跑（`pnpm run typecheck` / `pnpm test` / `pnpm run build` exit 0，`verify_release.py` exit 0，敏感扫描仅测试夹具）并提交推送 `3137d4e`；发布提交后复核 ZIP SHA-256 未变（ZIP 不含 `docs/`、`scripts/`、`handoff.md`）。如后续源码或换行发生变化，按 `docs/release-checklist.md` §4 重新 build、打包并更新 SHA-256。
2. `Decky测试发布组`：T4 已完成并验收通过；如后续源码或换行变化，按 `docs/release-checklist.md` §4 重新打包、校验并更新记录。
3. 后端组待命：如集成/验收发现 `main.py`、provider 配置、模型缓存或 Key 脱敏问题，按文件域内修复并补测试。
4. Steam Deck 安装：SSH 已通、1.1.0 ZIP 已传到 `~/Downloads` 并校验。待用户确认后，在掌机 Decky → 开发者设置 → Install Plugin from ZIP 选 `DeckyDSH.1.1.0.zip`；装完 SSH 复核 `package.json` 版本、`plugin_loader` 状态与日志。回滚用 `~/Downloads/DeckyDSH.v1.0.3.zip`。

## 禁区
- 已授权通过 SSH 连接 `deck@192.168.31.85` 做安装与排查；对掌机做破坏性操作（覆盖数据、重启/卸载插件、删除文件）前先向用户确认；密码由用户自行输入，不写进文档/对话。
- 不写密钥进文档/日志/git；Key 只进 `DSH_HOME/.env`（0600）。
- 不伪造或删除上游 LICENSE/署名（上游无 LICENSE，如实说明，不伪造）。
- 不删除、不跳过原有掌机功能与既有测试；不放宽测试断言。
- 不重跑会改远端状态的操作（已 fork；不要重复 fork 或强推）。
