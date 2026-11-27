"""Tri thức miền dùng cho giao diện: định nghĩa trường nhập, ngưỡng tham chiếu, mẫu bệnh nhân, thông tin nhóm.

Các con số đánh giá mô hình KHÔNG nằm ở đây — chúng được đọc từ outputs/ do src/ sinh ra.
"""
from __future__ import annotations

TEAM = {
    "group": "Nhóm 3",
    "class": "Công nghệ thông tin 20.2",
    "course": "Khai phá dữ liệu",
    "lecturer": "TS. Bùi Ngọc Thăng",
    "school": "Trường Đại học Kinh doanh và Công nghệ Hà Nội — Viện Sau đại học",
    "members": [
        ("Thạch Minh Quân", "Nhóm trưởng"),
        ("Nguyễn Thị Tình", "Thành viên"),
        ("Hà Đức Trung", "Thành viên"),
        ("Đỗ Thị Yên", "Thành viên"),
        ("Nguyễn Vạn Phúc", "Thành viên"),
    ],
    "topic": "Mô hình hồi quy (Linear Regression, Random Forest Regression) trong dự báo y tế",
}

# Nhóm trường hiển thị trên form (LDL không có trong mô hình vì chỉ 12 số đo thật)
FIELD_GROUPS = [
    ("Thông tin chung", ["Tuoi", "GioiTinh"]),
    ("Đường huyết", ["Glucose", "HbA1C"]),
    ("Mỡ máu", ["Cholesterol", "HDL", "Triglycerid"]),
    ("Chức năng thận", ["Creatinine", "Ure", "AcidUric"]),
    ("Men gan", ["AST", "ALT"]),
]

# label, đơn vị, khoảng tham chiếu (min, max) để gắn nhãn trạng thái, khoảng hợp lệ để kiểm tra đầu vào, gợi ý
FIELDS = {
    "Tuoi": {"label": "Tuổi", "unit": "năm", "valid": (1, 110), "ref": None,
             "hint": "Bắt buộc", "required": True, "step": "1"},
    "GioiTinh": {"label": "Giới tính", "unit": "", "valid": None, "ref": None,
                 "hint": "Bắt buộc", "required": True, "choices": ["Nam", "Nữ"]},
    "Glucose": {"label": "Glucose lúc đói", "unit": "mmol/L", "valid": (1.0, 50.0), "ref": (3.9, 6.4),
                "hint": "Tham chiếu 3,9 – 6,4"},
    "HbA1C": {"label": "HbA1C", "unit": "%", "valid": (3.0, 20.0), "ref": (4.0, 5.6),
              "hint": "Tham chiếu 4,0 – 5,6"},
    "Cholesterol": {"label": "Cholesterol toàn phần", "unit": "mmol/L", "valid": (1.0, 20.0),
                    "ref": (2.6, 5.2), "hint": "Tối ưu < 5,2"},
    "HDL": {"label": "HDL-Cholesterol", "unit": "mmol/L", "valid": (0.2, 5.0), "ref": (1.0, 2.5),
            "hint": "Mong muốn ≥ 1,0"},
    "Triglycerid": {"label": "Triglycerid", "unit": "mmol/L", "valid": (0.1, 60.0), "ref": (0.4, 1.7),
                    "hint": "Bình thường < 1,7"},
    "Creatinine": {"label": "Creatinine", "unit": "µmol/L", "valid": (5.0, 2000.0), "ref": (44.0, 106.0),
                   "hint": "Nam 62 – 106, nữ 44 – 88"},
    "Ure": {"label": "Ure", "unit": "mmol/L", "valid": (0.5, 80.0), "ref": (2.5, 7.5),
            "hint": "Tham chiếu 2,5 – 7,5"},
    "AcidUric": {"label": "Acid uric", "unit": "µmol/L", "valid": (50.0, 1500.0), "ref": (150.0, 420.0),
                 "hint": "Nam < 420, nữ < 360"},
    "AST": {"label": "AST (GOT)", "unit": "U/L", "valid": (1.0, 1000.0), "ref": (5.0, 40.0),
            "hint": "Bình thường ≤ 40"},
    "ALT": {"label": "ALT (GPT)", "unit": "U/L", "valid": (1.0, 1000.0), "ref": (5.0, 40.0),
            "hint": "Bình thường ≤ 40"},
}

