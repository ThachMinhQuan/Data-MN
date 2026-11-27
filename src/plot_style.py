"""Kiểu biểu đồ thống nhất cho báo cáo (font Times New Roman, bảng màu đã kiểm định CVD)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from src import config as C  # noqa: E402

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
RED = "#e34948"
INK, INK_2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
SERIES = [BLUE, ORANGE, AQUA]
MODEL_COLORS = {"linear": BLUE, "rf": ORANGE, "knn": AQUA}
DIVERGING = LinearSegmentedColormap.from_list("blue_gray_red", ["#104281", "#6da7ec", "#f0efec",
                                                                "#ec8a89", "#a12a2a"])


def setup() -> None:
    """Cấu hình matplotlib chung."""
    plt.rcParams.update({
        "font.family": "Times New Roman", "font.size": 10, "axes.titlesize": 10.5,
        "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
        "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK_2,
        "ytick.color": INK_2, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "legend.frameon": False, "figure.dpi": 150, "savefig.dpi": 150,
        "savefig.bbox": "tight", "pdf.fonttype": 42, "lines.linewidth": 2,
    })


def save(fig, name: str) -> None:
    """Lưu hình vào report/figures/ dạng PDF (vector) với dpi=150."""
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(C.FIG_DIR / f"{name}.pdf")
    plt.close(fig)
