# DeckyDSH 安装、配置与回滚

本文面向安装多服务商版的 Steam Deck 用户，覆盖安装前备份、Decky 安装、首次配置、旧配置迁移和回滚。安装包由本地开发机构建；本文档不要求、也不包含对 Steam Deck 的远程操作。

> **发布信息（1.1.3 当前发布包）**
> - 版本：`1.1.3`（以 `C:\Users\Administrator\projects\DeckyDSH\package.json` 的 `version` 为准，ZIP 内 `DeckyDSH/package.json` 同值）
> - 产物：`C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.3.zip`
> - SHA-256：`e2bfe10ef849e6376518fff84833c3e2fe99fec94c92c392122c95abf119808e`
> - 大小 / 文件数：223355 字节 / 43 个文件（ZIP 条目 62）
> - 构建输入：发布提交 `48348c042d701b374d43c51cf619e5a01d91e530`（`feat: 区分 Key 校验与默认显示二维码并发布 1.1.3`，已推送 `origin/feat/multi-provider`）；改动基于 `73668ba42b69be496240f2231bee036e9edf2a38`（`docs: 记录 1.1.2 掌机安装与网络排查`）的工作区构建；`docs/security-checklist.md` 由规范组并行复核，未纳入本次提交
> - 发布日期：2026-12-19
> - 校验：`python scripts\verify_release.py --zip out\DeckyDSH.1.1.3.zip --version 1.1.3` exit 0；`python -m zipfile -t out\DeckyDSH.1.1.3.zip` exit 0（`Done testing`）；`Get-FileHash` 输出同哈希
>
> 本记录对应 1.1.3 发布包。回填文档与发布提交后已复核 ZIP SHA-256 未变；若源码或换行发生变化，必须重新打包并更新本页 SHA-256。
> - 历史：`1.1.2` 包为 `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.2.zip`（221041 字节 / 43 个文件，SHA-256 `238744b87b818fb967e63b2528f3285d9e8942c7492b9f4be692b3b613a90750`，发布提交 `94f2b0b`）；掌机当前已装 1.1.2，1.1.3 尚未安装。`1.1.1` 包为 `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.1.zip`（218839 字节 / 43 个文件，SHA-256 `b88ac46391be2aae6c9f6ae7611153f104d0af35b2c6263adc8dc0616ed2055d`，发布提交 `9e773bf`）。`1.1.0` 包为 `C:\Users\Administrator\projects\DeckyDSH\out\DeckyDSH.1.1.0.zip`（214822 字节 / 43 个文件，SHA-256 `70578612151331a80475e948a275e2ed12140d51c8edead077e3bbd71797910b`，发布提交 `3137d4e`）。

## 1. 发布包与完整性

发布包是标准 Decky 插件 ZIP，顶层目录必须只有一个 `DeckyDSH/`，并且包含：

| 路径 | 用途 |
|---|---|
| `DeckyDSH/plugin.json` | Decky 插件清单（发布包已移除 `debug` flag） |
| `DeckyDSH/main.py` | Decky 插件后端入口 |
| `DeckyDSH/package.json` | 插件版本与脚本信息；Decky 显示版本取自这里的 `version` |
| `DeckyDSH/dist/index.js` | 已构建的前端面板 |
| `DeckyDSH/py_modules/` | Python 后端模块 |
| `DeckyDSH/skills/` | 内置技能 |
| `DeckyDSH/runtime/` | 运行时清单（`manifest.json`、`voice.json`） |
| `DeckyDSH/agent/` | dsh 的指令模板 |
| `DeckyDSH/dsh/LICENSE` | dsh 子模块的许可证与署名 |

`plugin.json` 不写 `version` 字段；Decky Loader 会读取同目录 `package.json` 的 `version`，并把它作为 `DECKY_PLUGIN_VERSION` 传给插件。因此发布版本以 `package.json.version` 为准，ZIP 文件名也使用同一个版本号。

`dsh` 运行时和语音模型不打进 ZIP：首次使用时会按 `runtime/manifest.json` / `runtime/voice.json` 的固定版本和 SHA-256 下载，因此首次启动需要网络和足够磁盘空间。

校验 SHA-256（与发布记录逐字符比对；不一致就不要安装）：

**Windows 开发机（PowerShell）**

