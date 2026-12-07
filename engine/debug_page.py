#!/usr/bin/env python3
"""在真实页面里跑一遍引擎，打印场景状态 / 关键 DOM / 控制台报错。
用法: python debug_page.py <page.html> [时间点...]
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

url = pathlib.Path(sys.argv[1]).resolve().as_uri()
times = [float(x) for x in sys.argv[2:]] or [1.2, 3.0, 5.5, 8.0, 10.5, 13.0]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": 540, "height": 960})
    pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e).splitlines()[0]))
    pg.on("console", lambda m: errs.append(m.type.upper() + " " + m.text) if m.type in ("error", "warning") else None)
    pg.goto(url); pg.wait_for_function("window.ready===true", timeout=60000)
    for t in times:
        out = pg.evaluate("""(t) => {
          window.render(t);
          const vis = [...document.querySelectorAll('.scene')].filter(s => s.style.opacity > 0.01)
                        .map(s => s.dataset.kind || s.id);
          const num = document.querySelector('.bigshot-num, [data-role=num]');
          const cv = [...document.querySelectorAll('canvas')].map(c => {
            const x = c.getContext('2d');
            const d = x.getImageData(0, 0, c.width, c.height).data;
            let nz = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 8) nz++;
            return {w: c.width, h: c.height, css: c.style.width + 'x' + c.style.height,
                    op: getComputedStyle(c.parentElement).opacity, painted: nz,
                    disp: getComputedStyle(c).display};
          });
          return {t, vis, num: num && num.textContent, cv,
                  scenes: SB.scenes.map(s => s.id + ':' + s.type + ':' + s.t0 + '-' + s.t1)};
        }""", t)
        print(f"t={out['t']}  visible={out['vis']}  canvas={out['cv']}")
    print("scenes:", pg.evaluate("SB.scenes.map(s=>s.id+'/'+s.type)"))
    b.close()
print("--- 控制台 ---")
for e in errs[:25]:
    print(" ", e)
if not errs:
    print("  (无报错)")
