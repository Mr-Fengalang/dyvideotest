# dy-抖音两性健康号 · 进度（OpenViking 本地镜像）

> 目标位置：`viking://user/lead/resources/dy-抖音两性健康号/notes/progress.md`
> 本机 OpenViking 不可用（12-13 02:05 测 `http://103.236.94.97:1933/health` → 502；MCP server disconnected；
> `ov` CLI 未安装），所以先落本地。**服务器恢复后第一件事就是把本文件推上去**（见 `待办.md` 第 14 条）。

## 2026-12-13 02:17 · painflags 出片（定时任务 12-12 07:30 那次顺延）

**今天这条**：`painflags`《半夜突然疼起来该打120还是等明天？》— D 线（就医与自查）
- 成片 `out\painflags\video.mp4`：**70.7s**，1080x1920@30，画风 **neon-hp**（首次启用），配乐 **cine**（CC0，无需署名）
- 实测：LUFS **-14.1**、`audio/score.wav` 有、`qa/readcheck.txt` **0 BAD**、合规预检（medical）**0 命中**
- 状态：**阶段 A**，只出片 + 过合规 + 生成 `发布卡片.md`，**未发布**，等人工在创作者中心点
- 台账已更新：`手册.md` 发布记录第 8 行、`发片清单.md` 队列表第 8 行 + 文末「2026-12-13 这一轮」

**事实底稿**：`factcheck_painflags.md`（317 行，A/B/C 分级，核验日期 2026-12-12）+ `out\painflags\copy\FACTS.md`
（20 条可上屏口径）。`brief.json` 22 条 facts，屏上 16 个数字逐条对过出处。

**口径纪律（这条片子最容易错的地方，已逐句核）**
- 6 小时（睾丸扭转）挂《睾丸扭转诊治安全共识》2019 **国内专家共识**，带「力争」；**没挂**中华医学会男科学分会
  2022 指南（那份摘要里没有 6 小时），也没说成「超过就切」。
- 4 小时（异常勃起）冠「美国泌尿学会 AUA/SMSNA 2022」；72 小时（带状疱疹）冠「世界卫生组织 2025-03-24」，
  只说「效果最好」，WHO 页面上的药名一个都没上屏。
- 13.2% / 3.1% 写成「美国泌尿学会引的 3500 人研究**检出率**」，不是观众个人风险；用 13.2% 反证「尿血≠癌」。
- 15 小时写成「62 家医院统计，**从发病到送进医院**中位数」＝到院延误，不是院内延误；
  「中风 120」宣传图官网禁商用 → 只用文字口诀（Lancet Neurol 2016）。
- 钩子「疼痛排行榜是编的」有底：流传的「疼痛排名第 X」查无一手出处，真实原型是 NRS 自评 + 急诊分诊
  （疼到 7~10 分＝Ⅱ级＝10 分钟内接诊，《急诊预检分诊专家共识》2018）。
- 全片不荐药、不给剂量、不冒充医生、不承诺疗效，结尾给正规就医路径 + 免责。

**轮换状态**（下一条要避开）：画风最近三条 = contra(data-folk) → cycling(steel) → **painflags(neon-hp)**，
下一条可回到 midnight-grid 或 gold-dust（gold-dust 至今没用过）；palette 最近三条 = contra(play) →
cycling(east) → **painflags(cine)**，下一条别再用 cine，建议 play / guitar / keys（keys 要署名）。
内容线最近三条 = flood(A) → contra(B) → cycling(C) → **painflags(D)**，四条线刚好轮完一圈，下一条随意。

## 2026-12-13 03:33 · bidding 出片（同一定时任务里的第二条）

**这条**：`bidding`《接话率86%真有依据吗》— A 线（关系与沟通）
- 成片 `out\bidding\video.mp4`：**73.5s**，1080x1920@30，画风 **gold-dust**（首次启用），配乐 **play**（CC0，无需署名）
- 实测（`video_status.py` 12-13 03:35）：LUFS **-14.1**、BGM 有、`qa/readcheck.txt` **0 BAD**、
  合规预检 **copy.json 与 storyboard.json 各 0 命中**（第⑩步从这条起改成两份都扫）
- 状态：**阶段 A**，只出片 + 过合规 + `发布卡片.md`，**未发布**
- 台账：`手册.md` 发布记录第 9 行、`发片清单.md` 队列表第 9 行 + 文末「2026-12-13 这一轮（bidding）」

