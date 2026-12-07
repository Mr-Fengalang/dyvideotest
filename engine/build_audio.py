#!/usr/bin/env python3
"""整段合成一条配音 + 从 WordBoundary 事件里抠出逐句逐词时间戳（先量声音再定镜长）。

用法:
  python build_audio.py <copy.json> <timing.json>
      [--voice zh-CN-YunxiNeural] [--rate +25%] [--tail 0.8] [--no-words]

为什么整段合成：一句一句合成再拼，句间韵律是断的（每句都像重新起头）。
一次合成整篇，edge-tts 会回一批 WordBoundary，绝对偏移就是最终音频上的时间轴
（rate 在合成时生效，所以偏移天然已经按加速后的时长排好，不用再做缩放换算）。

timing.json:
{
 "voice","rate","total","cps",
 "lines":[{"id","text","start","end","max_sec","over","words":[{"w","start","end"}]}]
}
"""
import argparse, asyncio, io, json, os, re, subprocess, sys

FFPROBE = os.environ.get('FFPROBE', r'D:\dsh\dy\bin\ffprobe.exe')
if not os.path.exists(FFPROBE):
    FFPROBE = 'ffprobe'

PUNCT = re.compile(r'[\s，。：；！？、,.:;!?\-—…·「」『』（）()《》“”‘’\'"0-9%．]')


def norm(s):
    """只留汉字和字母，用来把 WordBoundary 的词序列对回原文句子"""
    return re.sub(r'[^0-9a-zA-Z\u4e00-\u9fff]', '', s)


async def synth_one(text, voice, rate, out):
    """整篇一次合成（句间韵律不断），顺带收 edge-tts 的边界事件。

    edge-tts 7.4.2 的中文音色只发 SentenceBoundary（一句一个，正好对上我们的行），
    个别音色/版本才发 WordBoundary。两种都收，优先用句边界定行，词边界只用来做逐字点亮。
    """
    import edge_tts
    ev = []
    com = edge_tts.Communicate(text, voice, rate=rate)
    with open(out, 'wb') as f:
        async for chunk in com.stream():
            if chunk['type'] == 'audio':
                f.write(chunk['data'])
            elif chunk['type'] in ('WordBoundary', 'SentenceBoundary'):
                # offset/duration 单位是 100 纳秒
                ev.append({'kind': chunk['type'], 'text': chunk['text'],
                           'start': round(chunk['offset'] / 1e7, 3),
                           'end': round((chunk['offset'] + chunk['duration']) / 1e7, 3)})
    return ev


def dur(path):
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'default=nw=1:nk=1', path], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f'ffprobe failed on {path}: {r.stderr.strip()[:200]}')
    return float(r.stdout.strip())


def pseudo_words(text, start, end):
    """没有词边界时，按字符数把这一句的时间均分给 2 字左右的小块，字幕照样能跟着走。
    标点不单独成块，贴在前一块尾巴上——否则中文字幕会在词中间换行（「减轻脑电/记录证实了」）。"""
    toks = []
    for m in re.finditer(r'[0-9a-zA-Z%.\-]+|[\u4e00-\u9fff]{1,2}|.', text):
        g = m.group(0)
        if PUNCT.fullmatch(g):
            if toks:
                toks[-1] += g
            continue
        toks.append(g)
    if not toks:
        return []
    span, per = max(0.05, end - start), sum(len(t) for t in toks)
    ws, t = [], start
    for tk in toks:
        d = span * len(tk) / per
        ws.append({'w': tk, 'start': round(t, 3), 'end': round(t + d, 3)})
        t += d
    return ws


