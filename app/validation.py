"""Kiểm tra dữ liệu nhập: kiểu số (chấp nhận dấu phẩy), miền hợp lệ, trường bắt buộc. Lỗi trả về tiếng Việt theo từng trường."""
from __future__ import annotations

import math

from src import config as C

from reference import FIELDS, TARGET_INFO


class InputError(ValueError):
    """Lỗi dữ liệu nhập; errors là dict {tên trường: thông báo}."""

    def __init__(self, errors: dict[str, str], message: str = "Dữ liệu nhập chưa hợp lệ."):
        super().__init__(message)
        self.errors = errors
        self.message = message


def _fmt(x: float) -> str:
    """Số kiểu Việt Nam để đưa vào thông báo lỗi."""
    return f"{x:g}".replace(".", ",")


def parse_number(raw) -> float | None:
    """Chuyển chuỗi/số sang float; chuỗi rỗng -> None; ném ValueError nếu không phải số."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        if isinstance(raw, float) and math.isnan(raw):
            return None
        return float(raw)
    s = str(raw).strip().replace(" ", "")
    if s == "":
        return None
    if s.count(",") == 1 and "." not in s:
        s = s.replace(",", ".")
    v = float(s)
    if math.isnan(v) or math.isinf(v):
        raise ValueError
    return v


def validate_request(payload: dict) -> tuple[str, dict]:
    """Kiểm tra yêu cầu dự báo; trả về (biến đích, dict giá trị đã chuẩn hóa, NaN cho ô bỏ trống)."""
    if not isinstance(payload, dict):
        raise InputError({}, "Yêu cầu phải là JSON dạng đối tượng.")
    target = payload.get("target")
    if target not in TARGET_INFO:
        raise InputError({"target": "Chỉ số cần dự báo phải là một trong: " + ", ".join(TARGET_INFO)})
    raw = payload.get("values") or {}
    errors, values = {}, {}
    gender = C.GENDER_MAP.get(str(raw.get(C.GENDER_COL, "")).strip().lower())
    if gender not in FIELDS[C.GENDER_COL]["choices"]:
        errors[C.GENDER_COL] = "Chọn giới tính Nam hoặc Nữ."
    else:
        values[C.GENDER_COL] = gender
    for field, spec in FIELDS.items():
        if field == C.GENDER_COL or field == target:
            continue
        try:
            v = parse_number(raw.get(field))
        except (TypeError, ValueError):
            errors[field] = f"{spec['label']} phải là số (ví dụ 5,6 hoặc 5.6)."
            continue
        if v is None:
            if spec.get("required"):
                errors[field] = f"Vui lòng nhập {spec['label'].lower()}."
            else:
                values[field] = float("nan")
            continue
        lo, hi = spec["valid"]
        if not lo <= v <= hi:
            errors[field] = f"{spec['label']} phải trong khoảng {_fmt(lo)} – {_fmt(hi)} {spec['unit']}.".strip()
            continue
        values[field] = v
    if errors:
        raise InputError(errors)
    return target, values
