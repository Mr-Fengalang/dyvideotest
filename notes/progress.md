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

## 待人工 / 风险

1. **一条都没发出去**（12-06 起积压 8 条待人工发布）。瓶颈在人工关卡，不在流水线。
2. **另一个会话正在同一仓库批量出片**（Codex runtime，01:41 起）：`leak` / `snoring` / `painsignal` /
   `repair` / `bidding` / `firstvisit` / `sitting`，并改了 `daily-loop.md` 与 4 个引擎文件，全部未提交。
   其中 **`painsignal` 与今天的 `painflags` 同题**（D 线疼痛就医信号）→ 两条只能留一条，否则撞「清朗」
   专项打击的涉医同质化。我这次只提交了自己这条 + 三个台账文件。
3. 阶段 B 的 `douyin_publish.py` 路径与仓库结构不匹配，切自动发布前必须先适配（`待办.md` 第 2 条）。
4. `keys` 配乐需要署名（Salamander 钢琴 CC BY 3.0）——`sleep`、`leak` 两条的简介要抄
   `audio/score-credits.txt` 那行（`待办.md` 第 15 条，`手册.md` 里那句「全 CC0 不用署名」已改正）。
