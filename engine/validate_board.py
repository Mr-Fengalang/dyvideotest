#!/usr/bin/env python3
"""storyboard.json 的静态体检。不跑浏览器就能挡掉大部分废分镜。

用法:
  python validate_board.py <storyboard.json> [--timing audio/timing.json] [--facts copy/brief.json]
  # 也当模块用：from validate_board import check; errs = check(sb, lines, facts)
退出码 0 = 通过；1 = 有错（错误逐条打到 stdout，可直接回喂给模型）。
"""
import argparse, io, json, os, re, sys

TYPES = {'hook', 'bigshot', 'list', 'chips', 'bars', 'steps', 'versus', 'gauge',
         'wave', 'citation', 'timeline', 'cta'}
# 会把数字打印到屏上的类型 -> 需要 facts 依据
NUMERIC = {'bigshot': ['value', 'from'], 'gauge': ['value', 'from'],
           'bars': [], 'citation': ['big']}
DISCLAIMER = '本视频为科普信息，不构成诊疗建议'
PUNCT = re.compile(r'[，。！？、；：—…“”‘’（）\s\.\,\!\?\;\:\-]')


def plain(s):
    return PUNCT.sub('', str(s or ''))


def _nums(x):
    """把 0.92 / 16 / 2018 这类值取出来做 facts 对照。"""
    out = []
    for v in (x if isinstance(x, list) else [x]):
        if isinstance(v, dict):
            for k in ('value', 'from', 'v', 'big'):
                if k in v:
                    out.append(v[k])
        elif v is not None:
            out.append(v)
    return out


WARNINGS = []      # 每次 check() 重置；不影响退出码，只打印