def assign_lines(lines, ev, total):
    sent = [e for e in ev if e['kind'] == 'SentenceBoundary']
    wordy = [e for e in ev if e['kind'] == 'WordBoundary']
    if len(sent) == len(lines):
        for l, e in zip(lines, sent):
            l['start'], l['end'] = e['start'], e['end']
    elif wordy:
        assign_words(lines, wordy)                       # 老行为：词边界对回原文
    else:
        # 边界数对不上（音色不听话）：按字数比例摊，末尾留 0.25 停顿
        chars = [max(1, len(norm(l['text']))) for l in lines]
        gap, t = 0.25, 0.1
        avail = max(1.0, total - gap * len(lines))
        for l, c in zip(lines, chars):
            d = avail * c / sum(chars)
            l['start'], l['end'] = round(t, 3), round(t + d, 3)
            t += d + gap
    for l in lines:
        l['start'], l['end'] = round(l['start'], 3), round(l['end'], 3)
        if wordy:
            per = {}
            for w in wordy:
                per.setdefault(w.get('line', ''), []).append({'w': w['w'], 'start': w['start'], 'end': w['end']})
            l['words'] = per.get(l['id'], []) or pseudo_words(l['text'], l['start'], l['end'])
        else:
            l['words'] = pseudo_words(l['text'], l['start'], l['end'])


def assign_words(lines, words):
    """按字符数把词顺序分配到各句；对不齐时按字数比例兜底（不让一句抢下一句的字）"""
    li, used = 0, ''
    for w in words:
        target = norm(lines[li]['text']) if li < len(lines) else ''
        used += norm(w['text'] if 'text' in w else w['w'])
        w['line'] = lines[li]['id']
        if target and len(used) >= len(target):
            if li + 1 < len(lines):
                li += 1
                used = ''
    per = {}
    for w in words:
        per.setdefault(w['line'], []).append({'w': w.get('text', w.get('w')),
                                              'start': w['start'], 'end': w['end']})
    for l in lines:
        ws = per.get(l['id'], [])
        if ws:
            l['start'], l['end'] = ws[0]['start'], ws[-1]['end']
        else:
            l['start'], l['end'] = None, None
    t = 0.0
    for l in lines:
        if l['start'] is None:
            d = max(0.6, len(norm(l['text'])) / 4.7)
            l['start'], l['end'] = round(t, 3), round(t + d, 3)
        t = l['end'] + 0.25


def lemo_lib():
    lib = os.environ.get('LEMO_OPUSCAR_HOME') or os.path.join(os.path.expanduser('~'), 'lemo-opuscar')
    return lib if os.path.isdir(lib) else None


