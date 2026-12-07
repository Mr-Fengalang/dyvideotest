/* 引擎：把 storyboard.json 渲染成 window.render(t)。
   规则（照 charles-video-maker/references/craft-rules.md）：
   - 画面必须是 t 的纯函数：不用 CSS transition/animation，不用 Math.random（用 rnd(seed)）
   - 每个场景 build() 只在启动时建 DOM，render(t) 只改 style
   - 一屏一句主标题（≤10 字）+ 一行注释（≤16 字），旁白字幕单独一条带 */

/* ---------- 工具 ---------- */
function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
function lerp(a, b, x) { return a + (b - a) * x; }
function smooth(x) { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }
function ease(x) { x = clamp(x, 0, 1); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
function outCubic(x) { x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); }
function spring(x, w, z) {            // 闭式解，可任意顺序单帧渲染
  x = Math.max(0, x); w = w || 15; z = z === undefined ? 0.72 : z;
  var wd = w * Math.sqrt(Math.max(1e-6, 1 - z * z));
  return 1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + (z * w / wd) * Math.sin(wd * x));
}
function rnd(seed) {                  // 确定性伪随机
  var s = (seed * 2654435761) % 4294967296;
  return function () { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
}
function E(tag, css, parent) {
  var d = document.createElement(tag);
  if (css) d.style.cssText = css;
  (parent || document.getElementById('scenes')).appendChild(d);
  return d;
}
function hexa(h, a) {
  var r = parseInt(h.slice(1, 3), 16), g = parseInt(h.slice(3, 5), 16), b = parseInt(h.slice(5, 7), 16);
  return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
}
function fmtNum(v, dec) {
  if (dec === undefined) dec = (v >= 100 || v % 1 === 0) ? 0 : 1;
  return v.toFixed(dec);
}

/* ---------- 配色（对应 styles/ 目录的几种风格） ---------- */
var PALETTES = {
  'midnight-grid': { bg: '#0A1120', bg2: '#0E1A30', fg: '#EAF2FF', dim: '#7C93B8', accent: '#4C8DFF', accent2: '#7FE7FF', warn: '#FF6B6B', card: '#13203A', motif: 'grid' },
  'gold-dust':     { bg: '#0D0A06', bg2: '#171007', fg: '#FFF6E4', dim: '#A08A63', accent: '#E8B84B', accent2: '#FFE9A8', warn: '#FF7A4D', card: '#1C1409', motif: 'dust' },
  'data-folk':     { bg: '#101418', bg2: '#171E24', fg: '#F2F6F9', dim: '#7E8C99', accent: '#FF6B4A', accent2: '#5AD1B0', warn: '#FFC24B', card: '#1A2229', motif: 'dots' },
  'steel':         { bg: '#EBEEF2', bg2: '#DFE4EA', fg: '#141A22', dim: '#5C6875', accent: '#1F5FD6', accent2: '#0E8F73', warn: '#C8382F', card: '#FFFFFF', motif: 'rule' },
  'neon-hp':       { bg: '#08080F', bg2: '#101020', fg: '#F4F6FF', dim: '#7A7FA8', accent: '#FF3B6B', accent2: '#00E5A0', warn: '#FFD166', card: '#131327', motif: 'scan' }
};

/* ---------- 背景 ---------- */
var BG = null;
function buildBg(P) {
  var st = document.getElementById('stage');
  st.style.background = P.bg;
  var c = E('canvas', 'position:absolute;inset:0;width:1080px;height:1920px', document.getElementById('bg'));
  c.width = 1080; c.height = 1920;
  BG = { c: c, x: c.getContext('2d'), P: P };
}
function drawBg(t, energy) {
  if (!BG) return;
  var x = BG.x, P = BG.P, W = 1080, H = 1920;
  x.clearRect(0, 0, W, H);
  var g = x.createLinearGradient(0, 0, W * 0.35, H);
  g.addColorStop(0, P.bg2); g.addColorStop(1, P.bg);
  x.fillStyle = g; x.fillRect(0, 0, W, H);
  var i, r, px, py;
  if (P.motif === 'grid') {
    x.strokeStyle = hexa(P.fg, 0.05); x.lineWidth = 1;
    for (i = 0; i < 15; i++) { var yy = (i * 140 + (t * 12) % 140); x.beginPath(); x.moveTo(0, yy); x.lineTo(W, yy); x.stroke(); }
    for (i = 0; i < 9; i++) { x.beginPath(); x.moveTo(i * 140, 0); x.lineTo(i * 140, H); x.stroke(); }
    x.fillStyle = hexa(P.accent, 0.10 + 0.06 * energy);
    for (i = 0; i < 60; i++) { r = rnd(i + 7); px = r() * W; py = (r() * H + t * 26) % H; x.fillRect(px, py, 4, 4); }
  } else if (P.motif === 'dots') {
    x.fillStyle = hexa(P.fg, 0.07);
    for (i = 0; i < 260; i++) { r = rnd(i + 3); px = r() * W; py = r() * H; var rad = 1.5 + r() * 3.5; x.beginPath(); x.arc(px, (py + t * (8 + rad * 4)) % H, rad, 0, 6.2832); x.fill(); }
  } else if (P.motif === 'dust') {
    for (i = 0; i < 130; i++) { r = rnd(i + 11); px = (r() * W + Math.sin(t * 0.4 + i) * 26) % W; py = (r() * H - t * (12 + r() * 20)) % H; if (py < 0) py += H; x.fillStyle = hexa(P.accent, 0.05 + r() * 0.16); x.beginPath(); x.arc(px, py, 1 + r() * 4, 0, 6.2832); x.fill(); }
  } else if (P.motif === 'rule') {
    x.strokeStyle = hexa(P.fg, 0.06); x.lineWidth = 2;
    for (i = 0; i < 12; i++) { var yy2 = 120 + i * 150; x.beginPath(); x.moveTo(0, yy2); x.lineTo(W, yy2); x.stroke(); }
    x.fillStyle = hexa(P.accent, 0.07);
    for (i = 0; i < 5; i++) { x.fillRect(0, (i * 420 + t * 40) % H, W, 90); }
  } else { // scan
    x.strokeStyle = hexa(P.accent, 0.07); x.lineWidth = 2;
    for (i = 0; i < 40; i++) { var yy3 = (i * 52 + t * 30) % H; x.beginPath(); x.moveTo(0, yy3); x.lineTo(W, yy3); x.stroke(); }
    x.fillStyle = hexa(P.accent2, 0.10 + 0.08 * energy); x.fillRect(0, (t * 90) % H, W, 3);
  }
  var vg = x.createRadialGradient(W / 2, H * 0.42, H * 0.18, W / 2, H * 0.5, H * 0.78);
  vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, P.motif === 'rule' ? 'rgba(255,255,255,0.55)' : 'rgba(0,0,0,0.55)');
  x.fillStyle = vg; x.fillRect(0, 0, W, H);
}