```powershell
Get-FileHash -Algorithm SHA256 .\out\DeckyDSH.1.1.3.zip
```

**Steam Deck（文件复制到掌机后）**

```bash
sha256sum "$HOME/Downloads/DeckyDSH.1.1.3.zip"
```

把命令输出中的哈希与发布记录比对。不要从 GitHub 的 **Source code (zip)** 安装，那不是 Decky 插件包。

本次 1.1.3 发布包实测：`verify_release.py --zip ... --version 1.1.3` 输出 `OK`、`version: 1.1.3`、`files: 43`、`sha256: e2bfe10ef849e6376518fff84833c3e2fe99fec94c92c392122c95abf119808e`、`size: 223355 bytes`；`python -m zipfile -t` 输出 `Done testing`；`Get-FileHash -Algorithm SHA256` 输出同一哈希（大写显示）。ZIP 顶层唯一目录为 `DeckyDSH/`，不含 `docs/`、`scripts/`、`handoff.md`；含 `dsh/LICENSE`、`runtime/manifest.json`、`runtime/voice.json`；ZIP 内 `dist/index.js` 为 306312 字节，SHA-256 与本地构建一致；`plugin.json.flags=[]` 且不写 `version`。发布包不含 `docs/`（含本页），安装后需查看仓库内文档。

## 2. 安装前备份

在 Steam Deck 上打开 Konsole，先关闭 DeckyDSH 面板，并确认没有正在执行的聊天或安装任务。然后执行：

```bash
BACKUP="$HOME/DeckyDSH-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP/plugin" "$BACKUP/settings"

# 插件目录（可选；主要用于旧 ZIP 不可得时应急）
if [ -d "$HOME/homebrew/plugins/DeckyDSH" ]; then
  cp -a "$HOME/homebrew/plugins/DeckyDSH/." "$BACKUP/plugin/"
fi

# 旧版设置：回滚到旧版时必须有这一份
if [ -d "$HOME/homebrew/settings/DeckyDSH" ]; then
  cp -a "$HOME/homebrew/settings/DeckyDSH/." "$BACKUP/settings/"
fi

# API Key：只备份 .env 本身，权限保持 0600
if [ -f "$HOME/homebrew/data/DeckyDSH/dsh/.env" ]; then
  install -m 600 "$HOME/homebrew/data/DeckyDSH/dsh/.env" "$BACKUP/dsh.env"
fi

printf '备份目录：%s\n' "$BACKUP"
```

说明：

- 备份目录含 API Key，只留在本机，不要上传、发群或提交到 git。
- 不要为了“备份干净”而删除 `~/homebrew/data/DeckyDSH`：会话、运行时和语音模型都在这里；回滚通常不需要删除它们。
- 同时保留上一版 `DeckyDSH.1.1.2.zip`（更旧的 `DeckyDSH.1.1.1.zip`、`DeckyDSH.1.1.0.zip`、`DeckyDSH.1.0.3.zip` 如仍保留也可用）。只恢复插件目录不是首选回滚方式，优先用旧 ZIP 重新安装。
- 查看 `.env` 权限，正常应为 `600`：

```bash
stat -c '%a %n' "$HOME/homebrew/data/DeckyDSH/dsh/.env"
```

## 3. 安装或升级

1. 把 `DeckyDSH.1.1.3.zip` 复制到掌机，并按第 1 节核对 SHA-256。
2. 打开 **Decky Loader**，进入开发者设置（Developer），选择 **Install Plugin from ZIP** / 从 ZIP 安装插件。
3. 选择 `DeckyDSH.1.1.3.zip`，等待安装完成。若 Decky 提示重载插件或重启 Decky，按提示操作。
4. 打开快捷访问菜单（QAM）里的 **DeckyDSH**。插件标题/关于页显示的版本应与 `package.json.version`、ZIP 文件名一致。

升级时：

- 直接按上面的步骤安装新 ZIP 即可；Decky 会在覆盖安装时先停止旧插件。若当前 Decky 版本只允许先卸载再安装，先完成第 2 节备份。
- 升级不要清空 `~/homebrew/data/DeckyDSH`。旧设置和 `.env` 会保留。
- 安装后第一次打开可能需要等待运行时检查/下载。若面板停在安装页，保持掌机联网，等待完成后再进入聊天。

## 4. 首次设置

