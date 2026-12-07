# -*- coding: utf-8 -*-
"""把 readcheck 判「停留不够」的屏上短标签改短（只改 storyboard.json 里的字符串，不动时间轴）。

用法： python engine/shrink_labels.py            # 应用内置的对照表
读中文 JSON 一律 utf-8-sig，写回不带 BOM。
"""
import io
import json
import os
import sys

OUT = os.environ.get('DOUYIN_WORKDIR') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')

# slug -> {旧文本: 新文本}（新文本按 need = 字数*0.222 + 1.5 反推，留 0.3s 余量）
FIX = {
    'hpv': {
        '身体免疫系统会清除': '免疫系统清除',
        '男性和 30 岁以下女性无获批筛查手段': '男性无获批筛查手段',
    },
    'flood': {
        '预测准确率的真相': '准确率真相',
        '30 对夫妇 · 唤醒强度与满意度负相关': '30对夫妇的负相关',
        '调节不回来的那组后来更容易解体': '调节不回的更容易解体',
    },
    'heat': {
        '并腿坐 11 分钟就破 1℃': '并腿11分钟破1℃',
    },
    'sleep': {
        '部分睡眠剥夺 SMD -0.22 不显著': '部分剥夺 SMD -0.22',
    },
    'contra': {
        '2018 系统综述翻了 53 项，一项都没有': '53项研究，0项高质量',
    },
}


def walk(node, rep, hits):
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if isinstance(v, str) and v in rep:
                node[k] = rep[v]
                hits.append('%s -> %s' % (v, node[k]))
            else:
                walk(v, rep, hits)
    elif isinstance(node, list):
        for v in node:
            walk(v, rep, hits)


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    n = 0
    for slug, rep in FIX.items():
        p = os.path.join(OUT, slug, 'storyboard.json')
        if not os.path.exists(p):
            print('跳过 %s：没有 %s' % (slug, p))
            continue
        sb = json.load(io.open(p, encoding='utf-8-sig'))
        hits = []
        walk(sb, rep, hits)
        if not hits:
            print('%s：没找到要改的文本（可能已经改过了）' % slug)
            continue
        with io.open(p, 'w', encoding='utf-8') as f:
            json.dump(sb, f, ensure_ascii=False, indent=1)
        n += len(hits)
        print('%s：改了 %d 处' % (slug, len(hits)))
        for h in hits:
            print('   ' + h)
    print('共 %d 处。下一步：这些片子要重渲（build_page + render）。' % n)


if __name__ == '__main__':
    main()