/* ---------- 场景通用容器 ---------- */
var REG = {};
function sceneBox(cfg, parent) {
  var box = E('div', 'position:absolute;left:0;top:0;width:1080px;height:1920px;', parent);
  return box;
}
function head(box, cfg, P, size) {
  var out = [];
  if (cfg.title) {
    var h = E('div', 'position:absolute;left:84px;right:84px;top:' + (cfg.ty || 330) + 'px;font-size:' + (size || 96) +
      'px;font-weight:800;line-height:1.18;letter-spacing:-0.01em;color:' + P.fg + ';', box);
    h.textContent = cfg.title; out.push({ el: h, kind: 'title' });
  }
  if (cfg.sub) {
    var s = E('div', 'position:absolute;left:84px;right:84px;top:' + ((cfg.ty || 330) + (size ? size * 1.35 : 130)) +
      'px;font-size:40px;font-weight:500;color:' + P.dim + ';line-height:1.4;', box);
    s.textContent = cfg.sub; out.push({ el: s, kind: 'sub' });
  }
  return out;
}

/* ---------- 1. hook：大字钩子 ---------- */
REG.hook = {
  build: function (box, cfg, P) {
    var lines = cfg.lines || [cfg.title];
    var n = E('div', 'position:absolute;left:76px;right:76px;top:' + (cfg.ty || 520) + 'px;', box);
    var rows = [];
    lines.forEach(function (ln, i) {
      var row = E('div', 'overflow:hidden;margin-bottom:14px;', n);
      var inner = E('div', 'display:flex;flex-wrap:wrap;align-items:baseline;gap:0 6px;', row);
      var words = String(ln).split('');
      var chars = [];
      words.forEach(function (ch, j) {
        var em = (cfg.emphasis || []).indexOf(ch) >= 0;
        var sp = E('span', 'font-size:' + (cfg.size || 128) + 'px;font-weight:900;line-height:1.16;color:' +
          (em ? P.accent : P.fg) + ';display:inline-block;' + (em ? 'text-shadow:0 6px 26px ' + hexa(P.accent, 0.30) + ';' : ''), inner);
        sp.textContent = ch; chars.push({ el: sp, em: em, i: chars.length, row: i });
      });
      rows.push({ mask: row, chars: chars });
    });
    var badge = null;
    if (cfg.badge) {
      badge = E('div', 'position:absolute;left:76px;top:' + ((cfg.ty || 520) - 96) + 'px;font-size:34px;letter-spacing:.2em;font-weight:700;color:' + P.dim + ';opacity:0;', box);
      badge.textContent = cfg.badge;
    }
    var noteEl = null;
    if (cfg.note) {
      noteEl = E('div', 'position:absolute;left:84px;right:84px;top:' + ((cfg.ty || 520) + (cfg.size || 128) * ((cfg.lines || [1]).length * 1.3) + 40) + 'px;font-size:42px;color:' + P.dim + ';line-height:1.45;opacity:0;', box);
      noteEl.textContent = cfg.note;
    }
    return { rows: rows, badge: badge, noteEl: noteEl };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    (nd.rows || []).forEach(function (r, ri) {
      var p = clamp((l * dur - ri * 0.42) / 0.62, 0, 1);
      var e = outCubic(p);
      r.mask.style.transform = 'translateY(' + lerp(120, 0, e) + 'px)';
      r.chars.forEach(function (c) {
        var cp = clamp((l * dur - ri * 0.42 - 0.10 - c.i * 0.028) / 0.42, 0, 1);
        c.el.style.opacity = cp;
        c.el.style.transform = 'translateY(' + lerp(46, 0, outCubic(cp)) + 'px) scale(' + lerp(0.86, 1, spring(l * dur - c.i * 0.028 - ri * 0.42, 12, 0.9)) + ')';
      });
    });
    if (nd.badge) { nd.badge.style.opacity = clamp(l * dur / 0.4, 0, 1); }
    if (nd.noteEl) { nd.noteEl.style.opacity = clamp((l * dur - 0.5) / 0.4, 0, 1); }
  }
};

