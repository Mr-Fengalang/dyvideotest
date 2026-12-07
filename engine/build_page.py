#!/usr/bin/env python3
"""storyboard.json + timing.json -> page.html（把引擎和分镜数据内联进去，render.py 直接渲）。

用法:
  python build_page.py out/<slug>/storyboard.json out/<slug>/audio/timing.json out/<slug>/page.html

storyboard.json 里每个场景的 at / end 可以写：
  "L3"        -> at 位 = 该句开始；end 位 = 该句念完
  "L3s"/"L3e" -> 明确取该句的 开头 / 结尾
  "L3+0.4"    -> 再偏移 0.4 秒（可为负，如 "L3-0.3"）
  12.3        -> 绝对秒数
  "end"       -> 全片结束
所以覆盖 L2、L3 两句的镜头写 at:"L2", end:"L3"；想在本句念完前就切走写 end:"L3-0.4"。
推荐写法：每个镜头 end 用「下一句的开头」（end:"L4s"），这样句间停顿期屏幕上也一直有东西，不留空档。
这样镜头时间是配音实测出来的，不用手抄数字（改一句文案，整条时间轴自己跟着走）。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, 'template.html')
ENGINE = os.path.join(HERE, 'engine.js')


def resolve(v, L, total, default_start=False):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    if s == 'end':
        return total
    m = re.match(r'^(L?\w+?)(s|e)?([+-][\d.]+)?$', s)
    if m:
        lid, which, off = m.group(1), m.group(2), m.group(3)
        line = L.get(lid) or L.get('L' + lid.lstrip('L'))
        if line:
            use_start = (which == 's') if which else default_start
            base = line['start'] if use_start else line['end']
            return round(base + (float(off) if off else 0.0), 3)
    raise SystemExit(f'时间引用解析不了: {v!r}（可用句 id：{", ".join(L) or "无"}）')


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sb_path, tm_path, out = sys.argv[1:4]
    sb = json.load(open(sb_path, encoding='utf-8-sig'))
    tm = json.load(open(tm_path, encoding='utf-8-sig'))
    L = {l['id']: l for l in tm['lines']}
    total = sb.get('duration') or tm['duration']

    for sc in sb.get('scenes', []):
        if 'at' in sc:
            sc['t0'] = resolve(sc['at'], L, total, default_start=True)
        if 'end' in sc:
            sc['t1'] = resolve(sc['end'], L, total, default_start=False)
        if 't0' not in sc or 't1' not in sc:
            raise SystemExit(f"场景 {sc.get('id')} 缺 at/end")

    scenes = sb.get('scenes', [])
    # 镜头不许重叠（contra 踩过：Claude 给 steps 和 cta 写了同一个 at:"L10"，两屏叠在一起 6 秒）
    for a, b in zip(scenes, scenes[1:]):
        if b['t0'] < a['t1'] - 0.01:
            if b['t0'] - a['t0'] >= 1.2:
                print(f"  缩短 {a.get('id')} 结束 {a['t1']} -> {b['t0']}（与 {b.get('id')} 重叠）")
                a['t1'] = round(b['t0'], 3)
            else:
                print(f"  推迟 {b.get('id')} 起点 {b['t0']} -> {a['t1']}（与 {a.get('id')} 重叠）")
                b['t0'] = round(a['t1'], 3)
                b['t1'] = round(max(b['t1'], b['t0'] + 2.2), 3)
    if scenes:
        last = scenes[-1]
        # 结尾镜头（CTA）必须看得见：模型常把它排在最后一句「说完之后」，
        # 而那时已经到片尾，时长会算成 0 甚至负数。这里保证结尾至少留 2.2s 停留。
        if last['t0'] > total - 2.2:
            prev_end = scenes[-2]['t1'] if len(scenes) > 1 else 0.0
            new = round(max(prev_end, total - 2.2), 3)
            if new < last['t0']:
                print(f"  调整结尾镜头 {last.get('id')} 起点 {last['t0']} -> {new}（保证 CTA 有停留）")
                last['t0'] = new
        # Lemo 的 readcheck 实测：结尾那行「本视频为科普信息，不构成诊疗建议」16 字
        # 只给 3.3 秒读不完（要 4.9 秒），所以尾镜拉到现在这样：至少 6 秒、且留到旁白后 3.5 秒
        last['t1'] = round(max(last['t1'], last['t0'] + 6.0, total + 3.5), 3)

    for sc in scenes:
        if sc['t1'] <= sc['t0']:
            raise SystemExit(f"场景 {sc.get('id')} 时长为负：{sc['t0']} -> {sc['t1']}")
    sb['duration'] = round(max([sc['t1'] for sc in sb['scenes']] + [total]), 3)
    sb['lines'] = tm['lines']
    sb.setdefault('style', 'midnight-grid')
    sb.setdefault('size', '1080x1920')

    tpl = open(TEMPLATE, encoding='utf-8-sig').read()
    eng = open(ENGINE, encoding='utf-8-sig').read()
    js = json.dumps(sb, ensure_ascii=False).replace('</', '<\\/')
    html = tpl.replace('/*__SB_JSON__*/ null', js).replace('/*__ENGINE_JS__*/', eng)
    extra = sb.get('extra_js') and os.path.join(os.path.dirname(os.path.abspath(sb_path)), sb['extra_js'])
    extra_src = open(extra, encoding='utf-8-sig').read() if extra and os.path.exists(extra) else ''
    html = html.replace('/*__SCENES_JS__*/', extra_src)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(html)
    # Lemo-Opuscar 的工具（readcheck / still.mjs / video.mjs）只认「工程目录/index.html」，顺手多写一份同内容的
    idx = os.path.join(os.path.dirname(os.path.abspath(out)), 'index.html')
    open(idx, 'w', encoding='utf-8').write(html)
    # 解析后的分镜（带绝对时间）另存一份，qa.py / 复盘要用它对齐时间点
    rp = os.path.join(os.path.dirname(os.path.abspath(sb_path)), 'storyboard.resolved.json')
    json.dump(sb, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"{out}  duration={sb['duration']}s  scenes={len(sb['scenes'])}  style={sb['style']}  {os.path.getsize(out)/1024:.0f}KB")
    prev = 0
    for sc in sb['scenes']:
        gap = sc['t0'] - prev
        flag = f'   <-- 空档 {gap:.2f}s' if gap > 0.35 else ''
        print(f"  {sc.get('id', '?'):8s} {sc['type']:10s} {sc['t0']:6.2f}–{sc['t1']:6.2f} ({sc['t1']-sc['t0']:4.2f}s){flag}")
        prev = sc['t1']
    if prev < sb['duration'] - 0.4:
        print(f"  注意：最后 {sb['duration'] - prev:.2f}s 没有场景覆盖")


if __name__ == '__main__':
    main()
