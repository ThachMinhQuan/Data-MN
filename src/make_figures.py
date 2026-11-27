"""Sinh toàn bộ biểu đồ của báo cáo từ dữ liệu và kết quả trong outputs/.

Chạy: python -m src.make_figures  (sau data_audit, train, evaluate)
"""
from __future__ import annotations

import json

import joblib
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, LogLocator
from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.tree import DecisionTreeRegressor, plot_tree

from src import config as C
from src import plot_style as S
from src.preprocess import build_preprocessor, clean_dataset, target_frame

plt = S.plt
AUDIT = C.OUT_DIR / "audit"
VN = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
TARGET_VN = {"Glucose": "Glucose", "Creatinine": "Creatinine", "ALT": "ALT"}
MODEL_SHORT = {"dummy": "Dummy", "linear": "Linear", "ridge": "Ridge", "knn": "KNN",
               "tree": "Cây CART", "rf": "Random Forest"}


def vn_axes(ax, x: bool = True, y: bool = True) -> None:
    """Dùng dấu phẩy thập phân kiểu Việt Nam trên trục."""
    if x:
        ax.xaxis.set_major_formatter(VN)
    if y:
        ax.yaxis.set_major_formatter(VN)


def fig_spike_hist(fixed: pd.DataFrame, ph: pd.DataFrame) -> None:
    """Histogram 6 cột: cột tô cam là giá trị gai (placeholder)."""
    cols = ["Glucose", "Creatinine", "Ure", "AST", "Cholesterol", "HbA1C"]
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.0))
    phi = ph.set_index("column")
    for ax, col in zip(axes.ravel(), cols):
        s = fixed[col].dropna()
        hi = s.quantile(0.98)
        vc = s[s <= hi].round(1).value_counts().sort_index()
        val = round(phi.loc[col, "value"], 1)
        colors = [S.ORANGE if np.isclose(v, val) else S.BLUE for v in vc.index]
        width = (vc.index.max() - vc.index.min()) / 80
        ax.bar(vc.index, vc.values, width=width, color=colors, linewidth=0)
        ax.set_title(f"{col} ({C.UNITS[col]})")
        ax.annotate(f"{phi.loc[col, 'value']:g}".replace(".", ",") +
                    f": {phi.loc[col, 'share']*100:.1f}%".replace(".", ","),
                    xy=(val, vc.max()), xytext=(0.62, 0.86), textcoords="axes fraction",
                    fontsize=8.5, color=S.INK, arrowprops=dict(arrowstyle="-", color=S.MUTED, lw=0.7))
        ax.set_ylabel("Số dòng")
        vn_axes(ax)
    handles = [plt.Rectangle((0, 0), 1, 1, color=S.BLUE), plt.Rectangle((0, 0), 1, 1, color=S.ORANGE)]
    fig.legend(handles, ["Giá trị khác", "Giá trị gai (nghi điền sẵn)"], loc="lower center", ncol=2,
               bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    S.save(fig, "spike_histograms")


def fig_missing(ms: pd.DataFrame) -> None:
    """Thanh xếp chồng: tỉ lệ đo thật / giá trị gai / ô trống gốc của từng cột."""
    d = ms[ms.column != C.GENDER_COL].copy()
    n = d.measured + d.clean_missing
    d["p_measured"], d["p_ph"], d["p_raw"] = d.measured / n, d.placeholder / n, d.raw_missing / n
    d = d.sort_values("p_measured")
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    y = np.arange(len(d))
    ax.barh(y, d.p_measured, color=S.BLUE, label="Số đo thật", height=0.62, edgecolor="white", lw=1)
    ax.barh(y, d.p_ph, left=d.p_measured, color=S.ORANGE, label="Giá trị gai", height=0.62,
            edgecolor="white", lw=1)
    ax.barh(y, d.p_raw, left=d.p_measured + d.p_ph, color=S.MUTED, label="Ô trống gốc",
            height=0.62, edgecolor="white", lw=1)
    for yi, p in zip(y, d.p_measured):
        ax.text(1.01, yi, f"{p*100:.1f}%".replace(".", ","), va="center", fontsize=8.5, color=S.INK_2)
    ax.set_yticks(y, d.column)
    ax.set_xlim(0, 1.09)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x*100:.0f}%"))
    ax.set_xlabel("Tỉ lệ dòng (nhãn bên phải: tỉ lệ số đo thật)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3)
    S.save(fig, "missing_placeholder")


def fig_boxplots(clean: pd.DataFrame, iqr: pd.DataFrame) -> None:
    """Boxplot (thang log) các chỉ số đo thật; số ngoại lai theo quy tắc 1,5 IQR."""
    cols = C.NUMERIC_COLS
    fig, axes = plt.subplots(2, 6, figsize=(10, 4.6))
    io = iqr.set_index("column")
    for ax, col in zip(axes.ravel(), cols):
        s = clean[col].dropna()
        ax.boxplot(s, widths=0.55, patch_artist=True, showfliers=True,
                   boxprops=dict(facecolor="#cde2fb", edgecolor=S.BLUE, lw=1),
                   medianprops=dict(color=S.ORANGE, lw=1.6), whiskerprops=dict(color=S.BLUE, lw=1),
                   capprops=dict(color=S.BLUE, lw=1),
                   flierprops=dict(marker="o", ms=2.5, mfc="none", mec=S.MUTED, alpha=0.6))
        if col != C.AGE_COL:
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
        ax.set_title(col, fontsize=9.5)
        ax.set_xticks([])
        ax.text(0.5, -0.06, f"n={len(s)}; NL={io.loc[col,'n_low']+io.loc[col,'n_high']}",
                transform=ax.transAxes, ha="center", va="top", fontsize=7.5, color=S.INK_2)
        ax.yaxis.set_major_formatter(VN)
        ax.yaxis.set_minor_formatter(FuncFormatter(lambda *_: ""))
        ax.tick_params(axis="y", labelsize=7.5)
    fig.tight_layout(h_pad=1.6)
    S.save(fig, "boxplots")


def fig_glucose_label(clean: pd.DataFrame) -> None:
    """Phân bố Glucose theo nhãn nguy cơ và ngưỡng 7,0 mmol/L."""
    d = clean.dropna(subset=["Glucose", C.LABEL_COL])
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    bins = np.arange(0, 30.5, 0.5)
    for lab, color, name in [(0, S.BLUE, "Nhãn: không nguy cơ"), (1, S.ORANGE, "Nhãn: có nguy cơ")]:
        ax.hist(d.loc[d[C.LABEL_COL] == lab, "Glucose"].clip(upper=30), bins=bins, color=color,
                alpha=0.85, label=name, edgecolor="white", lw=0.5)
    ax.axvline(7.0, color=S.INK, lw=1, ls="--")
    ax.text(7.2, ax.get_ylim()[1] * 0.9, "Ngưỡng 7,0 mmol/L", fontsize=9, color=S.INK)
    ax.set_xlabel("Glucose lúc đói (mmol/L, giá trị > 30 gộp vào 30)")
    ax.set_ylabel("Số dòng")
    ax.legend(loc="upper right")
    vn_axes(ax)
    S.save(fig, "glucose_by_label")


def fig_corr() -> None:
    """Heatmap tương quan Pearson và Spearman (cặp giá trị đo thật)."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    for ax, kind, title in [(axes[0], "pearson", "Pearson"), (axes[1], "spearman", "Spearman")]:
        m = pd.read_csv(AUDIT / f"corr_{kind}.csv", index_col=0)
        m = m.drop(index="LDL", columns="LDL")  # LDL chỉ có 12 số đo thật -> hệ số không tin cậy
        im = ax.imshow(m.values, cmap=S.DIVERGING, vmin=-1, vmax=1)
        ax.set_xticks(range(len(m)), m.columns, rotation=60, ha="right", fontsize=8)
        ax.set_yticks(range(len(m)), m.index, fontsize=8)
        ax.grid(False)
        for i in range(len(m)):
            for j in range(len(m)):
                v = m.values[i, j]
                if i != j and abs(v) >= 0.2:
                    ax.text(j, i, f"{v:.2f}".replace(".", ","), ha="center", va="center",
                            fontsize=6.5, color="white" if abs(v) > 0.6 else S.INK)
        ax.set_title(f"Hệ số tương quan {title}")
    cb = fig.colorbar(im, ax=axes, shrink=0.8, pad=0.02)
    cb.ax.yaxis.set_major_formatter(VN)
    S.save(fig, "correlation_heatmaps")


def fig_target_dist(clean: pd.DataFrame) -> None:
    """Phân bố 3 biến mục tiêu trước và sau biến đổi log."""
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 4.8))
    for j, t in enumerate(C.TARGETS):
        s = clean[t].dropna()
        axes[0, j].hist(s.clip(upper=s.quantile(0.99)), bins=50, color=S.BLUE, edgecolor="white", lw=0.4)
        axes[0, j].set_title(f"{t} ({C.UNITS[t]}) — độ lệch {s.skew():.2f}".replace(".", ","))
        axes[1, j].hist(np.log(s), bins=50, color=S.AQUA, edgecolor="white", lw=0.4)
        axes[1, j].set_title(f"log({t}) — độ lệch {np.log(s).skew():.2f}".replace(".", ","))
        for i in range(2):
            vn_axes(axes[i, j])
    axes[0, 0].set_ylabel("Số dòng")
    axes[1, 0].set_ylabel("Số dòng")
    fig.tight_layout()
    S.save(fig, "target_distributions")


def fig_scaling(clean: pd.DataFrame) -> None:
    """So sánh dữ liệu gốc, min-max và z-score trên cặp (Tuổi, Creatinine)."""
    d = clean[[C.AGE_COL, "Creatinine"]].dropna()
    d = d[d.Creatinine < d.Creatinine.quantile(0.99)]
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.0))
    variants = [("Dữ liệu gốc", d.values), ("Min-max [0, 1]", MinMaxScaler().fit_transform(d)),
                ("Z-score", StandardScaler().fit_transform(d))]
    for ax, (title, v) in zip(axes, variants):
        ax.scatter(v[:, 0], v[:, 1], s=4, color=S.BLUE, alpha=0.35, lw=0)
        ax.set_title(title)
        ax.set_xlabel("Tuổi")
        vn_axes(ax)
    axes[0].set_ylabel("Creatinine")
    fig.tight_layout()
    S.save(fig, "scaling_comparison")


def fig_pca(clean: pd.DataFrame, info: dict) -> None:
    """PCA 2 thành phần trên đặc trưng đã tiền xử lý (fit trên train của mục tiêu chính)."""
    df = target_frame(clean, C.MAIN_TARGET)
    tr = df.loc[info["split_index"]["train"]]
    prep = build_preprocessor(info["numeric"], scale=True).fit(tr[info["features"]])
    Z = prep.transform(tr[info["features"]])
    pca = PCA(n_components=2, random_state=C.RANDOM_STATE).fit(Z)
    P = pca.transform(Z)
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    lab = tr[C.LABEL_COL].to_numpy()
    for v, color, name in [(0, S.BLUE, "Không nguy cơ"), (1, S.ORANGE, "Có nguy cơ")]:
        ax.scatter(P[lab == v, 0], P[lab == v, 1], s=6, color=color, alpha=0.5, lw=0, label=name)
    r = pca.explained_variance_ratio_
    ax.set_xlabel(f"PC1 ({r[0]*100:.1f}% phương sai)".replace(".", ","))
    ax.set_ylabel(f"PC2 ({r[1]*100:.1f}% phương sai)".replace(".", ","))
    ax.legend(loc="upper right", markerscale=2.5)
    vn_axes(ax)
    S.save(fig, "pca_scatter")
    with open(C.OUT_DIR / "pca.json", "w", encoding="utf-8") as f:
        json.dump({"n_inputs": int(Z.shape[1]), "ratio": r.tolist()}, f)


def fig_tree(clean: pd.DataFrame, info: dict) -> None:
    """Cây hồi quy CART độ sâu 3 cho Glucose (minh họa cách cây chia nút)."""
    df = target_frame(clean, C.MAIN_TARGET)
    tr = df.loc[info["split_index"]["train"]]
    prep = build_preprocessor(info["numeric"], scale=False, log_features=False, winsor=False)
    Z = prep.fit_transform(tr[info["features"]])
    names = [n.replace("missingindicator_", "thiếu_") for n in prep.get_feature_names_out()]
    tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=30, random_state=C.RANDOM_STATE)
    tree.fit(Z, tr[C.MAIN_TARGET])
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    plot_tree(tree, feature_names=names, filled=False, impurity=True, precision=2, fontsize=9,
              ax=ax, rounded=True)
    ax.grid(False)
    S.save(fig, "regression_tree")


def fig_depth_curve() -> None:
    """RMSE train và CV theo độ sâu tối đa của Random Forest."""
    d = pd.read_csv(C.OUT_DIR / "rf_depth_curve.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    ax.plot(d.max_depth, d.train_rmse, marker="o", ms=5, color=S.BLUE, label="RMSE trên fold huấn luyện")
    ax.plot(d.max_depth, d.cv_rmse, marker="s", ms=5, color=S.ORANGE, label="RMSE kiểm định chéo")
    ax.fill_between(d.max_depth, d.cv_rmse - d.cv_rmse_std, d.cv_rmse + d.cv_rmse_std,
                    color=S.ORANGE, alpha=0.15, lw=0)
    ax.set_xlabel("Độ sâu tối đa của mỗi cây (max_depth)")
    ax.set_ylabel("RMSE (mmol/L)")
    ax.legend(loc="upper right")
    vn_axes(ax)
    S.save(fig, "rf_depth_curve")


def fig_ablation() -> None:
    """R² CV của các phương án tiền xử lý (V0–V5)."""
    d = pd.read_csv(C.OUT_DIR / "ablation.csv")
    variants = d.variant.unique()
    x = np.arange(len(variants))
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    for k, (m, color, name) in enumerate([("linear", S.BLUE, "Linear Regression"),
                                          ("rf", S.ORANGE, "Random Forest")]):
        s = d[d.model == m].set_index("variant").loc[variants]
        ax.bar(x + (k - 0.5) * 0.36, s.cv_r2, width=0.34, color=color, label=name,
               yerr=s.cv_r2_std, error_kw=dict(ecolor=S.INK_2, lw=0.8, capsize=2))
    ax.set_xticks(x, variants)
    ax.set_ylabel("R² kiểm định chéo (Glucose)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    ax.grid(axis="x", visible=False)
    vn_axes(ax, x=False)
    S.save(fig, "ablation")


def fig_target_compare(summary: dict) -> None:
    """R² trên tập test của từng mô hình cho 3 biến mục tiêu."""
    models = ["linear", "ridge", "knn", "tree", "rf"]
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    x = np.arange(len(models))
    for k, t in enumerate(C.TARGETS):
        d = pd.read_csv(C.OUT_DIR / f"test_results_{t}.csv").set_index("model").loc[models]
        ax.bar(x + (k - 1) * 0.27, d.r2, width=0.25, color=S.SERIES[k], label=t)
    ax.set_xticks(x, [MODEL_SHORT[m] for m in models])
    ax.set_ylabel("R² trên tập test")
    ax.axhline(0, color=S.MUTED, lw=0.8)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
    ax.grid(axis="x", visible=False)
    vn_axes(ax, x=False)
    S.save(fig, "target_comparison")


def fig_pred_actual(tag: str, unit: str, name: str, ref: float | None = None) -> None:
    """Biểu đồ dự đoán – thực tế trên tập test cho Linear Regression và Random Forest."""
    d = pd.read_csv(C.OUT_DIR / f"test_predictions_{tag}.csv", index_col=0)
    r = pd.read_csv(C.OUT_DIR / f"test_results_{tag}.csv").set_index("model")
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9), sharex=True, sharey=True)
    lim = (min(d.y_true.min(), d[["linear", "rf"]].min().min()) * 0.95,
           d.y_true.quantile(0.995) * 1.05)
    for ax, m, color, title in [(axes[0], "linear", S.BLUE, "Linear Regression"),
                                (axes[1], "rf", S.ORANGE, "Random Forest Regression")]:
        ax.scatter(d.y_true, d[m], s=8, color=color, alpha=0.45, lw=0)
        ax.plot(lim, lim, color=S.INK, lw=1, ls="--")
        if ref is not None:
            ax.axvline(ref, color=S.MUTED, lw=0.8, ls=":")
            ax.axhline(ref, color=S.MUTED, lw=0.8, ls=":")
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        ax.set_title(f"{title}: R² = {r.loc[m,'r2']:.3f}, RMSE = {r.loc[m,'rmse']:.2f}".replace(".", ","))
        ax.set_xlabel(f"Giá trị thực tế ({unit})")
        vn_axes(ax)
    axes[0].set_ylabel(f"Giá trị dự đoán ({unit})")
    fig.tight_layout()
    S.save(fig, name)


def fig_residuals() -> None:
    """Phần dư của Random Forest (Glucose): theo giá trị dự đoán và histogram."""
    d = pd.read_csv(C.OUT_DIR / f"test_predictions_{C.MAIN_TARGET}.csv", index_col=0)
    res = d.y_true - d.rf
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.3))
    axes[0].scatter(d.rf, res, s=8, color=S.ORANGE, alpha=0.45, lw=0)
    axes[0].axhline(0, color=S.INK, lw=1, ls="--")
    axes[0].set_xlabel("Glucose dự đoán (mmol/L)")
    axes[0].set_ylabel("Phần dư = thực tế − dự đoán")
    axes[1].hist(res, bins=50, color=S.ORANGE, edgecolor="white", lw=0.4)
    axes[1].set_xlabel("Phần dư (mmol/L)")
    axes[1].set_ylabel("Số dòng")
    for ax in axes:
        vn_axes(ax)
    fig.tight_layout()
    S.save(fig, "residuals_glucose")


def fig_importance() -> None:
    """Độ quan trọng hoán vị (RF) và hệ số chuẩn hóa (Linear) cho Glucose."""
    perm = pd.read_csv(C.OUT_DIR / f"perm_importance_{C.MAIN_TARGET}.csv").head(10).iloc[::-1]
    coef = pd.read_csv(C.OUT_DIR / f"linear_coef_{C.MAIN_TARGET}.csv").head(10).iloc[::-1]
    coef["feature"] = coef.feature.str.replace("missingindicator_", "thiếu_")
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8))
    axes[0].barh(perm.feature, perm.perm_mean, xerr=perm.perm_std, color=S.ORANGE, height=0.6,
                 error_kw=dict(ecolor=S.INK_2, lw=0.8, capsize=2))
    axes[0].set_title("Random Forest: độ quan trọng hoán vị")
    axes[0].set_xlabel("Mức tăng RMSE khi xáo trộn (mmol/L)")
    colors = [S.ORANGE if v > 0 else S.BLUE for v in coef.coef]
    axes[1].barh(coef.feature, coef.coef, color=colors, height=0.6)
    axes[1].axvline(0, color=S.INK, lw=0.8)
    axes[1].set_title("Linear Regression: hệ số trên đặc trưng chuẩn hóa")
    axes[1].set_xlabel("mmol/L trên 1 độ lệch chuẩn (cam: dương, xanh: âm)")
    for ax in axes:
        ax.grid(axis="y", visible=False)
        vn_axes(ax, y=False)
    fig.tight_layout()
    S.save(fig, "feature_importance_glucose")


def main() -> None:
    """Sinh mọi hình."""
    S.setup()
    data = clean_dataset()
    with open(C.OUT_DIR / "train_summary.json", encoding="utf-8") as f:
        summary = json.load(f)
    ph = pd.read_csv(AUDIT / "placeholders.csv")
    fig_spike_hist(data["fixed"], ph)
    fig_missing(pd.read_csv(AUDIT / "missing_summary.csv"))
    fig_boxplots(data["clean"], pd.read_csv(AUDIT / "iqr_outliers.csv"))
    fig_glucose_label(data["clean"])
    fig_corr()
    fig_target_dist(data["clean"])
    fig_scaling(data["clean"])
    fig_pca(data["clean"], summary[C.MAIN_TARGET])
    fig_tree(data["clean"], summary[C.MAIN_TARGET])
    fig_depth_curve()
    fig_ablation()
    fig_target_compare(summary)
    fig_pred_actual(C.MAIN_TARGET, "mmol/L", "pred_vs_actual_glucose", ref=7.0)
    fig_pred_actual("ALT", "U/L", "pred_vs_actual_alt")
    fig_pred_actual("benchmark", "điểm tiến triển", "pred_vs_actual_benchmark")
    fig_residuals()
    fig_importance()
    print("Đã sinh hình vào", C.FIG_DIR)


if __name__ == "__main__":
    main()
