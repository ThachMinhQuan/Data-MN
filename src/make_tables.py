"""Sinh bảng LaTeX (report/tables/*.tex) và macro số liệu (numbers.tex) từ kết quả trong outputs/.

Chạy: python -m src.make_tables  — mọi con số trong báo cáo đọc từ đây, không gõ tay.
"""
from __future__ import annotations

import json

import pandas as pd

from src import config as C

AUDIT = C.OUT_DIR / "audit"
MODEL_VN = {"dummy": "Dummy (trung bình)", "linear": "Linear Regression", "ridge": "Ridge",
            "knn": "KNN Regression", "tree": "Cây hồi quy CART", "rf": "Random Forest", "y_true": "Glucose thực tế"}
PARAM_VN = {"alpha": r"$\alpha$", "n_neighbors": "$k$", "weights": "trọng số", "max_depth": "max\\_depth",
            "min_samples_leaf": "min\\_samples\\_leaf", "max_features": "max\\_features",
            "n_estimators": "n\\_estimators"}


VALUE_VN = {"uniform": "đều", "distance": "theo khoảng cách", None: "không giới hạn"}


def num(x: float, d: int = 3) -> str:
    """Định dạng số thực kiểu Việt Nam: dấu phẩy thập phân, dấu chấm phân cách nghìn."""
    if pd.isna(x):
        return "--"
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def integer(x: float) -> str:
    """Số nguyên có dấu chấm phân cách nghìn."""
    return f"{int(x):,}".replace(",", ".")


def pct(x: float, d: int = 1) -> str:
    """Phần trăm kiểu Việt Nam (đã có ký hiệu %, thoát cho LaTeX)."""
    return num(x * 100, d) + r"\%"


def tex(s: str) -> str:
    """Thoát ký tự đặc biệt LaTeX trong chuỗi."""
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


