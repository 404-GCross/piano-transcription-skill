# Piano Transcription Skill · 钢琴扒谱与校谱

**原创技能与代码：[MITNC-1.0（MIT + NO CLAUDE）](LICENSE)** · **DuET 权重：[CC BY-NC 4.0](THIRD_PARTY.md)**

遵循 [Agent Skills](https://agentskills.io/specification) 格式的钢琴扒谱技能。一个音频项目安装一份，多个助手共用。给它一段钢琴录音，先查同版本乐谱、带谱视频和瀑布流，再用本地模型交叉听辨，按原录音逐小节校订。默认只交付一份双手可弹的 `.musicxml`。

**脚本生成底稿，校谱由使用技能的助手继续完成。** `hybrid` 不会自行搜索网页、识别视频画面、判断所有错音或自动保证人手可弹。

- **Transkun v2 → DuET**：从录音生成演奏 MIDI 和带小节、声部、音值的钢琴底稿。
- **ByteDance**：独立估计音符和踏板，给出第二份演奏 MIDI。分歧由原录音裁决，不直接合并音符。
- **[校谱流程](skills/piano-transcription/SKILL.md)**：区分实弹与泛音、手指松键与踏板余响，检查原速换位和持续音占键，再把实际回放与录音对齐。

## 一次安装，多个助手共用

支持项目级 `.agents/skills/` 的客户端可以使用同一个目录，包括 [Codex](https://developers.openai.com/codex/skills/)、[OpenCode](https://opencode.ai/docs/skills)、[Cursor](https://cursor.com/docs/skills)、[Gemini CLI](https://geminicli.com/docs/cli/skills/) 和 [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)。是否自动启用、能否联网和执行本地命令取决于客户端版本、工作区信任和工具权限。

从仓库根目录执行，将 `PROJECT` 改成自己的音频工作区。若使用发布的技能 ZIP，将它解压到 `$PROJECT/.agents/skills/` 即可。目标已有同名技能时先比较内容，避免混用不同版本。

```sh
PROJECT="$HOME/Piano"
SKILL_DIR="$PROJECT/.agents/skills/piano-transcription"
mkdir -p "$PROJECT/.agents/skills"
if [ -e "$SKILL_DIR" ]; then
  echo "目标已存在，请先检查：$SKILL_DIR"
else
  cp -R skills/piano-transcription "$SKILL_DIR"
fi
```

在助手里打开音频工作区，确认技能列表里有 `piano-transcription`，然后用自然语言请求：

> 使用 piano-transcription 给 `demo/Tidepool.wav` 扒钢琴谱。按原速检查两手换位，逐小节核对，只要 MusicXML。

Codex 也可用 `$piano-transcription`，OpenCode 可用 `@piano-transcription`。Gemini CLI 可用 `/skills list` 检查发现情况。其他支持 `SKILL.md` 的助手可将整份 `piano-transcription/` 放入各自的技能目录，把 `SKILL_DIR` 改成实际安装路径。没有技能加载功能时，也能让助手直接阅读 `SKILL.md`，或单独使用下方命令生成底稿。

**从 v0.1.0 升级：** `.opencode/skills/` 下安装的旧版仍可使用。OpenCode 优先采用同名的 `.opencode/skills/` 副本；若要所有助手使用新版，请先备份自定义内容并将旧版移出技能搜索目录。音频项目和模型目录不需要迁移。

技能会先检查本地部署。缺少模型时，让你选择自行部署、由助手安装到项目目录或指定其他目录。希望离线工作可直接说「不要联网搜索」。联网检索只使用公开曲目信息，不上传录音；未公开的作品直接走本地流程。

## 手动部署与验证

本地推理环境：Linux x86-64（glibc 2.28+）、CPython 3.11（含 `venv` 和 `pip`）、CPU、FFmpeg。建议预留至少 6 GB 磁盘空间。使用 MuseScore 校验最终回放时需另行安装 MuseScore。只识别技能但无法访问这套环境的云端助手不能直接运行模型。

**首次安装需要联网。** 安装器创建两套独立的虚拟环境，从上游获取依赖和权重并校验 SHA-256。DuET 权重仅限非商业用途；请先查看[第三方许可与来源](THIRD_PARTY.md)。

以下命令沿用上面的 `PROJECT` 和 `SKILL_DIR`。直接用命令行时，可跳过安装到助手的步骤，改用仓库中的 `SKILL_DIR="$PWD/skills/piano-transcription"`。多个助手共用同一套模型，部署一次即可。

```sh
SCRIPTS="$SKILL_DIR/scripts"
python3.11 "$SCRIPTS/setup_runtime.py" --project "$PROJECT"
python3.11 "$SCRIPTS/runtime.py" --project "$PROJECT" check --verify
```

已备好匹配的权重时，可给安装器加 `--weights-from /path/to/models`。它从该目录读取 `bytedance/note_F1=0.9677_pedal_F1=0.9186.pth`、`duet/config.json` 和 `duet/model.safetensors`；Transkun 权重来自其 Python 包。此方式仍需安装 Python 依赖。现有权重若校验失败，安装器会报错并保留原文件。

## 跑通一段原创示例

```sh
python3.11 examples/tidepool.py "$PROJECT/demo"
python3.11 "$SCRIPTS/runtime.py" --project "$PROJECT" hybrid demo/Tidepool.wav --control
```

示例只用 Python 标准库合成 9 秒的类钢琴音色，并生成 `Tidepool.json` 标注：一个弱起、四小节 3/4 拍、21 次落键、四次踏板和末小节渐慢。它用于验证流程，不能代表真实录音上的精度。检查第一拍是否在约 0.30 秒、末小节的拍间距是否逐渐拉长，以及踏板下的余响有没有被误写成长按。模型可能漏掉弱起或渐慢，这正是需要复核的地方。

`runtime.py` 打印临时工作目录，包含：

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

`runtime_root` 是模型和虚拟环境目录，默认 `.pianotrans/`。`music_library` 是给助手查找音源的备用曲库，默认不配置；仅在项目内未找到时查找并复制选中录音。CLI 只读取项目内的音频，不扫描曲库。省略 `--project` 时以当前工作目录为项目根目录。

## 开发与许可

`python3.11 -m unittest discover -s tests -v` 运行不需要模型的测试。完整验收另需运行上面的示例，检查两路 MIDI 和 MusicXML，并在 MuseScore 实际导入回放。

本项目的原创技能、脚本、文档和示例采用 [MITNC-1.0](LICENSE)（`LicenseRef-MITNC-1.0`）。这是一份源码可见许可：不向 Anthropic 及第 2 条定义的其他排除方授予权利，其他使用者可按条款修改、再分发和商用。再分发时请保留版权和许可声明，并遵守第 2 条的传递要求。

仓库不包含权重或第三方曲目。上述许可不改变任何第三方授权。特别是 DuET epoch83 权重仅限非商业用途，详见 [THIRD_PARTY.md](THIRD_PARTY.md)。