/* ---------- 2. bigshot：单个大数字 ---------- */
REG.bigshot = {
  build: function (box, cfg, P) {
    var wrap = E('div', 'position:absolute;left:60px;right:60px;top:' + (cfg.ty || 560) + 'px;text-align:center;', box);
    var num = E('div', 'font-size:' + (cfg.size || 320) + 'px;font-weight:900;line-height:1;color:' + P.accent +
      ';letter-spacing:-0.04em;', wrap);
    var val = E('span', '', num); val.textContent = '0';
    var unit = E('div', 'display:inline-block;font-size:' + ((cfg.size || 320) * 0.34) + 'px;font-weight:800;color:' + P.accent2 + ';margin-left:10px;', num);
    var lab = E('div', 'margin-top:38px;font-size:66px;font-weight:800;color:' + P.fg + ';', wrap);
    lab.textContent = cfg.label || '';
    var sub = E('div', 'margin-top:22px;font-size:38px;color:' + P.dim + ';line-height:1.45;padding:0 40px;', wrap);
    sub.textContent = cfg.sub || '';
    var ring = E('div', 'position:absolute;left:50%;top:' + (cfg.ty || 560) + 'px;width:640px;height:640px;margin-left:-320px;margin-top:-60px;border-radius:50%;border:3px solid ' + hexa(P.accent, 0.25) + ';', box);
    return { val: val, unit: unit, lab: lab, sub: sub, ring: ring, wrap: wrap };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var p = clamp(l * dur / (cfg.fill || 1.1), 0, 1);
    var e = ease(p);
    var from = cfg.from === undefined ? 0 : cfg.from;
    nd.val.textContent = fmtNum(lerp(from, cfg.value, e), cfg.dec);
    nd.unit.textContent = cfg.unit || '';
    var s = spring(l * dur, 11, 0.86);
    nd.wrap.style.transform = 'scale(' + lerp(0.82, 1, s) + ')';
    nd.wrap.style.opacity = clamp(l * dur / 0.25, 0, 1);
    nd.ring.style.transform = 'scale(' + lerp(0.6, 1, outCubic(p)) + ')';
    nd.ring.style.opacity = lerp(0.9, 0.18, p);
  }
};

/* ---------- 3. list / chips：条目 ---------- */
REG.list = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 560;
    var items = (cfg.items || []).map(function (it, i) {
      var row = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 + i * (cfg.pitch || 168)) + 'px;height:' + ((cfg.pitch || 168) - 30) + 'px;display:flex;align-items:center;gap:26px;background:' + P.card + ';border-radius:26px;border:2px solid ' + hexa(P.fg, 0.08) + ';padding:0 34px;', box);
      var k = E('div', 'font-size:' + (cfg.size || 60) + 'px;font-weight:700;color:' + P.fg + ';flex:1;', row);
      k.textContent = it.k !== undefined ? it.k : it;
      var v = null;
      if (it.v !== undefined) { v = E('div', 'font-size:' + (cfg.size || 60) * 0.8 + 'px;font-weight:800;color:' + P.accent + ';min-width:170px;text-align:right;', row); v.textContent = it.v; }
      var tag = null;
      if (it.tag) { tag = E('div', 'font-size:32px;font-weight:700;color:' + P.bg + ';background:' + (it.tag_color || P.accent2) + ';padding:8px 20px;border-radius:999px;', row); tag.textContent = it.tag; }
      var bar = E('div', 'position:absolute;left:0;bottom:0;height:6px;width:0;background:' + P.accent + ';border-radius:6px;', row);
      return { row: row, bar: bar, i: i, it: it };
    });
    return { items: items };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    nd.items.forEach(function (r) {
      var p = clamp((l * dur - 0.12 - r.i * 0.16) / 0.5, 0, 1);
      r.row.style.opacity = p;
      r.row.style.transform = 'translateX(' + lerp(-70, 0, outCubic(p)) + 'px)';
      var bv = r.it.bar === undefined ? 0 : r.it.bar;
      r.bar.style.width = (bv * smooth(clamp((l * dur - 0.3 - r.i * 0.16) / 0.7, 0, 1))) + '%';
    });
  }
};
REG.chips = {
  build: function (box, cfg, P) {
    var n = (cfg.items || []).length;
    var h = cfg.h || 300, w = Math.floor((1080 - 168 - (n - 1) * 28) / Math.max(1, n));
    var y0 = cfg.ty || 640;
    var chips = (cfg.items || []).map(function (it, i) {
      var on = it.state === 'on', half = it.state === 'half';
      var c = E('div', 'position:absolute;left:' + (84 + i * (w + 28)) + 'px;top:' + y0 + 'px;width:' + w + 'px;height:' + h +
        'px;border-radius:30px;background:' + (on ? hexa(P.accent, 0.16) : P.card) + ';border:3px solid ' +
        (on ? P.accent : half ? hexa(P.accent, 0.45) : hexa(P.fg, 0.10)) + ';display:flex;flex-direction:column;justify-content:center;align-items:center;gap:20px;padding:0 16px;text-align:center;', box);
      var k = E('div', 'font-size:52px;font-weight:800;color:' + (on ? P.fg : P.dim) + ';line-height:1.3;', c); k.textContent = it.k;
      var m = E('div', 'font-size:34px;font-weight:700;color:' + (on ? P.accent2 : P.dim) + ';', c); m.textContent = it.m || '';
      var dot = E('div', 'width:26px;height:26px;border-radius:50%;background:' + (on ? P.accent : half ? hexa(P.accent, 0.5) : hexa(P.fg, 0.18)) + ';', c);
      return { c: c, i: i, dot: dot };
    });
    return { chips: chips };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    nd.chips.forEach(function (c) {
      var p = clamp((l * dur - 0.1 - c.i * 0.18) / 0.45, 0, 1);
      c.c.style.opacity = p;
      c.c.style.transform = 'translateY(' + lerp(60, 0, spring(l * dur - 0.1 - c.i * 0.18, 17, 0.55)) + 'px)';
      var pulse = 1 + 0.16 * Math.max(0, Math.sin((t - c.i * 0.2) * 3.2)) * (c.i === cfg.pulse ? 1 : 0);
      c.dot.style.transform = 'scale(' + pulse + ')';
    });
  }
};

