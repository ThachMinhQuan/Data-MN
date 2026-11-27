/* Biểu đồ SVG thuần (không cần thư viện ngoài, chạy được khi không có mạng).
   Mỗi biểu đồ vẽ theo đúng bề rộng phần tử, vẽ lại khi đổi kích thước hoặc đổi giao diện sáng/tối.
   Có tooltip khi rê chuột và aria-label mô tả cho trình đọc màn hình. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const registry = new Map();

  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function text(parent, x, y, str, attrs) {
    const t = el("text", Object.assign({ x: x, y: y }, attrs || {}), parent);
    t.textContent = str;
    return t;
  }
  function color(v) { return v && v.startsWith("--") ? U.cssVar(v) : v; }

  /* ---------- tooltip ---------- */
  let tip;
  function showTip(evt, html) {
    if (!tip) { tip = document.createElement("div"); tip.className = "chart-tip"; document.body.appendChild(tip); }
    tip.innerHTML = html;
    tip.style.opacity = "1";
    const x = Math.min(evt.clientX + 14, window.innerWidth - tip.offsetWidth - 8);
    tip.style.left = x + "px";
    tip.style.top = (evt.clientY - tip.offsetHeight - 10) + "px";
  }
  function hideTip() { if (tip) tip.style.opacity = "0"; }
  function bindTip(node, html) {
    node.addEventListener("mousemove", function (e) { showTip(e, html); });
    node.addEventListener("mouseleave", hideTip);
    node.style.cursor = "default";
  }

  function niceTicks(min, max, count) {
    const span = max - min || 1;
    const step0 = span / (count || 5);
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map(function (m) { return m * mag; }).find(function (s) { return s >= step0; });
    const ticks = [];
    for (let v = Math.ceil(min / step) * step; v <= max + step * 1e-9; v += step) ticks.push(+v.toFixed(10));
    return ticks;
  }

  function mount(container, render) {
    registry.set(container, render);
    draw(container);
  }
  function draw(container) {
    const render = registry.get(container);
    if (!render) return;
    container.innerHTML = "";
    const w = Math.max(container.clientWidth, 280);
    render(container, w);
  }
  let rt;
  window.addEventListener("resize", function () {
    clearTimeout(rt);
    rt = setTimeout(function () { registry.forEach(function (_, c) { if (document.body.contains(c)) draw(c); else registry.delete(c); }); }, 150);
  });
  document.addEventListener("themechange", function () { registry.forEach(function (_, c) { draw(c); }); });

  function svgRoot(container, w, h, label) {
    return el("svg", { viewBox: "0 0 " + w + " " + h, width: w, height: h, role: "img", "aria-label": label || "" }, container);
  }

  /* ---------- thanh ngang: items [{label, value, err, color, note}] ---------- */
  function barH(container, items, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const rowH = opt.rowH || 30, labelW = Math.min(opt.labelW || 150, w * 0.38), pad = { t: 8, r: 56, b: opt.xLabel ? 48 : 30, l: labelW };
      const h = pad.t + pad.b + rowH * items.length;
      const svg = svgRoot(c, w, h, opt.aria);
      const vals = items.map(function (d) { return d.value + (d.err || 0); });
      const minV = Math.min(0, Math.min.apply(null, items.map(function (d) { return d.value - (d.err || 0); })));
      const maxV = opt.max !== undefined ? opt.max : Math.max.apply(null, vals) * 1.05 || 1;
      const x = function (v) { return pad.l + (v - minV) / (maxV - minV) * (w - pad.l - pad.r); };
      const g = el("g", { class: "grid" }, svg);
      niceTicks(minV, maxV, 4).forEach(function (t) {
        el("line", { x1: x(t), x2: x(t), y1: pad.t, y2: h - pad.b }, g);
        text(svg, x(t), h - pad.b + 18, (opt.tickFmt || U.fmtShort)(t), { "text-anchor": "middle" });
      });
      el("line", { x1: x(0), x2: x(0), y1: pad.t, y2: h - pad.b, class: "baseline" }, svg);
      items.forEach(function (d, i) {
        const y = pad.t + i * rowH + rowH * 0.18, bh = rowH * 0.64;
        text(svg, pad.l - 10, y + bh / 2 + 4, d.label, { "text-anchor": "end", "font-weight": d.highlight ? "700" : "500" });
        const x0 = x(Math.min(0, d.value)), x1 = x(Math.max(0, d.value));
        const r = el("rect", { x: x0, y: y, width: Math.max(x1 - x0, 1.5), height: bh, rx: 4, fill: color(d.color || "--series-1") }, svg);
        if (d.err) {
          el("line", { x1: x(d.value - d.err), x2: x(d.value + d.err), y1: y + bh / 2, y2: y + bh / 2, stroke: U.cssVar("--ink-2"), "stroke-width": 1.2 }, svg);
        }
        text(svg, x1 + 6 + (d.err ? x(d.value + d.err) - x1 : 0), y + bh / 2 + 4, (opt.valFmt || U.fmtAuto)(d.value), { "font-weight": "600", fill: U.cssVar("--ink") });
        bindTip(r, "<strong>" + U.esc(d.label) + "</strong><br>" + (opt.valFmt || U.fmtAuto)(d.value) + (d.note ? "<br>" + d.note : ""));
      });
      if (opt.xLabel) text(svg, pad.l + (w - pad.l - pad.r) / 2, h - 2, opt.xLabel, { "text-anchor": "middle", class: "axis-label" });
    });
  }

  /* ---------- cột nhóm: categories[], series [{name, color, values, errors}] ---------- */
  function grouped(container, categories, series, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const h = opt.height || 280, pad = { t: 12, r: 12, b: 46, l: 52 };
      const svg = svgRoot(c, w, h, opt.aria);
      let all = [];
      series.forEach(function (s) { s.values.forEach(function (v, i) { all.push(v + ((s.errors && s.errors[i]) || 0)); all.push(v); }); });
      const minV = Math.min(0, Math.min.apply(null, all)), maxV = (opt.max || Math.max.apply(null, all) * 1.08) || 1;
      const y = function (v) { return h - pad.b - (v - minV) / (maxV - minV) * (h - pad.t - pad.b); };
      const gw = (w - pad.l - pad.r) / categories.length, bw = Math.min(34, gw * 0.8 / series.length);
      const g = el("g", { class: "grid" }, svg);
      niceTicks(minV, maxV, 5).forEach(function (t) {
        el("line", { x1: pad.l, x2: w - pad.r, y1: y(t), y2: y(t) }, g);
        text(svg, pad.l - 8, y(t) + 4, (opt.tickFmt || U.fmtShort)(t), { "text-anchor": "end" });
      });
      el("line", { x1: pad.l, x2: w - pad.r, y1: y(0), y2: y(0), class: "baseline" }, svg);
      categories.forEach(function (cat, i) {
        const cx = pad.l + gw * i + gw / 2;
        text(svg, cx, h - pad.b + 18, cat, { "text-anchor": "middle" });
        series.forEach(function (s, k) {
          const v = s.values[i], x0 = cx - (series.length * bw + (series.length - 1) * 3) / 2 + k * (bw + 3);
          const top = y(Math.max(v, 0)), bot = y(Math.min(v, 0));
          const r = el("rect", { x: x0, y: top, width: bw, height: Math.max(bot - top, 1.5), rx: 4, fill: color(s.color) }, svg);
          const e = s.errors && s.errors[i];
          if (e) el("line", { x1: x0 + bw / 2, x2: x0 + bw / 2, y1: y(v - e), y2: y(v + e), stroke: U.cssVar("--ink-2"), "stroke-width": 1.2 }, svg);
          bindTip(r, "<strong>" + U.esc(s.name) + "</strong> · " + U.esc(cat) + "<br>" + (opt.valFmt || U.fmtAuto)(v) + (e ? " ± " + (opt.valFmt || U.fmtAuto)(e) : ""));
        });
      });
      if (opt.yLabel) text(svg, 14, pad.t + (h - pad.t - pad.b) / 2, opt.yLabel, { transform: "rotate(-90 14 " + (pad.t + (h - pad.t - pad.b) / 2) + ")", "text-anchor": "middle", class: "axis-label" });
    });
  }

  /* ---------- histogram có đánh dấu cột gai ---------- */
  function histogram(container, edges, counts, spikeBin, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const h = opt.height || 260, pad = { t: 14, r: 12, b: 42, l: 52 };
      const svg = svgRoot(c, w, h, opt.aria);
      const maxC = Math.max.apply(null, counts) * 1.08 || 1;
      const x = function (v) { return pad.l + (v - edges[0]) / (edges[edges.length - 1] - edges[0]) * (w - pad.l - pad.r); };
      const y = function (v) { return h - pad.b - v / maxC * (h - pad.t - pad.b); };
      const g = el("g", { class: "grid" }, svg);
      niceTicks(0, maxC, 4).forEach(function (t) {
        el("line", { x1: pad.l, x2: w - pad.r, y1: y(t), y2: y(t) }, g);
        text(svg, pad.l - 8, y(t) + 4, U.fmt(t, 0), { "text-anchor": "end" });
      });
      niceTicks(edges[0], edges[edges.length - 1], 6).forEach(function (t) {
        text(svg, x(t), h - pad.b + 18, U.fmtShort(t), { "text-anchor": "middle" });
      });
      counts.forEach(function (cnt, i) {
        const x0 = x(edges[i]) + 0.5, x1 = x(edges[i + 1]) - 0.5;
        const spike = i === spikeBin;
        const r = el("rect", { x: x0, y: y(cnt), width: Math.max(x1 - x0, 1), height: Math.max(h - pad.b - y(cnt), 0), fill: color(spike ? "--series-2" : "--series-1"), rx: 1.5 }, svg);
        bindTip(r, U.fmtAuto(edges[i]) + " – " + U.fmtAuto(edges[i + 1]) + "<br><strong>" + U.fmt(cnt, 0) + " dòng</strong>" + (spike ? "<br>Chứa giá trị gai" : ""));
      });
      el("line", { x1: pad.l, x2: w - pad.r, y1: h - pad.b, y2: h - pad.b, class: "baseline" }, svg);
      if (opt.xLabel) text(svg, pad.l + (w - pad.l - pad.r) / 2, h - 4, opt.xLabel, { "text-anchor": "middle", class: "axis-label" });
      if (opt.yLabel) text(svg, 14, pad.t + (h - pad.t - pad.b) / 2, opt.yLabel, { transform: "rotate(-90 14 " + (pad.t + (h - pad.t - pad.b) / 2) + ")", "text-anchor": "middle", class: "axis-label" });
    });
  }

  /* ---------- tán xạ dự đoán – thực tế ---------- */
  function scatter(container, xs, ys, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const h = Math.min(opt.height || 340, w * 0.9), pad = { t: 12, r: 14, b: 44, l: 54 };
      const svg = svgRoot(c, w, h, opt.aria);
      const sorted = xs.slice().sort(function (a, b) { return a - b; });
      const hi = opt.max || sorted[Math.floor(sorted.length * 0.99)] * 1.05;
      const lo = opt.min !== undefined ? opt.min : Math.min(sorted[0], Math.min.apply(null, ys)) * 0.95;
      const x = function (v) { return pad.l + (Math.min(v, hi) - lo) / (hi - lo) * (w - pad.l - pad.r); };
      const y = function (v) { return h - pad.b - (Math.min(v, hi) - lo) / (hi - lo) * (h - pad.t - pad.b); };
      const g = el("g", { class: "grid" }, svg);
      niceTicks(lo, hi, 5).forEach(function (t) {
        el("line", { x1: pad.l, x2: w - pad.r, y1: y(t), y2: y(t) }, g);
        el("line", { x1: x(t), x2: x(t), y1: pad.t, y2: h - pad.b }, g);
        text(svg, pad.l - 8, y(t) + 4, U.fmtShort(t), { "text-anchor": "end" });
        text(svg, x(t), h - pad.b + 18, U.fmtShort(t), { "text-anchor": "middle" });
      });
      el("line", { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: U.cssVar("--ink-2"), "stroke-dasharray": "5 4", "stroke-width": 1.2 }, svg);
      if (opt.ref) {
        el("line", { x1: x(opt.ref), x2: x(opt.ref), y1: pad.t, y2: h - pad.b, stroke: U.cssVar("--muted"), "stroke-dasharray": "2 3" }, svg);
        el("line", { x1: pad.l, x2: w - pad.r, y1: y(opt.ref), y2: y(opt.ref), stroke: U.cssVar("--muted"), "stroke-dasharray": "2 3" }, svg);
      }
      const fill = color(opt.color || "--series-1");
      xs.forEach(function (xv, i) {
        const p = el("circle", { cx: x(xv), cy: y(ys[i]), r: 3.4, fill: fill, "fill-opacity": 0.5 }, svg);
        bindTip(p, "Thực tế <strong>" + U.fmtAuto(xv) + "</strong><br>Dự đoán <strong>" + U.fmtAuto(ys[i]) + "</strong>");
      });
      text(svg, pad.l + (w - pad.l - pad.r) / 2, h - 4, opt.xLabel || "Giá trị thực tế", { "text-anchor": "middle", class: "axis-label" });
      text(svg, 14, pad.t + (h - pad.t - pad.b) / 2, opt.yLabel || "Giá trị dự đoán", { transform: "rotate(-90 14 " + (pad.t + (h - pad.t - pad.b) / 2) + ")", "text-anchor": "middle", class: "axis-label" });
    });
  }

  /* ---------- đường: xs[], series [{name, color, values, band}] ---------- */
  function line(container, xs, series, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const h = opt.height || 260, pad = { t: 12, r: 14, b: 44, l: 56 };
      const svg = svgRoot(c, w, h, opt.aria);
      let all = [];
      series.forEach(function (s) { s.values.forEach(function (v, i) { all.push(v); if (s.band) { all.push(v + s.band[i]); all.push(v - s.band[i]); } }); });
      const lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), padV = (hi - lo) * 0.08;
      const minV = lo - padV, maxV = hi + padV;
      const x = function (v) { return pad.l + (v - xs[0]) / (xs[xs.length - 1] - xs[0]) * (w - pad.l - pad.r); };
      const y = function (v) { return h - pad.b - (v - minV) / (maxV - minV) * (h - pad.t - pad.b); };
      const g = el("g", { class: "grid" }, svg);
      niceTicks(minV, maxV, 5).forEach(function (t) {
        el("line", { x1: pad.l, x2: w - pad.r, y1: y(t), y2: y(t) }, g);
        text(svg, pad.l - 8, y(t) + 4, U.fmtShort(t), { "text-anchor": "end" });
      });
      xs.forEach(function (t) { text(svg, x(t), h - pad.b + 18, String(t), { "text-anchor": "middle" }); });
      series.forEach(function (s) {
        const col = color(s.color);
        if (s.band) {
          const up = xs.map(function (t, i) { return x(t) + "," + y(s.values[i] + s.band[i]); });
          const dn = xs.map(function (t, i) { return x(t) + "," + y(s.values[i] - s.band[i]); }).reverse();
          el("polygon", { points: up.concat(dn).join(" "), fill: col, "fill-opacity": 0.12 }, svg);
        }
        el("polyline", { points: xs.map(function (t, i) { return x(t) + "," + y(s.values[i]); }).join(" "), fill: "none", stroke: col, "stroke-width": 2.2 }, svg);
        xs.forEach(function (t, i) {
          const p = el("circle", { cx: x(t), cy: y(s.values[i]), r: 4.5, fill: col, stroke: U.cssVar("--surface"), "stroke-width": 2 }, svg);
          bindTip(p, "<strong>" + U.esc(s.name) + "</strong><br>" + (opt.xName || "x") + " = " + t + ": " + U.fmt(s.values[i], 3));
        });
      });
      if (opt.xLabel) text(svg, pad.l + (w - pad.l - pad.r) / 2, h - 4, opt.xLabel, { "text-anchor": "middle", class: "axis-label" });
      if (opt.yLabel) text(svg, 14, pad.t + (h - pad.t - pad.b) / 2, opt.yLabel, { transform: "rotate(-90 14 " + (pad.t + (h - pad.t - pad.b) / 2) + ")", "text-anchor": "middle", class: "axis-label" });
    });
  }

  /* ---------- heatmap tương quan (xanh – xám – đỏ, có ghi số) ---------- */
  function heatmap(container, cols, matrix, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const labelW = 86, size = Math.min((w - labelW - 8) / cols.length, 52), h = labelW + size * cols.length;
      const svg = svgRoot(c, labelW + size * cols.length + 8, h, opt.aria);
      svg.setAttribute("width", Math.min(w, labelW + size * cols.length + 8));
      function mix(v) {
        if (v === null) return U.cssVar("--surface-3");
        const a = Math.min(Math.abs(v), 1);
        const base = v >= 0 ? [220, 76, 70] : [42, 110, 210];
        const mid = [236, 236, 233];
        const m = mid.map(function (cc, i) { return Math.round(cc + (base[i] - cc) * a); });
        return "rgb(" + m.join(",") + ")";
      }
      cols.forEach(function (name, i) {
        text(svg, labelW - 6, labelW + i * size + size / 2 + 4, name, { "text-anchor": "end", "font-size": 11 });
        const t = text(svg, labelW + i * size + size / 2, labelW - 6, name, { "font-size": 11, transform: "rotate(-55 " + (labelW + i * size + size / 2) + " " + (labelW - 6) + ")" });
        t.setAttribute("text-anchor", "start");
      });
      matrix.forEach(function (row, i) {
        row.forEach(function (v, j) {
          const r = el("rect", { x: labelW + j * size + 1, y: labelW + i * size + 1, width: size - 2, height: size - 2, rx: 3, fill: mix(v) }, svg);
          if (v !== null && i !== j && Math.abs(v) >= 0.2 && size >= 30) {
            const t = text(svg, labelW + j * size + size / 2, labelW + i * size + size / 2 + 4, U.fmt(v, 2), { "text-anchor": "middle", "font-size": 10.5 });
            t.style.fill = Math.abs(v) > 0.55 ? "#fff" : "#1f2d36";
          }
          bindTip(r, "<strong>" + U.esc(cols[i]) + " × " + U.esc(cols[j]) + "</strong><br>ρ = " + (v === null ? "không đủ dữ liệu" : U.fmt(v, 3)));
        });
      });
    });
  }

  /* ---------- thanh xếp chồng 100%: rows [{label, parts:[{value, color, name}]}] ---------- */
  function stacked(container, rows, opt) {
    opt = opt || {};
    mount(container, function (c, w) {
      const rowH = 28, labelW = 96, pad = { t: 4, r: 56, b: 26, l: labelW }, h = pad.t + pad.b + rowH * rows.length;
      const svg = svgRoot(c, w, h, opt.aria);
      const x = function (v) { return pad.l + v * (w - pad.l - pad.r); };
      [0, 0.25, 0.5, 0.75, 1].forEach(function (t) {
        el("line", { x1: x(t), x2: x(t), y1: pad.t, y2: h - pad.b, stroke: U.cssVar("--grid") }, svg);
        text(svg, x(t), h - 8, U.fmt(t * 100, 0) + "%", { "text-anchor": "middle" });
      });
      rows.forEach(function (r, i) {
        const y = pad.t + i * rowH + 5, bh = rowH - 10;
        text(svg, pad.l - 10, y + bh / 2 + 4, r.label, { "text-anchor": "end" });
        let acc = 0;
        r.parts.forEach(function (p) {
          if (p.value <= 0) return;
          const rect = el("rect", { x: x(acc), y: y, width: Math.max(x(acc + p.value) - x(acc) - 1.5, 0.5), height: bh, rx: 3, fill: color(p.color) }, svg);
          bindTip(rect, "<strong>" + U.esc(r.label) + "</strong><br>" + U.esc(p.name) + ": " + U.pct(p.value));
          acc += p.value;
        });
        text(svg, w - pad.r + 8, y + bh / 2 + 4, U.pct(r.parts[0].value), { "font-weight": "600", fill: U.cssVar("--ink") });
      });
    });
  }

  window.Charts = { barH: barH, grouped: grouped, histogram: histogram, scatter: scatter, line: line, heatmap: heatmap, stacked: stacked, el: el, text: text };
})();