def write_table(name: str, colspec: str, header: list[str], rows: list[list[str]]) -> None:
    """Ghi phần thân tabularx (đường kẻ đầy đủ) vào report/tables/<name>.tex."""
    lines = [rf"\begin{{tabularx}}{{\linewidth}}{{{colspec}}}", r"\hline",
             " & ".join(rf"\thead{{{h}}}" for h in header) + r"\\ \hline"]
    lines += [" & ".join(r) + r"\\ \hline" for r in rows]
    lines.append(r"\end{tabularx}")
    C.TAB_DIR.mkdir(parents=True, exist_ok=True)
    (C.TAB_DIR / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def tables_audit(overview: dict) -> dict[str, str]:
    """Bảng của phần hiểu dữ liệu và làm sạch."""
    raw = pd.read_csv(AUDIT / "describe_raw.csv").set_index("column")
    ms = pd.read_csv(AUDIT / "missing_summary.csv").set_index("column")
    rows = []
    for col, (meaning, unit, kind) in C.COLUMN_INFO.items():
        miss = integer(ms.loc[col, "raw_missing"]) if col in ms.index else "0"
        rows.append([tex(col), meaning, tex(unit), kind, miss])
    write_table("data_dictionary", "|L{3.2cm}|Y|L{1.5cm}|L{2.0cm}|C{1.6cm}|",
                ["Cột", "Ý nghĩa", "Đơn vị", "Kiểu thuộc tính", "Ô trống gốc"], rows)

    rows = [[tex(c), integer(r["count"]), num(r["mean"], 2), num(r["std"], 2), num(r["min"], 2),
             num(r["q1"], 2), num(r["median"], 2), num(r["q3"], 2), num(r["max"], 1)]
            for c, r in raw.iterrows()]
    write_table("describe_raw", "|L{2.1cm}|*{8}{>{\\raggedleft\\arraybackslash}X|}",
                ["Cột", "Số giá trị", "Trung bình", "Độ lệch chuẩn", "Min", "Q1", "Trung vị", "Q3", "Max"],
                rows)

    h = pd.read_csv(AUDIT / "harmonize.csv")
    rows = [[tex(r.column), tex(r.raw), tex(r.mapped), integer(r["count"])] for _, r in h.iterrows()]
    write_table("harmonize", "|L{3.6cm}|Y|L{3.2cm}|C{2.0cm}|",
                ["Cột", "Giá trị gốc trong tệp", "Giá trị sau đồng bộ", "Số dòng"], rows)

    d = pd.read_csv(AUDIT / "decimal_fixes.csv")
    rows = [[tex(r.column), integer(r.row), num(r.old, 1), num(r.new, 3), f"$\\div {integer(r.factor)}$"]
            for _, r in d.iterrows()]
    write_table("decimal_fixes", "|L{2.6cm}|C{2.4cm}|Y|Y|C{2.4cm}|",
                ["Cột", "Dòng trong tệp", "Giá trị gốc", "Giá trị sau sửa", "Phép sửa"], rows)

    ph = pd.read_csv(AUDIT / "placeholders.csv")
    rows = [[tex(r.column), num(r.value, 3).rstrip("0").rstrip(","), integer(r["count"]),
             f"{num(r.second_value, 3).rstrip('0').rstrip(',')} ({integer(r.second_count)})",
             num(r.ratio, 1), pct(r.share), "Có" if r.is_placeholder else "Không"]
            for _, r in ph.sort_values("share", ascending=False).iterrows()]
    write_table("placeholders", "|L{2.1cm}|Y|C{1.5cm}|L{2.6cm}|C{1.5cm}|C{1.5cm}|C{1.5cm}|",
                ["Cột", "Giá trị mode", "Số lần", "Giá trị thứ 2 (số lần)", "Tỉ số", "Tỉ lệ dòng",
                 "Là giá trị gai"], rows)

    rows = [[tex(c), integer(r.raw_missing), integer(r.placeholder), integer(r.clean_missing),
             pct(r.clean_missing_share), integer(r.measured)] for c, r in ms.iterrows()]
    write_table("missing_summary", "|L{2.4cm}|Y|Y|Y|Y|Y|",
                ["Cột", "Ô trống gốc", "Giá trị gai", "Tổng thiếu sau xử lý", "Tỉ lệ thiếu",
                 "Số đo thật"], rows)

    cl = pd.read_csv(AUDIT / "describe_clean.csv").set_index("column")
    iq = pd.read_csv(AUDIT / "iqr_outliers.csv").set_index("column")
    rows = [[tex(c), integer(r["count"]), num(r["mean"], 2), num(r["median"], 2), num(r["std"], 2),
             num(r["skew"], 2), num(iq.loc[c, "upper"], 2),
             integer(iq.loc[c, "n_low"] + iq.loc[c, "n_high"])] for c, r in cl.iterrows()]
    write_table("describe_clean", "|L{2.1cm}|*{7}{>{\\raggedleft\\arraybackslash}X|}",
                ["Cột", "Số đo thật", "Trung bình", "Trung vị", "Độ lệch chuẩn", "Độ lệch (skew)",
                 "Cận trên IQR", "Số ngoại lai"], rows)

    chi = overview["chi2_gender"]
    t = chi["table"]
    rows = []
    for g in ["Nam", "Nữ"]:
        a, b = t["0"][g], t["1"][g]
        rows.append([g, integer(a), integer(b), integer(a + b), pct(b / (a + b))])
    write_table("chi2_gender", "|L{2.6cm}|Y|Y|Y|Y|",
                ["Giới tính", "Không nguy cơ", "Có nguy cơ", "Tổng", "Tỉ lệ có nguy cơ"], rows)
    return {}


def tables_models(summary: dict, metrics: dict) -> None:
    """Bảng tinh chỉnh, CV, val, test và so sánh mục tiêu."""
    g = summary[C.MAIN_TARGET]
    rows = []
    for m in ["ridge", "knn", "tree", "rf"]:
        bp = dict(g["best_params"][m])
        log_t = bp.pop("log_target")
        grid = {"ridge": "$\\alpha \\in \\{0{,}01; 0{,}1; 1; 10; 100\\}$",
                "knn": "$k \\in \\{5, 15, 30, 50\\}$; trọng số đều / theo khoảng cách",
                "tree": "max\\_depth $\\in \\{3,5,8,12\\}$; min\\_samples\\_leaf $\\in \\{5,20,50\\}$",
                "rf": "300 cây; max\\_depth $\\in \\{\\text{không giới hạn}, 8, 16\\}$; "
                      "min\\_samples\\_leaf $\\in \\{1,5,15\\}$; max\\_features $\\in \\{0{,}33; 0{,}6; 1\\}$"}[m]
        best = "; ".join(f"{PARAM_VN[k]} = {num(v, 2).rstrip('0').rstrip(',') if isinstance(v, float) else tex(VALUE_VN.get(v, v))}"
                         for k, v in bp.items() if k != "n_estimators")
        rows.append([MODEL_VN[m], grid, best + ("; log mục tiêu" if log_t else "; không log mục tiêu")])
    write_table("hyperparams", "|L{2.6cm}|Y|L{4.6cm}|", ["Mô hình", "Không gian tìm kiếm",
                                                         "Tham số tốt nhất (CV)"], rows)

    for tag in C.TARGETS + ["benchmark"]:
        cv = pd.read_csv(C.OUT_DIR / f"cv_results_{tag}.csv")
        best = summary[tag]["best_model"]
        rows = []
        for _, r in cv.iterrows():
            name = MODEL_VN[r.model] + (" $\\star$" if r.model == best else "")
            rows.append([name, f"{num(r.cv_rmse)} $\\pm$ {num(r.cv_rmse_std)}", num(r.cv_mae),
                         num(r.cv_r2), num(r.train_r2), num(r.val_rmse), num(r.val_r2)])
        write_table(f"cv_{tag}", "|L{3.7cm}|Y|Y|Y|Y|Y|Y|",
                    ["Mô hình", "RMSE CV ($\\pm$ độ lệch)", "MAE CV", "R² CV", "R² train", "RMSE val",
                     "R² val"], rows)
        te = pd.read_csv(C.OUT_DIR / f"test_results_{tag}.csv")
        rows = [[MODEL_VN[r.model] + (" $\\star$" if r.model == best else ""), num(r.mae), num(r.rmse),
                 num(r.r2), num(r.mape, 1) + r"\%"] for _, r in te.iterrows()]
        write_table(f"test_{tag}", "|L{4.4cm}|Y|Y|Y|Y|", ["Mô hình", "MAE", "RMSE", "R²", "MAPE"], rows)

    ab = pd.read_csv(C.OUT_DIR / "ablation.csv")
    rows = []
    for v, grp in ab.groupby("variant", sort=False):
        lr, rf = grp[grp.model == "linear"].iloc[0], grp[grp.model == "rf"].iloc[0]
        rows.append([v, tex(lr.description), integer(lr.n_features), num(lr.cv_rmse), num(lr.cv_r2),
                     num(rf.cv_rmse), num(rf.cv_r2)])
    write_table("ablation", "|C{0.9cm}|Y|C{1.2cm}|C{1.5cm}|C{1.3cm}|C{1.5cm}|C{1.3cm}|",
                ["PA", "Phương án tiền xử lý", "Số cột vào", "RMSE LR", "R² LR", "RMSE RF", "R² RF"], rows)

    rows = []
    for t in C.TARGETS:
        te = pd.read_csv(C.OUT_DIR / f"test_results_{t}.csv").set_index("model")
        perm = pd.read_csv(C.OUT_DIR / f"perm_importance_{t}.csv").head(3)
        top = ", ".join(tex(f) for f in perm.feature)
        rows.append([t, tex(C.UNITS[t]), integer(summary[t]["n_rows"]), MODEL_VN[summary[t]["best_model"]],
                     num(te.loc["linear", "r2"]), num(te.loc["rf", "r2"]), num(te.loc["rf", "mae"], 2), top])
    write_table("target_compare", "|L{1.8cm}|C{1.3cm}|C{1.3cm}|L{2.4cm}|C{1.3cm}|C{1.3cm}|C{1.4cm}|Y|",
                ["Mục tiêu", "Đơn vị", "Số dòng", "Tốt nhất theo CV", "R² test LR", "R² test RF",
                 "MAE test RF", "3 đặc trưng quan trọng nhất (RF)"], rows)

    sc = pd.read_csv(C.OUT_DIR / "screening_glucose.csv")
    rows = [[MODEL_VN[r.model], integer(r.tp), integer(r.fp), integer(r.fn), integer(r.tn), num(r.recall),
             num(r.precision), num(r.specificity)] for _, r in sc.iterrows()]
    write_table("screening", "|L{3.4cm}|C{0.9cm}|C{0.9cm}|C{0.9cm}|C{0.9cm}|Y|Y|Y|",
                ["Nguồn giá trị", "TP", "FP", "FN", "TN", "Recall", "Precision", "Specificity"], rows)

    rows = []
    for t in C.TARGETS + ["benchmark"]:
        s = summary[t]["split_sizes"]
        rows.append([tex(t if t != "benchmark" else "load\\_diabetes (đối chứng)").replace("\\\\_", "\\_"),
                     integer(summary[t]["n_rows"]), integer(s["train"]), integer(s["val"]), integer(s["test"]),
                     integer(len(summary[t]["features"]))])
    write_table("splits", "|L{4.4cm}|Y|Y|Y|Y|Y|",
                ["Bài toán", "Số dòng dùng", "Train (70\\%)", "Val (15\\%)", "Test (15\\%)", "Số đặc trưng"], rows)


def numbers(overview: dict, summary: dict, metrics: dict) -> None:
    """Ghi các macro \\newcommand cho số liệu dùng trong lời văn."""
    m = {}
    gr = overview["glucose_rule"]
    ph = pd.read_csv(AUDIT / "placeholders.csv").set_index("column")
    ms = pd.read_csv(AUDIT / "missing_summary.csv").set_index("column")
    m.update(NRows=integer(overview["n_rows"]), NCols=integer(overview["n_cols"]),
             NRawMissing=integer(overview["raw_missing_cells"]), NDup=integer(overview["n_duplicates"]),
             LabelPos=integer(overview["label_pos"]), LabelNeg=integer(overview["label_neg"]),
             LabelPosPct=pct(overview["label_pos"] / overview["n_rows"]),
             NChildren=integer(overview["n_children"]),
             NPlaceholderCols=integer(overview["n_placeholder_cols"]),
             NPlaceholderCells=integer(overview["n_placeholder_cells"]),
             NDecimalFixes=integer(overview["n_decimal_fixes"]),
             RuleN=integer(gr["n"]), RuleAgree=pct(gr["agreement"]), RuleFN=integer(gr["rule0_label1"]),
             RuleFP=integer(gr["rule1_label0"]),
             ChiSq=num(overview["chi2_gender"]["chi2"], 2), ChiP=(r"< 0{,}0001" if overview["chi2_gender"]["p_value"] < 1e-4
                   else num(overview["chi2_gender"]["p_value"], 4)),
             ChiCrit=num(overview["chi2_gender"]["critical_005"], 2),
             PhRatio=num(C.PLACEHOLDER_RATIO, 1), DropRatio=pct(C.DROP_MISSING_RATIO, 0),
             AggrRatio=pct(C.AGGRESSIVE_DROP_RATIO, 0))
    for col, key in [("Glucose", "Glu"), ("HbA1C", "Hba"), ("LDL", "Ldl"), ("Creatinine", "Cre"),
                     ("Ure", "Ure"), ("Cholesterol", "Cho"), ("AcidUric", "Acid"), ("HDL", "Hdl"),
                     ("ALT", "Alt"), ("AST", "Ast"), ("Triglycerid", "Tri")]:
        m[f"Ph{key}Share"] = pct(ph.loc[col, "share"])
        m[f"Ph{key}Count"] = integer(ph.loc[col, "count"])
        m[f"Ph{key}Second"] = integer(ph.loc[col, "second_count"])
        m[f"Measured{key}"] = integer(ms.loc[col, "measured"])
    pc = json.loads((C.OUT_DIR / "pca.json").read_text(encoding="utf-8"))
    m.update(PcaInputs=integer(pc["n_inputs"]), PcaOne=pct(pc["ratio"][0]), PcaTwo=pct(pc["ratio"][1]))
    ab = pd.read_csv(C.OUT_DIR / "ablation.csv")
    for _, r in ab.iterrows():
        key = "Ab" + "ABCDEF"[int(r.variant[1])] + ("Lr" if r.model == "linear" else "Rf")
        m[key] = num(r.cv_r2)
    dc = pd.read_csv(C.OUT_DIR / "rf_depth_curve.csv")
    best_d = dc.loc[dc.cv_rmse.idxmin()]
    m.update(DepthBest=integer(best_d.max_depth), DepthBestRmse=num(best_d.cv_rmse),
             DepthMaxTrain=num(dc.train_rmse.iloc[-1]), DepthMaxCv=num(dc.cv_rmse.iloc[-1]))
    for t, key in [("Glucose", "Glu"), ("Creatinine", "Cre"), ("ALT", "Alt"), ("benchmark", "Bm")]:
        s = summary[t]
        te = metrics[t]["test"]
        cv = pd.read_csv(C.OUT_DIR / f"cv_results_{t}.csv").set_index("model")
        m.update({f"{key}Rows": integer(s["n_rows"]), f"{key}Train": integer(s["split_sizes"]["train"]),
                  f"{key}Val": integer(s["split_sizes"]["val"]), f"{key}Test": integer(s["split_sizes"]["test"]),
                  f"{key}Best": MODEL_VN[s["best_model"]]})
        for mod, mk in [("dummy", "Dummy"), ("linear", "Lr"), ("ridge", "Ridge"), ("knn", "Knn"),
                        ("tree", "Tree"), ("rf", "Rf")]:
            m[f"{key}{mk}TestRtwo"] = num(te[mod]["r2"])
            m[f"{key}{mk}TestRmse"] = num(te[mod]["rmse"], 2)
            m[f"{key}{mk}TestMae"] = num(te[mod]["mae"], 2)
            m[f"{key}{mk}CvRtwo"] = num(cv.loc[mod, "cv_r2"])
            m[f"{key}{mk}CvRmse"] = num(cv.loc[mod, "cv_rmse"])
            m[f"{key}{mk}TrainRtwo"] = num(cv.loc[mod, "train_r2"])
    sc = pd.read_csv(C.OUT_DIR / "screening_glucose.csv").set_index("model")
    for mod, mk in [("y_true", "True"), ("linear", "Lr"), ("rf", "Rf"), ("tree", "Tree")]:
        m[f"Scr{mk}Recall"] = num(sc.loc[mod, "recall"])
        m[f"Scr{mk}Precision"] = num(sc.loc[mod, "precision"])
    m["GluRfParams"] = "; ".join(f"{PARAM_VN[k]} = {num(v, 2).rstrip('0').rstrip(',') if isinstance(v, float) else v}"
                                  for k, v in summary["Glucose"]["best_params"]["rf"].items() if k != "log_target")
    lines = ["% Sinh tự động bởi src/make_tables.py — không sửa tay"]
    lines += [rf"\newcommand{{\{k}}}{{{v}}}" for k, v in m.items()]
    (C.TAB_DIR / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Đã ghi {len(m)} macro số liệu")


def main() -> None:
    """Sinh mọi bảng và macro."""
    overview = json.loads((AUDIT / "overview.json").read_text(encoding="utf-8"))
    summary = json.loads((C.OUT_DIR / "train_summary.json").read_text(encoding="utf-8"))
    metrics = json.loads((C.OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
    tables_audit(overview)
    tables_models(summary, metrics)
    numbers(overview, summary, metrics)
    print("Đã sinh bảng vào", C.TAB_DIR)


if __name__ == "__main__":
    main()
