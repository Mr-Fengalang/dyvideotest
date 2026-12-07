# 每日自动任务说明（给 DSH schedule 用）

## 1. 定时任务本体

- 触发方式：DSH `schedule` 插件，`target = new_once`（每天开一个新会话跑，互不污染上下文）
- 时间：每天 07:30 起跑（Asia/Shanghai）。成片当天排到 **19:30–20:59 之间随机时刻**（别每天同一分钟）——抖音定时发布要求「2 小时后、14 天内」，07:30 起跑留足余量。
- **发布通道**：`sau douyin upload-video`（social-auto-upload），`--declaration` 勾 AI 声明、`--schedule` 用抖音**原生定时**（到点由抖音服务器发出，本机可关机）。charles 自带的 `douyin_publish.py --dry` 留作「只填表人工点」的关卡模式。
- rrule：
  ```
  DTSTART;TZID=Asia/Shanghai:20261207T073000
  RRULE:FREQ=DAILY
  ```
- 需要我创建时直接说「按 daily-loop.md 建定时任务」即可（默认 `--dry` 不自动发布，改成自动发布要明确说）。

## 2. 每天这个会话要做的事（prompt）

```
在 D:\dsh\dy 工作。按 手册.md 的规矩做今天这一条抖音视频，全程不许问，做完交清单。

环境：先点源 `. D:\dsh\dy\env.ps1`（它会把自带 ffmpeg 9.1 的 `bin` 前置到 PATH，并给出 $env:PY / $env:SAU_PY 和 New-Video 函数）。

1. 选题：读 手册.md「选题池」，取一条今天到期且没发过的；池子空了就用
   `python vendor\charles-video-maker\skills\charles-video-maker\scripts\douyin_radar.py rank`
   的近 72 小时榜补 3 条进池子（要符合四条内容线，不碰疾病诊疗/用药/功效）。
2. 事实（**这一关不能省，也不能凭记忆写**）：开一个 fact-check 子智能体查一手来源，每条事实记
   作者+年份+期刊+样本量+具体数值+可点击 URL+核验日期，写成报告存 `D:\dsh\dy\factcheck_<主题>.md`，
   再把核实过的句子逐条填进 `out\<slug>\copy\brief.json` 的 `facts`（**屏上出现的每个数字都必须能在 facts 里原样找到**，
   数字写法要和 facts 完全一致，否则体检会拦）。
3. 文案+做片（一条命令全干完）：`New-Video <slug>`。它内部依次跑：
   Claude Code CLI 写 `copy.json` → skill 自带体检（字数塞得进 slot、数字必须在 facts、标题≤20、tags=5、半角标点）
   → **体检不过自动把问题写进 `copy/feedback.txt` 让 Claude 重写，最多 3 轮**，3 轮还不过才放宽每句时长上限兜底 →
   配音（默认 edge-tts 整段合成拿逐句/逐词时间戳；`-Backend kokoro` 换离线 Kokoro，逐句时长是量出来的）→
   **真乐器配乐**（默认 `-Score play`，采样库齐了自动开；`-Score off` 关掉）→ Claude 按实测时间出分镜 → 分镜体检 →
   渲染 → 混音归一 -14 LUFS（人声一开口配乐自动压低）→ **阅读时长检查**（Lemo 的 readcheck，中文每秒 4.5 字+1.5 秒，
   BAD 只警告不拦停，要当硬闸门加 `-Strict`）→ 合规预检 → 生成 `发布卡片.md`。
   产物：`video.mp4`、`cover.png`、`qa/sheet.png`、`qa/readcheck.txt`、`audio/score-credits.txt`（配乐授权，CC BY 要抄进简介）、
   `合规报告.txt`、`发布卡片.md`。
   配音默认 `zh-CN-YunxiNeural` + `+25%`；风格在 brief 的 `style` 里换（midnight-grid / gold-dust / data-folk / steel / neon-hp），连续 3 条不重复。
   **想换 Lemo 的 100 种画风或加新工具，看 `Lemo工具.md`**（`Get-Style 关键词` 找风格，示范源码按需拉）。
4. 登录态自检：`Check-Douyin`（等价于 `sau douyin check --account main`；失败就停下，写待办，等人工重新扫码）。
5. 排发布（分两个阶段，看 手册.md 发布记录里今天算第几天）：
   - 阶段 A（前 7 天，养号期）：只做到「出片 + 过合规 + `douyin_publish.py <slug> now --dry`」，
     看 out/发布前核对.png，由人工在浏览器里点发布。
   - 阶段 B（养号期满后）：
     `sau douyin upload-video --account main --file out/<slug>/<slug>.mp4 --title "<标题>" --desc "<简介>" --tags <t1>,<t2>,<t3> --thumbnail <3x4封面.png> --declaration "内容由AI生成" --schedule "YYYY-MM-DD HH:MM"`
     （时间格式严格 `%Y-%m-%d %H:%M`，须在 2 小时后、14 天内；`--declaration` 绝不能省，它设不上会自己拒绝发布）
8. 交差：在 手册.md「发布记录」追加一行（日期/slug/标题/线/合规扫描结论/状态/成片路径/排期时刻），
   最后回一句：今天这条排到几号几点，卡在哪儿（如果卡住）。
每周日额外做：douyin_stats.py 拉近 7 天数据 → 写进手册「复盘」，据此调整下周选题与开头钩子。
```

## 3. 人工关卡（默认保留）

| 关卡 | 为什么留 |
|---|---|
| 阶段 A 的「人工点发布」 | 医疗/泛健康 + 新号 + 严打期三重叠加，一条踩线句可能换来整号限流；AI 判不了「语义擦边」 |
| 新选题第一次上 | 标题和封面字最容易滑向「两性擦边」，脚本只拦词面不拦尺度 |
| 数据连续 3 条 <500 播放 | 说明被降权，先停下人工看账号健康分与违规通知 |

养满 7 天、且连续 3 天零误发之后，把上面 `阶段 A` 改成 `阶段 B` 就是全自动（prompt 里已经写好两条命令，切一行即可）。

## 4. 失败即停的硬规则

- 合规扫描不干净 → 不发布。
- 登录态失效 / `DOUYIN_NICKNAME` 不匹配 → 不发布（防发错号）。
- 封面检测「封面不佳」→ 不发布，换封面构图重渲。
- 同一 slug 一天内不重复发；已发不重发（查手册发布记录）。
- 一条失败就停下查，**不要接着排下一条**（来自 skill 批量文档的踩坑记录）。
- **撞上验证码 / 短信验证 = 平台已经起疑**：当次放弃、顺延一天，人工处理。SAU 的 `verify_code.txt` 是留给你手动填验证码的，**绝不让脚本猜或重试刷接口**。
- **`--declaration` 必须带**（本赛道是 AI 生成内容，平台要求标识）。它设不上时 SAU 会抛 `拒绝继续发布`——这是好事，别改成跳过。
- **排期时刻每天随机抖动**（19:30–20:59 内取整 5 分钟），不要固定同一分钟；每天只 1 条，单账号单入口。
- **固定出口 IP + 固定设备**：不要今天宽带明天代理/VPN。
- 抖音《社区医疗健康公约》把范围从「医疗」扩到了「**医疗与泛健康**」；中央网信办 **2026-11-06 起「清朗·整治科普健康类网络谣言」专项行动（约 2 个月）**——这几个月对「AI 批量健康文案」尤其敏感，所以宁可少发，不要冲量。
