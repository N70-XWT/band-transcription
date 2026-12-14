# 乐队扒谱与 Live 工程

一个面向 Codex 的中文技能。给它一首歌的录音或分轨，可以按排练需求整理主唱、和声、双吉他、贝斯、架子鼓和键盘，制作带歌词的总谱、分谱与 Ableton Live 工程。

已有工程也可以直接做音色还原。五个脚本辅助分析节拍、推算指法、排版、映射鼓轨和比较音频片段。旋律听写、声部划分、歌词对位和最终试听仍需要结合录音判断。

## 安装到 Codex

需要 Git 和 Python 3.10 或更高版本。在 Windows PowerShell 中执行以下命令。如果已经安装过同名技能，请先检查本地改动，避免覆盖。

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skill = Join-Path $codexHome 'skills/band-transcription'
git clone https://github.com/N70-XWT/band-transcription.git $skill
python -m pip install -r (Join-Path $skill 'requirements.txt')
```

重新打开 Codex，进入存放录音的工作目录。在对话中输入类似下面的请求。

> 用 $band-transcription 扒这首歌。先确认 BPM、调性和拍号，再做带歌词的主唱与和声谱。总谱里的两把吉他和贝斯用 TAB，分谱各给纯 TAB 和五线谱上下对照版。导出 PDF、MusicXML、MIDI 和 Ableton Live 工程，标明听不清的乐句。

已有工程可以这样提要求。

> 用 $band-transcription 对照原曲优化 Live 工程，保留双吉他分轨和 MIDI。重点听 Funk 吉他的切音与长和弦，另存新版，给我独奏和合奏试听。

## 按需准备工具

| 任务 | 工具和输入 |
|---|---|
| 节拍分析 | NumPy、SciPy、SoundFile，至少 8 秒的可解码音频 |
| 声部分离与听写 | 可用 FFmpeg 解码，用 Demucs 或已有分轨辅助听辨 |
| 吉他和贝斯制谱 | Python 标准库、已对好节奏的 MusicXML。可用 MuseScore 导出 PDF |
| 鼓轨映射 | lxml、Live 12 编曲工程和本机保存的 Addictive Drums 2 VST3 模板 |

依赖清单只安装脚本所需的 Python 包。请按任务另行准备音频工具、宿主、插件与音色库。

## 单独使用脚本

在仓库根目录执行，文件名换成自己的输入。为输出指定新路径。

### 估算 BPM

```bash
python scripts/pulse.py mix.wav
```

脚本分别列出全频、低频和高频的候选速度。遇到相差一倍的结果，用军鼓、和弦换拍和小节重音复核。

### 生成指板谱和对照谱

```bash
python scripts/make_tab.py guitar.musicxml guitar-tab.musicxml
python scripts/make_tab.py bass.musicxml bass-tab.musicxml --tuning 28 33 38 43
python scripts/tab_layout.py pair guitar.musicxml dual.musicxml guitar-tab.musicxml --label "吉他 / 五线谱 + TAB"
python scripts/tab_layout.py full band.musicxml full-tab.musicxml P5=guitar-tab.musicxml P7=bass-tab.musicxml --label "乐队总谱"
```

输入应为无命名空间的 score-partwise MusicXML，使用单声部或同节奏和弦，五线谱写高八度并明确标记 `octave-change=-1`。P5 和 P7 是示例声部 ID，须换成总谱中的实际值。候选指法还需检查把位和手型。

### 将 GM 鼓轨映射到 Addictive Drums 2

```bash
python scripts/ad2_live.py source.als template.als 6 result.als
```

数字 6 表示第六条 MIDI 轨，从 1 开始计数。脚本只处理支持的十个 GM 鼓键，以及符合条件的 Live 12 编曲轨。模板应只含一个 PluginDevice，并使用 AD2 Standard 映射。若已使用 GM 映射，请跳过转换。使用前阅读[模板要求和映射表](references/live.md)，导出后在 Live 中逐件试听。

### 比较原曲与工程的同一乐句

```bash
python scripts/tone_check.py reference.wav render.wav --start 53.76 --duration 7.68
```

时间以秒为单位。若参考录音的乐句晚 20 ms 开始，加 `--reference-start 53.78`。脚本只读音频，输出采样峰值、RMS、匹配电平所需的增益和相对频带差异。用结果定位值得回听的频段，勿直接把差值当成均衡器设置。

## 工作流程

- [技能入口](SKILL.md)
- [音频对齐、听写与制谱](references/transcribe.md)
- [音源选择、效果器与回听，含 Funk 吉他实例](references/tone.md)
- [Live 工程、鼓映射与出声检查](references/live.md)

仓库仅包含技能与辅助工具。示例命令在本地工作文件上运行，无需把歌曲或乐队工程提交到此仓库。