### 4.1 首次安装的引导

首次安装后，在 QAM 打开 **DeckyDSH**，按界面上的 **Start setup / 开始设置** 向导操作。向导步骤依次为 **服务商和 Key、下载运行时、语音识别、安全设置、完成**。运行时下载来自 PyPI 或其镜像，文件带固定 SHA-256 校验，可断点续传。

**服务商和 Key 步骤**（1.1.1 起，1.1.2 增强扫码交接，1.1.3 起二维码默认显示并区分校验结果）：大标题是「选择模型服务商和 API Key」，可直接在这一页完成服务商配置，不必等向导结束再去设置页：

1. 在 **服务商预设** 中选择 `DeepSeek 官方`、`OpenAI`、`OpenRouter`、`Google Gemini`、`硅基流动 SiliconFlow`、`本地 Ollama / llama.cpp` 或 `自定义 OpenAI 兼容中转站`；按需选择 **协议**、填写 **Base URL**（字段含义与第 4.2 节相同）。
2. 填好模型：点 **获取模型** 拉取并选择，或在 **模型 ID（列表里没有可手填）** 中填写；可先点 **测试连接** 确认。**支持看图** 开关也在这一页，之后仍可在设置页修改。
3. 点击 **保存服务商设置**，让当前预设成为“已保存的服务商”。**只有保存过服务商设置，才能保存或清除该预设的 Key**。
4. 保存 Key 或跳过：
   - **需要 Key 的服务商**：顶部按钮为 **检查并保存** 和 **稍后再填**。**检查并保存** 会先校验 Key 再保存，成功后自动进入下一步；**稍后再填** 跳过 Key，之后到 **设置 → 通用 → 服务商** 补填。若服务商设置还有未保存的改动，**检查并保存** 会禁用，先点 **保存服务商设置**。1.1.2 起也可以先用手机扫码把 Key 存给当前草稿服务商（见下方说明）：若服务商设置已保存且没有未保存改动，扫码成功后自动进入下一步；仍在编辑草稿时留在本页，提示获取模型后保存服务商。1.1.3 起按校验结果分开提示：
     - 校验成功：保存并自动进入下一步；
     - Key 格式不对（含空格、中文或零宽字符等不可见或非 ASCII 字符）：不保存，提示「Key 格式不对（含空格、中文或零宽字符等），请重新复制。」，请回服务商控制台重新复制 Key；
     - Key 无效（服务商拒绝，通常是 401/403）：不保存，提示「服务商拒绝了这个 Key。」；
     - 服务商不支持模型列表校验（`/models` 返回 404/405/501 或非 JSON）：**仍然保存** Key，提示「Key 已保存；该服务商不支持模型列表校验，请手动填写模型 ID。」，且**不会自动进入下一步**，请手填模型 ID 后继续；
     - 网络、超时、DNS/TLS 或 5xx：不保存，提示「连不上服务商，请检查网络和 Base URL。」。
   - **本地 Ollama / llama.cpp**：严格免 Key，不显示 Key 输入框和二维码，顶部只有 **下一步**，页面提示该服务商无需 Key。
   - **自定义**：1.1.3 起二维码和手填区**默认显示**（不用再点展开），可留空直接点 **下一步**，也可点 **收起 Key 选项** 折叠；折叠后可用 **填写 API Key（可选）** 再次展开。当前已保存的服务商为自定义且 Key 区域展开时，顶部为 **保存 Key** 与 **下一步**；保存或扫码成功后留在本页并显示脱敏/成功提示，不会自动跳步。若自定义服务商尚未保存（例如刚从其他预设切换过来），先按第 3 步点 **保存服务商设置**，顶部按钮才会切到 **保存 Key**。未填 Base URL 时不会显示二维码。

Key 输入区上方的二维码供同一局域网的手机打开后把 Key 发回掌机（避免在手柄上逐字输入）。1.1.2 起，二维码卡标题与成功提示会显示服务商名（例如「用手机扫码填 OpenAI 的 Key」「已收到 OpenAI 的 Key，可以继续了。」），扫码页只显示服务商名，不含 Key、Base URL 或内部交接信息。1.1.3 起：

