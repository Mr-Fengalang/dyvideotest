"""一次性体检 Lemo 采样器：哪个乐器能 load、load 多久、渲染一小段要多久。
用法: cd ~/lemo-opuscar && timeout 180 .venv/bin/python /d/dsh/dy/engine/probe_sampler.py
"""
import os
import sys
import time

LIB = os.environ.get('LEMO_OPUSCAR_HOME', os.path.expanduser('~/lemo-opuscar'))
sys.path.insert(0, LIB)
t = time.time()
from core.audio import sampler as S          # noqa: E402
print('import sampler %.2fs' % (time.time() - t), flush=True)

NAMES = ['marimba', 'cello_pizz', 'glockenspiel', 'piano', 'upright', 'jazz_bass',
         'contrabass_pizz', 'erhu', 'flute', 'guitar_nylon', 'harp', 'shaker', 'timpani']
ok = []
for n in NAMES:
    t = time.time()
    try:
        S.load(n)
        print('OK   %-16s %.2fs' % (n, time.time() - t), flush=True)
        ok.append(n)
    except Exception as e:
        print('--   %-16s %.2fs %s %s' % (n, time.time() - t, type(e).__name__, str(e)[:60]), flush=True)

if ok:
    t = time.time()
    try:
        y = S.render([(0.0, ok[0], 60, 0.5, 0.9)]) if hasattr(S, 'render') else None
        print('render ->', type(y), '%.2fs' % (time.time() - t), flush=True)
    except Exception as e:
        print('render 失败 %s: %s' % (type(e).__name__, str(e)[:200]), '%.2fs' % (time.time() - t), flush=True)
    print('dir(S):', [x for x in dir(S) if not x.startswith('_')][:40], flush=True)