/* ---------- 4. bars：横向对比条 ---------- */
REG.bars = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 640, pitch = cfg.pitch || 176, rows = [];
    (cfg.rows || []).forEach(function (r, i) {
      var lab = E('div', 'position:absolute;left:84px;top:' + (y0 + i * pitch) + 'px;font-size:46px;font-weight:700;color:' + P.fg + ';', box);
      lab.textContent = r.k;
      var track = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 + i * pitch + 62) + 'px;height:44px;background:' + hexa(P.fg, 0.07) + ';border-radius:22px;', box);
      var fill = E('div', 'position:absolute;left:0;top:0;height:44px;width:0;background:' + (r.color || (i === 0 ? P.accent : P.dim)) + ';border-radius:22px;', track);
      var val = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 + i * pitch + 118) + 'px;font-size:36px;font-weight:700;color:' + (r.color || P.accent2) + ';', box);
      rows.push({ fill: fill, val: val, lab: lab, r: r, i: i });
    });
    return { rows: rows };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var vs = nd.rows.map(function (r) { return Math.abs(+r.r.v || 0); });
    var max = cfg.max || Math.max.apply(null, vs) * 1.15 || 1;
    // dec 不给就按数值本身推：整数就 0 位小数，否则 1 位（contra 踩过 max=15/dec=0 把 7% 印成 0%）
    var dec = cfg.dec === undefined ? (vs.every(function (x) { return x % 1 === 0; }) ? 0 : 1) : cfg.dec;
    nd.rows.forEach(function (r) {
      var p = clamp((l * dur - 0.15 - r.i * 0.22) / 0.85, 0, 1);
      var e = ease(p);
      r.fill.style.width = clamp((r.r.v / max) * e, 0, 1) * 100 + '%';
      r.val.textContent = (r.r.label || '') + ((+r.r.v || 0) * e).toFixed(dec) + (cfg.unit || '');
      r.lab.style.opacity = clamp((l * dur - r.i * 0.22) / 0.3, 0, 1);
      r.val.style.opacity = p > 0.1 ? 1 : 0;
    });
  }
};

/* ---------- 5. steps：流程（看诊流程那种） ---------- */
REG.steps = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 520, pitch = cfg.pitch || 232, n = (cfg.items || []).length;
    var spine = E('div', 'position:absolute;left:132px;top:' + (y0 + 40) + 'px;width:6px;height:0;background:' + hexa(P.accent, 0.5) + ';border-radius:3px;', box);
    var rows = (cfg.items || []).map(function (it, i) {
      var y = y0 + i * pitch;
      var dot = E('div', 'position:absolute;left:104px;top:' + (y + 6) + 'px;width:62px;height:62px;border-radius:50%;background:' + P.accent + ';color:' + P.bg + ';font-size:36px;font-weight:900;display:flex;align-items:center;justify-content:center;', box);
      dot.textContent = it.no || (i + 1);
      var k = E('div', 'position:absolute;left:206px;right:84px;top:' + y + 'px;font-size:62px;font-weight:800;color:' + P.fg + ';line-height:1.25;', box);
      k.textContent = it.k;
      var s = E('div', 'position:absolute;left:206px;right:84px;top:' + (y + 84) + 'px;font-size:40px;color:' + P.dim + ';line-height:1.4;', box);
      s.textContent = it.s || '';
      return { dot: dot, k: k, s: s, i: i, y: y };
    });
    return { spine: spine, rows: rows, total: (n - 1) * pitch + 90 };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var g = ease(clamp(l * dur / 0.9, 0, 1));
    nd.spine.style.height = (g * nd.total) + 'px';
    nd.rows.forEach(function (r) {
      var p = clamp((g * nd.total - r.i * (nd.total / (nd.rows.length + 1))) / 90, 0, 1);
      r.dot.style.opacity = p; r.k.style.opacity = p; r.s.style.opacity = p;
      r.dot.style.transform = 'scale(' + lerp(0.4, 1, spring(l * dur - 0.1 - r.i * 0.22, 20, 0.5)) + ')';
      r.k.style.transform = 'translateX(' + lerp(40, 0, outCubic(p)) + 'px)';
      r.s.style.transform = 'translateX(' + lerp(40, 0, outCubic(clamp(p - 0.15, 0, 1))) + 'px)';
    });
  }
};

/* ---------- 6. versus：说法 vs 证据 ---------- */
REG.versus = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 560, h = cfg.h || 560, w = (1080 - 168 - 30) / 2;
    function col(x, d, accent) {
      var c = E('div', 'position:absolute;left:' + x + 'px;top:' + y0 + 'px;width:' + w + 'px;height:' + h + 'px;border-radius:32px;background:' + P.card + ';border:3px solid ' + hexa(accent, 0.5) + ';padding:40px 34px;', box);
      var tag = E('div', 'font-size:34px;font-weight:800;letter-spacing:.12em;color:' + accent + ';', c); tag.textContent = d.tag;
      var txt = E('div', 'margin-top:34px;font-size:56px;font-weight:800;color:' + P.fg + ';line-height:1.35;', c); txt.textContent = d.k;
      var sub = E('div', 'margin-top:24px;font-size:36px;color:' + P.dim + ';line-height:1.45;', c); sub.textContent = d.s || '';
      var strike = E('div', 'position:absolute;left:34px;top:' + (y0 === undefined ? 0 : 0) + ';right:34px;margin-top:120px;height:7px;width:0;background:' + P.warn + ';border-radius:4px;', c);
      return { c: c, tag: tag, txt: txt, sub: sub, strike: strike };
    }
    var L = col(84, cfg.left, P.warn);
    var R = col(84 + w + 30, cfg.right, P.accent2);
    var vs = E('div', 'position:absolute;left:50%;top:' + (y0 + h / 2 - 46) + 'px;margin-left:-46px;width:92px;height:92px;border-radius:50%;background:' + P.bg + ';border:3px solid ' + hexa(P.fg, 0.25) + ';color:' + P.fg + ';font-size:38px;font-weight:900;display:flex;align-items:center;justify-content:center;', box);
    vs.textContent = 'VS';
    return { L: L, R: R, vs: vs };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var a = clamp(l * dur / 0.35, 0, 1), b = clamp((l * dur - 0.3) / 0.35, 0, 1);
    nd.L.c.style.opacity = a; nd.R.c.style.opacity = b;
    nd.L.c.style.transform = 'translateX(' + lerp(-56, 0, outCubic(a)) + 'px)';
    nd.R.c.style.transform = 'translateX(' + lerp(56, 0, outCubic(b)) + 'px)';
    nd.vs.style.opacity = clamp((l * dur - 0.55) / 0.3, 0, 1);
    nd.vs.style.transform = 'scale(' + lerp(0.3, 1, spring(l * dur - 0.55, 18, 0.5)) + ') rotate(' + lerp(-30, 0, spring(l * dur - 0.55, 18, 0.5)) + 'deg)';
    var s = clamp((l * dur - (cfg.strike_at === undefined ? 0.6 : cfg.strike_at)) / 0.35, 0, 1);
    nd.L.strike.style.width = (s * 100) + '%';
    nd.L.txt.style.opacity = lerp(1, 0.42, s);
  }
};

