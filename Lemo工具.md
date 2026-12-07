# Lemo-Opuscar 四件工具 · 本机使用说明

装好日期 2026-12-07。库在 `C:\Users\46727\lemo-opuscar`（v2.0.0，HEAD 439b98a），
入口统一走 `D:\dsh\dy\env.ps1`：先 `. D:\dsh\dy\env.ps1`，再敲下面的命令。

| 能力 | 状态 | 体积 | 怎么用 |
|---|---|---|---|
| 风格库（100 种画风） | ✅ 已在库里 | 文档为主，demo 按需拉 | `Get-Style 关键词` 找风格；`setup.sh demo <slug>` 拉该风格的示范源码 |
| 真乐器采样配乐 | ✅ 五套库已下（约 1.4GB） | — | `New-Video <slug> -Score play`（默认就是 play） |
| Kokoro 离线配音 | ✅ 模型 337MB 到位 | — | `New-Video <slug> -Backend kokoro` |
| 阅读时长检查 | ✅ 跑通 | — | `Read-Check <slug>`（每条片子自动跑） |

---

## 一、风格库：100 种画风怎么用

**它不是模板，是「规矩 + 示范」。** 每个风格目录默认只有四个文件：

- `STYLE.md` —— 这个风格不可变的规矩（配色、字体、动效、能做什么不能做什么）
- `DEMO.md` —— 示范片是怎么做的：故事结构、招牌镜头、逐段时间轴
- `style.json` —— 元数据（中英文名、分类、示范片名、时长）
- `<slug>.srt` —— 示范片字幕

示范片的**源码要单独拉**（库用 git sparse-checkout 控制体积）：

```powershell
& 'C:\Program Files\Git\bin\sh.exe' -c "cd ~/lemo-opuscar && sh plugin/skills/lemo-opuscar/scripts/setup.sh demo whiteboard"
```

拉完会多出 `styles/whiteboard/demo/`（film.js、engine/、music.py、mix.py、events.json、
lines.json、voices/、build.sh、CREDITS、FACTS.md、stills/）和一张 `poster.jpg`。
实测 whiteboard 拉到 30.6KB 主代码 + 32.4KB 逐笔书写引擎 + 98.8KB 事件表。

找风格：

```powershell
Get-Style 数据      # 在 styles/README.md 里按关键词搜
Get-Style           # 不带参数看前 60 行分类总览
```

竖屏 1080x1920 好用的（charles 实测清单）：`whiteboard`、`dataviz`、`iso-infographic`、
`game-show`、`swiss-motion`、`archive-lighttable`、`pixel-rpg`、`ink-wash`、
`shadow-puppet`、`ukiyoe`。本账号现有 5 套（`midnight-grid / gold-dust / data-folk / steel / neon-hp`）
对应的是 dataviz / swiss-motion / game-show 这一类。

**换风格的正确顺序**（charles 的硬规矩，别反）：

1. 先定方案：内容要讲什么 → 哪种风格服务这个内容
2. **再看 demo**：只学它的技术（怎么写、怎么动、怎么排），不学它的故事
3. 交付前和示范片比六项：结构 / 开场 / 招牌镜头 / 镜头路径 / 配乐走向 / 结尾，
   **至少四项必须不同**，否则就是在复制示范片

## 二、Kokoro 离线配音

```powershell
New-Video handholding -Backend kokoro          # 默认音色 zm_yunxi（中文男声）
$env:KOKORO_VOICE = 'zf_xiaoxiao'; New-Video xxx -Backend kokoro   # 换音色
```

- 模型在 `core/tts/kokoro-v1.0.onnx` + `voices-v1.0.bin`，**完全离线、不要 key、不限次数**。
- 底层是 `core/tts/tts.py`：一行一个 wav + `dur.json`。我的 `engine/build_audio.py`
  把每句实测时长累加成时间轴，句间插 0.22s 静音（它把首尾静音都裁干净了，直接拼会一句咬一句）。
- **好处**：每句时长是量出来的，不用猜句子边界，也没有 edge-tts 偶发 403。
- **代价**：中文偏平（实测同一篇 50.45s vs edge-tts 47.3s，cps 5.23 vs 5.67）。
  **默认还是 edge-tts**，要离线/要稳定才切 kokoro。
- 想要更自然的中文：`core/tts/tts_zh.py`（走微软 edge-tts，在线，接口和输出布局一样）。

## 三、真乐器采样配乐

```powershell
New-Video handholding -Score play      # keys / play / cine / east / guitar / off
```

- 五套库在 `core/audio/instruments/`（实测体积）：freepats 394MB/1228 文件、karoryfer 73MB/264、
  salamander 217MB/153、vcsl 269MB/813、vsco2ce 391MB/1410，合计约 **1.35GB**。
  **缺哪套会自动换替代乐器**（`score.py` 的 `pick()` 取第一个能 load 的），所以只下两三套也能用。
- 五个预设（`--palette` 只能填这五个，BPM 可另用 `--bpm` 覆盖）：
  `keys`=钢琴+爵士贝斯+沙锤(88)、`play`=马林巴+大提琴拨弦+钟琴+沙锤(108)、
  `cine`=大提琴/中提琴长音+竖琴+定音鼓(76，**每次换镜都敲定音鼓**)、`east`=弹筝+二胡+框鼓(84)、
  `guitar`=尼龙弦吉他+贝斯+沙锤(92)。
  乐器真实名字以 `sampler.py` 为准：**没有 `cello_pizz`，是 `cellos_pizz` / `contrabass_pizz`**。
- 产出 `audio/score.wav` + **`audio/score-credits.txt`（授权清单）**。发布卡片会自动把授权行抄进去。
  实测 `play` 那套全是 **CC0**（VS Chamber Orchestra CE + VCSL），不用署名。
