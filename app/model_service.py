"""Nạp mô hình đã huấn luyện và kết quả trong outputs/ (không huấn luyện lại), phục vụ dự báo và trang phân tích."""
from __future__ import annotations

import json
import math
import random

import joblib
import numpy as np
import pandas as pd

from src import config as C
from src.preprocess import clean_dataset, target_frame

from reference import FIELDS, TARGET_INFO, reference_status

MODEL_NAMES = {"dummy": "Dummy (trung bình)", "linear": "Linear Regression", "ridge": "Ridge",
               "knn": "KNN Regression", "tree": "Cây hồi quy CART", "rf": "Random Forest"}
SHOWN_MODELS = ["linear", "rf"]


class ModelUnavailable(RuntimeError):
    """Thiếu file kết quả/mô hình — cần chạy quy trình src/ trước."""


def _num(x):
    """Chuyển số numpy/NaN sang kiểu JSON (NaN -> None)."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) or math.isinf(x) else x


class ModelService:
    """Giữ mô hình, dữ liệu sạch và các bảng kết quả trong bộ nhớ."""

    def __init__(self) -> None:
        need = [C.OUT_DIR / "train_summary.json", C.OUT_DIR / "metrics.json", C.OUT_DIR / "audit" / "overview.json"]
        missing = [str(p) for p in need if not p.exists()]
        if missing:
            raise ModelUnavailable(
                "Chưa có kết quả huấn luyện: " + ", ".join(missing) +
                ". Hãy chạy lần lượt: python -m src.data_audit; python -m src.train; python -m src.evaluate")
        self.summary = json.loads((C.OUT_DIR / "train_summary.json").read_text(encoding="utf-8"))
        self.metrics = json.loads((C.OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        self.overview = json.loads((C.OUT_DIR / "audit" / "overview.json").read_text(encoding="utf-8"))
        self.models = {}
        for t in C.TARGETS:
            for m in MODEL_NAMES:
                path = C.MODEL_DIR / f"{t}_{m}.joblib"
                if not path.exists():
                    raise ModelUnavailable(f"Thiếu mô hình {path}. Hãy chạy: python -m src.train")
                self.models[(t, m)] = joblib.load(path)
        data = clean_dataset()
        self.fixed, self.clean = data["fixed"], data["clean"]
        self.placeholders = data["placeholders"]

    # ------------------------------------------------------------------ dự báo
    def features(self, target: str) -> list[str]:
        """Danh sách cột đầu vào của mô hình cho biến đích."""
        return self.summary[target]["features"]

    def predict(self, target: str, values: dict) -> dict:
        """Dự báo bằng mọi mô hình hiển thị; kèm sai số test, vùng tham chiếu và đối chiếu chỉ số đầu vào."""
        feats = self.features(target)
        row = {f: values.get(f, np.nan) for f in feats}
        X = pd.DataFrame([row], columns=feats)
        for f in feats:
            if f != C.GENDER_COL:
                X[f] = X[f].astype(float)
        best = self.summary[target]["best_model"]
        test = self.metrics[target]["test"]
        preds = []
        for m in dict.fromkeys(SHOWN_MODELS + [best]):
            y = float(self.models[(target, m)].predict(X)[0])
            preds.append({"key": m, "name": MODEL_NAMES[m], "value": y, "best": m == best,
                          "mae": test[m]["mae"], "rmse": test[m]["rmse"], "r2": test[m]["r2"]})
        main = next(p for p in preds if p["best"])
        info = TARGET_INFO[target]
        zone = next((z for z in info["zones"] if z[0] <= main["value"] < z[1]), info["zones"][-1])
        checks = []
        for f, v in values.items():
            if f in (C.GENDER_COL, C.AGE_COL) or v is None or (isinstance(v, float) and math.isnan(v)):
                continue
            label, level = reference_status(f, float(v), values.get(C.GENDER_COL))
            checks.append({"field": f, "label": FIELDS[f]["label"], "unit": FIELDS[f]["unit"],
                           "value": float(v), "status": label, "level": level})
        provided = [f for f in feats if f not in (C.GENDER_COL,) and not pd.isna(row[f])]
        return {"target": target, "unit": info["unit"], "predictions": preds, "best": best,
                "zone": {"label": zone[2], "level": zone[3]}, "checks": checks,
                "n_provided": len(provided), "n_features": len(feats) - 1,
                "missing": [FIELDS[f]["label"] for f in feats if f != C.GENDER_COL and pd.isna(row[f])]}

    def sample(self, target: str, seed: int | None = None) -> dict:
        """Một bệnh nhân ngẫu nhiên của tập kiểm tra (chưa từng dùng để huấn luyện) kèm giá trị thật."""
        df = target_frame(self.clean, target)
        idx = random.Random(seed).choice(self.summary[target]["split_index"]["test"])
        r = df.loc[idx]
        values = {}
        for f in FIELDS:
            v = r[f]
            values[f] = (None if pd.isna(v) else (v if f == C.GENDER_COL else float(v)))
        return {"row": int(idx) + 2, "values": values, "actual": float(r[target])}

    # ------------------------------------------------------------------ trang dữ liệu
    def data_summary(self) -> dict:
        """Tổng quan chất lượng dữ liệu cho trang Khám phá dữ liệu."""
        ms = pd.read_csv(C.OUT_DIR / "audit" / "missing_summary.csv")
        ph = pd.read_csv(C.OUT_DIR / "audit" / "placeholders.csv")
        corr = pd.read_csv(C.OUT_DIR / "audit" / "corr_spearman.csv", index_col=0).drop(index="LDL", columns="LDL")
        dfix = pd.read_csv(C.OUT_DIR / "audit" / "decimal_fixes.csv")
        harm = pd.read_csv(C.OUT_DIR / "audit" / "harmonize.csv")
        ov = self.overview
        return {
            "overview": {"rows": ov["n_rows"], "cols": ov["n_cols"], "raw_missing": ov["raw_missing_cells"],
                         "placeholder_cells": ov["n_placeholder_cells"], "placeholder_cols": ov["n_placeholder_cols"],
                         "decimal_fixes": ov["n_decimal_fixes"], "label_pos": ov["label_pos"],
                         "label_neg": ov["label_neg"], "rule_agree": ov["glucose_rule"]["agreement"],
                         "rule_n": ov["glucose_rule"]["n"], "rule_fn": ov["glucose_rule"]["rule0_label1"]},
            "missing": [{k: (_num(v) if isinstance(v, (int, float, np.number)) else v) for k, v in r.items()}
                        for r in ms.to_dict(orient="records")],
            "placeholders": [{"column": r.column, "value": r.value, "count": int(r["count"]),
                              "second_value": r.second_value, "second_count": int(r.second_count),
                              "ratio": r.ratio, "share": r.share, "is_placeholder": bool(r.is_placeholder)}
                             for _, r in ph.iterrows()],
            "corr": {"cols": corr.columns.tolist(),
                     "values": [[_num(v) for v in row] for row in corr.values]},
            "decimal_fixes": dfix.to_dict(orient="records"),
            "harmonize": harm.to_dict(orient="records"),
            "ratio": C.PLACEHOLDER_RATIO,
        }

    def histogram(self, col: str, bins: int = 60) -> dict:
        """Histogram một cột (sau sửa lỗi nhập liệu, trước khi bỏ giá trị gai), đánh dấu giá trị gai."""
        s = self.fixed[col].dropna()
        hi = float(s.quantile(0.98))
        lo = float(s.min())
        s_in = s[s <= hi]
        edges = np.linspace(lo, hi, bins + 1)
        counts, _ = np.histogram(s_in, bins=edges)
        ph = self.placeholders.set_index("column").loc[col]
        spike_bin = int(np.clip(np.searchsorted(edges, ph.value, side="right") - 1, 0, bins - 1))
        return {"column": col, "unit": FIELDS.get(col, {}).get("unit", ""), "edges": edges.tolist(),
                "counts": counts.tolist(), "spike_bin": spike_bin if bool(ph.is_placeholder) else None,
                "spike_value": float(ph.value), "spike_count": int(ph["count"]),
                "spike_share": float(ph.share), "is_placeholder": bool(ph.is_placeholder),
                "n": int(s.size), "clipped": int((s > hi).sum())}

    # ------------------------------------------------------------------ trang mô hình
    def model_info(self, target: str) -> dict:
        """Kết quả CV, test, độ quan trọng, điểm dự đoán – thực tế cho một biến đích."""
        cv = pd.read_csv(C.OUT_DIR / f"cv_results_{target}.csv")
        te = pd.read_csv(C.OUT_DIR / f"test_results_{target}.csv").set_index("model")
        perm = pd.read_csv(C.OUT_DIR / f"perm_importance_{target}.csv")
        pred = pd.read_csv(C.OUT_DIR / f"test_predictions_{target}.csv", index_col=0)
        rows = []
        for _, r in cv.iterrows():
            t = te.loc[r.model]
            rows.append({"key": r.model, "name": MODEL_NAMES[r.model], "cv_rmse": r.cv_rmse,
                         "cv_rmse_std": r.cv_rmse_std, "cv_r2": r.cv_r2, "train_r2": r.train_r2,
                         "val_r2": r.val_r2, "test_mae": t.mae, "test_rmse": t.rmse, "test_r2": t.r2,
                         "test_mape": t.mape, "log_target": bool(r.log_target)})
        s = self.summary[target]
        out = {"target": target, "unit": TARGET_INFO[target]["unit"], "best": s["best_model"],
               "split": s["split_sizes"], "n_rows": s["n_rows"], "models": rows,
               "importance": [{"feature": FIELDS.get(r.feature, {}).get("label", r.feature),
                               "mean": r.perm_mean, "std": r.perm_std} for _, r in perm.iterrows()],
               "scatter": {"actual": pred.y_true.round(3).tolist(), "linear": pred.linear.round(3).tolist(),
                           "rf": pred.rf.round(3).tolist()}}
        if target == C.MAIN_TARGET:
            ab = pd.read_csv(C.OUT_DIR / "ablation.csv")
            out["ablation"] = ab.to_dict(orient="records")
            out["screening"] = pd.read_csv(C.OUT_DIR / "screening_glucose.csv").replace(
                {np.nan: None}).to_dict(orient="records")
            out["depth"] = pd.read_csv(C.OUT_DIR / "rf_depth_curve.csv").to_dict(orient="records")
        return out

    def benchmark(self) -> dict:
        """Kết quả bộ đối chứng load_diabetes."""
        te = pd.read_csv(C.OUT_DIR / "test_results_benchmark.csv")
        cv = pd.read_csv(C.OUT_DIR / "cv_results_benchmark.csv").set_index("model")
        return {"n_rows": self.summary["benchmark"]["n_rows"],
                "models": [{"name": MODEL_NAMES[r.model], "key": r.model, "cv_r2": cv.loc[r.model, "cv_r2"],
                            "test_r2": r.r2, "test_mae": r.mae, "test_rmse": r.rmse} for _, r in te.iterrows()]}