/* ---------- 7. gauge：环形量表 ---------- */
REG.gauge = {
  build: function (box, cfg, P) {
    var cx = 540, cy = (cfg.ty || 620) + 220, r = cfg.r || 230;
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('width', 1080); svg.setAttribute('height', 1920);
    svg.setAttribute('viewBox', '0 0 1080 1920');
    svg.style.cssText = 'position:absolute;left:0;top:0;';
    box.appendChild(svg);
    function arc(a0, a1, color, wd) {
      var p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      p.setAttribute('stroke', color); p.setAttribute('stroke-width', wd); p.setAttribute('fill', 'none');
      p.setAttribute('stroke-linecap', 'round'); p.setAttribute('d', arcD(cx, cy, r, a0, a1));
      svg.appendChild(p); return p;
    }
    arc(-215, 35, hexa(P.fg, 0.10), 34);
    var live = arc(-215, 35, P.accent, 34);
    var txt = E('div', 'position:absolute;left:0;right:0;top:' + (cy - 90) + 'px;text-align:center;font-size:132px;font-weight:900;color:' + P.fg + ';', box);
    var lab = E('div', 'position:absolute;left:84px;right:84px;top:' + (cy + 30) + 'px;text-align:center;font-size:48px;font-weight:700;color:' + P.dim + ';', box);
    lab.textContent = cfg.label || '';
    var note = E('div', 'position:absolute;left:84px;right:84px;top:' + (cy + 320) + 'px;text-align:center;font-size:40px;color:' + P.accent2 + ';line-height:1.45;', box);
    note.textContent = cfg.note || '';
    return { live: live, txt: txt, cx: cx, cy: cy, r: r };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var p = ease(clamp(l * dur / (cfg.fill || 1.0), 0, 1));
    // value 就是屏上要印出来的那个数（contra 踩过：value=1.5 被当成 150% 印出来）
    var from = cfg.from === undefined ? 0 : +cfg.from, to = +cfg.value;
    var v = lerp(from, to, p);
    var scaleMax = cfg.max || (Math.abs(to) <= 1 && cfg.unit === undefined ? 1 : 100);
    var frac = clamp(Math.abs(v) / Math.abs(scaleMax), 0, 1);
    var dec = cfg.dec === undefined ? (Math.abs(to) % 1 === 0 ? 0 : 1) : cfg.dec;
    nd.live.setAttribute('d', arcD(nd.cx, nd.cy, nd.r, -215, lerp(-215, 35, frac)));
    nd.live.setAttribute('stroke', cfg.low_is_good ? (frac < 0.5 ? P.accent2 : P.warn) : P.accent);
    nd.txt.textContent = v.toFixed(dec) + (cfg.unit === undefined ? '%' : cfg.unit);
    nd.txt.style.transform = 'scale(' + lerp(0.9, 1, spring(l * dur, 12, 0.8)) + ')';
  }
};
function arcD(cx, cy, r, a0, a1) {
  var p0 = pol(cx, cy, r, a0), p1 = pol(cx, cy, r, a1);
  var large = Math.abs(a1 - a0) > 180 ? 1 : 0;
  return 'M ' + p0[0] + ' ' + p0[1] + ' A ' + r + ' ' + r + ' 0 ' + large + ' ' + (a1 > a0 ? 1 : 0) + ' ' + p1[0] + ' ' + p1[1];
}
function pol(cx, cy, r, deg) { var a = deg * Math.PI / 180; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; }