- **向导**：自定义服务商的二维码与手填区默认显示；需要 Key 的服务商显示在 Key 输入区；Ollama 不显示。
- **设置页**：**设置 → 通用 → 服务商** 的 Key 区也有「手机扫码填 Key」二维码，不用回向导。
- **跟随草稿**：二维码跟随当前**草稿**服务商（预设、协议、Base URL）：即使还没点 **保存服务商设置**，也可以先扫码把 Key 存给该草稿服务商，成功后页面提示「已收到 <服务商> 的 Key，请获取模型后保存服务商」，之后获取模型/测试连接可以直接使用这份 Key，无需重新粘贴；但要让服务商成为当前生效配置，仍需点 **保存服务商设置**。设置页里草稿与已保存服务商不一致时，不显示旧的脱敏 Key，并提示「扫码或手填的 Key 属于当前草稿地址，保存服务商设置后生效。」。
- **扫码页结果**：成功时显示「已收到 <服务商> 的 Key，可以继续了。」；服务商不支持模型列表校验时显示「已保存，但无法通过模型列表校验，请回掌机手动填写模型名。」；Key 含不可见或非 ASCII 字符时提示重新复制；Key 无效或网络失败分别提示。
- **自动跳步**：只有已保存且需要 Key 的服务商，在无未保存改动时扫码成功才会自动进入下一步；自定义扫码成功留在本页显示成功提示，不自动跳步。

手填 **保存 Key** 仍要求服务商设置已保存（有未保存改动时按钮禁用）。向导中保存的 Key 只对应当时选中的服务商（预设+协议+Base URL），只写入掌机上的 `.env`（权限 600），界面之后只显示脱敏值（如 `sk-****abcd`）。不要把 A 服务商的 Key 填到 B 服务商的预设里。

向导与设置页读写同一份设置：在向导里保存的服务商和 Key，打开 **设置 → 通用 → 服务商** 即可看到并继续修改，无需重复配置。

### 4.2 配置服务商

打开 **设置 → 通用**，找到 **服务商** 区域。各字段与界面文案对应如下：

1. **服务商预设**：选择 `DeepSeek 官方`、`OpenAI`、`OpenRouter`、`Google Gemini`、`硅基流动 SiliconFlow`、`本地 Ollama / llama.cpp` 或 `自定义 OpenAI 兼容中转站`。
2. **协议**：除 DeepSeek 官方外，按服务商选择：
   - `OpenAI Chat Completions`（大多数 OpenAI 兼容服务）
   - `OpenAI Responses`
   - `Anthropic Messages`
   - `Google Generative AI`

   一个服务商只使用一种协议；切换协议后重新获取模型或确认模型 ID。
3. **Base URL**：填 API 根地址，不要填完整接口路径。例如：

   | 场景 | 示例 |
   |---|---|
   | OpenAI | `https://api.openai.com/v1` |
   | OpenRouter | `https://openrouter.ai/api/v1` |
   | Gemini | `https://generativelanguage.googleapis.com/v1beta` |
   | SiliconFlow | `https://api.siliconflow.cn/v1` |
   | 本地 Ollama / llama.cpp | `http://127.0.0.1:11434/v1` |
   | 自定义中转站 | 由中转站提供，通常是 `https://<host>/v1` |

   - 不要包含 `?`、`#` 或用户名密码（`user:pass@host`）。
   - 不要粘贴 `/chat/completions`、`/responses`、`/messages`、`/models` 等接口结尾；这些已知结尾会在规范化时去掉。
   - DeepSeek 官方预设固定使用官方地址。要用 DeepSeek 兼容中转站，请选 **自定义**。
4. **API Key（先粘贴，暂不保存）**：粘贴新 Key。此时先不要点 **保存 Key**；下一步的获取模型和后面的测试连接会直接使用当前草稿和输入框里的 Key，但不会把 Key 写入 `.env`。
   - 每个服务商分别保存 Key；切换预设后，旧预设的 Key 不会自动套到新预设。
   - `本地 Ollama / llama.cpp` 和无 Key 的自定义服务可以留空；留空时不要填假 Key，插件会省略对应的 `apiKeyEnv`。
   - 1.1.3 起 Key 区上方有「手机扫码填 Key」二维码，跟随当前草稿服务商；草稿与已保存服务商不一致时，页面不显示旧的脱敏 Key，并提示「扫码或手填的 Key 属于当前草稿地址，保存服务商设置后生效。」。扫码或手填保存后，仍需点 **保存服务商设置** 才成为当前生效配置。
   - Key 只能包含可见 ASCII 字符；含空格、中文、零宽字符等不可见或非 ASCII 字符会被拒绝，界面提示重新复制 Key。
