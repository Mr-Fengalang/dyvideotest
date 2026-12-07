#!/usr/bin/env python3
"""brief.json --(Claude Code CLI)--> copy.json，然后用 skill 自带的硬校验把关。

用法:
  python claude_copy.py out/<slug>/copy/brief.json out/<slug>/copy/copy.json [--model claude-sonnet-5]
  python claude_copy.py ... --feedback out/<slug>/copy/feedback.txt     # 第二轮重写
  python claude_copy.py ... --dry                                       # 只打印提示词不调用

提示词模板在 engine/prompts/copy.md（从 charles 的 gemini-copy.md 改写：
写作规则保留，账号特有的 #Vibe知识大赏 换成通用 tag 规则，加了两性健康红线）。
输出必须是单个 JSON 对象，本脚本负责从一堆回显里抠出那个对象。
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_MD = os.environ.get('COPY_PROMPT', os.path.join(HERE, 'prompts', 'copy.md'))
DEFAULT_MODEL = os.environ.get('CLAUDE_MODEL', 'claude-sonnet-5')


def find_claude():
    for name in ('claude.cmd', 'claude.exe', 'claude'):
        p = shutil.which(name)
        if p and not p.lower().endswith('.ps1'):
            return p
    p = shutil.which('claude')
    return p


def build_prompt(brief, feedback, prev):
    raw = open(PROMPT_MD, encoding='utf-8-sig').read()
    m = re.search(r'```prompt\n(.*?)```', raw, re.S)
    if not m:
        sys.exit(f'prompt block not found in {PROMPT_MD}')
    p = m.group(1).strip()
    cps = brief.get('cps', 6.5)
    p = p.replace('每秒 6.5 个字', f'每秒 {cps:g} 个字')
    p += '\n\n任务单：\n' + json.dumps(brief, ensure_ascii=False, indent=1)
    if feedback and os.path.exists(feedback):
        p += '\n\n上一版的问题（逐条改掉，其余保持你的说法）：\n' + open(feedback, encoding='utf-8-sig').read()
        if prev and os.path.exists(prev):
            p += '\n\n上一版：\n' + open(prev, encoding='utf-8-sig').read()
    return p


def extract_json(out):
    i, j = out.find('{'), out.rfind('}')
    if i < 0 or j <= i:
        raise ValueError('模型没输出 JSON 对象：\n' + out[-1200:])
    return json.loads(out[i:j + 1])


def call_claude(prompt, model, timeout):
    exe = find_claude()
    if not exe:
        sys.exit('找不到 claude CLI（检查 PATH 里的 C:\\nvm4w\\nodejs）')
    last = ''
    # 中转站会偶发「退出码 0 但 stdout 只有个换行」的空回包（2026-12-06 实测：同一个
    # 提示词连续两次空、第三次就正常）。所以空回包在这里重试，别冒泡出去当失败处理。
    for try_no in range(1, 5):
        with tempfile.TemporaryDirectory() as cwd:      # 空目录：模型没有可读写的项目
            raw = os.path.join(cwd, 'out.txt')
            # 提示词走 stdin：Windows 上 argv 传几千字带换行的中文提示会被 claude.cmd 吞掉，
            # 它就回一句 "I'm ready to help."（2026-12-06 踩过）
            with open(raw, 'w', encoding='utf-8') as f:
                pr = subprocess.Popen([exe, '-p', '--model', model, '--output-format', 'text'],
                                      cwd=cwd, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.STDOUT,
                                      text=True, encoding='utf-8')
                try:
                    pr.communicate(input=prompt, timeout=timeout)
                except subprocess.TimeoutExpired:
                    pr.kill(); pr.communicate()
                    print(f'claude 第 {try_no} 次超时 {timeout}s，重试', file=sys.stderr)
                    continue
            out = open(raw, encoding='utf-8', errors='replace').read()
            if pr.returncode not in (0, None):
                sys.exit(f'claude failed ({pr.returncode}): {out.strip()[-600:]}')
        last = out
        if len(out.strip()) > 20:
            return out
        print(f'claude 第 {try_no} 次回包为空（{len(out)} 字符），等 8s 重试', file=sys.stderr)
        time.sleep(8)
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('brief'); ap.add_argument('out')
    ap.add_argument('--model', default=DEFAULT_MODEL)
    ap.add_argument('--feedback')
    ap.add_argument('--timeout', type=int, default=240)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    brief = json.load(open(a.brief, encoding='utf-8-sig'))
    prompt = build_prompt(brief, a.feedback, a.out)
    if a.dry:
        print(prompt)
        return
    for attempt in range(2):
        try:
            res = extract_json(call_claude(prompt, a.model, a.timeout))
            break
        except (ValueError, json.JSONDecodeError) as e:
            print(f'retry: {str(e)[:200]}', file=sys.stderr)
            if attempt:
                sys.exit(f'Claude 输出两次都不可用：{e}')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(res, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for l in res.get('lines', []):
        print(l.get('id'), l.get('text'))
    print('\n标题：' + res.get('title', ''))
    print('简介：' + res.get('description', ''))
    print('tags：' + ' '.join(res.get('tags', [])))


if __name__ == '__main__':
    main()
