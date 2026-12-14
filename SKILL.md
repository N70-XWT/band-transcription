---
name: band-transcription
description: 从歌曲录音或分轨听写 BPM、主唱与和声、双吉他、贝斯、鼓及键盘，制作带歌词的总谱、TAB 和五线谱对照分谱、可编辑 MIDI 与 Ableton Live 工程。也用于乐队谱改版、按原曲优化工程音色、选择音源与效果器、改善 Funk 吉他切音及核验 Addictive Drums 2 映射。
---

# 乐队听写与排练交付

先辨认录音版本和交付需求。若工作区已有谱子或工程，先比较内容、轨道和修改日期。仅改排版或音源时沿用原音符和歌词。另建版本目录，所有试听、宿主试验和冻结放在工作副本。

## 按原曲还原音色

用户要求改善已有工程的音色、演奏质感或混音时，直接读 [音源选择、效果器与回听](references/tone.md)。保留原有分轨、MIDI 和歌词，先比对同段的发音与收音，再调效果器。可用 `scripts/tone_check.py` 辅助匹配电平。用最终工程实际渲染的独奏和合奏验证，注明分离音频、引导音色与实测范围。仅调音色时跳过重新听写和制谱。

## 从录音到事件表

1. 用 ffprobe、MediaInfo 等检查时长、编码、声道布局和采样率。完整保留源文件。解码 PCM，保留多声道并做立体声参考。比对第二版本时，分开核查开头、中部与结尾的相关峰和人声入口，只有恒定延迟才用一次偏移对齐。
2. 使用 Python 3.10+。运行 `python scripts/pulse.py mix.wav`，需要 NumPy、SciPy、SoundFile。比较低频、全频和高频的脉冲候选，排除半速和倍速歧义。按底鼓、军鼓、贝斯换音及副歌强拍核对小节线、弱起与拍号。首尾漂移时重新拟合速度，必要时分段变速。没有音频时勿宣称测得 BPM。
3. 依照 [听写与制谱](references/transcribe.md) 逐段分离、听辨、校对同段复现，创建统一的实音音符表。保留每段的证据与不确定项。合理推测的内声、指法与音色分配在说明中披露。
4. 由同一事件表生成带歌词 MIDI、MusicXML 和编曲区片段。确认每轨从同一零点开始，长音跨小节保留连音。总谱保留人声和歌词，双吉他与贝斯使用 TAB。每件有品乐器分别交付纯 TAB 及上五线谱、下 TAB 的逐行对照谱，除非用户另有要求。

## 排版与宿主

- 指板脚本只支持无命名空间、单声部或同节奏和弦的 score-partwise MusicXML。五线谱写高八度，并显式提供 octave-change=-1。脚本拒绝不兼容的复调或品位，保留给人工处理。已有经核对的 TAB 优先沿用。
- `python scripts/make_tab.py guitar.musicxml guitar-tab.musicxml` 生成六弦标准调弦指法。四弦贝斯加 `--tuning 28 33 38 43`，其他调弦按实音从低到高传入。按需要指定 `--frets`。
- `python scripts/tab_layout.py pair guitar.musicxml dual.musicxml guitar-tab.musicxml --label "主奏吉他 / 五线谱 + TAB"`。用一对系统对齐的谱表显示同一组音，第二谱表 MIDI 音量为零。播放器若忽略音量，使用单轨 MIDI 试听。
- `python scripts/tab_layout.py full band.musicxml full-tab.musicxml P5=g1-tab.musicxml P6=g2-tab.musicxml P7=bass-tab.musicxml --label "乐队总谱"`。P5 等按源谱实际 part id 替换。总谱与指板谱的音符切分和连音必须对应。
- 通过本机 MuseScore 的批量转换把 MusicXML 输出为 PDF，作业 JSON 为含 in、out 绝对路径的对象数组。重读 PDF 并抽看首页、密集段、换页和终页。发现多休止挤到独立页、缺字、TAB 变普通五线谱或连线错位就修订。
- 制作或检查 Live 工程时读 [工程与鼓映射](references/live.md)。用 Live 本机保存的乐器状态，AD2 脚本需 lxml，确保所需插件和音色库可用。检查真实出声，区分测试副本与最终交付物。

## 交付验收

逐轨反读 ALS、MIDI 和 MusicXML。比较实音、起止、力度、休止、歌词落点、拍号和总长。把跨小节连音归并，鼓映射先逆转回统一编号。逐音验证弦号、品位和实音。检查总谱和分谱段落一致，每小节按 divisions 求时值，和弦不重复累加。保留导出脚本、必要的来源说明与测试结果。只打包成品，不放第三方音色、密钥、缓存或测试单击。报告可打开的本地路径和仍需耳校的段落。