5. **获取模型**：点击 **获取模型**，等待返回；模型列表会缓存到设置里，并显示更新时间。若接口不提供模型列表，或列表为空，可以直接在模型 ID 输入框手填。
6. **新会话默认模型**：从模型列表选择，或在 **模型 ID（列表里没有可手填）** 中填写。模型 ID 允许字母、数字和 `._:/@+~-`，最长 200 字符；不要求属于固定白名单。保存服务商设置前，模型 ID 必须非空；DeepSeek 官方预设已有默认模型，其他预设没有默认值时可先获取模型或手填。
7. **保存服务商设置**：确认模型 ID 已填写，点击 **保存服务商设置**，看到“服务商设置已保存”。这一步让当前预设成为“已保存的服务商”；**只有保存过服务商设置，才能保存或清除该预设的 Key**。如果切换预设后直接去点 **保存 Key**，界面会提示“先保存服务商设置，再保存或清除该服务商的 Key”。
8. **保存 Key**：确认 API Key 输入框里仍是第 4 步粘贴的 Key（若已清空，重新粘贴），点击 **保存 Key**。1.1.3 起按校验结果分开提示：成功则保存并显示脱敏值；Key 格式不对、服务商拒绝（401/403）或网络失败时不保存；服务商不支持模型列表校验（`/models` 返回 404/405/501 或非 JSON）时仍保存，并提示「Key 已保存；该服务商不支持模型列表校验，请手动填写模型 ID。」。界面之后只显示脱敏值（例如 `sk-****abcd`），不会回显明文。Key 只写入 `~/homebrew/data/DeckyDSH/dsh/.env`，不会写入 `settings.json`。如需删除当前服务商的 Key，使用 **清除 Key**。
9. **支持看图**：模型能接收图片时打开；纯文本模型或不想发送截图时关闭。关闭后聊天页会跳过截图并给出提示。DeepSeek 官方路由不能按模型关闭视觉能力：聊天页会隐藏截图入口并提示，但模型本身仍可能接收图片，界面会显示对应说明。
10. **测试连接**：点击 **测试连接**，确认显示“连接成功”或“连接成功 · N 个模型”。如果失败，按第 7 节排查。
11. **再次保存服务商设置**：如果第 9 步修改了看图开关，或第 5–6 步后模型/缓存有变化，再次点击 **保存服务商设置** 让改动落盘；看到“服务商设置已保存”后再切换页面。

> 修改的是“新会话默认模型”。已经打开的会话如果仍显示旧模型，在聊天页空闲时按 **Y** 开一个新会话后再试；切换服务商后不要继续在旧会话里验证新 Key。

### 4.3 升级后的确认

从旧版升级时，旧 `settings.json` 中的顶层 `model` 会在首次读取时迁移到 `provider` 块，`DEEPSEEK_API_KEY` 继续对应 DeepSeek 官方预设，无需重新填写。旧配置里的模型名会保留，不再强制回落到默认模型。

升级后建议确认：

- 设置页显示的服务商、协议、Base URL、模型和旧配置一致；
- API Key 显示脱敏值而不是空白（Ollama 等无 Key 服务除外）；
- 聊天页右上角的模型名正确；
- 快捷菜单聊天、按 **X** 语音、截图、技能开关、存档备份、手动审批仍可使用。

## 5. 回滚

适用情况：新版无法启动、服务商配置不可用、设置页无法操作，或需要回到旧版验证问题。