/* ---------- 8. wave：两条波慢慢对齐（脑波同步） ---------- */
REG.wave = {
  build: function (box, cfg, P) {
    var c = E('canvas', 'position:absolute;left:0;top:' + (cfg.ty || 520) + 'px;width:1080px;height:' + (cfg.h || 620) + 'px;', box);
    c.width = 1080; c.height = cfg.h || 620;
    var labA = E('div', 'position:absolute;left:84px;top:' + ((cfg.ty || 520) - 92) + 'px;font-size:40px;font-weight:700;color:' + P.accent + ';', box);
    labA.textContent = cfg.a || 'A';
    var labB = E('div', 'position:absolute;right:84px;top:' + ((cfg.ty || 520) - 92) + 'px;font-size:40px;font-weight:700;color:' + P.accent2 + ';', box);
    labB.textContent = cfg.b || 'B';
    var note = E('div', 'position:absolute;left:84px;right:84px;top:' + ((cfg.ty || 520) + (cfg.h || 620) + 30) + 'px;font-size:42px;color:' + P.dim + ';line-height:1.45;', box);
    note.textContent = cfg.note || '';
    return { c: c, x: c.getContext('2d'), note: note };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var x = nd.x, W = 1080, H = nd.c.height;
    x.clearRect(0, 0, W, H);
    var sync = smooth(clamp((l - (cfg.sync_at === undefined ? 0.45 : cfg.sync_at)) / 0.4, 0, 1));
    var mid = H / 2, amp = cfg.amp || 78, f = cfg.freq || 1.15;
    [[P.accent, 0], [P.accent2, 1]].forEach(function (s, k) {
      var ph = (1 - sync) * (k === 0 ? 0 : 1.9) + Math.sin(t * 0.7 + k) * (1 - sync) * 0.8;
      x.beginPath(); x.lineWidth = 7; x.strokeStyle = s[0]; x.globalAlpha = 0.95;
      for (var px = 0; px <= W; px += 6) {
        var u = px / W * Math.PI * 2 * (f + 2);
        var dy = mid + (k === 0 ? -1 : 1) * (H * 0.16) * (1 - sync * 0.55) + Math.sin(u + t * 4 + ph) * amp * (1 - sync * 0.25) + Math.sin(u * 2.3 + t * 5 + ph) * amp * 0.28;
        if (px === 0) x.moveTo(px, dy); else x.lineTo(px, dy);
      }
      x.stroke();
    });
    x.globalAlpha = sync * 0.85; x.fillStyle = hexa(P.fg, 0.9); x.font = '700 44px "Microsoft YaHei",sans-serif'; x.textAlign = 'center';
    if (cfg.sync_label) x.fillText(cfg.sync_label, W / 2, mid - 12);
    x.globalAlpha = 1;
    nd.note.style.opacity = clamp((l * dur - 0.4) / 0.4, 0, 1);
  }
};

/* ---------- 9. citation：出处卡 ---------- */
REG.citation = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 620;
    var card = E('div', 'position:absolute;left:84px;right:84px;top:' + y0 + 'px;background:' + P.card + ';border-radius:30px;border-left:10px solid ' + P.accent + ';padding:44px 46px;', box);
    var t = E('div', 'font-size:56px;font-weight:800;color:' + P.fg + ';line-height:1.3;', card); t.textContent = cfg.study || '';
    var m = E('div', 'margin-top:22px;font-size:40px;color:' + P.accent2 + ';font-weight:700;', card); m.textContent = cfg.journal || '';
    var f = E('div', 'margin-top:18px;font-size:38px;color:' + P.dim + ';line-height:1.5;', card); f.textContent = cfg.meta || '';
    var big = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 - 190) + 'px;text-align:center;font-size:120px;font-weight:900;color:' + P.accent + ';', box);
    big.textContent = cfg.big || '';
    return { card: card, t: t, m: m, f: f, big: big };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var p = clamp(l * dur / 0.4, 0, 1);
    nd.card.style.opacity = p;
    nd.card.style.transform = 'translateY(' + lerp(50, 0, outCubic(p)) + 'px)';
    nd.t.style.opacity = clamp((l * dur - 0.15) / 0.3, 0, 1);
    nd.m.style.opacity = clamp((l * dur - 0.3) / 0.3, 0, 1);
    nd.f.style.opacity = clamp((l * dur - 0.45) / 0.3, 0, 1);
    nd.big.style.opacity = clamp((l * dur - 0.05) / 0.3, 0, 1);
    nd.big.style.transform = 'scale(' + lerp(0.7, 1, spring(l * dur - 0.05, 13, 0.7)) + ')';
  }
};

/* ---------- 10. cta：片尾 ---------- */
REG.cta = {
  build: function (box, cfg, P) {
    var y0 = cfg.ty || 700;
    var q = E('div', 'position:absolute;left:84px;right:84px;top:' + y0 + 'px;font-size:96px;font-weight:900;line-height:1.28;color:' + P.fg + ';text-align:center;', box);
    q.textContent = cfg.q || '';
    var f = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 + 300) + 'px;text-align:center;font-size:46px;font-weight:700;color:' + P.accent + ';', box);
    f.textContent = cfg.follow || '';
    var d = E('div', 'position:absolute;left:84px;right:84px;top:' + (y0 + 400) + 'px;text-align:center;font-size:32px;color:' + P.dim + ';line-height:1.5;', box);
    d.textContent = cfg.disclaimer || '本视频为科普信息，不构成诊疗建议';
    var line = E('div', 'position:absolute;left:440px;top:' + (y0 + 268) + 'px;width:200px;height:6px;background:' + P.accent + ';border-radius:3px;', box);
    return { q: q, f: f, d: d, line: line };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var p = clamp(l * dur / 0.45, 0, 1);
    nd.q.style.opacity = p; nd.q.style.transform = 'scale(' + lerp(0.92, 1, outCubic(p)) + ')';
    nd.line.style.width = (smooth(clamp((l * dur - 0.3) / 0.5, 0, 1)) * 200) + 'px';
    nd.f.style.opacity = clamp((l * dur - 0.5) / 0.4, 0, 1);
    nd.d.style.opacity = clamp((l * dur - 0.7) / 0.4, 0, 1);
    nd.f.style.transform = 'translateY(' + lerp(24, 0, outCubic(clamp((l * dur - 0.5) / 0.4, 0, 1))) + 'px)';
  }
};

