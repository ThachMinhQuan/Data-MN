"""Đánh giá trên tập test (chỉ chạm test ở đây), độ quan trọng đặc trưng, minh họa sàng lọc.

Chạy: python -m src.evaluate
"""
from __future__ import annotations

import json

import joblib
import numpy as np
import pandas as pd
from sklearn.datasets import load_diabetes
from sklearn.inspection import permutation_importance

from src import config as C
from src.metrics import regression_metrics
from src.models import PARAM_GRIDS
from src.preprocess import clean_dataset, target_frame


def _load_frames(target: str, info: dict, data: dict) -> dict[str, pd.DataFrame]:
    """Dựng lại train/val/test từ chỉ số dòng đã lưu khi huấn luyện."""
    if target == "benchmark":
        ds = load_diabetes(as_frame=True, scaled=False).frame.rename(
            columns={"target": "progression", "sex": C.GENDER_COL})
        ds[C.GENDER_COL] = ds[C.GENDER_COL].map({1.0: "Nữ", 2.0: "Nam"}).fillna("Nam")
        df = ds
    else:
        df = target_frame(data["clean"], target)
    return {k: df.loc[idx] for k, idx in info["split_index"].items()}


def evaluate_target(target: str, info: dict, data: dict) -> dict:
    """Độ đo test mọi mô hình; dự đoán test; độ quan trọng hoán vị và hệ số tuyến tính."""
    frames = _load_frames(target, info, data)
    y_col = info["target"]
    feats = info["features"]
    test = frames["test"]
    rows, preds = [], {"y_true": test[y_col].to_numpy()}
    for name in PARAM_GRIDS:
        model = joblib.load(C.MODEL_DIR / f"{target}_{name}.joblib")
        y_hat = model.predict(test[feats])
        preds[name] = y_hat
        rows.append({"model": name, **regression_metrics(test[y_col], y_hat)})
    table = pd.DataFrame(rows)
    table.to_csv(C.OUT_DIR / f"test_results_{target}.csv", index=False)
    pred_df = pd.DataFrame(preds, index=test.index)
    if target != "benchmark":
        pred_df[C.LABEL_COL] = test[C.LABEL_COL]
    pred_df.to_csv(C.OUT_DIR / f"test_predictions_{target}.csv")

    rf = joblib.load(C.MODEL_DIR / f"{target}_rf.joblib")
    perm = permutation_importance(rf, test[feats], test[y_col], n_repeats=20,
                                  random_state=C.RANDOM_STATE, scoring="neg_root_mean_squared_error",
                                  n_jobs=-1)
    imp = pd.DataFrame({"feature": feats, "perm_mean": perm.importances_mean,
                        "perm_std": perm.importances_std}).sort_values("perm_mean", ascending=False)
    imp.to_csv(C.OUT_DIR / f"perm_importance_{target}.csv", index=False)

    rf_reg = rf.named_steps["model"].regressor_
    names = rf.named_steps["prep"].get_feature_names_out()
    pd.DataFrame({"feature": names, "mdi": rf_reg.feature_importances_}).sort_values(
        "mdi", ascending=False).to_csv(C.OUT_DIR / f"mdi_importance_{target}.csv", index=False)

    lin = joblib.load(C.MODEL_DIR / f"{target}_linear.joblib")
    lin_names = lin.named_steps["prep"].get_feature_names_out()
    lin_reg = lin.named_steps["model"].regressor_
    pd.DataFrame({"feature": lin_names, "coef": lin_reg.coef_}).assign(
        abs_coef=lambda d: d.coef.abs()).sort_values("abs_coef", ascending=False).to_csv(
        C.OUT_DIR / f"linear_coef_{target}.csv", index=False)
    out = {"test": table.set_index("model").to_dict(orient="index"), "n_test": int(len(test))}
    out["intercept_linear"] = float(lin_reg.intercept_)
    return out


def screening_table(target: str = C.MAIN_TARGET, threshold: float = 7.0) -> pd.DataFrame:
    """Dùng Glucose dự báo để sàng lọc ngưỡng 7,0 mmol/L, so với nhãn thật trên tập test (minh họa)."""
    pred = pd.read_csv(C.OUT_DIR / f"test_predictions_{target}.csv", index_col=0)
    label = pred[C.LABEL_COL].astype(int)
    rows = []
    for name in ["y_true"] + list(PARAM_GRIDS):
        flag = (pred[name] >= threshold).astype(int)
        tp = int(((flag == 1) & (label == 1)).sum())
        fp = int(((flag == 1) & (label == 0)).sum())
        fn = int(((flag == 0) & (label == 1)).sum())
        tn = int(((flag == 0) & (label == 0)).sum())
        rows.append({"model": name, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                     "recall": tp / (tp + fn) if tp + fn else np.nan,
                     "precision": tp / (tp + fp) if tp + fp else np.nan,
                     "specificity": tn / (tn + fp) if tn + fp else np.nan})
    return pd.DataFrame(rows)


def main() -> None:
    """Đánh giá mọi mục tiêu và bộ đối chứng; ghi outputs/metrics.json."""
    with open(C.OUT_DIR / "train_summary.json", encoding="utf-8") as f:
        summary = json.load(f)
    data = clean_dataset()
    metrics = {}
    for target, info in summary.items():
        print(f"== Đánh giá test: {target}")
        metrics[target] = {"best_model": info["best_model"], **evaluate_target(target, info, data)}
        for m, v in metrics[target]["test"].items():
            print(f"  {m:6s} RMSE={v['rmse']:.3f} MAE={v['mae']:.3f} R2={v['r2']:.3f}")
    scr = screening_table()
    scr.to_csv(C.OUT_DIR / "screening_glucose.csv", index=False)
    print(scr.to_string(index=False))
    with open(C.OUT_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
