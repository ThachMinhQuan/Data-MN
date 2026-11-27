"""Làm sạch, đồng bộ, phát hiện giá trị gai, chia tập và xây dựng Pipeline tiền xử lý."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src import config as C


def load_raw() -> pd.DataFrame:
    """Đọc file CSV gốc (UTF-8 có BOM), không sửa đổi gì."""
    return pd.read_csv(C.RAW_CSV, encoding="utf-8-sig")


def harmonize(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Đồng bộ giá trị phân loại (giới tính, nhãn); trả về dữ liệu và bảng ánh xạ đã áp dụng."""
    df = df.copy()
    rows = []
    for col, mapping in [(C.GENDER_COL, C.GENDER_MAP), (C.LABEL_COL, C.LABEL_MAP)]:
        raw = df[col].astype("string").str.strip()
        mapped = raw.str.lower().map(mapping)
        for value, count in raw.value_counts(dropna=False).items():
            target = mapping.get(str(value).lower()) if pd.notna(value) else None
            rows.append({"column": col, "raw": "(trống)" if pd.isna(value) else str(value),
                         "mapped": "(thiếu)" if target is None else str(target), "count": int(count)})
        df[col] = mapped.astype(object).where(mapped.notna(), np.nan)
    df[C.LABEL_COL] = df[C.LABEL_COL].astype(float)
    return df, pd.DataFrame(rows)


def fix_decimal_errors(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sửa lỗi dịch dấu thập phân: giá trị vượt ngưỡng sinh lý được chia 10 cho tới khi hợp lệ."""
    df = df.copy()
    rows = []
    for col, upper in C.PLAUSIBLE_MAX.items():
        for idx in df.index[df[col] > upper]:
            old = float(df.at[idx, col])
            new, k = old, 0
            while new > upper:
                new, k = new / 10.0, k + 1
            df.at[idx, col] = round(new, 4)
            rows.append({"column": col, "row": int(idx) + 2, "old": old, "new": round(new, 4),
                         "factor": 10 ** k})
    return df, pd.DataFrame(rows, columns=["column", "row", "old", "new", "factor"])


def detect_placeholders(df: pd.DataFrame, cols: list[str] | None = None) -> pd.DataFrame:
    """Phát hiện giá trị gai: mode xuất hiện >= PLACEHOLDER_RATIO lần giá trị phổ biến thứ hai."""
    rows = []
    for col in cols or C.LAB_COLS + [C.AGE_COL]:
        vc = df[col].value_counts()
        first, second = int(vc.iloc[0]), int(vc.iloc[1])
        rows.append({"column": col, "value": float(vc.index[0]), "count": first,
                     "second_value": float(vc.index[1]), "second_count": second,
                     "ratio": first / second, "share": first / len(df),
                     "is_placeholder": first >= C.PLACEHOLDER_RATIO * second})
    return pd.DataFrame(rows)


def mask_placeholders(df: pd.DataFrame, placeholders: pd.DataFrame) -> pd.DataFrame:
    """Thay giá trị gai bằng NaN (coi là "không xét nghiệm")."""
    df = df.copy()
    for _, r in placeholders[placeholders.is_placeholder].iterrows():
        df.loc[np.isclose(df[r.column], r.value), r.column] = np.nan
    return df


def clean_dataset(mask: bool = True) -> dict:
    """Chạy toàn bộ các bước làm sạch theo từng dòng (không học tham số từ dữ liệu khác)."""
    raw = load_raw()
    df, harmonize_log = harmonize(raw)
    df, decimal_log = fix_decimal_errors(df)
    placeholders = detect_placeholders(df)
    clean = mask_placeholders(df, placeholders) if mask else df
    return {"raw": raw, "fixed": df, "clean": clean, "harmonize_log": harmonize_log,
            "decimal_log": decimal_log, "placeholders": placeholders}


def target_frame(clean: pd.DataFrame, target: str) -> pd.DataFrame:
    """Giữ các dòng có giá trị mục tiêu đo thật (không thiếu, không phải giá trị gai)."""
    return clean[clean[target].notna()]


def split_data(df: pd.DataFrame, target: str) -> dict[str, pd.DataFrame]:
    """Chia 70/15/15, phân tầng theo 5 nhóm phân vị của biến mục tiêu."""
    bins = pd.qcut(df[target], q=5, labels=False, duplicates="drop")
    train, temp = train_test_split(df, test_size=C.TEST_SIZE + C.VAL_SIZE,
                                   random_state=C.RANDOM_STATE, stratify=bins)
    temp_bins = pd.qcut(temp[target], q=5, labels=False, duplicates="drop")
    val, test = train_test_split(temp, test_size=C.TEST_SIZE / (C.TEST_SIZE + C.VAL_SIZE),
                                 random_state=C.RANDOM_STATE, stratify=temp_bins)
    return {"train": train, "val": val, "test": test}


def select_features(train: pd.DataFrame, target: str,
                    max_missing: float = C.DROP_MISSING_RATIO) -> tuple[list[str], list[str]]:
    """Chọn đặc trưng: bỏ mục tiêu, nhãn phân loại và cột thiếu > max_missing trên train."""
    numeric, dropped = [], []
    for col in C.NUMERIC_COLS:
        if col == target:
            continue
        if train[col].isna().mean() > max_missing:
            dropped.append(col)
        else:
            numeric.append(col)
    return numeric, dropped


class Winsorizer(BaseEstimator, TransformerMixin):
    """Kẹp giá trị vào khoảng phân vị [low, high] học được trên dữ liệu fit (bỏ qua NaN)."""

    def __init__(self, low: float = C.WINSOR_LOW, high: float = C.WINSOR_HIGH):
        self.low = low
        self.high = high

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.lower_ = np.nanquantile(X, self.low, axis=0)
        self.upper_ = np.nanquantile(X, self.high, axis=0)
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=float)
        return np.clip(X, self.lower_, self.upper_)

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)


def build_preprocessor(numeric: list[str], scale: bool = True, winsor: bool = True,
                       log_features: bool = True, indicator: bool = True) -> ColumnTransformer:
    """Pipeline tiền xử lý: kẹp phân vị -> log1p -> điền trung vị + cờ thiếu -> (chuẩn hóa z-score)."""
    num_steps = []
    if winsor:
        num_steps.append(("winsor", Winsorizer()))
    if log_features:
        num_steps.append(("log", _Log1p()))
    num_steps.append(("impute", SimpleImputer(strategy="median", add_indicator=indicator)))
    if scale:
        num_steps.append(("scale", StandardScaler()))
    cat_steps = [("impute", SimpleImputer(strategy="most_frequent")),
                 ("onehot", OneHotEncoder(drop="if_binary", handle_unknown="ignore"))]
    return ColumnTransformer([("num", Pipeline(num_steps), numeric),
                              ("cat", Pipeline(cat_steps), [C.GENDER_COL])],
                             verbose_feature_names_out=False)


class _Log1p(BaseEstimator, TransformerMixin):
    """Biến đổi log(1+x) làm giảm độ lệch phải của các chỉ số xét nghiệm."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.log1p(np.asarray(X, dtype=float))

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)