/* ---------- 11. timeline：横轴 ---------- */
REG.timeline = {
  build: function (box, cfg, P) {
    var y = cfg.ty || 900;
    var axis = E('div', 'position:absolute;left:84px;right:84px;top:' + y + 'px;height:8px;width:0;background:' + hexa(P.fg, 0.2) + ';border-radius:4px;', box);
    var live = E('div', 'position:absolute;left:0;top:0;height:8px;width:0;background:' + P.accent + ';border-radius:4px;', axis);
    var ns = (cfg.marks || []).length;
    var marks = (cfg.marks || []).map(function (m, i) {
      var fx = ns === 1 ? 0 : i / (ns - 1);
      var x = 84 + fx * (1080 - 168);
      var dot = E('div', 'position:absolute;left:' + (x - 22) + 'px;top:' + (y - 18) + 'px;width:44px;height:44px;border-radius:50%;background:' + (m.color || P.accent) + ';border:6px solid ' + P.bg + ';', box);
      var up = m.up !== false;
      var lab = E('div', 'position:absolute;left:' + Math.max(40, Math.min(1040 - 260, x - 130)) + 'px;width:260px;text-align:center;font-size:38px;font-weight:700;color:' + P.fg + ';line-height:1.35;' +
        (up ? 'top:' + (y - 210) + 'px;' : 'top:' + (y + 60) + 'px;'), box);
      lab.innerHTML = '<div style="font-size:44px;color:' + (m.color || P.accent2) + '">' + (m.big || '') + '</div>' + (m.k || '');
      return { dot: dot, lab: lab, i: i };
    });
    return { axis: axis, live: live, marks: marks };
  },
  draw: function (nd, cfg, P, t, l, dur) {
    var g = ease(clamp(l * dur / (cfg.fill || 1.0), 0, 1));
    nd.axis.style.width = (1080 - 168) + 'px';
    nd.live.style.width = (g * (1080 - 168)) + 'px';
    nd.marks.forEach(function (m) {
      var at = m.at || (cfg.marks[m.i].pos === undefined ? m.i / Math.max(1, cfg.marks.length - 1) : cfg.marks[m.i].pos);
      var p = clamp((g - at) / 0.12, 0, 1);
      m.dot.style.transform = 'scale(' + lerp(0, 1, spring(l * dur - at * (cfg.fill || 1) * 0.9, 20, 0.5)) + ')';
      m.dot.style.opacity = p; m.lab.style.opacity = p;
      m.lab.style.transform = 'translateY(' + lerp(18, 0, outCubic(p)) + 'px)';
    });
  }
};

/* ---------- 字幕带 ---------- */
var CAP = { lines: [], cur: -1, spans: [] };
function pickLine(t) {
  for (var i = 0; i < CAP.lines.length; i++) {
    var l = CAP.lines[i];
    if (t >= l.start - 0.12 && t < l.end + (i === CAP.lines.length - 1 ? 0.8 : 0.06)) return i;
  }
  return -1;
}
/* 字幕切段：一句旁白常常 30+ 字，直接显示会挤成 4 行。先按「标点收尾」切成短语，
   再把短语拼成 ≤maxn 字的字幕段——这样断行落在标点后面，不会把「区域」切成「区|域」。 */
var ENDPUNCT = /[，。！？；：、—…）」』]$/;
function wlen(ws) { var n = 0; for (var i = 0; i < ws.length; i++) n += String(ws[i].w).length; return n; }
function makeSegs(lines, maxn) {
  var MIN = 7, out = [];
  (lines || []).forEach(function (l) {
    var ws = (l.words && l.words.length) ? l.words
      : String(l.text || '').split('').map(function (c) { return { w: c, start: l.start, end: l.end }; });
    var phrases = [], cur = [];
    ws.forEach(function (w) {
      cur.push(w);
      if (ENDPUNCT.test(String(w.w))) { phrases.push(cur); cur = []; }
    });
    if (cur.length) phrases.push(cur);
    var seg = [];
    phrases.forEach(function (ph) {
      if (seg.length && wlen(seg) + wlen(ph) > maxn && wlen(seg) >= MIN) { out.push(mkseg(seg)); seg = ph.slice(); }
      else if (seg.length && wlen(seg) + wlen(ph) > maxn * 1.5) { out.push(mkseg(seg)); seg = ph.slice(); }
      else seg = seg.concat(ph);
      if (wlen(seg) > maxn) {                       // 单个短语就超长：按 maxn 再硬切一次
        var b = [];
        seg.forEach(function (w) {
          if (b.length && wlen(b) + String(w.w).length > maxn) { out.push(mkseg(b)); b = [w]; }
          else b.push(w);
        });
        seg = b;
      }
    });
    if (seg.length) out.push(mkseg(seg));
  });
  return out;
}
function mkseg(ws) {
  return { words: ws, start: ws[0].start, end: ws[ws.length - 1].end,
           text: ws.map(function (w) { return w.w; }).join('') };
}
function drawCaption(t) {
  if (window.NOCAP) { CAP.box.style.opacity = 0; return; }   // 封面帧用：不带字幕
  var i = pickLine(t);
  if (i !== CAP.cur) {
    CAP.cur = i; CAP.box.innerHTML = '';
    CAP.spans = [];
    if (i >= 0) {
      var l = CAP.lines[i];
      var row = E('div', 'display:inline;', CAP.box);
      (l.words && l.words.length ? l.words : String(l.text).split('')).forEach(function (w, j) {
        var s = E('span', 'display:inline-block;transition:none;', row);
        s.textContent = w.w === undefined ? w : w.w;
        CAP.spans.push({ el: s, w: w, j: j });
      });
      CAP.box.style.opacity = 1;
    } else CAP.box.style.opacity = 0;
  }
  if (i >= 0) {
    CAP.spans.forEach(function (s) {
      var st = s.w.start !== undefined ? s.w.start : (CAP.lines[i].start + s.j * 0.08);
      var en = s.w.end !== undefined ? s.w.end : st + 0.2;
      var appear = clamp((t - (st - 0.14)) / 0.16, 0, 1);
      var spoken = t >= st - 0.02 && t <= en + 0.16;
      s.el.style.opacity = lerp(0.32, 1, appear);
      s.el.style.color = spoken ? (SB.P.accent2) : SB.P.fg;
      s.el.style.transform = 'translateY(' + lerp(14, 0, outCubic(appear)) + 'px) scale(' + lerp(0.94, spoken ? 1.04 : 1, appear) + ')';
    });
  }
}

