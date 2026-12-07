# -*- coding: utf-8 -*-
"""按 factcheck_hpv.md / factcheck_heat.md 的 A/B/C 结论修正两条片子的口径。

改的是「说法超出证据」而不是数字本身，所以 validate_board 拦不住，必须手改：
  hpv  #4 <1% 查无出处 / #5 漏「美国」且 30 岁以下女性口径已过时 / #7 Lei 2020 的结局是浸润性宫颈癌不是癌前病变 / #9 「都违规」无依据
  heat #6 旁白以破折号收尾、结论从没被念出来 / #8 定制内裤那条数字错配（成片没用它，但 fact 要改对）
顺带把 heat 剩下的 2 处 readcheck BAD 改掉（屏上文字缩短）。

用法：& $env:PY -X utf8 D:\dsh\dy\engine\patch_accuracy_20261207.py
"""
import io
import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')


def rd(p):
    return json.load(io.open(p, encoding='utf-8-sig'))


def wr(p, o):
    with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def set_lines(copy, repl):
    for l in copy['lines']:
        if l['id'] in repl:
            l['text'] = repl[l['id']]
            print('  旁白', l['id'], '%d 字' % len(l['text']), l['text'])


def bump(brief, slot, sec):
    for s in brief['slots']:
        if s['id'] == slot and s['max_sec'] < sec:
            s['max_sec'] = sec


# ============ hpv ============
d = os.path.join(OUT, 'hpv')
bp = os.path.join(d, 'copy', 'brief.json')
brief = rd(bp)
F = {
    4: '世界卫生组织的说法是：从持续感染发展到浸润性宫颈癌，通常需要 15 到 20 年（未经治疗者）；'
       '中国专家共识给的区间是 10 到 20 年。绝大多数感染会被清除，只有少数拖成持续感染。'
       '注意：网上流传的「不到 1% 感染会发展为癌前病变」查不到一手出处（2019 年中国共识里的 1% 说的是 CIN1 进展为宫颈癌），不要上屏。',
    5: '美国疾控中心（CDC）明确不推荐为男性和青少年做常规 HPV 检测，因为没有获批的男性常规筛查手段。'
       '这是美国口径；女性筛查年龄各国不同（美国癌症学会 2020 年起建议 25 岁开始），不要把「30 岁以下女性不查」当成通用结论。',
    7: '2020 年《新英格兰医学杂志》对瑞典 167 万人（1,672,983）的注册研究发现：17 岁以前接种 HPV 疫苗的女孩，'
       '之后诊断为**浸润性宫颈癌**的相对风险为 0.12（95% CI 0.00–0.34，事件数只有 19 例），即下降约 88%。'
       '结局指标是宫颈癌，不是癌前病变——把 88% 说成「癌前病变风险下降」是错的。',
    9: '目前没有任何药物被证实能清除 HPV，清除靠的是自身免疫力。打着「转阴」旗号卖产品没有疗效依据；'
       '是否构成平台违规要按抖音规则逐条判定，不要在片子里断言「所有转阴产品都违规」。',
}
for i, t in F.items():
    brief['facts'][i - 1]['text'] = t
H = {
    'L4': '从持续感染到宫颈癌通常要 15 到 20 年，绝大多数感染到不了那一步',
    'L5': '美国疾控中心不推荐给男性和青少年查 HPV，因为没有获批的男性筛查手段',
    'L6': '瑞典跟踪 167 万人发现，17 岁前打疫苗，浸润性宫颈癌风险降约 88%',
    'L9': '没有任何药物被证实能清除 HPV，靠的是自己的免疫力',
}
for s in brief['slots']:
    if s['id'] in H:
        s['hint'] = H[s['id']]
bump(brief, 'L5', 6.0)
bump(brief, 'L6', 5.5)
wr(bp, brief)

