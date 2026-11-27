"""Huấn luyện và tinh chỉnh các mô hình hồi quy bằng K-fold CV trên tập train; chọn mô hình theo RMSE CV.

Chạy: python -m src.train  (không chạm tập test).
"""
from __future__ import annotations

import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.datasets import load_diabetes
from sklearn.model_selection import GridSearchCV, KFold, cross_validate, validation_curve

from src import config as C
from src.metrics import regression_metrics
from src.models import PARAM_GRIDS, make_pipeline, search_space
from src.preprocess import clean_dataset, select_features, split_data, target_frame

SCORING = {"rmse": "neg_root_mean_squared_error", "mae": "neg_mean_absolute_error", "r2": "r2"}


def _cv() -> KFold:
    """K-fold xáo trộn, cố định random_state."""
    return KFold(n_splits=C.CV_FOLDS, shuffle=True, random_state=C.RANDOM_STATE)


def tune_models(X: pd.DataFrame, y: pd.Series, X_val: pd.DataFrame, y_val: pd.Series,
                numeric: list[str], tag: str) -> tuple[pd.DataFrame, dict]:
    """GridSearchCV từng mô hình; trả về bảng kết quả CV + val và tham số tốt nhất."""
    rows, best_params = [], {}
    for name in PARAM_GRIDS:
        t0 = time.time()
        gs = GridSearchCV(make_pipeline(name, numeric), search_space(name), cv=_cv(), scoring=SCORING,
                          refit="rmse", n_jobs=-1, return_train_score=True)
        gs.fit(X, y)
        i, res = gs.best_index_, gs.cv_results_
        val = regression_metrics(y_val, gs.best_estimator_.predict(X_val))
        rows.append({
            "model": name, "n_candidates": len(res["params"]),
            "cv_rmse": -res["mean_test_rmse"][i], "cv_rmse_std": res["std_test_rmse"][i],
            "cv_mae": -res["mean_test_mae"][i], "cv_r2": res["mean_test_r2"][i],
            "train_rmse": -res["mean_train_rmse"][i], "train_r2": res["mean_train_r2"][i],
            "val_rmse": val["rmse"], "val_mae": val["mae"], "val_r2": val["r2"],
            "val_mape": val["mape"], "seconds": time.time() - t0,
        })
        best_params[name] = {k.replace("model__regressor__", ""): v
                             for k, v in gs.best_params_.items() if "__func" not in k
                             and "inverse_func" not in k}
        best_params[name]["log_target"] = gs.best_params_["model__func"] is not None
        rows[-1]["log_target"] = best_params[name]["log_target"]
        joblib.dump(gs.best_estimator_, C.MODEL_DIR / f"{tag}_{name}.joblib")
        print(f"  [{tag}] {name:6s} CV RMSE={rows[-1]['cv_rmse']:.3f} R2={rows[-1]['cv_r2']:.3f}"
              f"  val R2={val['r2']:.3f}  ({rows[-1]['seconds']:.0f}s)")
    return pd.DataFrame(rows), best_params


def run_target(target: str, data: dict) -> dict:
    """Toàn bộ quy trình huấn luyện cho một biến mục tiêu."""
    df = target_frame(data["clean"], target)
    splits = split_data(df, target)
    numeric, dropped = select_features(splits["train"], target)
    feats = numeric + [C.GENDER_COL]
    tr, va = splits["train"], splits["val"]
    table, best_params = tune_models(tr[feats], tr[target], va[feats], va[target], numeric, target)
    table.to_csv(C.OUT_DIR / f"cv_results_{target}.csv", index=False)
    best = table.loc[table.cv_rmse.idxmin(), "model"]
    info = {"target": target, "n_rows": len(df), "features": feats, "numeric": numeric,
            "dropped_features": dropped, "best_model": best, "best_params": best_params,
            "split_sizes": {k: len(v) for k, v in splits.items()},
            "split_index": {k: v.index.tolist() for k, v in splits.items()}}
    return info


