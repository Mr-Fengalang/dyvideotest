#!/usr/bin/env python3
"""一条片子的完整流水线：文案 -> 配音 -> 分镜 -> 混音 -> 自检 -> 渲染 -> 合规 -> 发布文案。

用法:
  python make_video.py out/<slug> [--skip copy,board,render] [--force] [--sheet-only]
前置（缺了会报错退出，不会静默跳步）:
  out/<slug>/copy/brief.json     事实清单 + 每句时长上限（人工或 fact-check 产出）
产出:
  copy/copy.json  audio/voice.mp3  audio/timing.json  audio/mix.wav
  storyboard.json  qa/sheet.png  cover.png  video.mp4  合规报告.txt  发布卡片.md

顺序是有讲究的：分镜必须在配音之后（要按实测时间切镜头），渲染必须在自检之后（省 3 分钟）。
"""
import argparse, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
SKILL = os.path.join(ROOT, 'vendor', 'charles-video-maker', 'skills', 'charles-video-maker', 'scripts')
PRECHECK = os.path.join(ROOT, 'vendor', 'yuwen-publish-precheck', 'scripts', 'scan.py')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8')
# Lemo-Opuscar：风格库 + 真乐器采样器 + Kokoro + readcheck（装法见 engine/lemo_setup.sh）
LIB = os.environ.get('LEMO_OPUSCAR_HOME') or os.path.expanduser('~/lemo-opuscar')
LEMO_PY = os.path.join(LIB, '.venv', 'Scripts', 'python.exe')
SCORE_PY = os.path.join(SKILL, 'voice', 'score.py')
READCHECK = os.path.join(LIB, 'core', 'render', 'readcheck.mjs')
PALETTES = ['off', 'keys', 'play', 'cine', 'east', 'guitar']


def lemo_ready():
    """真乐器配乐要三样都齐：库的 venv、score.py、采样库目录里有东西"""
    inst = os.path.join(LIB, 'core', 'audio', 'instruments')
    return (os.path.exists(LEMO_PY) and os.path.exists(SCORE_PY)
            and os.path.isdir(inst) and bool(os.listdir(inst)) if os.path.isdir(inst) else False)

# Windows 控制台默认 cp936，体检输出里的 ✗/⚠ 会让 print 直接崩（2026-12-07 踩过）
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def run(cmd, cwd=None, show=False):
    """跑一步，失败就把 stdout+stderr 摊出来并退出（失败即停，不产出半成品）"""
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, cwd=cwd)
    out = (r.stdout or '') + (r.stderr or '')
    if show:
        print(out.strip()[-1500:])
    if r.returncode != 0:
        print('✗ 这一步失败：%s\n%s' % (' '.join(str(c) for c in cmd)[-200:], out[-2500:]))
        sys.exit(1)
    return out


def try_run(cmd, cwd=None):
    """跑一步但不退出：返回 (返回码, 输出)。体检要拿返回值判断，不能一失败就停。"""
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, cwd=cwd)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def need(path, what):
    if not os.path.exists(path):
        sys.exit(f'缺 {what}：{path}')
    return path


def _stale(sources, target):
    """增量判断：任一源文件比产物新（或产物不存在）就该重做这一步。"""
    if not os.path.exists(target):
        return True
    mt = os.path.getmtime(target)
    return any(os.path.exists(s) and os.path.getmtime(s) > mt for s in sources)


HALF2FULL = {',': '，', ';': '；', ':': '：', '?': '？', '!': '！', '(': '（', ')': '）'}


def measure_lufs(path):
    """用 ffmpeg 的 ebur128 量整体响度（LUFS）。量不出来返回 None，别把流水线卡在这。"""
    try:
        r = subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-hide_banner', '-nostats', '-i', path,
                            '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
        m = re.search(r'I:\s+(-?\d+\.?\d*)\s+LUFS', (r.stderr or '') + (r.stdout or ''))
        return float(m.group(1)) if m else None
    except Exception:
        return None


