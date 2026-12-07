# dy — 抖音「两性健康 × 泛科普」视频流水线

Windows + PowerShell 下的一条命令出片流水线：一条 60–70 秒竖屏成片 + 合规预检报告 + 发布卡片。
日常入口是 `daily-loop.md`（每天该做什么），环境搭建照 `装机清单.md`，账号策略与红线看 `手册.md`，
已出片待发队列在 `发片清单.md`，卡住的事记在 `待办.md`。

## 一条视频是怎么出来的

`env.ps1` 点源后 `New-Video <slug>`，等价于 `python engine\make_video.py out\<slug>`，按 10 步跑：

| 步 | 干什么 | 把关的东西 |
|---|---|---|
| 1 | 事实核查（人工/子智能体，一手来源） | 产出 `factcheck_*.md`，核实过的句子填进 `out\<slug>\copy\brief.json` 的 `facts` |
| 2 | `claude_copy.py` 按 brief 写口播 `copy.json` | 只许用 facts 里的事实 |
| 3 | 文案硬校验（charles-video-maker 的 `gemini_copy.py check`） | 句长/语速、屏上数字必须有来源、关键词必须出现、半角标点 |
| 4 | `build_audio.py` 配音 | edge-tts，整段音频 + 逐句时间戳 |
| 5 | `claude_board.py` 出分镜 + `validate_board.py` | 每屏数字必须在 facts 里、末场必须是 CTA + 免责声明 |
| 6 | `build_page.py` + `engine.js` + chromium 渲染 | 1080×1920@30，5 套画风（`Get-Style` 查最近用过哪套） |
| 7 | 混音 | ffmpeg loudnorm `I=-14:TP=-1:LRA=11`，可选 Lemo 真乐器配乐（拿不到就降级纯人声） |
| 8 | `qa.py` + `readcheck` | 静帧、联系表、封面；每屏文字读完需要的时间 vs 停留时间 |
| 9 | **合规闸门** `yuwen-publish-precheck --industry medical` | 命中「极高/高」必须改写重跑，改不掉换选题 |
| 10 | 生成 `发布卡片.md` | 标题/话题/简介/封面/发布时间 |

发布**不在**流水线里：当前是阶段 A（养号期），只出片、过合规、填卡片，由人工在抖音创作者中心点发布并勾「内容由 AI 生成」。
切阶段 B 才用 `vendor\social-auto-upload` 自动排期。

## 仓库里为什么没有这些

这个仓库只放**源码、引擎、文档、文案与分镜 JSON**（约 2.5 MB），刻意排除：

- `.venv\`、`bin\`、`vendor\`、`profile\` —— 环境与第三方仓库，按 `装机清单.md` 重建；
- `out\**\*.mp4 / *.wav / *.png / *.html` —— 渲染产物，装好引擎后 `New-Video <slug>` 可原地重渲；
- 论文原文与扫描件（`jiang2002*`、`jp*.png`）—— 版权材料不放公开仓库，只在 `factcheck_*.md` 里留出处链接；
- 一切密钥与抖音登录态 —— `profile\douyin\` 必须是空目录，登录靠 `Login-Douyin` 现场扫码。

`out\<slug>\copy\brief.json`（含 facts 与槽位字数）和 `storyboard.json` 有，所以每条片的**事实口径和分镜**是可审计、可复现的。

## 目录

```
engine/            出片引擎（make_video.py 是入口，共 20 个文件）
out/<slug>/        每条视频一个目录：copy/ 文案与事实、storyboard.json 分镜、qa/ 检查帧、发布卡片.md、合规报告.txt
vendor/            三个外部仓库（本仓库不含，见装机清单第 4 节）
factcheck_*.md     事实核查报告（作者+年份+期刊+样本量+数值+URL+核验日期）
手册.md            账号定位、阶段 A/B/C、红线词、选题池、发布记录
发片清单.md        已产出待发布的片子与排队顺序
daily-loop.md      每天定时任务照抄的 prompt
装机清单.md        新电脑复刻所需的全部工具/库/插件/密钥
待办.md            已知坑与没做完的事
```

## 三条不能商量的规矩

1. 查不到一手来源的句子不写，宁缺毋滥；屏上出现的每个数字都得在 `facts` 里。
2. 合规闸门不可跳过；两性健康赛道不荐药、不给剂量、不冒充医生、不承诺疗效、不擦边，结尾给正规就医路径。
3. 撞上验证码或登录态失效 = 平台起疑，当次停手顺延，绝不重试刷接口。
