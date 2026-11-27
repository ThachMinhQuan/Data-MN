/* Trang Mô hình: chọn biến đích, bảng so sánh, R², độ quan trọng, tán xạ, thí nghiệm tiền xử lý, sàng lọc, đối chứng */
(function () {
  "use strict";
  const MODEL_SHORT = { dummy: "Dummy", linear: "Linear", ridge: "Ridge", knn: "KNN", tree: "Cây CART", rf: "Random Forest" };
  const VARIANT = { V0: "Như code cũ", V1: "Gai → thiếu", V2: "+ cờ thiếu", V3: "+ kẹp, log", V4: "+ log đích", V5: "Loại cột > 90%" };
  let info = null;

  function kpi(label, value, note) {
    return '<div class="kpi fade-in"><div class="kpi__label">' + label + '</div><div class="kpi__value">' + value + '</div><div class="kpi__note">' + note + "</div></div>";
  }
  function setTable(id, head, rows, bestIdx) {
    const el = document.getElementById(id);
    const cap = el.querySelector("caption");
    let h = cap ? cap.outerHTML : "";
    h += "<thead><tr>" + head.map(function (c) { return '<th scope="col" class="' + (c[1] || "") + '">' + c[0] + "</th>"; }).join("") + "</tr></thead><tbody>";
    rows.forEach(function (r, k) {
      h += "<tr" + (k === bestIdx ? ' class="is-best"' : "") + ">" + r.map(function (v, i) { return '<td class="' + (head[i][1] || "") + '">' + v + "</td>"; }).join("") + "</tr>";
    });
    el.innerHTML = h + "</tbody>";
  }

  function drawScatter() {
    if (!info) return;
    const m = document.querySelector('input[name="smodel"]:checked').value;
    Charts.scatter(document.getElementById("scatterChart"), info.scatter.actual, info.scatter[m], {
      color: m === "rf" ? "--series-2" : "--series-1", ref: info.target === "Glucose" ? 7 : null,
      xLabel: "Giá trị thực tế (" + info.unit + ")", yLabel: "Giá trị dự đoán (" + info.unit + ")",
      aria: "Biểu đồ dự đoán so với thực tế của " + MODEL_SHORT[m]
    });
  }

  async function load(target) {
    try { info = await U.api("/api/model-info?target=" + encodeURIComponent(target)); } catch (e) { U.toast(e.message); return; }
    const best = info.models.find(function (m) { return m.key === info.best; });
    const dummy = info.models.find(function (m) { return m.key === "dummy"; });
    document.getElementById("mkpis").innerHTML =
      kpi("Mô hình được chọn", MODEL_SHORT[info.best], "Theo RMSE kiểm định chéo 5 lần") +
      kpi("R² tập kiểm tra", U.fmt(best.test_r2, 3), "CV: " + U.fmt(best.cv_r2, 3) + " · Dummy: " + U.fmt(dummy.test_r2, 3)) +
      kpi("MAE tập kiểm tra", U.fmtAuto(best.test_mae) + ' <small class="muted">' + info.unit + "</small>", "Dummy: " + U.fmtAuto(dummy.test_mae) + " " + info.unit) +
      kpi("Dữ liệu", U.fmt(info.n_rows, 0), "Train " + U.fmt(info.split.train, 0) + " · Val " + U.fmt(info.split.val, 0) + " · Test " + U.fmt(info.split.test, 0));

    const bestIdx = info.models.findIndex(function (m) { return m.key === info.best; });
    setTable("mTable", [["Mô hình"], ["RMSE CV", "num"], ["R² CV", "num"], ["R² train", "num"], ["R² test", "num"], ["MAE test", "num"], ["RMSE test", "num"], ["MAPE test", "num"]],
      info.models.map(function (m) {
        return [U.esc(m.name) + (m.key === info.best ? ' <span class="badge badge--info badge--plain">Chọn</span>' : ""),
          U.fmtAuto(m.cv_rmse) + ' <span class="muted">± ' + U.fmtAuto(m.cv_rmse_std) + "</span>", U.fmt(m.cv_r2, 3), U.fmt(m.train_r2, 3),
          U.fmt(m.test_r2, 3), U.fmtAuto(m.test_mae), U.fmtAuto(m.test_rmse), U.fmt(m.test_mape, 1) + "%"];
      }), bestIdx);

    Charts.barH(document.getElementById("r2Chart"), info.models.filter(function (m) { return m.key !== "dummy"; }).map(function (m) {
      return { label: MODEL_SHORT[m.key], value: m.test_r2, highlight: m.key === info.best,
        color: m.key === "rf" ? "--series-2" : m.key === "linear" ? "--series-1" : "--muted", note: "MAE " + U.fmtAuto(m.test_mae) + " " + info.unit };
    }), { valFmt: function (v) { return U.fmt(v, 3); }, tickFmt: function (v) { return U.fmt(v, 2); }, aria: "R² trên tập kiểm tra theo mô hình", labelW: 120 });

    Charts.barH(document.getElementById("impChart"), info.importance.slice(0, 8).map(function (d) {
      return { label: d.feature, value: Math.max(d.mean, 0), err: d.std, color: "--series-2" };
    }), { valFmt: function (v) { return U.fmt(v, 3); }, xLabel: "Mức tăng RMSE (" + info.unit + ")", aria: "Độ quan trọng hoán vị", labelW: 150 });

    drawScatter();

    const g = document.getElementById("glucoseOnly");
    g.hidden = !info.ablation;
    if (info.ablation) {
      const vs = Object.keys(VARIANT);
      const pick = function (model, key) { return vs.map(function (v) { return info.ablation.find(function (a) { return a.variant === v && a.model === model; })[key]; }); };
      Charts.grouped(document.getElementById("ablChart"), vs, [
        { name: "Linear Regression", color: "--series-1", values: pick("linear", "cv_r2"), errors: pick("linear", "cv_r2_std") },
        { name: "Random Forest", color: "--series-2", values: pick("rf", "cv_r2"), errors: pick("rf", "cv_r2_std") }
      ], { yLabel: "R² kiểm định chéo", valFmt: function (v) { return U.fmt(v, 3); }, tickFmt: function (v) { return U.fmt(v, 2); }, aria: "R² theo phương án tiền xử lý" });
      document.getElementById("ablList").innerHTML = vs.map(function (v) {
        const row = info.ablation.find(function (a) { return a.variant === v; });
        return "<li><strong>" + v + "</strong>: " + U.esc(row.description) + "</li>";
      }).join("");
      const dep = info.depth;
      Charts.line(document.getElementById("depthChart"), dep.map(function (d) { return d.max_depth; }), [
        { name: "Huấn luyện", color: "--series-1", values: dep.map(function (d) { return d.train_rmse; }) },
        { name: "Kiểm định chéo", color: "--series-2", values: dep.map(function (d) { return d.cv_rmse; }), band: dep.map(function (d) { return d.cv_rmse_std; }) }
      ], { xLabel: "Độ sâu tối đa của cây", yLabel: "RMSE (mmol/L)", xName: "độ sâu", aria: "RMSE theo độ sâu cây" });
      const names = { y_true: "Glucose thực tế (giới hạn trên)", dummy: "Dummy", linear: "Linear Regression", ridge: "Ridge", knn: "KNN", tree: "Cây CART", rf: "Random Forest" };
      setTable("scrTable", [["Nguồn giá trị"], ["Phát hiện đúng (TP)", "num"], ["Báo nhầm (FP)", "num"], ["Bỏ sót (FN)", "num"], ["Recall", "num"], ["Precision", "num"]],
        info.screening.map(function (s) {
          return [names[s.model], s.tp, s.fp, s.fn, U.fmt(s.recall, 3), s.precision === null ? "—" : U.fmt(s.precision, 3)];
        }), 0);
    }

    setTable("bmTable", [["Mô hình"], ["R² CV", "num"], ["R² test", "num"], ["MAE test", "num"], ["RMSE test", "num"]],
      info.benchmark.models.map(function (m) { return [U.esc(m.name), U.fmt(m.cv_r2, 3), U.fmt(m.test_r2, 3), U.fmt(m.test_mae, 1), U.fmt(m.test_rmse, 1)]; }));
  }

  document.querySelectorAll('input[name="mtarget"]').forEach(function (r) { r.addEventListener("change", function () { load(r.value); }); });
  document.querySelectorAll('input[name="smodel"]').forEach(function (r) { r.addEventListener("change", drawScatter); });
  load(document.querySelector('input[name="mtarget"]:checked').value);
})();
