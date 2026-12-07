#!/usr/bin/env python3
"""一条片子的自检：建页 -> 每个场景取中点静帧 -> 拼成一张联系表。

用法:
  python qa.py out/<slug> [--w 540] [--fps 30] [--full]      # --full 顺带渲整片
渲染前先跑一遍，肉眼看过再花几分钟渲全片（charles 手册第 6 步的同款做法）。
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.environ.get('RENDER_PY', os.path.join(
    HERE, '..', 'vendor', 'charles-video-maker', 'skills', 'charles-video-maker', 'scripts', 'render.py'))
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING='utf-8')


def sh(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--w', type=int, default=540)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--audio', default='audio/voice.mp3')
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    sb_p, tm_p = os.path.join(d, 'storyboard.json'), os.path.join(d, 'audio', 'timing.json')
    page = os.path.join(d, 'page.html')
    qa = os.path.join(d, 'qa'); os.makedirs(qa, exist_ok=True)

    r = sh([PY, os.path.join(HERE, 'build_page.py'), sb_p, tm_p, page])
    print(r.stdout.strip().splitlines()[0] if r.stdout else '')
    if r.returncode:
        sys.exit(r.stdout + r.stderr)

    sb = json.load(open(os.path.join(d, 'storyboard.resolved.json'), encoding='utf-8-sig'))
    tm = json.load(open(tm_p, encoding='utf-8-sig'))
    H = int(round(a.w * 1920 / 1080))
    times, names = [], []
    for sc in sb['scenes']:
        mid = round((sc['t0'] + sc['t1']) / 2, 2)
        times.append(mid); names.append(os.path.join(qa, f"{sc.get('id', len(names)+1)}.png"))
    # 封面帧：第一个场景开头 0.9s。抖音封面不能带字幕，所以另造一份 page.nocap.html
    nocap = os.path.join(d, 'page.nocap.html')
    h = open(page, encoding='utf-8-sig').read()
    h = h.replace('</body>', '<script>window.NOCAP=1;</script></body>')
    open(nocap, 'w', encoding='utf-8').write(h)
    cover_t = round(sb['scenes'][0]['t0'] + 0.9, 2)
    cover = os.path.join(d, 'cover.png')
    rc = sh([PY, RENDER, nocap, cover, '--still', str(cover_t), '--size', '1080x1920'])
    if os.path.exists(cover):
        print('封面 -> ' + cover)
    else:
        bad.append((cover_t, (rc.stderr or rc.stdout).strip()[-300:]))

    bad = []
    for t, out in zip(times, names):
        r = sh([PY, RENDER, page, out, '--still', str(t), '--size', f'{a.w}x{H}'])
        if r.returncode or not os.path.exists(out):
            bad.append((t, (r.stderr or r.stdout).strip()[-300:]))
    for t, msg in bad:
        print(f'✗ t={t}  {msg}')

    cols = min(5, len(names))
    pad = list(names)
    while len(pad) % cols:                 # 补齐到整行，否则各行宽度不一致，vstack 会失败
        pad.append(pad[-1])
    rows = len(pad) // cols
    inputs = []
    for n in pad:
        inputs += ['-i', n.replace('\\', '/')]
    filt = []
    for rr in range(rows):
        idx = list(range(rr * cols, rr * cols + cols))
        filt.append(''.join(f'[{i}:v]' for i in idx) + f'hstack=inputs={cols}[r{rr}]')
    if rows == 1:
        filt.append('[r0]scale=1500:-2[out]')
    else:
        filt.append(''.join(f'[r{i}]' for i in range(rows)) + f'vstack=inputs={rows}[v];[v]scale=1500:-2[out]')
    sheet = os.path.join(qa, 'sheet.png')
    cmd = inputs + ['-filter_complex', ';'.join(filt), '-map', '[out]', sheet.replace('\\', '/')]
    r = sh([os.environ.get('FFMPEG', 'ffmpeg'), '-y'] + cmd)
    if not os.path.exists(sheet):
        print('联系表拼接失败：', r.stderr.strip()[-400:])
    print(f"静帧 {len(names) - len(bad)}/{len(names)} 张 -> {qa}")

    if a.full:
        out_mp4 = os.path.join(d, 'video.mp4')
        audio = os.path.join(d, a.audio)
        print('渲染整片…')
        p = subprocess.run([PY, RENDER, page, out_mp4, '--size', '1080x1920', '--fps', '30',
                            '--duration', str(sb['duration']), '--audio', audio, '--crf', '17'], env=ENV)
        print('exit', p.returncode, out_mp4 if os.path.exists(out_mp4) else '失败')


if __name__ == '__main__':
    main()
