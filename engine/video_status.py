# -*- coding: utf-8 -*-
"""盘点 out/ 下每条片子的真实状态：时长、响度、有没有 BGM、readcheck 还剩几处 BAD、合规命中数。

    python engine/video_status.py            # 全部
    python engine/video_status.py heat sleep # 指定

判「这条到底重渲过没有」只看 mtime，别猜。所有数字都从文件里读。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.environ.get('DOUYIN_WORKDIR') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
FFPROBE = os.environ.get('FFPROBE') or 'ffprobe'
FFMPEG = os.environ.get('FFMPEG') or 'ffmpeg'
PY = sys.executable


def dur(p):
    if not os.path.exists(p):
        return None
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'default=nw=1:nk=1', p], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    try:
        return float(r.stdout.strip())
    except Exception:
        return None


def lufs(p):
    if not os.path.exists(p):
        return None
    r = subprocess.run([FFMPEG, '-i', p, '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json',
                        '-f', 'null', '-'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', (r.stderr or '') + (r.stdout or ''))
    return float(m.group(1)) if m else None


def bad_count(p):
    if not os.path.exists(p):
        return None
    t = io.open(p, encoding='utf-8-sig').read()
    return len([l for l in t.splitlines() if l.startswith('BAD')])


def scan_hits(p):
    if not os.path.exists(p):
        return None
    t = io.open(p, encoding='utf-8-sig').read()
    m = re.search(r'风险候选\s*(\d+)\s*处', t)
    return int(m.group(1)) if m else '?'


def main():
    slugs = sys.argv[1:] or sorted([d for d in os.listdir(ROOT)
                                    if os.path.isdir(os.path.join(ROOT, d))
                                    and os.path.exists(os.path.join(ROOT, d, 'copy', 'copy.json'))])
    print('%-14s %8s %8s %7s %-9s %8s %6s %6s %s' % ('slug', '时长', 'LUFS', 'BGM', 'palette', 'readcheck', '合规', '渲染', '标题'))
    for s in slugs:
        d = os.path.join(ROOT, s)
        v = os.path.join(d, 'video.mp4')
        sc = os.path.join(d, 'audio', 'score.wav')
        pal = ''
        if os.path.exists(sc):
            # timeline.json 里没有 palette 字段，退而求其次从发布卡片的「配乐」行读
            card = os.path.join(d, '发布卡片.md')
            if os.path.exists(card):
                m = re.search(r'配乐\*\*：(\w+)', io.open(card, encoding='utf-8-sig').read())
                pal = m.group(1) if m else 'on'
            else:
                pal = 'on'
        try:
            copy = json.load(io.open(os.path.join(d, 'copy', 'copy.json'), encoding='utf-8-sig'))
        except Exception:
            copy = {}
        mt = os.path.getmtime(v) if os.path.exists(v) else 0
        print('%-14s %8s %8s %7s %-9s %8s %6s %6s %s' % (
            s,
            '%.1fs' % dur(v) if dur(v) else '—',
            '%.1f' % lufs(v) if lufs(v) is not None else '—',
            '有' if os.path.exists(sc) else '无',
            pal or '—',
            ('%d BAD' % bad_count(os.path.join(d, 'qa', 'readcheck.txt'))) if os.path.exists(os.path.join(d, 'qa', 'readcheck.txt')) else '—',
            scan_hits(os.path.join(d, '合规报告.txt')),
            __import__('time').strftime('%m-%d %H:%M', __import__('time').localtime(mt)) if mt else '—',
            (copy.get('title') or '')[:24]))


if __name__ == '__main__':
    main()