# Biến đích: mô tả, thang hiển thị, các vùng tham chiếu (từ, đến, nhãn, mức)
TARGET_INFO = {
    "Glucose": {
        "title": "Glucose lúc đói", "short": "Đường huyết", "unit": "mmol/L", "scale": (2.0, 20.0),
        "zones": [(2.0, 3.9, "Thấp", "warn"), (3.9, 5.6, "Bình thường", "ok"),
                  (5.6, 7.0, "Tiền đái tháo đường", "warn"), (7.0, 20.0, "Ngưỡng đái tháo đường", "bad")],
        "desc": "Chỉ số trung tâm trong chẩn đoán đái tháo đường (ngưỡng ADA/WHO ≥ 7,0 mmol/L).",
    },
    "Creatinine": {
        "title": "Creatinine máu", "short": "Chức năng thận", "unit": "µmol/L", "scale": (20.0, 300.0),
        "zones": [(20.0, 44.0, "Thấp", "warn"), (44.0, 106.0, "Bình thường", "ok"),
                  (106.0, 177.0, "Tăng", "warn"), (177.0, 300.0, "Tăng nhiều", "bad")],
        "desc": "Phản ánh chức năng lọc của thận — liên quan biến chứng thận ở người tiểu đường.",
    },
    "ALT": {
        "title": "ALT (GPT)", "short": "Men gan", "unit": "U/L", "scale": (0.0, 200.0),
        "zones": [(0.0, 40.0, "Bình thường", "ok"), (40.0, 120.0, "Tăng", "warn"),
                  (120.0, 200.0, "Tăng nhiều", "bad")],
        "desc": "Men gan đặc hiệu, thường tăng trong viêm gan, gan nhiễm mỡ.",
    },
}

# Mẫu bệnh nhân minh họa (kế thừa 3 mẫu của sản phẩm cũ, bỏ trống các xét nghiệm "chưa làm" như dữ liệu thật)
PRESETS = {
    "tong_quat": {
        "label": "Khám tổng quát", "desc": "Chỉ có các xét nghiệm cơ bản",
        "values": {"Tuoi": 34, "GioiTinh": "Nam", "Glucose": 5.0, "Creatinine": 82, "Ure": 4.8,
                   "AST": 22, "ALT": 19},
    },
    "tien_tieu_duong": {
        "label": "Tiền tiểu đường", "desc": "Đường huyết và mỡ máu ranh giới",
        "values": {"Tuoi": 48, "GioiTinh": "Nữ", "Glucose": 6.8, "HbA1C": 6.1, "Cholesterol": 5.4,
                   "HDL": 1.1, "Triglycerid": 2.1, "Creatinine": 68, "Ure": 5.2, "AcidUric": 340,
                   "AST": 28, "ALT": 31},
    },
    "roi_loan": {
        "label": "Rối loạn chuyển hóa", "desc": "Nhiều chỉ số vượt ngưỡng",
        "values": {"Tuoi": 56, "GioiTinh": "Nam", "Glucose": 11.5, "HbA1C": 8.8, "Cholesterol": 6.8,
                   "HDL": 0.9, "Triglycerid": 3.8, "Creatinine": 115, "Ure": 8.2, "AcidUric": 480,
                   "AST": 48, "ALT": 55},
    },
}

GENDER_REF = {"Creatinine": {"Nam": (62.0, 106.0), "Nữ": (44.0, 88.0)},
              "AcidUric": {"Nam": (150.0, 420.0), "Nữ": (150.0, 360.0)}}


def reference_status(field: str, value: float, gender: str | None = None) -> tuple[str, str]:
    """Trả về (nhãn trạng thái, mức ok/warn/bad) khi đối chiếu một chỉ số với khoảng tham chiếu."""
    ref = GENDER_REF.get(field, {}).get(gender or "", FIELDS[field]["ref"])
    if ref is None:
        return "", "none"
    lo, hi = ref
    if field == "HDL":
        return ("Thấp", "warn") if value < lo else ("Đạt", "ok")
    if field == "Glucose" and value >= 7.0:
        return "Vượt ngưỡng ĐTĐ", "bad"
    if field == "HbA1C" and value >= 6.5:
        return "Vượt ngưỡng ĐTĐ", "bad"
    if value < lo:
        return "Thấp", "warn"
    if value > hi * 2:
        return "Tăng nhiều", "bad"
    if value > hi:
        return "Cao", "warn"
    return "Bình thường", "ok"