cp = os.path.join(d, 'copy', 'copy.json')
copy = rd(cp)
set_lines(copy, H)
copy['description'] = ('最常见的性传播病毒你可能中招了，而男性连常规筛查手段都没有。'
                       '九成感染会自己清除；只有少数拖成持续感染，才可能在 15 到 20 年后走到宫颈癌。'
                       '17 岁前接种能把浸润性宫颈癌风险降约 88%，但打疫苗不能代替筛查。'
                       '本视频为科普信息，不构成诊疗建议')
wr(cp, copy)

sp = os.path.join(d, 'storyboard.json')
sb = rd(sp)
for s in sb['scenes']:
    if s['id'] == 'S4':
        s['marks'] = [
            {'big': '感染', 'k': '多数两年内清除', 'pos': 0.0, 'up': True, 'color': '#7f8ea8'},
            {'big': '持续感染', 'k': '少数才走到这', 'pos': 0.5, 'up': False, 'color': '#d4a259'},
            {'big': '15–20 年', 'k': '拖成宫颈癌', 'pos': 1.0, 'up': True, 'color': '#e74c3c'}]
        s['src'] = 'WHO 口径 · 中国共识 10–20 年'
    if s['id'] == 'S5':
        s['left'] = {'tag': '误区', 'k': '人人都该查 HPV', 's': '男性无获批筛查手段'}
        s['right'] = {'tag': '事实', 'k': '美国 CDC 不给男性查', 's': '没有获批的常规手段'}
        s['src'] = '美国 CDC 公开指南'
    if s['id'] == 'S6':
        s['sub'] = '浸润性宫颈癌风险下降'
        s['src'] = 'Lei 2020 · NEJM · 瑞典 167 万人'
    if s['id'] == 'S9':
        s['left'] = {'tag': '谎言', 'k': '转阴产品能清除', 's': '没有疗效依据'}
        s['right'] = {'tag': '真相', 'k': '没有药物能清除', 's': '只能靠免疫系统'}
wr(sp, sb)

# ============ heat ============
d = os.path.join(OUT, 'heat')
bp = os.path.join(d, 'copy', 'brief.json')
brief = rd(bp)
brief['facts'][7]['text'] = ('有一项只含 5 名男性的研究用定制托举内裤把睾丸长期托在阴囊上方，报告精子数量下降；'
                             '恢复期约 73 天（Ahmad 2012，J Androl）。摘要里没有「非整倍体翻倍」这个结论，'
                             '网上把它写成「Garolla 2009」也查无此文——这两个说法都不要上屏。')
for s in brief['slots']:
    if s['id'] == 'L4':
        s['max_sec'] = 6.0
    if s['id'] == 'L4':
        s['hint'] = '强调只有 10 个人、无对照组'
    if s['id'] == 'L6':
        s['hint'] = '必须把「没有显著关联」念完整，不许用破折号吊着'
wr(bp, brief)

cp = os.path.join(d, 'copy', 'copy.json')
copy = rd(cp)
set_lines(copy, {
    'L4': '只有 10 个人的实验：每周两次 90 度桑拿泡三个月，浓度和活力确实会掉',
    'L6': '关键在这儿：3041 对夫妇的真实数据里，泡热水澡和生育力没有显著关联',
})
copy['description'] = ('你觉得热水澡会把精子泡坏吗。温度确实会升；在小样本实验里参数会掉、停几个月复查回到正常，'
                       '但那类研究只有 10 个人、没有对照组。跟踪 3041 对夫妇的大研究发现泡热水澡和生育力没有显著关联'
                       '（0.87，置信区间跨 1）。备孕少泡是低成本选择，真正该做的是一年没怀双方一起去生殖科查。'
                       '本视频为科普信息，不构成诊疗建议')
wr(cp, copy)

sp = os.path.join(d, 'storyboard.json')
sb = rd(sp)
for s in sb['scenes']:
    if s['id'] == 'S1':
        s['badge'] = '有实验'
    if s['id'] == 'S4':
        s['sub'] = '仅10人·无对照组'
    if s['id'] == 'S6':
        s['meta'] = '泡热水澡与生育力无关'
        s['journal'] = '3041对夫妇 · 队列研究'
wr(sp, sb)
print('完成')
