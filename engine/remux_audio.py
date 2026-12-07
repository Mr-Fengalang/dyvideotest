#!/usr/bin/env python3
"""只换音轨、不重渲画面：把 audio/mix.wav 塞进已有的 video.mp4（视频流直接 copy）。

用途：响度/混音改了但画面没变时，省掉 3–4 分钟的整片重渲。
用法:
  python remux_audio.py <工程目录> [<工程目录2> ...]
  python remux_audio.py handholding sleep          # 相对 out/ 的名字也行

前提：mix.wav 的时长要和原片一致（差太多说明分镜改过，那就得重渲而不是换轨）。
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('DOUYIN_WORKDIR') or os.path.join(os.path.dirname(HERE), 'out')
FF = os.environ.get('FFMPEG', 'ffmpeg')
FP = os.environ.get('FFPROBE', 'ffprobe')

# Windows 控制台默认 GBK，打印 ✓/✗ 会 UnicodeEncodeError
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def d(path):
    r = subprocess.run([FP, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'default=nw=1:nk=1', path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def fix(slug):
    d0 = slug if os.path.isabs(slug) else (slug if os.path.isdir(slug) else os.path.join(OUT, slug))
    vid = os.path.join(d0, 'video.mp4')
    mix = os.path.join(d0, 'audio', 'mix.wav')
    if not os.path.exists(vid):
        return '跳过 %s：没有 video.mp4' % d0
    if not os.path.exists(mix):
        return '跳过 %s：没有 audio/mix.wav（先跑 make_video --skip copy,audio,board,qa,render,scan）' % d0
    a, b = d(vid), d(mix)
    if a is None:
        return '✗ %s：video.mp4 读不出来（可能正在被渲染占用，等它跑完）' % d0
    if b is None:
        return '✗ %s：mix.wav 读不出来' % d0
    if abs(a - b) > 0.6:
        return '✗ %s：画面 %.2fs 与混音 %.2fs 差 %.2fs，换轨会错位 → 要重渲' % (d0, a, b, abs(a - b))
    tmp = vid + '.mux.mp4'
    r = subprocess.run([FF, '-y', '-loglevel', 'error', '-i', vid, '-i', mix,
                        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 or not os.path.exists(tmp):
        return '✗ %s 换轨失败：%s' % (d0, (r.stderr or '').strip()[-200:])
    os.replace(tmp, vid)
    return '✓ %s：%.2fs → %.2fs，响度 %s LUFS' % (os.path.basename(d0), a, d(vid) or 0, lufs(vid))


def lufs(path):
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', path,
                        '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    import re
    m = re.search(r'I:\s+(-?\d+\.?\d*)', r.stderr or '')
    return m.group(1) if m else '?'


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for s in sys.argv[1:]:
        print(fix(s), flush=True)