1. 关闭聊天和面板，确认没有任务在执行。
2. 在 Decky Loader 中卸载当前的 DeckyDSH 插件。卸载清理会删除运行时、语音模型和活动记录，但**保留 API Key、设置和日志**；已有备份更稳妥。
3. 在 Decky 的开发者设置中选择 **Install Plugin from ZIP**，安装上一版 `DeckyDSH.1.1.2.zip`（更旧的 `DeckyDSH.1.1.1.zip`、`DeckyDSH.1.1.0.zip`、`DeckyDSH.1.0.3.zip` 如仍保留也可用）。
4. 恢复旧版设置（仅当回滚目标不识别 v2 设置时才必须做）：

   - 回滚到 **1.1.2、1.1.1 或 1.1.0**：1.1.0、1.1.1、1.1.2、1.1.3 使用同一套 v2 设置格式（`provider` 块），通常**无需**恢复第 2 节的旧设置备份；回滚后原设置和 Key 仍可用。
   - 回滚到 **1.0.3 等不识别 v2 设置的旧版**：必须恢复第 2 节备份的旧设置，否则旧版可能读不懂 `provider` 块：

     ```bash
     rm -rf "$HOME/homebrew/settings/DeckyDSH"
     mkdir -p "$HOME/homebrew/settings/DeckyDSH"
     cp -a "$BACKUP/settings/." "$HOME/homebrew/settings/DeckyDSH/"
     ```

5. 恢复旧版 `.env`（仅当回滚目标需要旧 Key 布局，或升级后改坏了 Key 时执行；会覆盖升级后新增的 provider Key。如升级后新增了仍想保留的 Key，先手工合并，且不要把内容贴到聊天或日志里）：

   ```bash
   mkdir -p "$HOME/homebrew/data/DeckyDSH/dsh"
   install -m 600 "$BACKUP/dsh.env" "$HOME/homebrew/data/DeckyDSH/dsh/.env"
   ```

6. 打开插件，确认版本、Key 脱敏值和旧模型恢复。若旧版需要重新下载运行时/语音模型，按界面提示操作。

如果旧 ZIP 已不可得，可在应急情况下恢复第 2 节备份的插件目录，然后重载插件：

```bash
rm -rf "$HOME/homebrew/plugins/DeckyDSH"
mkdir -p "$HOME/homebrew/plugins/DeckyDSH"
cp -a "$BACKUP/plugin/." "$HOME/homebrew/plugins/DeckyDSH/"
```

这属于应急路径；Decky 的插件注册信息可能仍需重载插件或重启 Decky 才会刷新，能用旧 ZIP 时优先用旧 ZIP。

## 6. 旧配置迁移

- 旧版 `settings.json` 没有 `provider` 块时，会按 `deepseek` 预设生成 v2 的 `provider` 块，顶层 `model` 被移除。
- 旧 `DEEPSEEK_API_KEY` 无需迁移；它天然对应 DeepSeek 官方预设。
- 旧模型名不在旧白名单中也会原样保留；`load()` 只读，首次保存后写回 v2。
- 迁移后的 Key 仍然只存在 `.env`，不会进入 `settings.json`。
- 回滚到 1.1.2、1.1.1 或 1.1.0 时设置格式兼容，通常无需恢复备份；回滚到 1.0.3 等不识别 v2 设置的旧版前，必须恢复第 2 节的旧设置备份，否则旧版可能读不懂 v2 设置。

## 7. 常见问题

### 7.1 保存 Key 后仍提示未保存 / 401、403

- 确认 Key 属于当前选中的服务商；切换预设后需要重新保存对应 Key。
- 确认没有多复制空格、引号或换行。Key 只在保存时提交，页面之后只显示脱敏值。
- 1.1.3 起，Key 含空格、中文、零宽字符等不可见或非 ASCII 字符时不会保存，提示「Key 格式不对（含空格、中文或零宽字符等），请重新复制。」；请回服务商控制台重新复制 Key，不要手工删改。
- 提示「服务商拒绝了这个 Key。」说明校验返回 401/403：确认 Key 未过期、属于当前服务商，并且 Base URL 与协议匹配。
- 某些中转站使用自己的 Key 前缀和鉴权方式，请按中转站文档选择协议，并确认 Base URL 正确。
- 如果服务商确实不需要 Key（本地 Ollama / llama.cpp），留空即可，不要填 `sk-...` 占位符。

### 7.2 获取模型失败：404、405、501 或“不支持获取模型列表”

该服务商可能没有 `/models` 接口，或 Base URL 少了/多了路径段。1.1.3 起，如果只是**保存 Key** 时遇到 `/models` 返回 404/405/501 或非 JSON，Key 仍会保存，界面提示「Key 已保存；该服务商不支持模型列表校验，请手动填写模型 ID。」；这不再被当作「连不上服务商」。可以先点击 **测试连接**；仍失败时，在模型 ID 输入框手填服务商文档给出的模型 ID，保存后即可使用。不要为了绕过问题伪造模型列表。