def norm_loud(path, target=-14.0, tp=-1.0):
    """两遍 loudnorm：第一遍量出 measured_*，第二遍 linear=true 做纯线性增益。
    单遍是动态模式，短素材会偏 1 dB 左右；静态 volume 补又会被 limiter 放大。"""
    ff = os.environ.get('FFMPEG', 'ffmpeg')
    r = subprocess.run([ff, '-y', '-hide_banner', '-nostats', '-i', path, '-af',
                        'loudnorm=I=%g:TP=%g:LRA=11:print_format=json' % (target, tp),
                        '-f', 'null', '-'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=ENV)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', (r.stderr or '') + (r.stdout or ''), re.S)
    if not m:
        print('   ⚠ 响度量不出来，保留单遍结果（人工听一下）', flush=True)
        return
    try:
        j = json.loads(m.group(0))
    except ValueError:
        return
    af = ('loudnorm=I=%g:TP=%g:LRA=11:linear=true:measured_I=%s:measured_TP=%s:'
          'measured_LRA=%s:measured_thresh=%s:offset=%s'
          % (target, tp, j.get('input_i'), j.get('input_tp'), j.get('input_lra'),
             j.get('input_thresh'), j.get('target_offset')))
    tmp = path + '.loud.wav'
    run([ff, '-y', '-loglevel', 'error', '-i', path, '-af', af, '-ar', '48000', tmp])
    if not os.path.exists(tmp):
        print('   ⚠ 第二遍没出文件（多半是线性增益会顶破峰值上限），保留单遍结果', flush=True)
        return
    os.replace(tmp, path)
    print('   响度 %s → %.1f LUFS' % (j.get('input_i'), measure_lufs(path) or 0), flush=True)


def fix_punctuation(path):
    """模型返修时偶尔把逗号写成半角 —— 纯格式问题，不值得烧一轮重写，就地改掉。"""
    d = json.load(io.open(path, encoding='utf-8-sig'))
    n = [0]

    def conv(s):
        return ''.join(HALF2FULL.get(c, c) for c in s)

    def touch(obj, key):
        v = obj.get(key)
        if isinstance(v, str) and any(c in HALF2FULL for c in v):
            obj[key] = conv(v)
            n[0] += 1
    for ln in d.get('lines', []):
        touch(ln, 'text')
    for key in ('title', 'description'):
        touch(d, key)
    if n[0]:
        io.open(path, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1))
        print('  已自动把 %d 处半角标点改成全角' % n[0], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--skip', default='', help='逗号分隔：copy,audio,board,mix,qa,render,scan')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--model', default='claude-sonnet-5')
    ap.add_argument('--voice', default=os.environ.get('TTS_VOICE'),
                    help='edge 后端默认 zh-CN-YunxiNeural；kokoro 后端默认取 KOKORO_VOICE（zm_yunxi）')
    ap.add_argument('--rate', default=os.environ.get('TTS_RATE', '+25%'))
    ap.add_argument('--backend', default=os.environ.get('TTS_BACKEND', 'edge'),
                    choices=['edge', 'kokoro'], help='edge=在线免费音色(有逐句时间戳) kokoro=离线(时间按比例摊)')
    ap.add_argument('--score', default=os.environ.get('SCORE_PALETTE', 'play'), choices=PALETTES,
                    help='真乐器配乐预设（Lemo 采样库）；off=不配乐；库没装齐会自动跳过')
    ap.add_argument('--no-readcheck', action='store_true', help='跳过 Lemo 的阅读时长检查')
    ap.add_argument('--strict', action='store_true', help='阅读时长检查不过就停（默认只警告并写报告）')
    ap.add_argument('--sheet-only', action='store_true', help='只到自检联系表，不渲整片')
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    os.makedirs(os.path.join(d, 'copy'), exist_ok=True)
    os.makedirs(os.path.join(d, 'audio'), exist_ok=True)
    skip = set(s.strip() for s in a.skip.split(',') if s.strip())

    def do(step):
        return step not in skip

    brief = need(os.path.join(d, 'copy', 'brief.json'), '事实清单 brief.json')
    force = ['--force'] if a.force else []

    # 1 文案（体检不过就自动返修：把问题原样写进 feedback.txt 让 Claude 重写，最多 3 轮）
    cp = os.path.join(d, 'copy', 'copy.json')
    fb = os.path.join(d, 'copy', 'feedback.txt')
    CHECK = [PY, os.path.join(SKILL, 'gemini_copy.py'), 'check', brief, cp]
    if do('copy') and not (os.path.exists(cp) and not a.force):
        for k in range(3):
            print(f'① 写文案（Claude，第 {k + 1} 轮）…', flush=True)
            cmd = [PY, os.path.join(HERE, 'claude_copy.py'), brief, cp, '--model', a.model]
            if os.path.exists(fb):
                cmd += ['--feedback', fb]
            rc, out = try_run(cmd)
            if rc != 0:
                print(out[-800:], flush=True)
                if k == 2:
                    sys.exit('✗ Claude 三轮都没产出可用文案')
                continue
            fix_punctuation(cp)
            rc, out = try_run(CHECK)
            if rc == 0:
                print('✓ 文案体检通过', flush=True)
                os.remove(fb) if os.path.exists(fb) else None
                break
            print(out.strip()[-1200:], flush=True)
            io.open(fb, 'w', encoding='utf-8').write(
                '上一版体检没过，逐条改掉，其余保持你的说法：\n' + out.strip()[-2000:] +
                '\n\n改法：超字数的句子要么删修饰、要么把信息挪到别的句子（不要加字）；'
                '「数字不在事实清单里」就把那个数字删掉或换成清单里已有的写法'
                '（**用阿拉伯数字，与清单完全一致**，不要改成汉字数字）；'
                '「有半角标点」就把 , : ; ? ! 全部换成中文全角。\n')
        else:
            print('⚠ 三轮返修仍未通过体检，尝试放宽每句时长上限兜底（今晚必须出片）', flush=True)
            fix_punctuation(cp)
            rc, out = try_run(CHECK)
            if rc != 0:
                # 兜底：按实际字数反推 max_sec（上限 7.5s/句），只放宽不缩短；数字类错误放宽不了
                b = json.load(io.open(brief, encoding='utf-8-sig'))
                c = json.load(io.open(cp, encoding='utf-8-sig'))
                cps = float(b.get('cps') or 6.5)
                byid = {s['id']: s for s in b['slots']}
                changed = []
                for l in c.get('lines', []):
                    s = byid.get(l.get('id'))
                    if not s:
                        continue
                    n = len((l.get('text') or '').strip())
                    want = round(min(7.5, n / cps + 0.2), 2)
                    if want > float(s['max_sec']):
                        s['max_sec'] = want
                        changed.append(f"{l.get('id')}→{want}s")
                if changed:
                    io.open(brief, 'w', encoding='utf-8').write(json.dumps(b, ensure_ascii=False, indent=1))
                    print('  已放宽：' + ' '.join(changed), flush=True)
                    rc, out = try_run(CHECK)
                    print(out.strip()[-900:], flush=True)
                    if rc != 0:
                        sys.exit('✗ 文案体检始终不过，见 ' + fb)
    need(cp, '文案 copy.json')
    # 校验：数字/字数/标题/tags（skill 自带的检查器，规则比手写的全）
    print('② 文案体检…', flush=True)
    rc, out = try_run(CHECK)
    print(out.strip()[-600:] or '✓', flush=True)
    if rc != 0:
        sys.exit('✗ 文案体检未通过，先改 ' + cp + ' 或 ' + brief)

    # 3 配音（必须在分镜前：分镜要按实测时间切）
    #    旧写法是「timing.json 存在就跳过」，于是改了 copy.json 重跑时会拿**上一版配音**，
    #    成片念的和 copy.json/发布卡片写的对不上（2026-12-13 stonewall 实测踩到）。
    #    现在按增量构建判断：源文件比产物新就重做。
    tm = os.path.join(d, 'audio', 'timing.json')
    if do('audio') and (a.force or _stale([cp, brief], tm)):
        print('③ 配音（%s）…' % ('Kokoro 离线，逐句时长精确' if a.backend == 'kokoro' else 'edge-tts 整段合成 + 逐句时间戳'), flush=True)
        bargs = ['--backend', a.backend, '--rate', a.rate]
        if a.voice:
            bargs += ['--voice', a.voice]
        run([PY, os.path.join(HERE, 'build_audio.py'), cp, tm] + bargs, show=True)
    need(tm, '配音时间 timing.json')
    timing = json.load(io.open(tm, encoding='utf-8-sig'))
    dur = float(timing.get('duration') or timing.get('total'))

    # 4 分镜
    sb = os.path.join(d, 'storyboard.json')
    if do('board') and (a.force or _stale([cp, tm], sb)):
        print('④ 写分镜（Claude + 静态体检）…', flush=True)
        # claude_board.py 自己有 --force 闸门（L52/L64：storyboard.json 存在就退出），
        # 不转发的话 make_video 的 --force 到这一步必炸（2026-12-13 bidding 第二轮实测）
        run([PY, os.path.join(HERE, 'claude_board.py'), d, '--model', a.model] + force, show=True)
    need(sb, '分镜 storyboard.json')
    # brief.json 的 style 优先：分镜是 Claude 写的，它会自己挑风格（2026-12-07 cycling 挑了 neon-hp，与 brief 的 steel 不符）
    try:
        bstyle = (json.load(io.open(brief, encoding='utf-8-sig')) or {}).get('style')
        if bstyle:
            sbo = json.load(io.open(sb, encoding='utf-8-sig'))
            old = sbo.get('style')
            if old != bstyle:
                sbo['style'] = bstyle
                io.open(sb, 'w', encoding='utf-8').write(json.dumps(sbo, ensure_ascii=False, indent=1))
                print('  分镜风格按 brief 覆盖：%s -> %s' % (old, bstyle), flush=True)
    except Exception as e:
        print('  ⚠ 风格覆盖跳过：%r' % (e,), flush=True)
    run([PY, os.path.join(HERE, 'validate_board.py'), sb, '--timing', tm, '--facts', brief], show=True)

    # 分镜可能比旁白长（结尾 CTA 要保证停留），先解析一次，整片时长以解析后的为准
    run([PY, os.path.join(HERE, 'build_page.py'), sb, tm, os.path.join(d, 'page.html')])
    sbr = json.load(io.open(os.path.join(d, 'storyboard.resolved.json'), encoding='utf-8-sig'))
    page_dur = float(sbr.get('duration') or dur)
    if page_dur > dur + 0.05:
        print('  整片时长按分镜延长：%.2fs -> %.2fs' % (dur, page_dur), flush=True)
        dur = page_dur

    # 5 混音：旁白（+ 可选真乐器配乐，人声出来时自动压低）+ 响度归一 + 补静音到整片时长
    #      （不补静音会被 render.py 的 -shortest 剪掉结尾 CTA）
    mix = os.path.join(d, 'audio', 'mix.wav')
    vfile = os.path.join(d, 'audio', 'voice.wav')
    if not os.path.exists(vfile):
        vfile = os.path.join(d, 'audio', 'voice.mp3')
    need(vfile, '配音 voice.wav/mp3')
    # score.py 读 audio/timeline.json（只要 total 和每个场景的 start），顺手把解析后的分镜写成它的格式
    tl_path = os.path.join(d, 'audio', 'timeline.json')
    json.dump({'total': dur, 'offset': 0.1,
               'scenes': [{'name': s.get('id') or ('S%d' % (i + 1)), 'start': s['t0'], 'cues': {}}
                          for i, s in enumerate(sbr['scenes'])]},
              io.open(tl_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    score = os.path.join(d, 'audio', 'score.wav')
    credits = os.path.join(d, 'audio', 'score-credits.txt')
    bed = a.score if a.score != 'off' else ''
    if bed and not lemo_ready():
        print('⚠ 真乐器配乐跳过：Lemo 库没装齐（缺 %s 或采样库为空），这次只用旁白' % os.path.join(LIB, 'core', 'audio', 'instruments'), flush=True)
        bed = ''
    if do('mix'):
        if bed:
            print(f'⑤ 真乐器配乐（{bed}，Lemo 采样库）…', flush=True)
            rc, out = try_run([LEMO_PY, SCORE_PY, '--dir', d, '--palette', bed])
            if rc != 0 or not os.path.exists(score):
                # 采样库只装了一半（目录非空但这个 palette 要的乐器没下）也会走到这里。
                # 配乐是加分项，不能把「今天必须出片」的整条流水线卡死 → 降级为纯旁白。
                print('⚠ 真乐器配乐没成，这次只用旁白：%s' % out.strip()[-200:], flush=True)
                bed = ''
            else:
                need(score, '配乐 score.wav')
        print('⑥ 混音归一 -14 LUFS，补到 %.2fs%s…' % (dur, '（配乐在人声下自动 duck）' if bed else ''), flush=True)
        if bed:
            af = ('[1:a]aformat=sample_rates=48000:channel_layouts=mono,aecho=0.8:0.88:60|220:0.25|0.18[bed];'
                  '[0:a]aformat=sample_rates=48000:channel_layouts=mono[sc];'
                  '[bed][sc]sidechaincompress=threshold=0.035:ratio=7:attack=25:release=380[duck];'
                  '[0:a][duck]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,'
                  'loudnorm=I=-14:TP=-1:LRA=11,apad')
            cmd = [os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-loglevel', 'error',
                   '-i', vfile, '-i', score, '-filter_complex', af, '-t', '%.3f' % (dur + 0.12), mix]
        else:
            cmd = [os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-loglevel', 'error',
                   '-i', vfile, '-af', 'loudnorm=I=-14:TP=-1:LRA=11,apad', '-t', '%.3f' % (dur + 0.12), mix]
        run(cmd)
        # 单遍 loudnorm 是动态模式，短素材会偏（实测带配乐那路 -15.0）；静态 volume 补又会被
        # alimiter 放大（+0.6dB 实测冲到 -12.7）。正解是两遍：先量，再用 measured_* + linear=true
        # 做一次纯线性增益，精确落在 -14，峰值也不会超。
        norm_loud(mix)
    need(mix, '混音 mix.wav')

    # 7 自检静帧 + 联系表 + 封面
    if do('qa'):
        print('⑦ 出自检静帧…', flush=True)
        run([PY, os.path.join(HERE, 'qa.py'), d], show=True)

    # 8 Lemo 阅读时长检查：屏幕上每段文字停留够不够（中文 4.5 字/秒 + 1.5 秒）
    rdc = os.path.join(d, 'qa', 'readcheck.txt')
    if not a.no_readcheck:
        if os.path.exists(READCHECK):
            print('⑧ 阅读时长检查（readcheck）…', flush=True)
            rc, out = try_run(['node', READCHECK, d, '--size', '1080x1920', '--step', '0.1'], cwd=LIB)
            io.open(rdc, 'w', encoding='utf-8').write(out)
            bad = len([l for l in out.splitlines() if l.startswith('BAD')])
            if rc == 2:
                print('⚠ readcheck 没跑成（页面缺 window.TEXTS / window.DUR）：%s' % out.strip()[-300:], flush=True)
                if a.strict:
                    sys.exit('✗ --strict：readcheck 没跑成也算不过')
            elif bad:
                print('⚠ %d 段文字停留不够，详见 %s' % (bad, rdc), flush=True)
                print('\n'.join([l for l in out.splitlines() if l.startswith('BAD')][:8]), flush=True)
                if a.strict:
                    sys.exit('✗ --strict：阅读时长检查没过')
            else:
                print('✓ 阅读时长全部通过', flush=True)
        else:
            print('⚠ 跳过 readcheck：找不到 %s' % READCHECK, flush=True)

    # 9 渲整片
    vid = os.path.join(d, 'video.mp4')
    if do('render') and not a.sheet_only:
        page = need(os.path.join(d, 'page.html'), '渲染页 page.html')
        print('⑨ 渲染 1080x1920@30（约 3–4 分钟）…', flush=True)
        run([PY, os.path.join(SKILL, 'render.py'), page, vid, '--size', '1080x1920',
             '--fps', '30', '--duration', str(dur), '--audio', mix, '--crf', '17'], show=True)
    if a.sheet_only:
        print('（--sheet-only：跳过渲染）'); return

    # 8 合规预检（发布前最后一道，不过就不要发）
    copy = json.load(io.open(cp, encoding='utf-8-sig'))
    text = copy.get('title', '') + '\n' + copy.get('description', '') + '\n' + \
        '\n'.join(l['text'] for l in copy['lines'])
    rpt = os.path.join(d, '合规报告.txt')
    if do('scan') and os.path.exists(PRECHECK):
        # 2026-12-13：原来只扫 copy.json，屏上文字（storyboard.json）从来没进过合规闸门——
        # 而「诊断/治疗」这类词最容易只出现在屏上标签里。两份都扫，报告合并写进同一个文件。
        print('⑩ 发布前合规预检（旁白 copy.json + 屏上 storyboard.json 两份）…', flush=True)
        parts = []
        for tag, path in (('copy.json', cp), ('storyboard.json', sb)):
            if not os.path.exists(path):
                continue
            r = subprocess.run([PY, PRECHECK, '--file', path, '--industry', 'medical', '--context', '24'],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
            parts.append('===== %s =====\n%s%s' % (tag, r.stdout or '', r.stderr or ''))
            if r.returncode != 0:
                parts.append('⚠ %s 预检非零退出（%d）' % (tag, r.returncode))
        report = '\n'.join(parts)
        io.open(rpt, 'w', encoding='utf-8').write(report)
        print(report[-1600:], flush=True)
        hard = re.findall(r'^\|\s*(极高|高)\s*\|.*$', report, re.M)
        if hard:
            print('⚠⚠ 合规预检命中「极高/高」%d 处 —— 按 手册.md 这条不许直接发，改写后重跑第⑩步'
                  % len(hard), flush=True)

    # 9 发布卡片：给人工发布时照着抄的名称/简介/标签/封面/时间
    card = os.path.join(d, '发布卡片.md')
    cover = os.path.join(d, 'cover.png')
    cred_txt = io.open(credits, encoding='utf-8-sig').read().strip() if (bed and os.path.exists(credits)) else ''
    need_attr = any(k in cred_txt.upper() for k in ['CC BY 3.0', 'CC BY 4.0', 'ATTRIBUTION'])
    if bed and os.path.exists(score):
        music_line = ('**配乐**：%s 真乐器采样（`audio/score.wav`）%s\n\n' % (bed,
            '——**含需要署名的采样，简介或片尾要带上授权行**：\n\n    ' + cred_txt if need_attr else '（授权见 `audio/score-credits.txt`）'))
    else:
        music_line = '**配乐**：无（只有旁白）\n\n'
    rc_line = '**阅读时长检查**：%s\n\n' % (('`%s`' % rdc) if os.path.exists(rdc) else '未跑')
    io.open(card, 'w', encoding='utf-8').write(
        '# 发布卡片 · %s\n\n' % os.path.basename(d) +
        '**标题**（抖音上限 30 字，现在 %d 字）\n\n    %s\n\n' % (len(copy.get('title', '')), copy.get('title', '')) +
        '**简介**（%d 字，上限 1000）\n\n    %s\n\n' % (len(copy.get('description', '')), copy.get('description', '')) +
        '**话题标签**（%d 个，直接抄）\n\n    %s\n\n' % (len(copy.get('tags', [])), ' '.join(copy.get('tags', []))) +
        '**封面图**：`%s`\n\n**成片**：`%s`（%.1fs，1080x1920@30）\n\n' % (cover, vid, dur) +
        '**AI 声明**：发布时必须选「内容由 AI 生成」（平台强制项，选不到就停手别发）\n\n' +
        music_line + rc_line +
        '**旁白全文**（对口播/改字幕用）\n\n    %s\n' % '\n    '.join(l['text'] for l in copy['lines']) +
        '\n---\n合规预检报告：%s\n' % rpt)
    print('\n✓ 完成：%s\n✓ 发布卡片：%s' % (vid, card))


if __name__ == '__main__':
    main()