def run_ablation(data: dict, target: str = C.MAIN_TARGET) -> pd.DataFrame:
    """So sánh các phương án tiền xử lý (CV trên train, cùng tập dòng) để chứng minh tác dụng từng bước."""
    df = target_frame(data["clean"], target)
    train_idx = split_data(df, target)["train"].index
    masked, unmasked = data["clean"].loc[train_idx], data["fixed"].loc[train_idx]
    numeric_all = [c for c in C.NUMERIC_COLS if c != target]
    numeric_sel, _ = select_features(masked, target)
    numeric_aggr, _ = select_features(masked, target, C.AGGRESSIVE_DROP_RATIO)
    plain = dict(winsor=False, log_features=False, indicator=False)
    full = dict(winsor=True, log_features=True, indicator=True)
    variants = [
        ("V0", "Giữ giá trị gai như số đo thật, điền trung vị (như code cũ)", unmasked, numeric_all,
         plain, False),
        ("V1", "Coi giá trị gai là thiếu, điền trung vị", masked, numeric_sel, plain, False),
        ("V2", "V1 + cờ thiếu (missing indicator)", masked, numeric_sel,
         dict(plain, indicator=True), False),
        ("V3", "V2 + kẹp phân vị + log đặc trưng", masked, numeric_sel, full, False),
        ("V4", "V3 + log biến mục tiêu", masked, numeric_sel, full, True),
        ("V5", "V3 nhưng loại mọi cột thiếu > 90% (mất HbA1C)", masked, numeric_aggr, full, False),
    ]
    rows = []
    for code, desc, frame, numeric, opts, log_t in variants:
        for name in ["linear", "rf"]:
            pipe = make_pipeline(name, numeric, log_target=log_t, **opts)
            if name == "rf":
                pipe.set_params(model__regressor__n_estimators=300,
                                model__regressor__min_samples_leaf=5,
                                model__regressor__max_features=0.33)
            cv = cross_validate(pipe, frame[numeric + [C.GENDER_COL]], frame[target], cv=_cv(),
                                scoring=SCORING, n_jobs=-1)
            rows.append({"variant": code, "description": desc, "model": name,
                         "n_features": len(numeric) + 1,
                         "cv_rmse": -cv["test_rmse"].mean(), "cv_mae": -cv["test_mae"].mean(),
                         "cv_r2": cv["test_r2"].mean(), "cv_r2_std": cv["test_r2"].std()})
            print(f"  [ablation] {code} {name:6s} R2={rows[-1]['cv_r2']:.3f}")
    return pd.DataFrame(rows)


def run_depth_curve(data: dict, info: dict, target: str = C.MAIN_TARGET) -> pd.DataFrame:
    """Đường cong RMSE train/CV theo độ sâu cây của Random Forest (minh họa quá khớp)."""
    df = target_frame(data["clean"], target)
    tr = df.loc[info["split_index"]["train"]]
    best = dict(info["best_params"]["rf"])
    log_t = best.pop("log_target")
    params = {f"model__regressor__{k}": v for k, v in best.items() if k != "max_depth"}
    pipe = make_pipeline("rf", info["numeric"], log_target=log_t).set_params(**params)
    depths = [1, 2, 3, 4, 6, 8, 12, 16, 24]
    train_s, test_s = validation_curve(pipe, tr[info["features"]], tr[target],
                                       param_name="model__regressor__max_depth", param_range=depths,
                                       cv=_cv(), scoring="neg_root_mean_squared_error", n_jobs=-1)
    return pd.DataFrame({"max_depth": depths, "train_rmse": -train_s.mean(1),
                         "cv_rmse": -test_s.mean(1), "cv_rmse_std": test_s.std(1)})


def run_benchmark() -> dict:
    """Bộ dữ liệu đối chứng công khai sklearn load_diabetes (442 bệnh nhân, Efron và cs., 2004)."""
    ds = load_diabetes(as_frame=True, scaled=False)
    df = ds.frame.rename(columns={"target": "progression"})
    df["sex"] = df["sex"].map({1.0: "Nữ", 2.0: "Nam"}).fillna("Nam")
    splits = split_data(df, "progression")
    numeric = [c for c in df.columns if c not in ("progression", "sex")]
    tr, va = splits["train"].rename(columns={"sex": C.GENDER_COL}), splits["val"].rename(
        columns={"sex": C.GENDER_COL})
    feats = numeric + [C.GENDER_COL]
    table, best_params = tune_models(tr[feats], tr["progression"], va[feats], va["progression"],
                                     numeric, "benchmark")
    table.to_csv(C.OUT_DIR / "cv_results_benchmark.csv", index=False)
    return {"target": "progression", "n_rows": len(df), "features": feats, "numeric": numeric,
            "best_model": table.loc[table.cv_rmse.idxmin(), "model"], "best_params": best_params,
            "split_sizes": {k: len(v) for k, v in splits.items()},
            "split_index": {k: v.index.tolist() for k, v in splits.items()}}


def main() -> None:
    """Huấn luyện mọi mục tiêu, chạy thí nghiệm tiền xử lý, đường cong độ sâu và bộ đối chứng."""
    C.OUT_DIR.mkdir(exist_ok=True)
    C.MODEL_DIR.mkdir(exist_ok=True)
    data = clean_dataset()
    summary = {}
    for target in C.TARGETS:
        print(f"== Mục tiêu: {target}")
        summary[target] = run_target(target, data)
    print("== Thí nghiệm tiền xử lý")
    run_ablation(data).to_csv(C.OUT_DIR / "ablation.csv", index=False)
    print("== Đường cong độ sâu RF")
    run_depth_curve(data, summary[C.MAIN_TARGET]).to_csv(C.OUT_DIR / "rf_depth_curve.csv",
                                                         index=False)
    print("== Bộ đối chứng load_diabetes")
    summary["benchmark"] = run_benchmark()
    with open(C.OUT_DIR / "train_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=_json_default)
    print("Đã lưu outputs/train_summary.json")


def _json_default(o):
    """Chuyển kiểu numpy sang kiểu JSON."""
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    return str(o)


if __name__ == "__main__":
    main()