- 混音时人声一开口配乐自动压低（ffmpeg `sidechaincompress`，threshold 0.035 / ratio 7 /
  attack 25ms / release 380ms），不用手调。
- **响度是两遍 loudnorm 做的**（`engine/make_video.py` 的 `norm_loud()`）：第一遍
  `print_format=json` 量出 `measured_*`，第二遍 `linear=true` 做纯线性增益，精确落 -14 LUFS / TP -1。
  别退回单遍——单遍是动态模式，实测带配乐那路只有 -15.0；也别用静态 `volume` 补，
  实测 +0.6dB 会被 alimiter 放大成 -12.7。

## 四、阅读时长检查

```powershell
Read-Check handholding        # 或 New-Video xxx（第 8 步自动跑）
```

- 命令：`cd ~/lemo-opuscar && node core/render/readcheck.mjs <工程绝对路径> --size 1080x1920 --step 0.1`
- 规则：**中文每秒 4.5 字 + 1.5 秒**（下限 1.5s），英文每秒 15 字母。
- 判定：BAD 的条目要么**延长停留**，要么**删字**。
- 我的引擎已按它的契约导出 `window.TEXTS(t)`（`engine/engine.js` 末尾）：
  只报场景里的文字，**字幕条、顶部 kicker、来源行不报**（字幕由 .srt 那条线管）。
  `engine/build_page.py` 会同时写 `index.html`（Lemo 工具只认这个文件名）。
- 退出码：0 全过 / 1 有 BAD / 2 检查没跑成（缺 `window.TEXTS` 或 `window.DUR`）。
- 默认不拦停（只警告并写 `qa/readcheck.txt`）；要当硬闸门就加 `-Strict`。
- **滚动计数器不算要读的文字**：`engine.js` 里给「整段只有数字」的节点自动带 `pass: true`，
  readcheck 只登记不计时（否则 bigshot 每帧变动的数字会被判成一堆 0.1s 的 BAD）。
- **改完 `engine.js` / `template.html` 必须重跑 `build_page.py`**：这两个文件是**内联**进
  `index.html` 的，不重建就还是旧代码（readcheck 读的正是 `index.html`）。`qa.py` 每次会重建，
  所以走 `New-Video` / `Read-Check` 不用担心，手工调试时才要记这条。
- 换算：中文 `need = 字数 × 0.222s + 1.5s`（下限 1.5s）→ 3.5s 只够 9 字、4.4s 够 13 字、6.4s 够 22 字。
  这条已写进 `engine/prompts/board.md` 规则 9：**次要文字 ≤12 字，除非该镜头 ≥6 秒**。

---

## 本机环境要点（踩过坑的）

1. **直连 GitHub 会被重置**，所有下载走本机 Clash：`http://127.0.0.1:7897`。
   npm 只认小写 `https_proxy`；git 用 `-c http.proxy=... -c https.proxy=...`。
2. **playwright 的 headless shell 用 node 下不动**（cdn.playwright.dev 反复 SSL 报错），
   已用 curl 手工塞进 `%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-1243\`。
   `env.ps1` 会自动找到它并设 `PLAYWRIGHT_CHROME`，Lemo 的渲染工具就能用。
3. **ffmpeg 用 `D:\dsh\dy\bin` 里的 9.1**（env.ps1 已前置 PATH）。系统里那个
   ImageMagick 的 ffmpeg 3.4 没有 ffprobe，会坑掉所有依赖 ffprobe 的脚本。
4. **写 JSON 不要带 BOM**。PowerShell 的 `Set-Content -Encoding UTF8` 会加 BOM，
   Lemo 的 `core/tts/tts.py` 用 `encoding='utf-8'` 读会直接报错。
   用 `[IO.File]::WriteAllText($p,$s,(New-Object Text.UTF8Encoding($false)))`。
5. **`tools/fetch.sh` 不能两个同时跑**：它们会抢 `.release/*.download`，
   报 `PermissionError: WinError 32`。一次只跑一个，中断了重跑同一条命令会断点续传。
   下载期间 `core/audio/sampler.py` 会打印
   `sampler: another process is downloading sample libraries; waiting for it` 并等锁 ——
   **这是设计行为，不是卡死**。锁目录 `core/audio/instruments/.fetch.lock` 带 pid，
   进程死了会被自动清；万一残留，手动删掉那个目录即可。
6. **`uv venv` 建的环境里没有 pip**，一律 `uv pip install --python <venv>/Scripts/python.exe ...`。
7. Lemo 的脚本找的是 `.venv/bin/python`（unix 布局），Windows venv 在 `Scripts/` 下，
   `engine/lemo_setup.sh` 已经造好垫片，别删。

## 版权红线（charles 文档里的硬规矩）

- 成片里**不能出现 LemoLab 的署名或水印**，交付前跑 `grep -rniE "lemo ?lab" <工程>` 自检。
- 示范片本身是 CC BY 4.0，**不许把示范片的画面/音频直接剪进成片**，只学技术。
- 配乐里 CC BY 的采样（如三角钢琴 Salamander 是 CC BY 3.0）**必须在简介或片尾写授权行**，
  `audio/score-credits.txt` 就是干这个的；全 CC0 的可以不说。

## 想更新库的时候

```powershell
& 'C:\Program Files\Git\bin\sh.exe' -c "cd ~/lemo-opuscar && git -c http.proxy=http://127.0.0.1:7897 pull && sh plugin/skills/lemo-opuscar/scripts/setup.sh"
sh D:/dsh/dy/engine/lemo_setup.sh          # 依赖 + 大文件（幂等，已装的会秒过）
```