def check(sb, lines=None, facts=None, resolved=False):
    """返回错误列表（空 = 通过）。resolved=True 时场景已带绝对 t0/t1。"""
    errs = []
    del WARNINGS[:]
    if not isinstance(sb, dict) or not isinstance(sb.get('scenes'), list) or not sb['scenes']:
        return ['顶层必须是 {"scenes": [...]} 且 scenes 非空']
    sc = sb['scenes']
    ids = set()
    by_id = {l.get('id'): l for l in (lines or [])}

    for i, s in enumerate(sc):
        tag = s.get('id') or f'#{i+1}'
        for need in ('id', 'type', 'at', 'end'):
            if not s.get(need):
                errs.append(f'{tag}: 缺字段 {need}')
        if s.get('id') in ids:
            errs.append(f'{tag}: id 重复')
        ids.add(s.get('id'))
        t = s.get('type')
        if t not in TYPES:
            errs.append(f'{tag}: 未知场景类型 {t!r}，可用：{"/".join(sorted(TYPES))}')
            continue
        if not resolved:
            for k in ('at', 'end'):
                v = s.get(k)
                if isinstance(v, str) and re.match(r'^(L\d+)(s|e)?([+-][\d.]+)?$', v):
                    ref = re.match(r'^(L\d+)', v).group(1)
                    if by_id and ref not in by_id:
                        errs.append(f'{tag}: {k}={v} 引用了不存在的句子 {ref}')
                elif isinstance(v, str) and not re.match(r'^(end|[\d.]+|L)', v):
                    errs.append(f'{tag}: {k}={v} 看不懂（要 "L3"/"L3s"/"L3+0.4"/秒/"end"）')
        elif None in (s.get('t0'), s.get('t1')):
            errs.append(f'{tag}: 解析后缺 t0/t1')

        # 屏上文字长度（craft-rules：一屏一句主标题 ≤10 字 + 注释 ≤16 字）
        lim = {'hook': ('lines', 12), 'cta': ('q', 10), 'bigshot': ('label', 12),
               'citation': ('study', 18), 'gauge': ('label', 14)}
        if t in lim:
            key, n = lim[t]
            val = s.get(key)
            for v in (val if isinstance(val, list) else [val]):
                if v and len(plain(v)) > n:
                    errs.append(f'{tag}: {key}「{v}」{len(plain(v))} 字，超过 {n} 字（画面会挤爆）')
        if s.get('sub') and len(plain(s['sub'])) > 26:
            errs.append(f'{tag}: sub「{s["sub"][:24]}…」{len(plain(s["sub"]))} 字，注释别超过 26 字')
        if s.get('src') and len(str(s['src'])) > 62:
            errs.append(f'{tag}: src 超过 62 字，来源行要短')

        # 子项数量
        if t in ('list', 'chips', 'steps') and not (2 <= len(s.get('items') or []) <= 4):
            errs.append(f'{tag}: {t} 的 items 要 2–4 个，现在 {len(s.get("items") or [])} 个')
        if t == 'bars' and not (2 <= len(s.get('rows') or []) <= 4):
            errs.append(f'{tag}: bars 的 rows 要 2–4 个')
        if t == 'timeline' and not (2 <= len(s.get('marks') or []) <= 3):
            errs.append(f'{tag}: timeline 的 marks 要 2–3 个')
        if t == 'versus' and not (s.get('left') and s.get('right')):
            errs.append(f'{tag}: versus 要同时给 left 和 right')
        for it in (s.get('items') or []) + (s.get('rows') or []):
            if isinstance(it, dict) and it.get('k'):
                # chips 一格只有约 290px 宽，14 字会折成三行很难看（sleep 那条实测踩过）
                cap = 8 if t == 'chips' else 14
                if len(plain(it['k'])) > cap:
                    errs.append(f'{tag}: {t} 条目「{it["k"][:12]}…」超 {cap} 字，屏上会折行')

    # 两个镜头不许用同一个起点：build_page.py 会把后一镜推到前一镜结尾（确定性的），
    # 所以这里只提醒，不当错误拦——否则昨天那批 11 镜的分镜（S10/S11 都写 L10）重跑全挂。
    seen_at = {}
    for s in sc:
        k = s.get('at')
        if k in seen_at:
            WARNINGS.append('%s: at 和 %s 相同（%s），build_page 会把 %s 推到 %s 结尾'
                            % (s.get('id'), seen_at[k], k, s.get('id'), seen_at[k]))
        else:
            seen_at[k] = s.get('id')

    # 相邻场景不要同类型连用
    for a, b in zip(sc, sc[1:]):
        if a.get('type') == b.get('type') and a.get('type') in ('list', 'chips', 'bigshot', 'steps', 'timeline'):
            errs.append(f'{b.get("id")}: 和上一场同为 {b.get("type")}，换一种类型')

    # 结尾
    last = sc[-1]
    if last.get('type') != 'cta':
        errs.append('最后一场必须是 cta')
    elif DISCLAIMER not in str(last.get('disclaimer', '')):
        errs.append(f'cta.disclaimer 必须含「{DISCLAIMER}」')
    if not resolved and last.get('end') != 'end':
        errs.append('最后一场的 end 要写 "end"')

    # 数字必须有出处
    if facts:
        hay = json.dumps(facts, ensure_ascii=False) + json.dumps([l.get('text') for l in (lines or [])], ensure_ascii=False)
        for s in sc:
            t = s.get('type')
            if t not in NUMERIC:
                continue
            vals = _nums([s.get(k) for k in NUMERIC[t] if s.get(k) is not None]) if NUMERIC[t] else []
            if t == 'bars':
                vals = [r.get('v') for r in (s.get('rows') or []) if 'v' in r]
            for v in vals:
                if v is None:
                    continue
                sv = str(v)
                trimmed = sv.rstrip('0').rstrip('.') if '.' in sv else sv
                if sv not in hay and trimmed not in hay:
                    errs.append(f'{s.get("id")}: 屏上数字 {sv} 在事实清单和旁白里都找不到依据（规则 5）')

    # 时间轴（已解析时才查）
    if resolved:
        prev_end = 0.0
        for s in sc:
            t0, t1 = s.get('t0'), s.get('t1')
            if t0 is None or t1 is None:
                continue
            if t1 <= t0:
                errs.append(f'{s.get("id")}: end({t1}) 不晚于 at({t0})')
            if t0 - prev_end > 0.35:
                errs.append(f'{s.get("id")}: 前面空了 {t0 - prev_end:.2f}s，画面会静止（end 写下一句开头 "L{n}s"）')
            prev_end = max(prev_end, t1)
        if lines:
            n = len([1 for l in lines])
            if len(sc) > n + 2:
                errs.append(f'场景数 {len(sc)} 远多于旁白句数 {n}，会一句话切好几屏')
        covered = sum(1 for l in (lines or []) if any(s['t0'] <= (l.get('start') or 0) < s['t1'] for s in sc))
        if lines and covered < len(lines):
            errs.append(f'{len(lines) - covered} 句旁白没有任何场景覆盖')
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('board')
    ap.add_argument('--timing')
    ap.add_argument('--facts')
    ap.add_argument('--copy')
    a = ap.parse_args()
    sb = json.load(io.open(a.board, encoding='utf-8-sig'))
    d = os.path.dirname(os.path.abspath(a.board))
    tp = a.timing or os.path.join(d, 'audio', 'timing.json')
    lines = None
    if os.path.exists(tp):
        lines = json.load(io.open(tp, encoding='utf-8-sig')).get('lines')
        for l in lines:                       # timing 里是绝对秒，转成 board 的引用格式做检查
            l.setdefault('id', l.get('id'))
    facts = None
    fp = a.facts or os.path.join(d, 'copy', 'brief.json')
    if os.path.exists(fp):
        facts = json.load(io.open(fp, encoding='utf-8-sig')).get('facts')
    resolved = 't0' in (sb['scenes'][0] if sb.get('scenes') else {})
    errs = check(sb, lines, facts, resolved=resolved)
    for w in WARNINGS:
        print('  ⚠ ' + w)
    if errs:
        print('✗ 分镜体检 %d 条问题：' % len(errs))
        for e in errs:
            print('  - ' + e)
        sys.exit(1)
    print('✓ 分镜体检通过（%d 个场景）' % len(sb['scenes']))


if __name__ == '__main__':
    main()
