"""Khai báo các mô hình hồi quy và lưới siêu tham số."""
from __future__ import annotations

import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from src import config as C
from src.preprocess import build_preprocessor


def _estimators() -> dict:
    """Mô hình gốc; mô hình dựa trên khoảng cách/tuyến tính cần chuẩn hóa, mô hình cây thì không."""
    rs = C.RANDOM_STATE
    return {
        "dummy": (DummyRegressor(strategy="mean"), True),
        "linear": (LinearRegression(), True),
        "ridge": (Ridge(random_state=rs), True),
        "knn": (KNeighborsRegressor(), True),
        "tree": (DecisionTreeRegressor(random_state=rs), False),
        "rf": (RandomForestRegressor(random_state=rs, n_jobs=1), False),
    }


PARAM_GRIDS = {
    "dummy": {},
    "linear": {},
    "ridge": {"model__regressor__alpha": [0.01, 0.1, 1.0, 10.0, 100.0]},
    "knn": {"model__regressor__n_neighbors": [5, 15, 30, 50],
            "model__regressor__weights": ["uniform", "distance"]},
    "tree": {"model__regressor__max_depth": [3, 5, 8, 12],
             "model__regressor__min_samples_leaf": [5, 20, 50]},
    "rf": {"model__regressor__n_estimators": [300],
           "model__regressor__max_depth": [None, 8, 16],
           "model__regressor__min_samples_leaf": [1, 5, 15],
           "model__regressor__max_features": [0.33, 0.6, 1.0]},
}


def search_space(name: str) -> list[dict]:
    """Lưới tìm kiếm: siêu tham số mô hình x (có / không biến đổi log biến mục tiêu)."""
    grid = PARAM_GRIDS[name]
    return [{**grid, "model__func": [np.log], "model__inverse_func": [np.exp]},
            {**grid, "model__func": [None], "model__inverse_func": [None]}]


def make_pipeline(name: str, numeric: list[str], log_target: bool = True,
                  **prep_options) -> Pipeline:
    """Pipeline = tiền xử lý (fit trên train) + mô hình; mục tiêu biến đổi log nếu log_target."""
    est, scale = _estimators()[name]
    model = (TransformedTargetRegressor(regressor=est, func=np.log, inverse_func=np.exp)
             if log_target else TransformedTargetRegressor(regressor=est))
    prep = build_preprocessor(numeric, scale=scale, **prep_options)
    return Pipeline([("prep", prep), ("model", model)])
