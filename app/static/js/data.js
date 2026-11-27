/* Trang Khám phá dữ liệu: số liệu tổng quan, histogram giá trị gai, tỉ lệ số đo thật, tương quan, bảng làm sạch */
(function () {
  "use strict";
  const LAB = ["Glucose", "HbA1C", "Cholesterol", "HDL", "LDL", "Triglycerid", "Creatinine", "Ure", "AcidUric", "AST", "ALT"];

  function kpi(label, value, note) {
    return '<div class="kpi fade-in"><div class="kpi__label">' + label + '</div><div class="kpi__value">' + value + '</div><div class="kpi__note">' + note + "</div></div>";
  }

  async function loadHist(col, btn) {
    document.querySelectorAll("#colPicker .chip-btn").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
    try {
      const h = await U.api("/api/histogram?col=" + encodeURIComponent(col));
      Charts.histogram(document.getElementById("histChart"), h.edges, h.counts, h.spike_bin,
        { xLabel: col + (h.unit ? " (" + h.unit + ")" : ""), yLabel: "Số dòng", aria: "Histogram cột " + col });
      document.getElementById("histNote").textContent = h.is_placeholder
        ? "Giá trị " + U.fmtShort(h.spike_value, 3) + " xuất hiện " + U.fmt(h.spike_count, 0) + " lần (" + U.pct(h.spike_share) + " số dòng). Đã ẩn " + U.fmt(h.clipped, 0) + " giá trị lớn hơn phân vị 98% để dễ quan sát."
        : "Cột này không có giá trị gai.";
    } catch (e) { U.toast(e.message); }
  }

  function table(id, head, rows) {
    const el = document.getElementById(id);
    let h = "<thead><tr>" + head.map(function (c) { return '<th scope="col" class="' + (c[1] || "") + '">' + c[0] + "</th>"; }).join("") + "</tr></thead><tbody>";
    rows.forEach(function (r) { h += "<tr>" + r.map(function (v, i) { return '<td class="' + (head[i][1] || "") + '">' + v + "</td>"; }).join("") + "</tr>"; });
    el.insertAdjacentHTML("beforeend", h + "</tbody>");
  }

  async function init() {
    let d;
    try { d = await U.api("/api/data-summary"); } catch (e) { U.toast(e.message); return; }
    const o = d.overview;
    document.getElementById("ratio").textContent = U.fmt(d.ratio, 1);
    document.getElementById("kpis").innerHTML =
      kpi("Bệnh nhân", U.fmt(o.rows, 0), o.cols + " cột · " + U.fmt(o.label_pos, 0) + " mang nhãn có nguy cơ") +
      kpi("Ô thiếu thật sự", U.fmt(d.missing.reduce(function (s, m) { return s + m.clean_missing; }, 0), 0), "Tệp gốc chỉ có " + U.fmt(o.raw_missing, 0) + " ô trống") +
      kpi("Cột có giá trị gai", o.placeholder_cols + "/11", "Mọi cột xét nghiệm, trừ Tuổi") +
      kpi("Nhãn khớp Glucose ≥ 7", U.pct(o.rule_agree), "Trên " + U.fmt(o.rule_n, 0) + " bệnh nhân — dấu hiệu rò rỉ");

    const picker = document.getElementById("colPicker");
    ["Glucose", "Creatinine", "Ure", "AST", "ALT", "Cholesterol", "Triglycerid", "HbA1C", "HDL", "AcidUric"].forEach(function (c, i) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "chip-btn"; b.textContent = c;
      b.addEventListener("click", function () { loadHist(c, b); });
      picker.appendChild(b);
      if (i === 0) loadHist(c, b);
    });

    const rows = d.missing.filter(function (m) { return LAB.indexOf(m.column) >= 0 || m.column === "Tuoi"; }).map(function (m) {
      const n = m.measured + m.clean_missing;
      return { label: m.column, parts: [
        { value: m.measured / n, color: "--series-1", name: "Số đo thật" },
        { value: m.placeholder / n, color: "--series-2", name: "Giá trị gai" },
        { value: m.raw_missing / n, color: "--muted", name: "Ô trống gốc" }] };
    }).sort(function (a, b) { return b.parts[0].value - a.parts[0].value; });
    Charts.stacked(document.getElementById("stackChart"), rows, { aria: "Tỉ lệ số đo thật theo cột" });

    Charts.heatmap(document.getElementById("corrChart"), d.corr.cols, d.corr.values, { aria: "Ma trận tương quan Spearman" });

    const ph = d.placeholders.slice().sort(function (a, b) { return b.share - a.share; });
    table("phTable", [["Cột"], ["Giá trị gai", "num"], ["Số lần", "num"], ["Giá trị thứ 2 (số lần)", "num"], ["Tỉ số", "num"], ["Tỉ lệ dòng", "num"], ["Kết luận"]],
      ph.map(function (p) {
        return [U.esc(p.column), U.fmtShort(p.value, 3), U.fmt(p.count, 0), U.fmtShort(p.second_value, 3) + " (" + p.second_count + ")", U.fmt(p.ratio, 1), U.pct(p.share),
          p.is_placeholder ? '<span class="badge badge--warn">Giá trị gai</span>' : '<span class="badge badge--ok">Bình thường</span>'];
      }));
    table("fixTable", [["Cột"], ["Dòng", "num"], ["Giá trị gốc", "num"], ["Sau sửa", "num"]],
      d.decimal_fixes.map(function (f) { return [U.esc(f.column), f.row, U.fmtAuto(f.old), U.fmt(f.new, 3)]; }));
    table("harmTable", [["Cột"], ["Giá trị gốc"], ["Sau đồng bộ"], ["Số dòng", "num"]],
      d.harmonize.map(function (h) { return [U.esc(h.column), U.esc(h.raw), U.esc(h.mapped), U.fmt(h.count, 0)]; }));
  }
  init();
})();