/* ---------- 启动 ---------- */
var built = [];          // SB 由 template.html 里的 window.SB 提供（别再声明一次，否则会把数据清掉）
function boot() {
  SB = window.SB;
  if (!SB) { console.error('SB 未注入'); return; }
  var P = SB.P = PALETTES[SB.style] || PALETTES['midnight-grid'];
  var st = document.getElementById('stage');
  st.style.background = P.bg;
  document.body.style.background = P.bg;
  CAP.lines = makeSegs(SB.lines || [], 16);
  CAP.box = document.getElementById('cap');
  CAP.src = document.getElementById('src');
  CAP.kick = document.getElementById('kicker');
  CAP.prog = document.getElementById('prog');
  CAP.kick.textContent = SB.kicker || '';
  buildBg(P);
  var holder = document.getElementById('scenes');
  built = (SB.scenes || []).map(function (cfg) {
    var box = E('div', 'position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0;', holder);
    box.className = 'scene';
    var R = REG[cfg.type];
    if (!R) { return { cfg: cfg, nd: null, box: box, missing: true }; }
    var nd = R.build(box, cfg, P);
    nd.box = box;
    tagTexts(box, cfg.id || ('S' + (i + 1)));
    return { cfg: cfg, nd: nd, box: box };
  });
  CAP.prog.style.background = hexa(P.accent, 0.85);
  document.getElementById('cap').style.color = P.fg;
  document.getElementById('kicker').style.color = P.dim;
  document.getElementById('src').style.color = P.dim;
}
function render(t) {
  if (!SB) return;
  var P = SB.P;
  var sc = SB.scenes || [], cur = null;
  for (var i = 0; i < sc.length; i++) {
    var cfg = sc[i], on = t >= cfg.t0 && t < cfg.t1;
    var b = built[i];
    if (!b || b.missing) continue;
    if (on) {
      var l = (t - cfg.t0) / Math.max(0.001, cfg.t1 - cfg.t0);
      var fade = clamp(Math.min((t - cfg.t0) / 0.28, (cfg.t1 - t) / 0.28), 0, 1);
      b.box.style.opacity = fade;
      var D = REG[cfg.type] && REG[cfg.type].draw;
      if (D) D(b.nd, cfg, P, t, l, cfg.t1 - cfg.t0);
      cur = cfg;
    } else if (cfg.t0 <= t && t < cfg.t0 + 0.01) {
      b.box.style.opacity = 0;
    } else {
      b.box.style.opacity = 0;
    }
  }
  drawBg(t, cur ? 1 : 0.3);
  drawCaption(t);
  CAP.src.textContent = cur && cur.src ? cur.src : '';
  CAP.src.style.opacity = cur && cur.src ? smooth(clamp((t - cur.t0 - 0.35) / 0.4, 0, 1)) : 0;
  CAP.prog.style.width = (clamp(t / SB.duration, 0, 1) * 1080) + 'px';
}
/* ---------- readcheck 契约：屏上文字（不含字幕条） ---------- */
/* Lemo-Opuscar 的 core/render/readcheck.mjs 会按 4.5 字/秒 + 1.5 秒检查每段文字停留够不够。
   契约：window.TEXTS(t) → [{id, text, x0, y0, x1, y1}]，坐标是视口像素。
   字幕条不报（它的停留时间由配音决定，readcheck 文档明确要求排除）；
   顶部小标 #kicker 与来源行 #src 也不报——它们是常驻标签/引用小字，不是要观众逐字读完的内容。
   id 必须稳定：build 时给每个"文字叶子"打 data-lid，同一块文字在整个片子里 id 不变。 */
var TEXTSEQ = 0;
function tagTexts(box, sid) {
  var all = box.querySelectorAll('*'), leaves = [];
  for (var i = 0; i < all.length; i++) {
    var el = all[i], direct = false;
    for (var j = 0; j < el.childNodes.length; j++) {
      var n = el.childNodes[j];
      if (n.nodeType === 3 && /\S/.test(n.nodeValue)) { direct = true; break; }
    }
    if (direct) leaves.push(el);
  }
  leaves.forEach(function (el) {
    for (var k = 0; k < leaves.length; k++) {                    // 只标叶子：父元素里还有带文字的孩子就不报，免得同一段字算两遍
      if (leaves[k] !== el && el.contains(leaves[k])) return;
    }
    if (!el.getAttribute('data-lid')) el.setAttribute('data-lid', sid + ':' + (++TEXTSEQ));
  });
}
function textsAt(t) {
  if (!SB) return [];
  var out = [], sc = SB.scenes || [];
  for (var i = 0; i < sc.length; i++) {
    var cfg = sc[i], b = built[i];
    if (!b || b.missing) continue;
    if (!(t >= cfg.t0 && t < cfg.t1)) continue;
    if (parseFloat(b.box.style.opacity || 0) < 0.05) continue;
    var els = b.box.querySelectorAll('[data-lid]');
    for (var k = 0; k < els.length; k++) {
      var el = els[k];
      if (parseFloat(getComputedStyle(el).opacity) < 0.05) continue;   // 还没淡入的不算"出现"
      var r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;
      var txt = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (!txt) continue;
      // 纯数字（bigshot 的滚动计数、bars/gauge 的刻度值）是"看一眼"的信息不是要读完的文字：
      // 它每帧都在变，readcheck 会把每次变化当成新段落，全判读不完。标成 pass 让它只登记不计时。
      var isnum = /^[\d.,%\s×~+\-–—℃]+$/.test(txt);
      out.push({ id: el.getAttribute('data-lid'), text: txt,
                 x0: Math.round(r.left), y0: Math.round(r.top),
                 x1: Math.round(r.right), y1: Math.round(r.bottom),
                 pass: isnum || undefined });
    }
  }
  return out;
}
window.TEXTS = textsAt;
window.render = render;