### 7.3 超时、DNS 或 TLS 错误

- 检查掌机网络和代理；Base URL 必须是掌机能访问的地址。
- 本地 Ollama 只在掌机本机监听时，用 `http://127.0.0.1:11434/v1`；先确认 Ollama 服务已启动并且模型已拉取。
- 不要把 Base URL 写成完整聊天接口，也不要带查询串。

### 7.4 模型列表为空

服务商可能返回空数组。直接手填模型 ID；或换用支持模型列表的协议/地址后重试。空列表不会阻止保存已填写的模型 ID。

### 7.5 DeepSeek 官方和 DeepSeek 兼容中转站怎么选

- 用 DeepSeek 官方 Key 和官方地址：选 **DeepSeek 官方**。该预设固定官方 Base URL，不支持逐模型关闭看图。
- 用中转站、自建网关或兼容服务：选 **自定义**，按网关能力选协议（常见是 `OpenAI Chat Completions`），填写网关 Base URL 和该网关的 Key。

### 7.6 看图开关

- 纯文本模型：关闭 **支持看图**，聊天页会跳过截图并提示。
- 支持图片的模型：打开；首次发送截图前确认服务商计费与隐私政策。
- DeepSeek 官方预设：界面会提示无法逐模型关闭视觉能力，聊天页隐藏截图入口，但模型仍可能接收图片。

### 7.7 设置改了但当前会话没变化

设置作用于新会话。在聊天页空闲时按 **Y** 开新会话；切换服务商后尤其不要复用旧会话验证。若仍异常，查看插件 **设置 → 关于** 中的日志（日志已脱敏，不包含 Key）。

### 7.8 首次向导里配置的服务商没有生效

向导和设置页读写同一份设置，向导里保存的服务商与 Key 不需要在设置页重复配置。若聊天里仍像没生效：先按 7.7 在聊天页空闲时按 **Y** 开新会话；再确认向导里点过 **保存服务商设置**（只填了字段没保存，不会生效；1.1.2 起手机扫码保存的 Key 也还需要再保存服务商设置才会成为当前生效配置；1.1.3 起设置页 Key 区也能扫码，二维码默认跟随当前草稿显示）；最后到 **设置 → 通用 → 服务商** 核对当前预设、协议、Base URL、模型与 Key 脱敏值是否就是预期的那一组。若扫码页显示的服务商名和想配的不一致，回到掌机确认「服务商和 Key」步骤当前的草稿预设/协议/Base URL，再重新生成二维码。

### 7.9 1.1.3 的 Key 校验结果与二维码位置

- 校验结果共五种：成功、Key 格式不对、Key 无效、服务商不支持模型列表校验、网络失败。只有「成功」和「服务商不支持模型列表校验」会保存 Key；后者不会自动跳步，需要手动填写模型 ID。
- 二维码位置：首次向导的「服务商和 Key」步骤（自定义服务商默认显示，Ollama 不显示）；以及 **设置 → 通用 → 服务商** 的 Key 区（标题「手机扫码填 Key」）。两处都跟随当前草稿服务商；草稿与已保存服务商不一致时，设置页不显示旧脱敏 Key，并提示保存服务商设置后生效。
- 扫码页只显示服务商名，不显示 Key、Base URL 或内部交接信息。若二维码卡提示找不到局域网，直接在掌机手填 Key。

## 8. 文件位置速查

| 内容 | Steam Deck 路径 |
|---|---|
| 插件目录 | `~/homebrew/plugins/DeckyDSH` |
| 设置 | `~/homebrew/settings/DeckyDSH/settings.json` |
| 运行数据 | `~/homebrew/data/DeckyDSH` |
| dsh 数据目录 | `~/homebrew/data/DeckyDSH/dsh` |
| API Key 文件 | `~/homebrew/data/DeckyDSH/dsh/.env`（权限 600） |
| 日志 | `~/homebrew/logs/DeckyDSH` |
| 默认工作目录 | `~/DeckyDSH` |

安全提醒：`settings.json`、日志和前端只应出现脱敏后的 Key。不要把 `.env`、备份目录或带 Key 的截图发到群里；如怀疑 Key 泄露，先到服务商控制台吊销，再在本机重新保存。
