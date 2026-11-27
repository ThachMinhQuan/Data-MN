/* Trang Dự báo: chọn biến đích, nhập liệu có kiểm tra tức thời, nạp mẫu / bệnh nhân thật, hiển thị kết quả */
(function () {
  "use strict";
  const { fields, presets, targets, stats } = window.APP;
  const form = document.getElementById("predictForm");
  const resultEmpty = document.getElementById("resultEmpty");
  const resultBody = document.getElementById("resultBody");
  const submitBtn = document.getElementById("submitBtn");
  const GENDER_REF = { Creatinine: { "Nam": [62, 106], "Nữ": [44, 88] }, AcidUric: { "Nam": [150, 420], "Nữ": [150, 360] } };
  let sample = null; // {target, actual, row}

  const numericFields = Object.keys(fields).filter(function (k) { return k !== "GioiTinh"; });
  const input = function (name) { return document.getElementById("f-" + name); };
  const fieldBox = function (name) { return form.querySelector('[data-field="' + name + '"]'); };
  const target = function () { return form.querySelector('input[name="target"]:checked').value; };
  const gender = function () { return form.querySelector('input[name="GioiTinh"]:checked').value; };

  function parseNum(raw) {
    const s = String(raw).trim().replace(/\s/g, "");
    if (s === "") return null;
    const norm = (s.split(",").length === 2 && s.indexOf(".") === -1) ? s.replace(",", ".") : s;
    const v = Number(norm);
    return Number.isFinite(v) ? v : NaN;
  }

  function status(name, v) {
    const f = fields[name];
    const ref = (GENDER_REF[name] && GENDER_REF[name][gender()]) || f.ref;
    if (!ref) return null;
    if (name === "HDL") return v < ref[0] ? ["Thấp", "warn"] : ["Đạt", "ok"];
    if ((name === "Glucose" && v >= 7) || (name === "HbA1C" && v >= 6.5)) return ["Vượt ngưỡng ĐTĐ", "bad"];
    if (v < ref[0]) return ["Thấp", "warn"];
    if (v > ref[1] * 2) return ["Tăng nhiều", "bad"];
    if (v > ref[1]) return ["Cao", "warn"];
    return ["Bình thường", "ok"];
  }

  function setError(name, msg) {
    const box = fieldBox(name);
    if (!box) return;
    box.classList.toggle("has-error", !!msg);
    const err = box.querySelector(".field__error");
    if (err) err.textContent = msg || "";
    const inp = input(name);
    if (inp) inp.setAttribute("aria-invalid", msg ? "true" : "false");
  }

  function validateField(name) {
    const inp = input(name);
    if (!inp || name === target()) return true;
    const f = fields[name];
    const v = parseNum(inp.value);
    const statusEl = fieldBox(name).querySelector(".field__status");
    statusEl.innerHTML = "";
    if (v === null) {
      if (f.required) { setError(name, "Vui lòng nhập " + f.label.toLowerCase() + "."); return false; }
      setError(name, ""); return true;
    }
    if (Number.isNaN(v)) { setError(name, f.label + " phải là số (ví dụ 5,6)."); return false; }
    if (v < f.valid[0] || v > f.valid[1]) {
      setError(name, "Nhập trong khoảng " + U.fmtShort(f.valid[0]) + " – " + U.fmtShort(f.valid[1]) + " " + f.unit + ".");
      return false;
    }
    setError(name, "");
    const st = status(name, v);
    if (st) statusEl.innerHTML = '<span class="badge badge--' + st[1] + '">' + st[0] + "</span>";
    return true;
  }

  function applyTarget() {
    const t = target();
    numericFields.forEach(function (name) {
      const box = fieldBox(name), inp = input(name);
      const isT = name === t;
      box.classList.toggle("is-target", isT);
      inp.disabled = isT;
      const hint = box.querySelector(".field__hint");
      if (isT) {
        inp.dataset.saved = inp.value;
        inp.value = "";
        inp.placeholder = "Mô hình sẽ dự báo";
        setError(name, "");
        box.querySelector(".field__status").innerHTML = '<span class="target-flag">' + U.icon("target", 14) + " Đang dự báo</span>";
        hint.textContent = fields[name].hint;
      } else {
        if (inp.dataset.saved !== undefined) { inp.value = inp.dataset.saved; delete inp.dataset.saved; }
        inp.placeholder = fields[name].required ? "Bắt buộc" : "Chưa xét nghiệm";
        validateField(name);
      }
    });
    clearResult();
  }

  function fill(values) {
    numericFields.forEach(function (name) {
      const v = values[name];
      const inp = input(name);
      delete inp.dataset.saved;
      inp.value = (v === null || v === undefined) ? "" : String(+(+v).toFixed(3)).replace(".", ",");
    });
    if (values.GioiTinh) form.querySelector('input[name="GioiTinh"][value="' + values.GioiTinh + '"]').checked = true;
    applyTarget();
  }

  function setPressed(btn) {
    form.querySelectorAll("[data-preset]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
  }

  form.querySelectorAll('input[name="target"]').forEach(function (r) { r.addEventListener("change", function () { sample = null; applyTarget(); }); });
  form.querySelectorAll('input[name="GioiTinh"]').forEach(function (r) { r.addEventListener("change", function () { numericFields.forEach(validateField); }); });
  numericFields.forEach(function (name) {
    const inp = input(name);
    inp.addEventListener("blur", function () { validateField(name); });
    inp.addEventListener("input", function () { sample = null; if (fieldBox(name).classList.contains("has-error")) validateField(name); });
  });

  form.querySelectorAll("[data-preset]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      sample = null;
      fill(presets[btn.dataset.preset].values);
      setPressed(btn);
      U.toast("Đã nạp mẫu: " + presets[btn.dataset.preset].label);
    });
  });

  document.getElementById("resetBtn").addEventListener("click", function () {
    sample = null;
    fill({ GioiTinh: "Nam" });
    numericFields.forEach(function (n) { setError(n, ""); fieldBox(n).querySelector(".field__status").innerHTML = ""; });
    applyTarget();
    setPressed(null);
    input("Tuoi").focus();
  });

  document.getElementById("sampleBtn").addEventListener("click", async function () {
    const btn = this;
    btn.disabled = true;
    try {
      const t = target();
      const data = await U.api("/api/sample?target=" + encodeURIComponent(t));
      const values = Object.assign({}, data.values);
      fill(values);
      sample = { target: t, actual: data.actual, row: data.row };
      setPressed(null);
      U.toast("Đã nạp bệnh nhân ở dòng " + data.row + " của tệp dữ liệu (tập kiểm tra)");
    } catch (e) {
      U.toast(e.message);
    } finally {
      btn.disabled = false;
    }
  });

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    const t = target();
    let firstBad = null;
    numericFields.forEach(function (n) { if (!validateField(n) && !firstBad) firstBad = input(n); });
    if (firstBad) { firstBad.focus(); U.toast("Vui lòng kiểm tra các ô được đánh dấu đỏ."); return; }
    const values = { GioiTinh: gender() };
    numericFields.forEach(function (n) { if (n !== t) values[n] = input(n).value; });
    setLoading(true);
    try {
      const data = await U.api("/api/predict", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ target: t, values: values })
      });
      renderResult(data);
    } catch (err) {
      if (err.fields) {
        let first = null;
        Object.keys(err.fields).forEach(function (n) { setError(n, err.fields[n]); if (!first && input(n)) first = input(n); });
        if (first) first.focus();
      }
      U.toast(err.message);
    } finally {
      setLoading(false);
    }
  });

  function setLoading(on) {
    submitBtn.disabled = on;
    submitBtn.querySelector(".btn__text").textContent = on ? "Đang dự báo…" : "Dự báo";
    submitBtn.querySelector(".btn__icon").innerHTML = on ? U.icon("loader", 20, "spin") : U.icon("activity", 20);
  }

  function clearResult() {
    resultBody.hidden = true;
    resultBody.innerHTML = "";
    resultEmpty.hidden = false;
  }

  /* ---------- thước đo vùng tham chiếu ---------- */
  function gauge(info, value, mae, actual) {
    const W = 520, H = 76, L = 12, R = 12, top = 34, bh = 18;
    const lo = info.scale[0], hi = info.scale[1];
    const x = function (v) { return L + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (W - L - R); };
    const fillFor = { ok: "--ok-bg", warn: "--warn-bg", bad: "--bad-bg" };
    const lineFor = { ok: "--ok", warn: "--warn", bad: "--bad" };
    let s = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Giá trị dự báo ' + U.fmtAuto(value) + " " + info.unit + ' trên thang tham chiếu">';
    info.zones.forEach(function (z, i) {
      const rx = (i === 0 || i === info.zones.length - 1) ? 6 : 0;
      s += '<rect x="' + x(z[0]) + '" y="' + top + '" width="' + (x(z[1]) - x(z[0]) - 2) + '" height="' + bh + '" rx="' + rx + '" fill="' + U.cssVar(lineFor[z[3]]) + '" fill-opacity=".32"/>';
    });
    info.zones.slice(1).forEach(function (z) {
      s += '<text x="' + x(z[0]) + '" y="' + (top + bh + 15) + '" text-anchor="middle" font-size="11" fill="' + U.cssVar("--muted") + '">' + U.fmtShort(z[0]) + "</text>";
    });
    const a = x(value - mae), b = x(value + mae);
    s += '<rect x="' + a + '" y="' + (top - 5) + '" width="' + Math.max(b - a, 2) + '" height="' + (bh + 10) + '" rx="5" fill="' + U.cssVar("--primary") + '" fill-opacity=".16" stroke="' + U.cssVar("--primary") + '" stroke-opacity=".5" stroke-dasharray="3 3"/>';
    const xv = x(value);
    s += '<line x1="' + xv + '" x2="' + xv + '" y1="' + (top - 9) + '" y2="' + (top + bh + 5) + '" stroke="' + U.cssVar("--ink") + '" stroke-width="2.5"/>';
    s += '<polygon points="' + (xv - 7) + "," + (top - 18) + " " + (xv + 7) + "," + (top - 18) + " " + xv + "," + (top - 9) + '" fill="' + U.cssVar("--ink") + '"/>';
    s += '<text x="' + Math.min(Math.max(xv, 40), W - 40) + '" y="' + (top - 22) + '" text-anchor="middle" font-size="12.5" font-weight="700" fill="' + U.cssVar("--ink") + '">Dự báo ' + U.fmtAuto(value) + "</text>";
    if (actual !== null && actual !== undefined) {
      const xa = x(actual);
      s += '<rect x="' + (xa - 6) + '" y="' + (top + bh / 2 - 6) + '" width="12" height="12" transform="rotate(45 ' + xa + " " + (top + bh / 2) + ')" fill="' + U.cssVar("--series-2") + '" stroke="' + U.cssVar("--surface") + '" stroke-width="2"/>';
    }
    return s + "</svg>";
  }

  function advice(t, zone, checks, stat) {
    const out = [];
    if (t === "Glucose") {
      if (zone.level === "bad") out.push("Giá trị dự báo ở vùng ngưỡng đái tháo đường: nên đo đường huyết lúc đói trực tiếp, kết hợp HbA1C hoặc nghiệm pháp dung nạp glucose (OGTT) để xác định.");
      else if (zone.level === "warn") out.push("Giá trị dự báo ở vùng ranh giới: nên xét nghiệm lại đường huyết sau 3 – 6 tháng; kiểm soát cân nặng, hạn chế tinh bột hấp thu nhanh, vận động tối thiểu 150 phút/tuần.");
      else out.push("Giá trị dự báo trong vùng bình thường: duy trì chế độ ăn cân bằng và khám sức khỏe định kỳ.");
    } else if (t === "Creatinine") {
      if (zone.level !== "ok") out.push("Creatinine dự báo cao hơn bình thường: nên đánh giá chức năng thận (Creatinine, eGFR, tổng phân tích nước tiểu), nhất là ở người tiểu đường hoặc tăng huyết áp.");
      else out.push("Creatinine dự báo trong vùng bình thường; vẫn nên kiểm tra chức năng thận định kỳ nếu có bệnh nền.");
    } else {
      if (zone.level !== "ok") out.push("ALT dự báo tăng: nên kiểm tra men gan trực tiếp, cân nhắc siêu âm gan; hạn chế rượu bia và thuốc không cần thiết.");
      else out.push("ALT dự báo trong vùng bình thường.");
    }
    const bad = checks.filter(function (c) { return c.level === "bad"; }).map(function (c) { return c.label; });
    if (bad.length) out.push("Chỉ số đã nhập vượt ngưỡng đáng chú ý: " + bad.join(", ") + " — cần được bác sĩ đánh giá, độc lập với kết quả dự báo.");
    if (stat && stat.level === "warn") out.push("Mô hình cho chỉ số này có độ tin cậy thấp trên tập kiểm tra; kết quả chỉ để tham khảo, không thay cho xét nghiệm trực tiếp.");
    return out;
  }

  let lastResult = null;
  document.addEventListener("themechange", function () { if (lastResult && !resultBody.hidden) renderResult(lastResult, true); });

  function renderResult(d, quiet) {
    lastResult = d;
    const info = targets[d.target], stat = stats[d.target];
    const best = d.predictions.find(function (p) { return p.best; });
    const actual = (sample && sample.target === d.target) ? sample.actual : null;
    const ranges = info.zones.filter(function (z) { return z[3] === "ok"; }).map(function (z) { return U.fmtShort(z[0]) + " – " + U.fmtShort(z[1]); });
    let h = "";
    h += '<div class="fade-in">';
    h += '<div class="result-label">' + U.esc(info.title) + " dự báo · " + U.esc(best.name) + "</div>";
    h += '<div class="result-main"><div class="result-value">' + U.fmtAuto(best.value) + "<small>" + info.unit + "</small></div>";
    h += '<span class="badge badge--' + d.zone.level + '">' + U.esc(d.zone.label) + "</span></div>";
    h += '<div class="result-range">Sai số trung bình trên tập kiểm tra: ± ' + U.fmtAuto(best.mae) + " " + info.unit + " (MAE) · Vùng bình thường " + ranges.join(", ") + " " + info.unit + "</div>";
    h += '<div class="gauge">' + gauge(info, best.value, best.mae, actual) + "</div>";
    h += '<div class="gauge-legend"><span><i class="swatch" style="background:' + U.cssVar("--ink") + '"></i>Giá trị dự báo</span>';
    h += '<span><i class="swatch" style="background:' + U.cssVar("--primary") + ';opacity:.35"></i>± sai số trung bình</span>';
    if (actual !== null) h += '<span><i class="swatch" style="background:' + U.cssVar("--series-2") + '"></i>Giá trị thật</span>';
    h += "</div><div class=\"gauge-legend\">";
    const lineFor = { ok: "--ok", warn: "--warn", bad: "--bad" };
    info.zones.forEach(function (z) {
      h += '<span><i class="swatch" style="background:' + U.cssVar(lineFor[z[3]]) + ';opacity:.45"></i>' + z[2] + " (" + U.fmtShort(z[0]) + " – " + U.fmtShort(z[1]) + ")</span>";
    });
    h += "</div>";
    if (actual !== null) {
      const err = best.value - actual;
      h += '<div class="actual-box"><span>' + U.icon("target", 16) + " Giá trị thật của bệnh nhân (dòng " + sample.row + "): <strong>" + U.fmtAuto(actual) + " " + info.unit + "</strong></span>";
      h += '<span class="badge badge--' + (Math.abs(err) <= best.mae ? "ok" : "warn") + '">Lệch ' + (err > 0 ? "+" : "") + U.fmtAuto(err) + "</span></div>";
    }
    h += '<div class="subhead">So sánh mô hình</div><div class="model-rows">';
    d.predictions.forEach(function (p) {
      h += '<div class="model-row' + (p.best ? " is-best" : "") + '"><span class="model-row__name">' + U.esc(p.name) + (p.best ? ' <span class="badge badge--info badge--plain">' + U.icon("star", 12) + " Chọn theo CV</span>" : "") + "</span>";
      h += '<span class="model-row__val">' + U.fmtAuto(p.value) + " " + info.unit + "</span>";
      h += '<span class="model-row__meta">Trên tập kiểm tra: R² ' + U.fmt(p.r2, 3) + " · MAE " + U.fmtAuto(p.mae) + " · RMSE " + U.fmtAuto(p.rmse) + "</span></div>";
    });
    h += "</div>";
    if (d.missing.length) {
      h += '<div class="callout callout--info">' + U.icon("info", 18) + "<p>Đã dùng " + d.n_provided + "/" + d.n_features + " chỉ số đầu vào. Các ô bỏ trống (" + U.esc(d.missing.join(", ")) + ") được mô hình xử lý như “chưa xét nghiệm”.</p></div>";
    }
    if (d.checks.length) {
      h += '<div class="subhead">Đối chiếu chỉ số đã nhập</div><ul class="check-list">';
      d.checks.forEach(function (c) {
        h += "<li><span>" + U.esc(c.label) + '</span><span class="num muted">' + U.fmtAuto(c.value) + " " + c.unit + '</span><span class="badge badge--' + c.level + '">' + U.esc(c.status || "—") + "</span></li>";
      });
      h += "</ul>";
    }
    h += '<div class="subhead">Gợi ý</div><ul class="advice">';
    advice(d.target, d.zone, d.checks, stat).forEach(function (a) { h += "<li>" + U.esc(a) + "</li>"; });
    h += "</ul>";
    h += '<div class="callout callout--warn" style="margin-top:16px">' + U.icon("alert", 18) + "<p>Kết quả mang tính tham khảo, dựa trên mô hình học từ bộ dữ liệu của đề tài; các chỉ số chỉ thể hiện mối liên quan, không phải nguyên nhân. Không thay thế chẩn đoán của bác sĩ.</p></div>";
    h += "</div>";
    resultBody.innerHTML = h;
    resultEmpty.hidden = true;
    resultBody.hidden = false;
    if (!quiet && window.innerWidth < 1024) document.getElementById("resultCard").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  applyTarget();
})();