**事实底稿**：`factcheck_bidding.md`（**441 行 / 91KB，28 条 URL、69 处 DOI，核验 2026-12-12**）+
`out\bidding\copy\brief.json`（27 条 facts，每条带机构/作者/年份/期刊/样本量/数值/URL/核验日期）。

**口径纪律（这条最容易错的地方，已逐句核）**
- **「接话率 86%／33%」是 B 级机构自述**：逐字只见于戈特曼机构方法学文档（©2013 第 4 页）与博客（2015-04-01），
  PubMed 检索 0 条；真实原型是 Carrère et al. 2000「7 对已离婚夫妻里 6 对（86%）被模型**判对**」——判对率，不是接话率。
  所以这条是**辟谣**它，屏上写「86%和33%查无」，标题用反问。
- **「56 对」查无 → 已删**；屏上只出现可核的 130 / 124 / 95 对。
- **三分类（畅销书）≠ 四分类（Gable 2004 论文）**，同屏不混用；chips 那屏来源行挂 Gable 2004。
- **效应很小没夸大**：Stanton 2019 二十年只有 β=-0.04（屏上写「效应极小」）；
  Wang 2025 荟萃 62 项研究 43860 人只说「回应 r=0.19 与睡眠相关、支持 r=0.03 不显著」，r 没换算成百分比。
- 中国两条都限定设计：Yuan 2022（550 对/28 省）横断自评、只有妻子侧同时关联双方；
  Li 2018（268 对）3 个年度波次交叉滞后、日常沟通单向预测婚姻质量。
  **中国没有「回应性→离婚」前瞻队列**，全片没说「不接话会离婚」。
- 结尾只给法定边界 + 12356 官方热线，不点名任何机构/课程/App，无疗效承诺。

**这轮最大的发现（工程层面，已写进 `待办.md` 第 18 条）**：Claude 写的分镜**整条挂错行**
（屏上内容是下一句旁白的研究）+ 归属错 + 一个损坏字符，而 `validate_board.py` 完全拦不住
（它只查 bigshot/citation/bars/gauge 的数字在不在 facts 文本里，k/s/label/sub/src 一律不查）。
→ 13 场全部人工重写；并新增半自动复核脚本 `.cache\verify\board_shift.py`。
用该脚本扫全库，**另一会话的 `cycling` / `leak` / `repair` / `sitting` 也有挂错行嫌疑**，发布前需人眼看 `qa/sheet.png`。

**轮换状态（下一条要避开）**：画风最近三条 = painflags(neon-hp) → **bidding(gold-dust)**（另一会话同期用了
midnight-grid / data-folk / steel / neon-hp / east）→ 下一条避开 gold-dust、neon-hp、steel，可回 **midnight-grid** 或 **data-folk**；
palette 最近三条 = leak(keys) → painflags(cine) → **bidding(play)** → 下一条避开 play/cine/keys，建议 **east** 或 **guitar**；
内容线最近四条 = painflags(D) → **bidding(A)** → 下一条建议 B 或 C。

## 待人工 / 风险

1. **一条都没发出去**（12-06 起积压 **9 条**待人工发布，一天最多发 1 条）。瓶颈在人工关卡，不在流水线。
2. **另一个会话正在同一仓库批量出片**（Codex runtime，01:41 起）：`leak` / `snoring` / `painsignal` /
   `repair` / `firstvisit` / `sitting` / `stonewall`，并改了 `daily-loop.md` 与 4 个引擎文件，全部未提交。
   其中 **`painsignal` 与 `painflags` 同题**（D 线疼痛就医信号）→ 两条只能留一条，否则撞「清朗」
   专项打击的涉医同质化。我只提交自己这两条 + 台账 + 2 个引擎补丁，**没有 `git add -A`**。
3. **另一会话 03:35 实测有两条没过闸门**：`firstvisit` readcheck **1 BAD + 合规 4 处命中**、
   `stonewall` readcheck **7 BAD** → 先别发，得改短屏上文字并按合规报告改写再重渲。
4. 阶段 B 的 `douyin_publish.py` 路径与仓库结构不匹配，切自动发布前必须先适配（`待办.md` 第 2 条）。
5. `keys` 配乐需要署名（Salamander 钢琴 CC BY 3.0）——`sleep`、`leak` 两条的简介要抄
   `audio/score-credits.txt` 那行（`待办.md` 第 15 条，`手册.md` 里那句「全 CC0 不用署名」已改正）。
