#!/usr/bin/env python3
"""旁白 + 精确时间 + 事实清单 -> storyboard.json（Claude 写分镜，脚本把关）。

用法:
  python claude_board.py out/<slug> [--model claude-sonnet-5] [--force] [--dry]
需要 out/<slug>/copy/copy.json、out/<slug>/copy/brief.json、out/<slug>/audio/timing.json 都在。
分镜过不了 validate_board 就带着错误清单重写一次，还不过就退出码 1（不产出半成品）。
"""
import argparse, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from claude_copy import call_claude, extract_json          # noqa: E402
from validate_board import check                           # noqa: E402


def prompt_text():
    md = io.open(os.path.join(HERE, 'prompts', 'board.md'), encoding='utf-8-sig').read()
    m = re.search(r'```prompt\n(.*?)```', md, re.S)
    return m.group(1)


def data_block(copy, timing, brief):
    L = {l['id']: l for l in timing['lines']}
    rows = []
    for l in copy['lines']:
        t = L.get(l['id'], {})
        rows.append(f"{l['id']}  [{t.get('start', 0):.2f}s – {t.get('end', 0):.2f}s]  {l['text']}")
    facts = '\n'.join(
        f"- {f.get('claim', '')}  ｜依据：{f.get('source', f.get('url', ''))}" for f in brief.get('facts', []))
    return ('\n\n## 本片数据\n\n### 旁白逐句（时间就是配音实测时间，别改）\n' + '\n'.join(rows) +
             f'\n\n全片时长 {timing.get("duration", timing.get("total"))}s，共 {len(copy["lines"])} 句。\n' +
             '\n### 事实清单 facts（屏上数字只能从这里来）\n' + (facts or '（无）') +
             '\n\n### 标题（hook 场景可以借它的关键词）\n' + copy.get('title', '') +
             '\n\n现在输出 storyboard.json，只输出 JSON。')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--model', default=os.environ.get('CLAUDE_BOARD_MODEL', 'claude-sonnet-5'))
    ap.add_argument('--timeout', type=int, default=420)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    copy = json.load(io.open(os.path.join(d, 'copy', 'copy.json'), encoding='utf-8-sig'))
    brief = json.load(io.open(os.path.join(d, 'copy', 'brief.json'), encoding='utf-8-sig'))
    tp = os.path.join(d, 'audio', 'timing.json')
    if not os.path.exists(tp):
        sys.exit('先跑 build_audio.py 生成 audio/timing.json（分镜要按实测时间切）')
    timing = json.load(io.open(tp, encoding='utf-8-sig'))
    out = os.path.join(d, 'storyboard.json')
    if os.path.exists(out) and not a.force:
        sys.exit(f'{out} 已存在，要重写加 --force')

    base = prompt_text() + data_block(copy, timing, brief)
    prompt = base
    errs = ['（还没生成）']
    for attempt in (1, 2):
        print(f'— 第 {attempt} 轮写分镜（{a.model}）…', flush=True)
        raw = call_claude(prompt, a.model, a.timeout)
        if raw is None:
            print('Claude 调用失败'); continue
        sb = extract_json(raw)
        if sb is None:
            errs = ['输出里找不到合法 JSON，请只输出 JSON 对象，不要任何前后说明']
            print('✗ ' + errs[0])
        else:
            errs = check(sb, timing['lines'], brief.get('facts'))
            if not errs:
                if a.dry:
                    print(json.dumps(sb, ensure_ascii=False, indent=1))
                else:
                    json.dump(sb, io.open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    print(f'✓ {out}  {len(sb["scenes"])} 个场景')
                sys.exit(0)
            print('✗ 分镜体检 %d 条问题：' % len(errs))
            for e in errs:
                print('  - ' + e)
        prompt = base + '\n\n## 上一版被打回，这些问题必须改掉\n' + \
            '\n'.join('- ' + e for e in errs) + '\n\n重新输出完整 storyboard.json，只输出 JSON。'
    print('\n两轮都没过，未写出文件。人工改分镜：' + out)
    sys.exit(1)


if __name__ == '__main__':
    main()
