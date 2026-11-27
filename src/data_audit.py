"""Hiểu dữ liệu: thống kê mô tả, giá trị thiếu, giá trị gai, lỗi nhập liệu, tương quan, kiểm định chi-square.

Chạy: python -m src.data_audit  -> outputs/audit/*
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats

from src import config as C
from src.preprocess import clean_dataset

AUDIT_DIR = C.OUT_DIR / "audit"


def describe(df: pd.DataFrame) -> pd.DataFrame:
    """Thống kê mô tả + five-number summary + độ lệch cho các cột số."""
    rows = []
    for col in C.NUMERIC_COLS:
        s = df[col].dropna()
        mode = s.mode().iloc[0]
        rows.append({"column": col, "count": int(s.size), "mean": s.mean(), "std": s.std(),
                     "min": s.min(), "q1": s.quantile(0.25), "median": s.median(),
                     "q3": s.quantile(0.75), "max": s.max(), "mode": mode,
                     "skew": stats.skew(s), "nunique": int(s.nunique())})
    return pd.DataFrame(rows)


def iqr_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """Đếm ngoại lai theo quy tắc 1,5 x IQR (cơ sở của boxplot)."""
    rows = []
    for col in C.NUMERIC_COLS:
        s = df[col].dropna()
        q1, q3 = s.quantile([0.25, 0.75])
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        rows.append({"column": col, "lower": lo, "upper": hi, "n_low": int((s < lo).sum()),
                     "n_high": int((s > hi).sum()), "share": float(((s < lo) | (s > hi)).mean())})
    return pd.DataFrame(rows)


def missing_summary(raw: pd.DataFrame, clean: pd.DataFrame, placeholders: pd.DataFrame) -> pd.DataFrame:
    """Số ô thiếu gốc, số giá trị gai và tổng thiếu sau khi coi giá trị gai là thiếu."""
    ph = placeholders.set_index("column")
    rows = []
    for col in C.FEATURE_COLS:
        n_ph = int(ph.loc[col, "count"]) if col in ph.index and ph.loc[col, "is_placeholder"] else 0
        rows.append({"column": col, "raw_missing": int(raw[col].isna().sum()), "placeholder": n_ph,
                     "clean_missing": int(clean[col].isna().sum()),
                     "clean_missing_share": float(clean[col].isna().mean()),
                     "measured": int(clean[col].notna().sum())})
    return pd.DataFrame(rows)


def chi_square_gender(clean: pd.DataFrame) -> dict:
    """Kiểm định chi-square độc lập giữa giới tính và nhãn nguy cơ."""
    d = clean.dropna(subset=[C.GENDER_COL, C.LABEL_COL])
    table = pd.crosstab(d[C.GENDER_COL], d[C.LABEL_COL].astype(int))
    chi2, p, dof, expected = stats.chi2_contingency(table, correction=False)
    return {"table": table.to_dict(), "expected": expected.tolist(), "chi2": float(chi2),
            "p_value": float(p), "dof": int(dof), "critical_005": float(stats.chi2.ppf(0.95, dof))}


def glucose_rule(clean: pd.DataFrame) -> dict:
    """Mức khớp giữa nhãn và quy tắc Glucose >= 7,0 mmol/L (trên các dòng có Glucose đo thật)."""
    d = clean.dropna(subset=["Glucose", C.LABEL_COL])
    rule = (d["Glucose"] >= 7.0).astype(int)
    label = d[C.LABEL_COL].astype(int)
    ct = pd.crosstab(rule, label)
    return {"n": int(len(d)), "agreement": float((rule == label).mean()),
            "rule1_label0": int(ct.loc[1, 0]), "rule0_label1": int(ct.loc[0, 1]),
            "rule1_label1": int(ct.loc[1, 1]), "rule0_label0": int(ct.loc[0, 0])}


def main() -> None:
    """Sinh toàn bộ kết quả hiểu dữ liệu."""
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    data = clean_dataset()
    raw, fixed, clean = data["raw"], data["fixed"], data["clean"]
    raw_num = raw.copy()
    describe(raw_num).to_csv(AUDIT_DIR / "describe_raw.csv", index=False)
    describe(clean).to_csv(AUDIT_DIR / "describe_clean.csv", index=False)
    iqr_outliers(clean).to_csv(AUDIT_DIR / "iqr_outliers.csv", index=False)
    data["placeholders"].to_csv(AUDIT_DIR / "placeholders.csv", index=False)
    data["decimal_log"].to_csv(AUDIT_DIR / "decimal_fixes.csv", index=False)
    data["harmonize_log"].to_csv(AUDIT_DIR / "harmonize.csv", index=False)
    ms = missing_summary(raw, clean, data["placeholders"])
    ms.to_csv(AUDIT_DIR / "missing_summary.csv", index=False)
    cols = C.NUMERIC_COLS
    clean[cols].corr(method="pearson").to_csv(AUDIT_DIR / "corr_pearson.csv")
    clean[cols].corr(method="spearman").to_csv(AUDIT_DIR / "corr_spearman.csv")
    label = clean[C.LABEL_COL]
    overview = {
        "n_rows": int(len(raw)), "n_cols": int(raw.shape[1]),
        "n_duplicates": int(raw.duplicated().sum()),
        "raw_missing_cells": int(raw.isna().sum().sum()),
        "label_pos": int((label == 1).sum()), "label_neg": int((label == 0).sum()),
        "n_children": int((clean[C.AGE_COL] < 18).sum()),
        "age_min": float(clean[C.AGE_COL].min()), "age_max": float(clean[C.AGE_COL].max()),
        "n_placeholder_cols": int(data["placeholders"].is_placeholder.sum()),
        "n_placeholder_cells": int(ms.placeholder.sum()),
        "n_decimal_fixes": int(len(data["decimal_log"])),
        "glucose_rule": glucose_rule(clean),
        "chi2_gender": chi_square_gender(clean),
    }
    with open(AUDIT_DIR / "overview.json", "w", encoding="utf-8") as f:
        json.dump(overview, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps({k: v for k, v in overview.items() if k != "chi2_gender"}, ensure_ascii=False,
                     indent=1))
    print(ms.to_string(index=False))


if __name__ == "__main__":
    main()