def synth_kokoro(lines, voice, speed, outdir, gap=0.22):
    """Lemo 的 Kokoro 离线合成：每行一个 wav + dur.json，再拼成一条整轨。

    比 edge-tts 好的地方：每行时长是**量出来的**，不用猜句子边界，也没有 403 风险；
    差的地方：没有词级时间戳（逐字点亮交给 pseudo_words），音色偏平。
    返回 (音频路径, [(id, 秒数)])。
    """
    lib = lemo_lib()
    if not lib:
        sys.exit('找不到 Lemo-Opuscar 库（设 LEMO_OPUSCAR_HOME，或先跑 setup.ps1）')
    tts = os.path.join(lib, 'core', 'tts', 'tts.py')
    for c in (os.path.join(lib, '.venv', 'Scripts', 'python.exe'),
              os.path.join(lib, '.venv', 'bin', 'python')):
        if os.path.exists(c):
            py = c
            break
    else:
        sys.exit('Lemo 库的 .venv 还没装：跑 sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice')
    work = os.path.join(outdir, 'kokoro')
    os.makedirs(work, exist_ok=True)
    spec = [dict(id=l['id'], text=l['text'], voice=voice, lang='cmn', speed=speed) for l in lines]
    lj = os.path.join(work, 'lines.json')
    with io.open(lj, 'w', encoding='utf-8') as f:
        f.write(json.dumps(spec, ensure_ascii=False, indent=1))
    r = subprocess.run([py, tts, lj, work], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 or not os.path.exists(os.path.join(work, 'dur.json')):
        sys.exit('Kokoro 合成失败：%s' % ((r.stderr or r.stdout).strip()[-500:]))
    durs = json.load(io.open(os.path.join(work, 'dur.json'), encoding='utf-8-sig'))
    # 行间补一点静音：tts.py 把首尾静音都裁了，直接拼会一句咬一句
    sil = os.path.join(work, 'gap.wav')
    if not os.path.exists(sil):
        subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-v', 'error', '-f', 'lavfi',
                        '-i', 'anullsrc=r=24000:cl=mono', '-t', str(gap), sil], check=True)
    lst = os.path.join(work, 'list.txt')
    with io.open(lst, 'w', encoding='utf-8') as f:
        for i, l in enumerate(lines):
            w = os.path.join(work, '%s.wav' % l['id'])
            if not os.path.exists(w):
                sys.exit('Kokoro 没产出 %s' % w)
            f.write("file '%s'\n" % w.replace('\\', '/'))
            if i < len(lines) - 1:
                f.write("file '%s'\n" % sil.replace('\\', '/'))
    wav = os.path.join(outdir, 'voice.wav')
    subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-v', 'error', '-f', 'concat', '-safe', '0',
                    '-i', lst, '-c:a', 'pcm_s16le', wav], check=True)
    return wav, [(l['id'], float(durs[l['id']])) for l in lines]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('copy'); ap.add_argument('out')
    ap.add_argument('--backend', default=os.environ.get('TTS_BACKEND', 'edge'), choices=['edge', 'kokoro'])
    ap.add_argument('--voice', default=None)
    ap.add_argument('--rate', default=os.environ.get('TTS_RATE', '+25%'))
    ap.add_argument('--tail', type=float, default=0.8)
    ap.add_argument('--audio', help='音频输出路径（默认与 timing.json 同目录 voice.mp3 / voice.wav）')
    a = ap.parse_args()

    cp = json.load(open(a.copy, encoding='utf-8-sig'))
    lines = [dict(id=l['id'], text=l['text'], max_sec=(l.get('slot') or {}).get('max_sec') or l.get('max_sec'))
             for l in cp['lines']]
    outdir = os.path.dirname(os.path.abspath(a.out))
    os.makedirs(outdir, exist_ok=True)

    if a.backend == 'kokoro':
        voice = a.voice or os.environ.get('KOKORO_VOICE', 'zm_yunxi')
        speed = round(1.0 + float(a.rate.rstrip('%')) / 100.0, 2)
        mp3, spans = synth_kokoro(lines, voice, speed, outdir)
        t = 0.1
        st = {}
        for lid, d in spans:
            st[lid] = (round(t, 3), round(t + d, 3))
            t += d + 0.22
        for l in lines:
            l['start'], l['end'] = st[l['id']]
            l['words'] = pseudo_words(l['text'], l['start'], l['end'])
        total = dur(mp3)
        meta = {'voice': 'kokoro:' + voice, 'rate': '%d%%' % int((speed - 1) * 100)}
    else:
        voice = a.voice or os.environ.get('TTS_VOICE', 'zh-CN-YunxiNeural')
        mp3 = a.audio or os.path.join(outdir, 'voice.mp3')
        text = '\n'.join(l['text'] for l in lines)
        ev = asyncio.run(synth_one(text, voice, a.rate, mp3))
        total = dur(mp3)
        if not ev:
            print('警告：这个音色一个边界事件都没发，全部按字数比例估算', file=sys.stderr)
        assign_lines(lines, ev, total)
        meta = {'voice': voice, 'rate': a.rate}

    for l in lines:
        l['over'] = bool(l['max_sec'] and (l['end'] - l['start']) > l['max_sec'] * 1.10)
        l['dur'] = round(l['end'] - l['start'], 3)
    chars = sum(len(norm(l['text'])) for l in lines)
    doc = dict(meta)
    doc.update({'backend': a.backend, 'total': round(total, 3),
                'cps': round(chars / max(1.0, total), 2),
                'audio': os.path.basename(mp3), 'tail': a.tail,
                'duration': round(total + a.tail, 3),
                'lines': lines})
    json.dump(doc, io.open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    for l in lines:
        flag = f"   [超槽位 {l['dur']:.1f}/{l['max_sec']:.1f}]" if l['over'] else ''
        print(f"{l['id']} {l['start']:6.2f}–{l['end']:6.2f} ({l['dur']:4.2f}s) {l['text']}{flag}")
    print(f"\naudio={os.path.basename(mp3)} total={total:.2f}s  视频时长={total + a.tail:.2f}s  cps={doc['cps']}")
    if any(l['over'] for l in lines):
        print('注意：有句子超出槽位——改文案（删字），不要拉长镜头硬凑', file=sys.stderr)


if __name__ == '__main__':
    main()
