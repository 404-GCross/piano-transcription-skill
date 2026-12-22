# Piano Transcription Skill · 钢琴扒谱与校谱

把一首钢琴录音交给 AI agent，得到一份可以用 MuseScore 打开、编辑的双手钢琴谱（`.musicxml`）。支持 Codex、OpenCode、Cursor、Gemini CLI 和 GitHub Copilot。

**[下载技能包 v0.2.0（ZIP）](https://github.com/404-GCross/piano-transcription-skill/releases/download/v0.2.0/piano-transcription-v0.2.0.zip)** · [项目许可 MITNC-1.0](LICENSE) · [DuET 权重仅限非商业用途](THIRD_PARTY.md)

## 第一次安装

第一次要装两样东西：**技能**让 agent 知道怎么扒谱，**模型**负责识别琴音。技能包里没有模型，首次部署需要联网。同一个音乐文件夹装一次就够了，以后换歌、换 agent 都可以复用。

**先看运行环境：** 目前安装器支持 Linux x86-64（glibc 2.28+），需要 Python 3.11（含 `venv` 和 `pip`）、FFmpeg 和至少 6 GB 可用空间。CPU 即可，不需要独立显卡。完整回放校验还需要 [MuseScore](https://musescore.org/)。agent 需要能读写你的音乐文件夹、运行本地命令。

### 1. 用 AI agent 打开存放录音的文件夹

例如，新建一个叫 `Piano` 的文件夹，把 `练习曲.wav` 放进去。在编辑器里选择 **打开文件夹 → Piano**；如果用的是命令行 agent，就在 `Piano` 里启动它。已有音乐文件夹也可以直接用，不需要新建 Git 仓库。

### 2. 安装技能（二选一）

**推荐：让 agent 安装。** 在刚打开的文件夹里，把下面这段话发给 agent：

```text
请将这个钢琴扒谱技能安装到当前文件夹：
https://github.com/404-GCross/piano-transcription-skill/releases/download/v0.2.0/piano-transcription-v0.2.0.zip
下载后将压缩包中的 piano-transcription 文件夹放进 .agents/skills/。
确认技能目录里有 SKILL.md、scripts/runtime.py 和 scripts/setup_runtime.py。
如果已安装，不要覆盖。检查这台电脑是否满足运行要求，等我确认后再下载模型。
```

**也可以手动安装。** [下载技能 ZIP](https://github.com/404-GCross/piano-transcription-skill/releases/download/v0.2.0/piano-transcription-v0.2.0.zip)，解压后把整个 `piano-transcription` 文件夹放进 `Piano/.agents/skills/`。如果没有 `.agents` 和 `skills`，就依次新建它们。Linux 文件管理器通常可以按 `Ctrl+H` 显示以点开头的隐藏文件夹。

两种方式装好后，目录都应该是这样：

```text
Piano/                         ← 用 AI agent 打开这一层
├── 练习曲.wav
└── .agents/
    └── skills/
        └── piano-transcription/
            ├── SKILL.md
            ├── LICENSE
            └── scripts/
                ├── runtime.py
                └── setup_runtime.py
```

### 3. 安装模型并开始扒谱

在 `Piano` 文件夹里新开一个对话，把下面的文件名换成你的录音：

> 使用 piano-transcription 给 `练习曲.wav` 扒钢琴谱。按原速检查双手换位，逐小节核对，只要 MusicXML。

首次使用时，agent 会询问模型装在哪里。**没有特殊要求，直接回复「请你部署到当前项目的 `.pianotrans/`，验证通过后继续扒谱」。** 看到 `本地部署就绪` 就说明模型检查通过了。

校订完成后，打开录音旁的 **`Piano/练习曲.musicxml`** 即可。下次把新录音放进 `Piano`，直接说「给 `新曲.wav` 扒钢琴谱」。不想联网查谱时，加一句「不要联网搜索」。

## 常见问题

**agent 找不到技能？** 先对照上面的目录图：打开的是 `Piano` 这一层吗？解压时多套了一层文件夹吗？`scripts/` 在吗？在 Codex 中可以输入 `$piano-transcription`，在 OpenCode 中输入 `@piano-transcription`，在 Gemini CLI 中用 `/skills list` 查看。若 agent 不支持自动加载，直接让它阅读 `.agents/skills/piano-transcription/SKILL.md` 并按说明执行。

**Windows 或 macOS 能用吗？** agent 能识别技能，不代表能在这台电脑上跑模型。当前安装器只支持 Linux x86-64；若使用远程 Linux，agent、录音和模型要在同一台远程机器上可用。

**只看到 `score.musicxml`？** 这是模型底稿。让 agent 继续按原录音校订，并把成品另存到录音旁。单独运行脚本只会生成底稿。

**换 agent 需要重装吗？** [Codex](https://developers.openai.com/codex/skills/)、[OpenCode](https://opencode.ai/docs/skills)、[Cursor](https://cursor.com/docs/skills)、[Gemini CLI](https://geminicli.com/docs/cli/skills/) 和 [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) 可共用 `.agents/skills/`。从 v0.1.0 升级时，OpenCode 会优先加载 `.opencode/skills/` 下的同名副本，请先备份自定义内容，再把旧副本移出技能搜索目录。模型目录不用迁移。

## 进阶：手动安装模型和验证

如果已让 agent 完成安装，可以跳过本节。以下命令都在上面示例的 **`Piano` 文件夹** 里执行。

第一次手动安装模型：

```sh
python3.11 .agents/skills/piano-transcription/scripts/setup_runtime.py
```

检查模型是否就绪（不会下载文件）：

```sh
python3.11 .agents/skills/piano-transcription/scripts/runtime.py check --verify
```

用自己的录音试跑前 8 秒。把 `练习曲.wav` 换成真实文件名；去掉 `--preview-seconds 8` 就会处理整首：

```sh
python3.11 .agents/skills/piano-transcription/scripts/runtime.py hybrid '练习曲.wav' --preview-seconds 8
```

已备好匹配的权重时，可给安装器加 `--weights-from /path/to/models`。它从该目录读取 `bytedance/note_F1=0.9677_pedal_F1=0.9186.pth`、`duet/config.json` 和 `duet/model.safetensors`；Transkun 权重来自其 Python 包。此方式仍需安装 Python 依赖。现有权重若校验失败，安装器会报错并保留原文件。

## 进阶：从源码运行原创示例

本节仅供下载了**完整仓库源码**的用户使用，技能 ZIP 不包含 `examples/`。从仓库根目录执行，把第一行改成已经装好模型的音乐文件夹路径：

```sh
PROJECT="$HOME/Piano"
python3.11 examples/tidepool.py "$PROJECT/demo"
python3.11 skills/piano-transcription/scripts/runtime.py --project "$PROJECT" hybrid demo/Tidepool.wav --control
```

示例只用 Python 标准库合成 9 秒的类钢琴音色，并生成 `Tidepool.json` 标注：一个弱起、四小节 3/4 拍、21 次落键、四次踏板和末小节渐慢。它用于验证流程，不能代表真实录音上的精度。检查第一拍是否在约 0.30 秒、末小节的拍间距是否逐渐拉长，以及踏板下的余响有没有被误写成长按。模型可能漏掉弱起或渐慢，这正是需要复核的地方。

agent 按[校谱流程](skills/piano-transcription/SKILL.md)先查同版本参考资料，再用 Transkun v2 听音、DuET 写出底稿、ByteDance 独立查漏，最后核对音符、踏板、双手跨度和换位。`runtime.py` 打印的临时工作目录包含：

| 文件 | 用途 |
| --- | --- |
| `transkun-performance.mid` | 未量化的主转写 |
| `bytedance-performance.mid`、`bytedance-activations.npz` | 独立转写、起音和逐帧置信度 |
| `duet-draft/score.musicxml`、`duet-draft/review.json` | DuET 底稿及记谱疑点 |
| `duet-byte-control/score.musicxml` | 仅 `--control` 生成，用同一记谱模型比较两种听音结果 |

将示例路径换成项目内的录音即可处理全曲。`--preview-seconds 8` 只处理前八秒，适合快速自检。中间产物保存在系统临时目录（可设 `TMPDIR`）；提交给演奏者的是校订后的 MusicXML，放在源音频旁。不要把两模型共同起音的匹配比例当成整谱准确率。

**示例实测：** 一次 Linux CPU 测试中，两路分别识别出 19 和 29 个起音，主底稿保留了弱起。可选的 `--control` 对照稿在 MuseScore 3 导入时提示首个踏板结束标记缺少起点。两份底稿均可导入回放，但都应按示例标注复核后再使用。

## 可选配置

所有客户端及命令行共用音频项目根目录的 `piano-runtime.json`，路径相对于音频项目根目录，也可使用绝对路径。只有该文件不存在时，才读取旧版 `.opencode/piano-runtime.json`，两者不合并。未配置则使用默认值。

```json
{
  "runtime_root": ".pianotrans",
  "music_library": "../Music"
}
```

`runtime_root` 是模型和虚拟环境目录，默认 `.pianotrans/`。`music_library` 是给 agent 查找音源的备用曲库，默认不配置；仅在项目内未找到时查找并复制选中录音。CLI 只读取项目内的音频，不扫描曲库。省略 `--project` 时以当前工作目录为项目根目录。

## 开发与许可

`python3.11 -m unittest discover -s tests -v` 运行不需要模型的测试。完整验收另需运行上面的示例，检查两路 MIDI 和 MusicXML，并在 MuseScore 实际导入回放。

本项目的原创技能、脚本、文档和示例采用 [MITNC-1.0](LICENSE)（`LicenseRef-MITNC-1.0`）。这是一份源码可见许可：不向 Anthropic 及第 2 条定义的其他排除方授予权利，其他使用者可按条款修改、再分发和商用。再分发时请保留版权和许可声明，并遵守第 2 条的传递要求。

仓库不包含权重或第三方曲目。上述许可不改变任何第三方授权。特别是 DuET epoch83 权重仅限非商业用途，详见 [THIRD_PARTY.md](THIRD_PARTY.md)。
